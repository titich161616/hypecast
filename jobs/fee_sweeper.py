"""
Creator-fee sweeper — REAL on-chain transfer from creator-fee wallet to
the Treasury Wallet.

Runs every 30 minutes. Reads the creator-fee wallet's SOL balance, leaves
a small reserve for rent, and sweeps the rest into the Treasury Wallet
via a signed transfer transaction.

Requires two private keys in .env:
  CREATOR_FEE_WALLET_PRIVATE_KEY  — signs the outgoing sweep
  TREASURY_WALLET                  — destination (public address only)

In DRY_RUN, we record what WOULD have been swept without signing.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
from decimal import Decimal
from typing import Optional

import base58
import httpx
from solders.hash import Hash
from solders.keypair import Keypair
from solders.message import MessageV0
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer
from solders.transaction import VersionedTransaction

from config import settings
from db.session import get_session
from services.pool import balance as pool_balance
from services.pricing import get_sol_usd
from services.util import current_week_start

log = logging.getLogger(__name__)

LAMPORTS_PER_SOL = 1_000_000_000
# Leave ~0.005 SOL for rent + future fees (≈ $1)
RENT_RESERVE_LAMPORTS = 5_000_000
# Skip sweep if there's less than 0.01 SOL above the reserve (not worth the tx fee)
MIN_SWEEP_LAMPORTS = 10_000_000


def _load_keypair(env_key: str) -> Optional[Keypair]:
    sk = os.getenv(env_key, "")
    if not sk:
        return None
    try:
        raw = base58.b58decode(sk)
        if len(raw) == 64:
            return Keypair.from_bytes(raw)
        if sk.strip().startswith("["):
            arr = json.loads(sk)
            return Keypair.from_bytes(bytes(arr))
    except Exception as e:
        log.error("keypair load failed for %s: %s", env_key, e)
    return None


async def _get_balance_lamports(wallet: str) -> int:
    payload = {"jsonrpc": "2.0", "id": 1, "method": "getBalance",
               "params": [wallet, {"commitment": "confirmed"}]}
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.post(settings.SOLANA_RPC_URL, json=payload)
        r.raise_for_status()
        return r.json().get("result", {}).get("value", 0)


async def _send_sol_transfer(kp: Keypair, to_wallet: str, lamports: int) -> Optional[str]:
    """Returns tx signature on success, None on failure."""
    rpc = settings.SOLANA_RPC_URL
    async with httpx.AsyncClient(timeout=15.0) as client:
        bh_payload = {"jsonrpc": "2.0", "id": 1, "method": "getLatestBlockhash",
                      "params": [{"commitment": "finalized"}]}
        r = await client.post(rpc, json=bh_payload)
        r.raise_for_status()
        bh = r.json()["result"]["value"]["blockhash"]
        blockhash = Hash.from_string(bh)

        ix = transfer(TransferParams(
            from_pubkey=kp.pubkey(),
            to_pubkey=Pubkey.from_string(to_wallet),
            lamports=lamports,
        ))
        msg = MessageV0.try_compile(
            payer=kp.pubkey(),
            instructions=[ix],
            address_lookup_table_accounts=[],
            recent_blockhash=blockhash,
        )
        tx = VersionedTransaction(msg, [kp])
        raw_tx = bytes(tx)

        send_payload = {
            "jsonrpc": "2.0", "id": 1, "method": "sendTransaction",
            "params": [base64.b64encode(raw_tx).decode(),
                       {"encoding": "base64", "skipPreflight": False, "maxRetries": 3}],
        }
        r2 = await client.post(rpc, json=send_payload)
        r2.raise_for_status()
        data = r2.json()
        if "error" in data:
            log.error("sweep sendTransaction error: %s", data["error"])
            return None
        return data["result"]


async def job_fee_sweep():
    try:
        creator_wallet = settings.CREATOR_FEE_WALLET
        treasury = settings.HOST_TREASURY_WALLET or os.getenv("TREASURY_WALLET", "")
        if not creator_wallet:
            return  # nothing to sweep from
        if not treasury:
            log.warning("HOST_TREASURY_WALLET / TREASURY_WALLET unset; skipping sweep")
            return

        bal_lamports = await _get_balance_lamports(creator_wallet)
        sweepable = bal_lamports - RENT_RESERVE_LAMPORTS

        if sweepable < MIN_SWEEP_LAMPORTS:
            return  # not worth the gas

        sol_amount = Decimal(sweepable) / Decimal(LAMPORTS_PER_SOL)
        sol_usd = await get_sol_usd()
        usd_amount = (sol_amount * sol_usd).quantize(Decimal("0.01"))
        week = current_week_start()

        if settings.DRY_RUN:
            # Just record the would-be sweep in pool's fees_collected
            async with get_session() as session:
                await pool_balance.credit_pool_fees(session, week, creator_fees=usd_amount)
            log.info("DRY sweep — would have moved %.4f SOL ($%s) from %s → %s",
                     float(sol_amount), usd_amount, creator_wallet[:8], treasury[:8])
            return

        # Live path: sign + send the SOL transfer
        kp = _load_keypair("CREATOR_FEE_WALLET_PRIVATE_KEY")
        if kp is None:
            log.warning("CREATOR_FEE_WALLET_PRIVATE_KEY missing; cannot sign sweep tx")
            return
        if str(kp.pubkey()) != creator_wallet:
            log.error("CREATOR_FEE_WALLET_PRIVATE_KEY pubkey %s != CREATOR_FEE_WALLET %s — refusing to sign",
                      str(kp.pubkey()), creator_wallet)
            return

        sig = await _send_sol_transfer(kp, treasury, sweepable)
        if sig is None:
            log.warning("sweep tx failed; will retry next cycle")
            return

        # Confirm + book in DB
        async with get_session() as session:
            await pool_balance.credit_pool_fees(session, week, creator_fees=usd_amount)
        log.info("✅ swept %.4f SOL ($%s) from %s → %s — tx %s",
                 float(sol_amount), usd_amount, creator_wallet[:8], treasury[:8], sig)
        await asyncio.sleep(1)  # rate limit

    except Exception as e:
        log.exception("fee_sweep failed: %s", e)
