"""
Account & dashboard endpoints — tier, credit, P&L summary.
"""
from __future__ import annotations

from decimal import Decimal
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import current_user
from db.models import CreditWeekly, HoldingSnapshot, Payout, Position, User
from db.session import get_session_dep
from services.credit.calculator import compute_credit_line
from services.holdings.live_check import fetch_live_balance, has_dropped_below
from services.pool.balance import current_balance, get_pool_row
from services.util import current_week_start

router = APIRouter(prefix="/account", tags=["account"])


class AccountSummary(BaseModel):
    wallet: str
    tier: str
    supply_pct: float
    balance: float
    eligible: bool
    ineligibility_reason: str | None
    credit_total_usd: float
    credit_used_usd: float
    credit_remaining_usd: float
    realized_pnl_week: float
    in_cooldown: bool
    cooldown_reason: str | None
    # Live on-chain state
    live_tier: str | None
    live_supply_pct: float | None     # current on-chain % (vs frozen supply_pct)
    live_balance: float | None        # current on-chain $HYPE balance
    week_start_tier: str | None
    sold_mid_week: bool
    week_start: date


@router.get("/me", response_model=AccountSummary)
async def me(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session_dep),
) -> AccountSummary:
    today = datetime.now(timezone.utc).date()
    week = current_week_start(today)

    # Latest snapshot
    snap_row = (
        await session.execute(
            select(HoldingSnapshot)
            .where(HoldingSnapshot.user_id == user.id)
            .order_by(HoldingSnapshot.snapshot_date.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    # Pool size
    pool_row = await get_pool_row(session, week)
    pool_size = current_balance(pool_row) if pool_row else Decimal("0")

    # Compute credit line
    cl = await compute_credit_line(session, user.id, week, pool_size)

    # Week credit ledger
    credit_row = (
        await session.execute(
            select(CreditWeekly).where(
                and_(CreditWeekly.week_start == week, CreditWeekly.user_id == user.id)
            )
        )
    ).scalar_one_or_none()

    credit_used = float(credit_row.credit_used) if credit_row else 0.0
    realized = float(credit_row.realized_pnl) if credit_row else 0.0
    cooldown = bool(credit_row.in_cooldown) if credit_row else False
    week_start_tier = credit_row.tier_at_week_start if credit_row else None

    # Live on-chain check — has the user sold since week-start?
    live = await fetch_live_balance(user.wallet)
    live_tier_str = live.tier.value if live else None
    sold_mid_week = bool(
        live and week_start_tier and has_dropped_below(week_start_tier, live.tier)
    )

    cooldown_reason = None
    if cooldown and sold_mid_week:
        cooldown_reason = (
            f"You sold $HYPE this week — tier dropped from {week_start_tier} to "
            f"{live_tier_str}. Credit revoked until Monday."
        )
    elif cooldown:
        cooldown_reason = "Weekly loss limit hit — credit paused until Monday."

    return AccountSummary(
        wallet=user.wallet,
        tier=cl.tier.value,
        supply_pct=float(cl.supply_pct),
        balance=float(snap_row.balance) if snap_row else 0.0,
        eligible=cl.eligible,
        ineligibility_reason=cl.ineligibility_reason,
        credit_total_usd=float(cl.credit_usd),
        credit_used_usd=credit_used,
        credit_remaining_usd=float(cl.credit_usd) - credit_used,
        realized_pnl_week=realized,
        in_cooldown=cooldown,
        cooldown_reason=cooldown_reason,
        live_tier=live_tier_str,
        live_supply_pct=float(live.supply_pct) if live else None,
        live_balance=float(live.balance) if live else None,
        week_start_tier=week_start_tier,
        sold_mid_week=sold_mid_week,
        week_start=week,
    )


class PayoutEntry(BaseModel):
    amount_usd: float
    paid_at: datetime
    tx_sig: str
    position_id: str


@router.get("/payouts", response_model=list[PayoutEntry])
async def my_payouts(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session_dep),
) -> list[PayoutEntry]:
    rows = (
        await session.execute(
            select(Payout).where(Payout.user_id == user.id).order_by(Payout.paid_at.desc()).limit(100)
        )
    ).scalars().all()
    return [
        PayoutEntry(
            amount_usd=float(r.amount_usd),
            paid_at=r.paid_at,
            tx_sig=r.tx_sig,
            position_id=str(r.position_id),
        )
        for r in rows
    ]
