"""
HypeCast — Fee-Pool Trading Platform
FastAPI app entry point.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.account import router as account_router
from api.admin import router as admin_router
from api.auth import router as auth_router
from api.leaderboard import router as leaderboard_router
from api.trade import router as trade_router
from api.trending import router as trending_router
from config import settings
from jobs.daily_snapshot import job_daily_snapshot
from jobs.fee_sweeper import job_fee_sweep
from jobs.payout_worker import job_payout_dispatch
from jobs.position_expiry import job_position_expiry
from jobs.reconciler import job_reconcile
from jobs.sell_detector import job_sell_detector
from jobs.trending_refresh import job_trending_refresh
from jobs.weekly_reset import job_weekly_reset

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("hypecast.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = AsyncIOScheduler(timezone="UTC")

    # 00:00 UTC daily snapshot
    scheduler.add_job(
        job_daily_snapshot,
        "cron",
        hour=settings.HOLDING_SNAPSHOT_HOUR_UTC,
        minute=0,
        id="daily_snapshot",
        replace_existing=True,
    )

    # Trending refresh every 15 min
    scheduler.add_job(
        job_trending_refresh,
        "interval",
        minutes=settings.TRENDING_REFRESH_MIN,
        id="trending_refresh",
        replace_existing=True,
    )

    # Position expiry check every 10 min
    scheduler.add_job(
        job_position_expiry,
        "interval",
        minutes=10,
        id="position_expiry",
        replace_existing=True,
    )

    # Weekly reset at start of week 00:01 UTC
    scheduler.add_job(
        job_weekly_reset,
        "cron",
        day_of_week=settings.WEEK_START_UTC_DAY.lower()[:3],
        hour=0,
        minute=1,
        id="weekly_reset",
        replace_existing=True,
    )

    # Payout dispatcher — every 60s
    scheduler.add_job(
        job_payout_dispatch,
        "interval",
        seconds=60,
        id="payout_dispatch",
        replace_existing=True,
    )

    # Sell detector — every 30 min, flags wallets that sold mid-week
    scheduler.add_job(
        job_sell_detector,
        "interval",
        minutes=30,
        id="sell_detector",
        replace_existing=True,
    )

    # Fee sweeper — every 30 min, signs SOL transfer from creator-fee → treasury
    scheduler.add_job(
        job_fee_sweep,
        "interval",
        minutes=30,
        id="fee_sweep",
        replace_existing=True,
    )

    # Treasury reconciler — every hour, compares on-chain SOL to DB pool balance
    scheduler.add_job(
        job_reconcile,
        "interval",
        minutes=60,
        id="reconcile",
        replace_existing=True,
    )

    scheduler.start()
    log.info("Scheduler started")
    log.info("DRY_RUN=%s ENV=%s", settings.DRY_RUN, settings.ENV)
    if not settings.HOST_TOKEN_MINT:
        log.warning("⚠️  HOST_TOKEN_MINT is empty — set this after token launch")

    yield

    scheduler.shutdown()
    log.info("Scheduler stopped")


app = FastAPI(title="HypeCast API", version="0.1.0", lifespan=lifespan)

origins = (
    [o.strip() for o in settings.ALLOWED_ORIGINS.split(",")]
    if settings.ALLOWED_ORIGINS != "*"
    else ["*"]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(account_router)
app.include_router(trending_router)
app.include_router(trade_router)
app.include_router(leaderboard_router)
app.include_router(admin_router)


@app.get("/healthz")
async def healthz():
    return {"ok": True, "dry_run": settings.DRY_RUN}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        log_level=settings.LOG_LEVEL.lower(),
        reload=False,
    )
