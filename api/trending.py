"""Trending page endpoints — public read, admin write."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import require_admin
from db.models import TrendingToken, User
from db.session import get_session_dep
from services.trending import curator

router = APIRouter(prefix="/trending", tags=["trending"])


class TrendingTokenOut(BaseModel):
    mint: str
    symbol: Optional[str]
    name: Optional[str]
    image_url: Optional[str]
    market_cap_usd: Optional[float]
    liquidity_usd: Optional[float]
    kol_buy_count: int
    score: Optional[float]
    status: str
    approved_at: Optional[datetime]


def _to_out(row) -> TrendingTokenOut:
    return TrendingTokenOut(
        mint=row.mint,
        symbol=row.symbol,
        name=row.name,
        image_url=row.image_url,
        market_cap_usd=float(row.market_cap_usd) if row.market_cap_usd else None,
        liquidity_usd=float(row.liquidity_usd) if row.liquidity_usd else None,
        kol_buy_count=row.kol_buy_count,
        score=float(row.score) if row.score else None,
        status=row.status,
        approved_at=row.approved_at,
    )


@router.get("", response_model=list[TrendingTokenOut])
async def list_trending(session: AsyncSession = Depends(get_session_dep)):
    rows = await curator.list_approved(session)
    return [_to_out(r) for r in rows]


@router.get("/showcase", response_model=list[TrendingTokenOut])
async def showcase(
    limit: int = 12,
    session: AsyncSession = Depends(get_session_dep),
):
    """
    Top trending tokens by score, regardless of approval status.
    Used by the marketing landing page to showcase what's currently
    moving on Solana via our DexScreener feed (refreshed every 15 min).

    Public, no auth, no curation gate — these are NOT tradeable from
    the platform until an admin approves them on /trending.
    """
    stmt = (
        select(TrendingToken)
        .where(TrendingToken.removed_at.is_(None))
        .where(TrendingToken.liquidity_usd.isnot(None))
        .order_by(TrendingToken.score.desc().nullslast())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [_to_out(r) for r in rows]


@router.get("/pending", response_model=list[TrendingTokenOut])
async def list_pending(
    session: AsyncSession = Depends(get_session_dep),
    _admin: User = Depends(require_admin),
):
    rows = await curator.list_pending(session)
    return [_to_out(r) for r in rows]


@router.post("/{mint}/approve")
async def approve(
    mint: str,
    session: AsyncSession = Depends(get_session_dep),
    admin: User = Depends(require_admin),
):
    ok = await curator.approve(session, mint, admin.wallet)
    if not ok:
        raise HTTPException(404, "not found")
    await session.commit()
    return {"ok": True}


@router.post("/{mint}/reject")
async def reject(
    mint: str,
    session: AsyncSession = Depends(get_session_dep),
    _admin: User = Depends(require_admin),
):
    ok = await curator.reject(session, mint)
    if not ok:
        raise HTTPException(404, "not found")
    await session.commit()
    return {"ok": True}


@router.post("/{mint}/remove")
async def remove(
    mint: str,
    session: AsyncSession = Depends(get_session_dep),
    _admin: User = Depends(require_admin),
):
    ok = await curator.remove(session, mint)
    if not ok:
        raise HTTPException(404, "not found")
    await session.commit()
    return {"ok": True}
