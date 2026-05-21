"""
Sign-In With Solana (SIWS) auth.

Flow:
  1. POST /auth/challenge  with { wallet } → returns nonce + message
  2. Frontend signs message with wallet
  3. POST /auth/verify    with { wallet, signature, message } → returns JWT
  4. Subsequent requests use Authorization: Bearer <jwt>
"""
from __future__ import annotations

import base64
import secrets
from datetime import datetime, timedelta, timezone

import base58
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from nacl.signing import VerifyKey
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.models import User
from db.session import get_session_dep

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer()

# In-memory nonce store. For production move to Redis with TTL.
_NONCE_STORE: dict[str, tuple[str, datetime]] = {}
NONCE_TTL_SECONDS = 600


class ChallengeReq(BaseModel):
    wallet: str = Field(..., min_length=32, max_length=44)


class ChallengeResp(BaseModel):
    nonce: str
    message: str


class VerifyReq(BaseModel):
    wallet: str
    signature: str        # base58-encoded signature from wallet adapter
    message: str          # full message that was signed


class VerifyResp(BaseModel):
    token: str
    expires_at: datetime


@router.post("/challenge", response_model=ChallengeResp)
async def issue_challenge(req: ChallengeReq) -> ChallengeResp:
    nonce = secrets.token_urlsafe(24)
    issued_at = datetime.now(timezone.utc).isoformat()
    message = (
        f"hypecast.app wants you to sign in with your Solana account:\n"
        f"{req.wallet}\n\n"
        f"Nonce: {nonce}\n"
        f"Issued At: {issued_at}"
    )
    _NONCE_STORE[req.wallet] = (nonce, datetime.now(timezone.utc))
    return ChallengeResp(nonce=nonce, message=message)


def _verify_solana_signature(wallet: str, message: str, signature_b58: str) -> bool:
    try:
        pubkey_bytes = base58.b58decode(wallet)
        sig_bytes = base58.b58decode(signature_b58)
        VerifyKey(pubkey_bytes).verify(message.encode("utf-8"), sig_bytes)
        return True
    except Exception:
        return False


@router.post("/verify", response_model=VerifyResp)
async def verify_signature(
    req: VerifyReq,
    session: AsyncSession = Depends(get_session_dep),
) -> VerifyResp:
    stored = _NONCE_STORE.get(req.wallet)
    if not stored:
        raise HTTPException(status_code=400, detail="no active challenge")
    nonce, issued_at = stored
    if datetime.now(timezone.utc) - issued_at > timedelta(seconds=NONCE_TTL_SECONDS):
        _NONCE_STORE.pop(req.wallet, None)
        raise HTTPException(status_code=400, detail="challenge expired")
    if nonce not in req.message:
        raise HTTPException(status_code=400, detail="nonce mismatch")

    if not _verify_solana_signature(req.wallet, req.message, req.signature):
        raise HTTPException(status_code=401, detail="invalid signature")

    # Upsert user
    res = await session.execute(select(User).where(User.wallet == req.wallet))
    user = res.scalar_one_or_none()
    if user is None:
        user = User(wallet=req.wallet)
        session.add(user)
        await session.flush()
    await session.commit()

    _NONCE_STORE.pop(req.wallet, None)

    exp = datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXP_HOURS)
    token = jwt.encode(
        {"sub": str(user.id), "wallet": user.wallet, "exp": exp},
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALG,
    )
    return VerifyResp(token=token, expires_at=exp)


async def current_user(
    creds: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_session_dep),
) -> User:
    try:
        payload = jwt.decode(creds.credentials, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
        wallet = payload["wallet"]
    except (JWTError, KeyError):
        raise HTTPException(status_code=401, detail="invalid token")
    res = await session.execute(select(User).where(User.wallet == wallet))
    user = res.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="user not found")
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if user.wallet not in settings.admin_wallet_list:
        raise HTTPException(status_code=403, detail="admin only")
    return user
