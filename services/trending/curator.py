"""
Trending curation — admin actions on candidate tokens.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import TrendingStatusEnum, TrendingToken
from services.trending.candidate_gen import Candidate


async def upsert_candidate(session: AsyncSession, c: Candidate) -> TrendingToken:
    stmt = select(TrendingToken).where(TrendingToken.mint == c.mint)
    existing = (await session.execute(stmt)).scalar_one_or_none()

    if existing:
        # Update live metrics but preserve approval status
        existing.market_cap_usd = c.market_cap_usd
        existing.liquidity_usd = c.liquidity_usd
        existing.score = c.score
        existing.top10_pct = c.top10_pct
        existing.dev_pct = c.dev_pct
        return existing

    row = TrendingToken(
        mint=c.mint,
        symbol=c.symbol,
        name=c.name,
        image_url=c.image_url,
        market_cap_usd=c.market_cap_usd,
        liquidity_usd=c.liquidity_usd,
        kol_buy_count=0,
        top10_pct=c.top10_pct,
        dev_pct=c.dev_pct,
        score=c.score,
        status=TrendingStatusEnum.PENDING.value,
    )
    session.add(row)
    await session.flush()
    return row


async def approve(session: AsyncSession, mint: str, admin_wallet: str) -> bool:
    stmt = select(TrendingToken).where(TrendingToken.mint == mint)
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None:
        return False
    row.status = TrendingStatusEnum.APPROVED.value
    row.approved_by = admin_wallet
    row.approved_at = datetime.now(timezone.utc)
    return True


async def reject(session: AsyncSession, mint: str) -> bool:
    stmt = select(TrendingToken).where(TrendingToken.mint == mint)
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None:
        return False
    row.status = TrendingStatusEnum.REJECTED.value
    return True


async def remove(session: AsyncSession, mint: str) -> bool:
    stmt = select(TrendingToken).where(TrendingToken.mint == mint)
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None:
        return False
    row.status = TrendingStatusEnum.REMOVED.value
    row.removed_at = datetime.now(timezone.utc)
    return True


async def list_approved(session: AsyncSession, limit: int = 50) -> list[TrendingToken]:
    stmt = (
        select(TrendingToken)
        .where(TrendingToken.status == TrendingStatusEnum.APPROVED.value)
        .order_by(TrendingToken.score.desc().nullslast())
        .limit(limit)
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_pending(session: AsyncSession, limit: int = 100) -> list[TrendingToken]:
    stmt = (
        select(TrendingToken)
        .where(TrendingToken.status == TrendingStatusEnum.PENDING.value)
        .order_by(TrendingToken.score.desc().nullslast())
        .limit(limit)
    )
    return list((await session.execute(stmt)).scalars().all())
