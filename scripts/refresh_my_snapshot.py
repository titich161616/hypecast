"""
Refresh today's holding snapshot for a single wallet from live on-chain data.

Use this when you've bought (or sold) more $HYPE during the week and want the
dashboard's frozen "Supply Held" number to catch up to your real balance.

Normally the daily snapshotter (jobs/snapshot_runner.py) runs at 00:00 UTC and
freezes everyone's tier for credit-calc purposes. This script lets a single
wallet force-refresh outside that cadence for testing/dev.

Run on the server:
    cd /opt/hypecast && .venv/bin/python -m scripts.refresh_my_snapshot <WALLET>

If <WALLET> is omitted, defaults to the smoke-test wallet.
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from datetime import datetime, timezone

from sqlalchemy import select

from db.models import HoldingSnapshot, User
from db.session import get_session
from services.holdings.live_check import fetch_live_balance

DEFAULT_WALLET = os.getenv("TEST_USER_WALLET")


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    log = logging.getLogger("refresh_snapshot")

    wallet = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_WALLET
    if not wallet:
        log.error("❌ Pass wallet as first arg, or set TEST_USER_WALLET in .env")
        sys.exit(1)
    log.info("Refreshing snapshot for %s", wallet)

    live = await fetch_live_balance(wallet)
    if live is None:
        log.error("❌ Could not fetch live balance — is HOST_TOKEN_MINT set?")
        sys.exit(1)

    log.info(
        "Live: balance=%s, supply_pct=%s (%.4f%%), tier=%s",
        live.balance,
        live.supply_pct,
        float(live.supply_pct) * 100,
        live.tier.value,
    )

    today = datetime.now(timezone.utc).date()

    async with get_session() as session:
        # Find or create the user row
        user = (
            await session.execute(select(User).where(User.wallet == wallet))
        ).scalar_one_or_none()
        if user is None:
            user = User(wallet=wallet)
            session.add(user)
            await session.flush()

        # Find or create today's snapshot
        snap = (
            await session.execute(
                select(HoldingSnapshot).where(
                    HoldingSnapshot.user_id == user.id,
                    HoldingSnapshot.snapshot_date == today,
                )
            )
        ).scalar_one_or_none()

        if snap is None:
            snap = HoldingSnapshot(
                snapshot_date=today,
                user_id=user.id,
                balance=live.balance,
                supply_pct=live.supply_pct,
                tier=live.tier.value,
            )
            session.add(snap)
            log.info("Inserted new snapshot for %s", today)
        else:
            snap.balance = live.balance
            snap.supply_pct = live.supply_pct
            snap.tier = live.tier.value
            log.info("Updated existing snapshot for %s", today)

    log.info("✅ Snapshot refreshed. Reload /dashboard to see the new frozen value.")
    log.info("   Note: this only affects today's row. The credit_weekly row")
    log.info("   (tier_at_week_start, supply_pct_at_week_start) still uses the")
    log.info("   Sunday-before-week-start tier, so this week's CREDIT is unchanged.")
    log.info("   Next week's credit will use this snapshot if you hold through Sunday.")


if __name__ == "__main__":
    asyncio.run(main())
