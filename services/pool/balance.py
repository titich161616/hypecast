"""
Pool balance management — atomic operations on the weekly pool row.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import PoolWeekly


class PoolDepleted(Exception):
    """Raised when a trade would push the pool below zero."""


async def get_pool_row(session: AsyncSession, week_start: date) -> Optional[PoolWeekly]:
    stmt = select(PoolWeekly).where(PoolWeekly.week_start == week_start)
    return (await session.execute(stmt)).scalar_one_or_none()


async def ensure_pool_row(session: AsyncSession, week_start: date, starting_balance: Decimal) -> PoolWeekly:
    row = await get_pool_row(session, week_start)
    if row is None:
        row = PoolWeekly(week_start=week_start, starting_balance=starting_balance)
        session.add(row)
        await session.flush()
    return row


def current_balance(row: PoolWeekly) -> Decimal:
    """
    Live balance = starting + fees + platform_fees + treasury_topup + trading_pnl - payouts.
    """
    return (
        row.starting_balance
        + row.fees_collected
        + row.platform_trade_fees
        + row.treasury_topup
        + row.trading_pnl
        - row.payouts_total
    )


async def can_afford(session: AsyncSession, week_start: date, amount_usd: Decimal) -> bool:
    row = await get_pool_row(session, week_start)
    if row is None:
        return False
    return current_balance(row) >= amount_usd


async def credit_pool_fees(
    session: AsyncSession,
    week_start: date,
    *,
    creator_fees: Decimal = Decimal("0"),
    platform_trade_fees: Decimal = Decimal("0"),
    treasury_topup: Decimal = Decimal("0"),
) -> None:
    row = await get_pool_row(session, week_start)
    if row is None:
        raise RuntimeError(f"no pool row for {week_start}")
    row.fees_collected += creator_fees
    row.platform_trade_fees += platform_trade_fees
    row.treasury_topup += treasury_topup


async def apply_trading_pnl(session: AsyncSession, week_start: date, delta_usd: Decimal) -> None:
    row = await get_pool_row(session, week_start)
    if row is None:
        raise RuntimeError(f"no pool row for {week_start}")
    row.trading_pnl += delta_usd


async def record_payout(session: AsyncSession, week_start: date, amount_usd: Decimal) -> None:
    row = await get_pool_row(session, week_start)
    if row is None:
        raise RuntimeError(f"no pool row for {week_start}")
    row.payouts_total += amount_usd
