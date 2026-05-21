"""
Devnet end-to-end smoke test.

Creates a fake user + holding + closed position + pending payout, then runs
the payout dispatcher once. Reports the real on-chain tx signature if it works.

Prerequisites (see DEVNET_TEST.md):
  - SOLANA_RPC_URL=https://api.devnet.solana.com
  - HOST_TOKEN_MINT=<devnet test mint>
  - TREASURY_WALLET_PRIVATE_KEY=<funded devnet keypair, base58>
  - HOST_TREASURY_WALLET=<treasury pubkey>
  - EXEC_PAYOUT=force_live
  - DRY_RUN can stay true (we want to skip PumpPortal)

Run on the server:
    cd /opt/hypecast && .venv/bin/python -m scripts.devnet_smoke
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import delete, select

from config import settings
from db.models import (
    CreditWeekly,
    HoldingSnapshot,
    Payout,
    PoolWeekly,
    Position,
    PositionStatusEnum,
    User,
)
from db.session import get_session
from services.pool.payout_dispatch import dispatch_pending

# Test recipient — set TEST_USER_WALLET in .env (see .env.example)
TEST_USER_WALLET = os.getenv("TEST_USER_WALLET")


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    log = logging.getLogger("devnet_smoke")

    # ── Preflight ─────────────────────────────────────────────────
    if not TEST_USER_WALLET:
        log.error("❌ TEST_USER_WALLET env var not set — required for devnet smoke test")
        log.error("   Add it to .env (see .env.example for the placeholder)")
        sys.exit(1)
    if "devnet" not in settings.SOLANA_RPC_URL.lower():
        log.error("❌ SOLANA_RPC_URL doesn't look like devnet: %s", settings.SOLANA_RPC_URL)
        log.error("   Devnet test must NOT run against mainnet — aborting.")
        sys.exit(1)
    if settings.EXEC_PAYOUT != "force_live":
        log.error("❌ EXEC_PAYOUT must be 'force_live' for this test. Got: %s", settings.EXEC_PAYOUT)
        sys.exit(1)
    if not settings.TREASURY_WALLET_PRIVATE_KEY:
        log.error("❌ TREASURY_WALLET_PRIVATE_KEY not set")
        sys.exit(1)

    log.info("Preflight OK — running on devnet with force_live payouts")

    # ── Setup test data ──────────────────────────────────────────
    today = datetime.now(timezone.utc).date()
    week_start = today - timedelta(days=today.weekday())
    payout_amount_usd = Decimal("20.00")

    async with get_session() as session:
        # Wipe any prior devnet test artifacts for this wallet
        result = await session.execute(select(User).where(User.wallet == TEST_USER_WALLET))
        user = result.scalar_one_or_none()
        if user:
            await session.execute(delete(Payout).where(Payout.user_id == user.id))
            await session.execute(delete(Position).where(Position.user_id == user.id))
            await session.execute(delete(HoldingSnapshot).where(HoldingSnapshot.user_id == user.id))
            await session.execute(delete(CreditWeekly).where(CreditWeekly.user_id == user.id))
        else:
            user = User(wallet=TEST_USER_WALLET)
            session.add(user)
            await session.flush()

        # Snapshot for tier
        snap = HoldingSnapshot(
            snapshot_date=today,
            user_id=user.id,
            balance=Decimal("30000000"),
            supply_pct=Decimal("0.03"),
            tier="Diamond",
        )
        session.add(snap)

        # Credit row
        credit = CreditWeekly(
            week_start=week_start,
            user_id=user.id,
            credit_total=Decimal("500.00"),
            credit_used=Decimal("100.00"),
            realized_pnl=Decimal("40.00"),
            in_cooldown=False,
            tier_at_week_start="Diamond",
            supply_pct_at_week_start=Decimal("0.03"),
        )
        session.add(credit)

        # Ensure pool row exists
        pool_q = await session.execute(select(PoolWeekly).where(PoolWeekly.week_start == week_start))
        if pool_q.scalar_one_or_none() is None:
            session.add(PoolWeekly(week_start=week_start, starting_balance=Decimal("1000.00")))

        # Closed position
        pos = Position(
            id=uuid4(),
            user_id=user.id,
            mint="DEVNETXXXX",
            entry_price_usd=Decimal("0.001"),
            entry_amount_usd=Decimal("99.00"),
            entry_token_amount=Decimal("99000"),
            platform_fee_usd=Decimal("1.00"),
            exit_price_usd=Decimal("0.0014"),
            exit_amount_usd=Decimal("139.00"),
            realized_pnl_usd=Decimal("40.00"),
            stop_loss_pct=Decimal("-0.70"),
            take_profit_pct=Decimal("1.0"),
            status=PositionStatusEnum.CLOSED.value,
            open_tx="DEVNET-SMOKE-OPEN",
            close_tx="DEVNET-SMOKE-CLOSE",
            opened_at=datetime.now(timezone.utc) - timedelta(hours=1),
            closed_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )
        session.add(pos)
        await session.flush()

        # Pending payout row
        payout = Payout(
            id=uuid4(),
            user_id=user.id,
            position_id=pos.id,
            amount_usd=payout_amount_usd,
            tx_sig=f"PENDING-{pos.id.hex[:12]}",
        )
        session.add(payout)
        payout_id = payout.id

        log.info("Seeded smoke-test data — payout id: %s, amount: $%s", payout_id, payout_amount_usd)

    # ── Run dispatcher ───────────────────────────────────────────
    log.info("Dispatching pending payouts (this will sign + send a REAL devnet tx)…")
    n = await dispatch_pending()
    log.info("Dispatcher processed %d payouts", n)

    # ── Verify ───────────────────────────────────────────────────
    async with get_session() as session:
        result = await session.execute(select(Payout).where(Payout.id == payout_id))
        p = result.scalar_one()
        tx_sig = p.tx_sig

    if tx_sig.startswith("PENDING-"):
        log.error("❌ Payout still PENDING — dispatcher did not process it")
        log.error("   Check journalctl -u hypecast for errors")
        sys.exit(1)
    if tx_sig.startswith("DRYRUN-"):
        log.error("❌ Payout marked as DRY_RUN — EXEC_PAYOUT=force_live was not honored")
        sys.exit(1)
    if tx_sig.startswith("SKIPPED-"):
        log.error("❌ Payout SKIPPED — likely lamports=0, check SOL_USD_REF / amount")
        sys.exit(1)

    log.info("")
    log.info("══════════════════ ✅ SUCCESS ══════════════════")
    log.info("Payout dispatched on Solana devnet!")
    log.info("Amount:   $%s (~%s SOL)", p.amount_usd, p.amount_sol)
    log.info("To:       %s", TEST_USER_WALLET)
    log.info("Tx:       %s", tx_sig)
    log.info("Explorer: https://explorer.solana.com/tx/%s?cluster=devnet", tx_sig)
    log.info("")
    log.info("Open that link to verify the SOL transfer on-chain.")
    log.info("Open the wallet in Phantom (with network set to devnet) to see the funds.")


if __name__ == "__main__":
    asyncio.run(main())
