"""Pull DexScreener every TRENDING_REFRESH_MIN minutes, upsert candidates."""
import logging

from db.session import get_session
from services.trending.candidate_gen import generate_candidates
from services.trending.curator import upsert_candidate

log = logging.getLogger(__name__)


async def job_trending_refresh():
    try:
        candidates = await generate_candidates(limit=50)
        async with get_session() as session:
            for c in candidates:
                await upsert_candidate(session, c)
        log.info("trending_refresh ok — %d candidates", len(candidates))
    except Exception as e:
        log.exception("trending_refresh failed: %s", e)
