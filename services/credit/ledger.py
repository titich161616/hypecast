"""
Credit ledger — tracks remaining credit per user per week and enforces
cooldown when a user loses too much.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.models import CreditWeekly


class InsufficientCredit(Exception):
    """Raised when a position would exceed remaining credit."""


class UserInCooldown(Exception):
    """Raised when a user has tripped the weekly loss limit."""


async def get_or_create_week_row(
    session: AsyncSession,
    user_id,
    week_start: date,
    credit_total: Decimal,
    tier: str,
    supply_pct: Decimal,
) -> CreditWeekly:
    stmt = select(CreditWeekly).where(
        and_(CreditWeekly.week_start == week_start, CreditWeekly.user_id == user_id)
    )
    result = await session.execute(stmt)
    row: Optional[CreditWeekly] = result.scalar_one_or_none()

    if row is None:
        row = CreditWeekly(
            week_start=week_start,
            user_id=user_id,
            credit_total=credit_total,
            credit_used=Decimal("0"),
            realized_pnl=Decimal("0"),
            in_cooldown=False,
            tier_at_week_start=tier,
            supply_pct_at_week_start=supply_pct,
        )
        session.add(row)
        await session.flush()

    return row


async def reserve_credit(
    session: AsyncSession,
    user_id,
    week_start: date,
    amount_usd: Decimal,
) -> None:
    """
    Reserve `amount_usd` of credit for a new position. Raises if user is in
    cooldown or has insufficient remaining credit.
    """
    row = await _get_row(session, user_id, week_start)
    if row is None:
        raise InsufficientCredit("no credit row for week")
    if row.in_cooldown:
        raise UserInCooldown("user in weekly cooldown")
    remaining = row.credit_total - row.credit_used
    if amount_usd > remaining:
        raise InsufficientCredit(f"requested {amount_usd}, remaining {remaining}")
    row.credit_used += amount_usd


async def release_credit(
    session: AsyncSession,
    user_id,
    week_start: date,
    amount_usd: Decimal,
) -> None:
    """Return unspent credit (e.g., if a trade fails to execute)."""
    row = await _get_row(session, user_id, week_start)
    if row is None:
        return
    row.credit_used = max(Decimal("0"), row.credit_used - amount_usd)


async def record_pnl(
    session: AsyncSession,
    user_id,
    week_start: date,
    pnl_usd: Decimal,
) -> None:
    """
    Update realized P&L for the week. Triggers cooldown if cumulative loss
    exceeds MAX_LOSS_PCT_PER_WEEK of starting credit.
    """
    row = await _get_row(session, user_id, week_start)
    if row is None:
        return
    row.realized_pnl += pnl_usd
    if row.realized_pnl < 0 and row.credit_total > 0:
        loss_pct = abs(row.realized_pnl) / row.credit_total
        if loss_pct >= settings.MAX_LOSS_PCT_PER_WEEK:
            row.in_cooldown = True


async def _get_row(
    session: AsyncSession,
    user_id,
    week_start: date,
) -> Optional[CreditWeekly]:
    stmt = select(CreditWeekly).where(
        and_(CreditWeekly.week_start == week_start, CreditWeekly.user_id == user_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
