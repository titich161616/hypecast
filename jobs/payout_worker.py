"""Runs every 60s. Dispatches any PENDING-* payouts."""
import logging

from services.pool.payout_dispatch import dispatch_pending

log = logging.getLogger(__name__)


async def job_payout_dispatch():
    try:
        count = await dispatch_pending()
        if count:
            log.info("payout_dispatch ok — sent %d", count)
    except Exception as e:
        log.exception("payout_dispatch failed: %s", e)
