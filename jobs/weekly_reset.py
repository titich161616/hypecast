"""
Weekly reset — runs at 00:01 UTC on the configured week start day.

Steps:
  1. Finalize last week's pool row (write ending_balance)
  2. Create this week's pool row, carrying over last week's ending balance
  3. Reset cooldown flags (handled implicitly by week_start change in CreditWeekly)
"""
import logging
from datetime import timedelta
from decimal import Decimal

from db.session import get_session
from services.pool import balance as pool_balance
from services.util import current_week_start

log = logging.getLogger(__name__)


async def job_weekly_reset():
    new_week = current_week_start()
    prev_week = new_week - timedelta(days=7)

    async with get_session() as session:
        prev = await pool_balance.get_pool_row(session, prev_week)
        if prev is not None:
            prev.ending_balance = pool_balance.current_balance(prev)
            prev.finalized_at = None
            from datetime import datetime, timezone
            prev.finalized_at = datetime.now(timezone.utc)
            log.info("finalized week %s ending_balance=%s", prev_week, prev.ending_balance)

        starting = prev.ending_balance if prev and prev.ending_balance else Decimal("0")
        await pool_balance.ensure_pool_row(session, new_week, starting)
        log.info("started week %s starting_balance=%s", new_week, starting)
