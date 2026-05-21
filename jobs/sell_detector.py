"""
Runs every 30 minutes. For each user with active credit this week, fetches
their LIVE host-token balance from Solana RPC and compares against their
week-start tier.

If they've dropped tier → mark `credit_weekly.in_cooldown = True` so they
can't open any more positions this week.

This catches sells that happen between trades. The per-trade live check in
api/trade.py is the strict path; this is the safety net for users who sold
but haven't tried to trade yet.
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from db.models import AuditLog, CreditWeekly, User
from db.session import get_session
from services.holdings.live_check import fetch_live_balance, has_dropped_below
from services.util import current_week_start

log = logging.getLogger(__name__)


async def job_sell_detector():
    week = current_week_start()
    checked = 0
    flagged = 0

    async with get_session() as session:
        # Only check users with active credit who aren't already in cooldown
        stmt = (
            select(CreditWeekly, User)
            .join(User, CreditWeekly.user_id == User.id)
            .where(CreditWeekly.week_start == week)
            .where(CreditWeekly.in_cooldown.is_(False))
            .where(CreditWeekly.credit_total > 0)
        )
        rows = (await session.execute(stmt)).all()

        # Concurrent batches of 10 to keep RPC happy
        for i in range(0, len(rows), 10):
            batch = rows[i:i + 10]
            tasks = [fetch_live_balance(u.wallet) for _, u in batch]
            balances = await asyncio.gather(*tasks, return_exceptions=True)

            for (cw, u), bal in zip(batch, balances):
                checked += 1
                if isinstance(bal, Exception) or bal is None:
                    continue
                if has_dropped_below(cw.tier_at_week_start, bal.tier):
                    cw.in_cooldown = True
                    session.add(AuditLog(
                        event_type="sell_detected_background",
                        actor_wallet=u.wallet,
                        payload_json=json.dumps({
                            "week_start_tier": cw.tier_at_week_start,
                            "live_tier": bal.tier.value,
                            "live_supply_pct": str(bal.supply_pct),
                            "detected_at": datetime.now(timezone.utc).isoformat(),
                        }),
                    ))
                    flagged += 1
                    log.warning(
                        "Sell detected for %s — week-start %s → live %s — credit frozen",
                        u.wallet, cw.tier_at_week_start, bal.tier.value,
                    )

    log.info("sell_detector: checked %d users, flagged %d sellers", checked, flagged)
