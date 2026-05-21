"""
Admin-only endpoints: pool top-up, manual snapshot trigger, pool stats.
Trending curation lives in api/trending.py (also admin-gated).
"""
from __future__ import annotations

import json
import logging
from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import require_admin
from db.models import AuditLog, CreditWeekly, PoolWeekly, User
from db.session import get_session_dep
from services.holdings.snapshot import run_daily_snapshot
from services.pool import balance as pool_balance
from services.util import current_week_start

log = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


# ─── Pool ──────────────────────────────────────────────────────


class PoolStats(BaseModel):
    week_start: date
    starting_balance: float
    fees_collected: float
    platform_trade_fees: float
    treasury_topup: float
    trading_pnl: float
    payouts_total: float
    current_balance: float
    active_users: int


@router.get("/pool", response_model=PoolStats)
async def pool_stats(
    session: AsyncSession = Depends(get_session_dep),
    _admin: User = Depends(require_admin),
):
    week = current_week_start()
    row = await pool_balance.get_pool_row(session, week)
    if row is None:
        row = await pool_balance.ensure_pool_row(session, week, Decimal("0"))
        await session.commit()

    active = (
        await session.execute(
            select(func.count(CreditWeekly.user_id)).where(CreditWeekly.week_start == week)
        )
    ).scalar() or 0

    return PoolStats(
        week_start=week,
        starting_balance=float(row.starting_balance),
        fees_collected=float(row.fees_collected),
        platform_trade_fees=float(row.platform_trade_fees),
        treasury_topup=float(row.treasury_topup),
        trading_pnl=float(row.trading_pnl),
        payouts_total=float(row.payouts_total),
        current_balance=float(pool_balance.current_balance(row)),
        active_users=int(active),
    )


class PoolTopupReq(BaseModel):
    amount_usd: Decimal = Field(..., gt=0)
    note: Optional[str] = None


@router.post("/pool/topup")
async def pool_topup(
    req: PoolTopupReq,
    session: AsyncSession = Depends(get_session_dep),
    admin: User = Depends(require_admin),
):
    """
    Manually add USD to the Treasury Pool. Used for initial seed + emergency
    top-ups. Assumes you've separately sent the equivalent SOL into the
    Treasury Wallet — this is just bookkeeping.
    """
    week = current_week_start()
    row = await pool_balance.get_pool_row(session, week)
    if row is None:
        row = await pool_balance.ensure_pool_row(session, week, Decimal("0"))
    row.treasury_topup += req.amount_usd

    session.add(AuditLog(
        event_type="pool_topup",
        actor_wallet=admin.wallet,
        payload_json=json.dumps({"amount_usd": str(req.amount_usd), "note": req.note}),
    ))
    await session.commit()
    return {"ok": True, "new_balance_usd": float(pool_balance.current_balance(row))}


# ─── Snapshot ──────────────────────────────────────────────────


@router.post("/snapshot/run")
async def snapshot_now(
    session: AsyncSession = Depends(get_session_dep),
    admin: User = Depends(require_admin),
):
    count = await run_daily_snapshot()
    session.add(AuditLog(
        event_type="snapshot_manual",
        actor_wallet=admin.wallet,
        payload_json=json.dumps({"users_snapshotted": count}),
    ))
    await session.commit()
    return {"ok": True, "users_snapshotted": count}


# ─── Users ─────────────────────────────────────────────────────


class UserSummary(BaseModel):
    wallet: str
    tier: str
    supply_pct: float
    credit_total: float
    credit_used: float
    realized_pnl: float
    in_cooldown: bool


@router.get("/users", response_model=list[UserSummary])
async def list_users(
    limit: int = 100,
    session: AsyncSession = Depends(get_session_dep),
    _admin: User = Depends(require_admin),
):
    week = current_week_start()
    stmt = (
        select(CreditWeekly, User)
        .join(User, CreditWeekly.user_id == User.id)
        .where(CreditWeekly.week_start == week)
        .order_by(CreditWeekly.credit_total.desc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    return [
        UserSummary(
            wallet=u.wallet,
            tier=cw.tier_at_week_start,
            supply_pct=float(cw.supply_pct_at_week_start),
            credit_total=float(cw.credit_total),
            credit_used=float(cw.credit_used),
            realized_pnl=float(cw.realized_pnl),
            in_cooldown=cw.in_cooldown,
        )
        for cw, u in rows
    ]
