"""
Credit-line calculator.

The fundamental formula:

    credit_line_usd = supply_pct × tier_multiplier × pool_size_usd

Plus the eligibility gate (`HOLDING_LOCK_DAYS` consecutive snapshots ≥ tier
threshold ending the Sunday before week_start).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.models import HoldingSnapshot, TierEnum
from services.holdings.tier_calc import credit_multiplier, tier_for_supply_pct


@dataclass(frozen=True)
class CreditLine:
    user_id: str
    tier: TierEnum
    supply_pct: Decimal
    pool_size_usd: Decimal
    multiplier: Decimal
    credit_usd: Decimal
    eligible: bool
    ineligibility_reason: Optional[str] = None


async def lookback_supply_pcts(
    session: AsyncSession,
    user_id,
    end_date: date,
    days: int,
) -> list[Decimal]:
    """Returns supply_pct for each of the last N days, ordered ascending."""
    start_date = end_date - timedelta(days=days - 1)
    stmt = (
        select(HoldingSnapshot.supply_pct, HoldingSnapshot.snapshot_date)
        .where(
            and_(
                HoldingSnapshot.user_id == user_id,
                HoldingSnapshot.snapshot_date >= start_date,
                HoldingSnapshot.snapshot_date <= end_date,
            )
        )
        .order_by(HoldingSnapshot.snapshot_date.asc())
    )
    result = await session.execute(stmt)
    return [row[0] for row in result.all()]


def _meets_tier_lock(pcts: list[Decimal], tier: TierEnum, required_days: int) -> bool:
    """
    All of the last `required_days` snapshots must meet or exceed the tier
    threshold. Missing days count as failures.
    """
    if len(pcts) < required_days:
        return False
    tier_min = {
        TierEnum.NONE: Decimal("0"),
        TierEnum.ROOKIE: settings.TIER_ROOKIE_PCT,
        TierEnum.TRADER: settings.TIER_TRADER_PCT,
        TierEnum.WHALE: settings.TIER_WHALE_PCT,
        TierEnum.DIAMOND: settings.TIER_DIAMOND_PCT,
    }[tier]
    return all(p >= tier_min for p in pcts[-required_days:])


async def compute_credit_line(
    session: AsyncSession,
    user_id,
    week_start: date,
    pool_size_usd: Decimal,
) -> CreditLine:
    """
    Determines a user's credit line for the given week.

    Uses the Sunday before week_start as the cutoff day for the holding-lock check.
    """
    # Cutoff = day before week_start
    cutoff = week_start - timedelta(days=1)

    # Most-recent snapshot defines the user's tier
    latest_stmt = (
        select(HoldingSnapshot)
        .where(
            and_(
                HoldingSnapshot.user_id == user_id,
                HoldingSnapshot.snapshot_date <= cutoff,
            )
        )
        .order_by(HoldingSnapshot.snapshot_date.desc())
        .limit(1)
    )
    result = await session.execute(latest_stmt)
    latest: Optional[HoldingSnapshot] = result.scalar_one_or_none()

    if latest is None:
        return CreditLine(
            user_id=str(user_id),
            tier=TierEnum.NONE,
            supply_pct=Decimal("0"),
            pool_size_usd=pool_size_usd,
            multiplier=Decimal("0"),
            credit_usd=Decimal("0"),
            eligible=False,
            ineligibility_reason="no snapshots",
        )

    pct = latest.supply_pct
    tier = tier_for_supply_pct(pct)

    if tier == TierEnum.NONE:
        return CreditLine(
            user_id=str(user_id),
            tier=tier,
            supply_pct=pct,
            pool_size_usd=pool_size_usd,
            multiplier=Decimal("0"),
            credit_usd=Decimal("0"),
            eligible=False,
            ineligibility_reason=f"holding {pct} below Rookie threshold",
        )

    # Holding lock: all of last HOLDING_LOCK_DAYS snapshots must meet tier
    pcts = await lookback_supply_pcts(session, user_id, cutoff, settings.HOLDING_LOCK_DAYS)
    if not _meets_tier_lock(pcts, tier, settings.HOLDING_LOCK_DAYS):
        return CreditLine(
            user_id=str(user_id),
            tier=tier,
            supply_pct=pct,
            pool_size_usd=pool_size_usd,
            multiplier=Decimal("0"),
            credit_usd=Decimal("0"),
            eligible=False,
            ineligibility_reason=f"failed {settings.HOLDING_LOCK_DAYS}-day holding lock",
        )

    mult = credit_multiplier(tier)
    credit = pct * mult * pool_size_usd

    return CreditLine(
        user_id=str(user_id),
        tier=tier,
        supply_pct=pct,
        pool_size_usd=pool_size_usd,
        multiplier=mult,
        credit_usd=credit.quantize(Decimal("0.01")),
        eligible=True,
    )
