"""Daily 00:00 UTC snapshot of every user's host-token balance."""
import logging

from services.holdings.snapshot import run_daily_snapshot

log = logging.getLogger(__name__)


async def job_daily_snapshot():
    try:
        count = await run_daily_snapshot()
        log.info("daily_snapshot ok — %d users", count)
    except Exception as e:
        log.exception("daily_snapshot failed: %s", e)
