"""
Payout dispatcher — turns PENDING-* payout rows into real SOL transfers.

Uses the Treasury Wallet (TREASURY_WALLET_PRIVATE_KEY) to sign transfers.
Converts USD → SOL at the current price reference (same constant the rest
of the platform uses; replace with an oracle later if needed).

Runs every 60s. Safe to interrupt — rows stay PENDING until successful
signature lands.
"""
from __future__ import annotations

import asyncio
import logging
from decimal import Decimal
from typing import List, Optional

import base58
import httpx
from solders.hash import Hash
from solders.keypair import Keypair
from solders.message import MessageV0
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer
from solders.transaction import VersionedTransaction
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.models import Payout
from db.session import get_session
from services.pricing import get_sol_usd

log = logging.getLogger(__name__)

LAMPORTS_PER_SOL = 1_000_000_000


def _load_treasury_keypair() -> Optional[Keypair]:
    sk = settings.TREASURY_WALLET_PRIVATE_KEY
    if not sk:
        return None
    try:
        # Accepts base58-encoded 64-byte secret key (Phantom/Solflare export format)
        raw = base58.b58decode(sk)
        if len(raw) == 64:
            return Keypair.from_bytes(raw)
        # Or JSON array
        if sk.strip().startswith("["):
            import json
            arr = json.loads(sk)
            return Keypair.from_bytes(bytes(arr))
    except Exception as e:
        log.error("treasury keypair load failed: %s", e)
    return None


async def _send_transfer(
    kp: Keypair,
    to_wallet: str,
    lamports: int,
) -> Optional[str]:
    """Returns tx signature on success, None on failure."""
    rpc = settings.SOLANA_RPC_URL

    # Get recent blockhash
    async with httpx.AsyncClient(timeout=15.0) as client:
        bh_payload = {"jsonrpc": "2.0", "id": 1, "method": "getLatestBlockhash",
                      "params": [{"commitment": "finalized"}]}
        r = await client.post(rpc, json=bh_payload)
        r.raise_for_status()
        bh_str = r.json()["result"]["value"]["blockhash"]
        blockhash = Hash.from_string(bh_str)

        # Build instruction
        ix = transfer(TransferParams(
            from_pubkey=kp.pubkey(),
            to_pubkey=Pubkey.from_string(to_wallet),
            lamports=lamports,
        ))

        # Build + sign tx
        msg = MessageV0.try_compile(
            payer=kp.pubkey(),
            instructions=[ix],
            address_lookup_table_accounts=[],
            recent_blockhash=blockhash,
        )
        tx = VersionedTransaction(msg, [kp])
        raw_tx = bytes(tx)

        # Submit
        import base64
        send_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "sendTransaction",
            "params": [base64.b64encode(raw_tx).decode(), {"encoding": "base64", "skipPreflight": False}],
        }
        r2 = await client.post(rpc, json=send_payload)
        r2.raise_for_status()
        data = r2.json()
        if "error" in data:
            log.error("sendTransaction error: %s", data["error"])
            return None
        return data["result"]


async def fetch_pending_payouts(session: AsyncSession, limit: int = 25) -> List[Payout]:
    stmt = (
        select(Payout)
        .where(Payout.tx_sig.like("PENDING-%"))
        .order_by(Payout.paid_at.asc())
        .limit(limit)
    )
    return list((await session.execute(stmt)).scalars().all())


async def dispatch_pending() -> int:
    """One pass. Returns count of payouts successfully dispatched."""
    kp = _load_treasury_keypair()
    if kp is None:
        log.warning("TREASURY_WALLET_PRIVATE_KEY not set; skipping payout dispatch")
        return 0

    # EXEC_PAYOUT=force_live skips the DRY_RUN gate so we can validate signing
    # on devnet without mocking out PumpPortal swaps elsewhere.
    force_live = settings.EXEC_PAYOUT == "force_live"
    sol_usd = await get_sol_usd()    # fetched once per pass — same price for every payout in batch

    if settings.DRY_RUN and not force_live:
        # In dry-run, just stamp the payout with a fake signature
        async with get_session() as session:
            pending = await fetch_pending_payouts(session)
            for p in pending:
                p.tx_sig = f"DRYRUN-PAY-{p.id.hex[:12]}"
                if p.amount_sol is None:
                    p.amount_sol = (p.amount_usd / sol_usd).quantize(Decimal("0.000001"))
            return len(pending)

    if settings.DRY_RUN and force_live:
        log.info("EXEC_PAYOUT=force_live — dispatching real on-chain payouts even though DRY_RUN=true (devnet test mode)")

    dispatched = 0
    async with get_session() as session:
        pending = await fetch_pending_payouts(session)
        for p in pending:
            sol_amount = (p.amount_usd / sol_usd).quantize(Decimal("0.000001"))
            lamports = int(sol_amount * LAMPORTS_PER_SOL)
            if lamports <= 0:
                p.tx_sig = f"SKIPPED-ZERO-{p.id.hex[:12]}"
                continue

            # Need user's wallet
            await session.refresh(p, ["user"])
            to_wallet = p.user.wallet

            sig = await _send_transfer(kp, to_wallet, lamports)
            if sig is None:
                log.warning("payout dispatch failed for %s", p.id)
                continue
            p.tx_sig = sig
            p.amount_sol = sol_amount
            dispatched += 1
            log.info("paid out %s ($%s = %s SOL) to %s — tx %s",
                     p.id, p.amount_usd, sol_amount, to_wallet, sig)
            await asyncio.sleep(0.5)        # Rate limit

    return dispatched
