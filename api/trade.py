"""
Trade endpoints — the user's primary action surface.

Flow on POST /trade/open:
  1. Look up trending token; ensure approved
  2. Compute the user's current credit line + remaining credit
  3. Size the position (credit / 5% liq / hard cap)
  4. Skim 1% platform fee → pool.platform_trade_fees
  5. Execute buy via trader.executor.buy()
  6. Persist Position row
  7. Reserve credit on user's weekly ledger

POST /trade/close[/{position_id}] — manual sell.
GET /positions — user's open + recent closed positions.
"""
from __future__ import annotations

import json
import logging
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import current_user
from config import settings
from db.models import (
    AuditLog,
    CreditWeekly,
    Payout,
    Position,
    PositionStatusEnum,
    TrendingStatusEnum,
    TrendingToken,
    User,
)
from db.session import get_session_dep
from services.credit.calculator import compute_credit_line
from services.credit.ledger import (
    InsufficientCredit,
    UserInCooldown,
    get_or_create_week_row,
    record_pnl,
    release_credit,
    reserve_credit,
)
from services.holdings.live_check import fetch_live_balance, has_dropped_below, tier_rank
from db.models import TierEnum
from services.pool import balance as pool_balance
from services.pool.pnl_accountant import close_position
from services.pool.sizer import size_position
from services.trader import executor
from services.util import current_week_start, fetch_token_price_usd

log = logging.getLogger(__name__)

router = APIRouter(prefix="/trade", tags=["trade"])


# ─── Request / response models ─────────────────────────────────


class OpenReq(BaseModel):
    mint: str
    amount_usd: Decimal = Field(..., gt=0, description="USD position size requested")
    take_profit_pct: Optional[Decimal] = None      # e.g. 1.0 = +100%
    stop_loss_pct: Optional[Decimal] = None        # e.g. -0.5 = -50%, will be clamped to >= -0.70


class CloseReq(BaseModel):
    position_id: UUID


class PositionOut(BaseModel):
    id: str
    mint: str
    status: str
    entry_price_usd: float
    entry_amount_usd: float
    entry_token_amount: float
    platform_fee_usd: float
    exit_price_usd: Optional[float]
    exit_amount_usd: Optional[float]
    realized_pnl_usd: Optional[float]
    stop_loss_pct: float
    take_profit_pct: Optional[float]
    opened_at: datetime
    closed_at: Optional[datetime]
    expires_at: datetime
    open_tx: Optional[str]
    close_tx: Optional[str]
    # Set when close() detected user sold $HYPE this week and forfeited their share
    payout_forfeited: Optional[bool] = None
    forfeit_reason: Optional[str] = None


def _to_out(p: Position, forfeit: bool = False, forfeit_reason: Optional[str] = None) -> PositionOut:
    return PositionOut(
        id=str(p.id),
        mint=p.mint,
        status=p.status,
        entry_price_usd=float(p.entry_price_usd),
        entry_amount_usd=float(p.entry_amount_usd),
        entry_token_amount=float(p.entry_token_amount),
        platform_fee_usd=float(p.platform_fee_usd),
        exit_price_usd=float(p.exit_price_usd) if p.exit_price_usd else None,
        exit_amount_usd=float(p.exit_amount_usd) if p.exit_amount_usd else None,
        realized_pnl_usd=float(p.realized_pnl_usd) if p.realized_pnl_usd is not None else None,
        stop_loss_pct=float(p.stop_loss_pct),
        take_profit_pct=float(p.take_profit_pct) if p.take_profit_pct else None,
        opened_at=p.opened_at,
        closed_at=p.closed_at,
        expires_at=p.expires_at,
        open_tx=p.open_tx,
        close_tx=p.close_tx,
        payout_forfeited=forfeit if forfeit else None,
        forfeit_reason=forfeit_reason,
    )


# ─── Routes ────────────────────────────────────────────────────


@router.post("/open", response_model=PositionOut)
async def open_trade(
    req: OpenReq,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session_dep),
) -> PositionOut:
    # 1. Token must be approved on Trending
    tt = (
        await session.execute(select(TrendingToken).where(TrendingToken.mint == req.mint))
    ).scalar_one_or_none()
    if tt is None or tt.status != TrendingStatusEnum.APPROVED.value:
        raise HTTPException(400, "token not on approved Trending page")

    liq = tt.liquidity_usd or Decimal("0")
    if liq <= 0:
        raise HTTPException(400, "no liquidity info for token")

    # 2. Credit
    week = current_week_start()
    pool_row = await pool_balance.get_pool_row(session, week)
    if pool_row is None:
        raise HTTPException(503, "pool not initialized for current week")
    pool_size = pool_balance.current_balance(pool_row)

    cl = await compute_credit_line(session, user.id, week, pool_size)
    if not cl.eligible:
        raise HTTPException(403, f"not eligible: {cl.ineligibility_reason}")

    week_row = await get_or_create_week_row(
        session, user.id, week, cl.credit_usd, cl.tier.value, cl.supply_pct
    )

    # 2b. LIVE balance check — refuse if user sold mid-week
    # Reads $HYPE balance fresh from Solana RPC. If they've dropped below
    # their week-start tier, they sold and lose credit access until next week.
    live = await fetch_live_balance(user.wallet)
    if live is not None:
        if has_dropped_below(week_row.tier_at_week_start, live.tier):
            # Freeze them for the rest of the week so subsequent attempts also fail
            week_row.in_cooldown = True
            session.add(AuditLog(
                event_type="hold_violation_open",
                actor_wallet=user.wallet,
                payload_json=json.dumps({
                    "week_start_tier": week_row.tier_at_week_start,
                    "live_tier": live.tier.value,
                    "live_supply_pct": str(live.supply_pct),
                }),
            ))
            await session.commit()
            raise HTTPException(
                403,
                f"You sold $HYPE this week — tier dropped from "
                f"{week_row.tier_at_week_start} to {live.tier.value}. "
                f"Credit access revoked until Monday.",
            )

    remaining = week_row.credit_total - week_row.credit_used

    # 3. Size
    sizing = size_position(
        remaining_credit_usd=remaining,
        token_liquidity_usd=liq,
        requested_usd=req.amount_usd,
    )
    if sizing.position_usd <= 0:
        raise HTTPException(400, f"position size 0 (capped by {sizing.capped_by})")

    # 4. Pool must afford it
    if not await pool_balance.can_afford(session, week, sizing.deployable_usd):
        raise HTTPException(503, "pool depleted; try again next week")

    # 5. Reserve credit + execute buy
    try:
        await reserve_credit(session, user.id, week, sizing.position_usd)
    except UserInCooldown:
        raise HTTPException(403, "in cooldown for this week")
    except InsufficientCredit as e:
        raise HTTPException(400, str(e))

    price = await fetch_token_price_usd(req.mint)
    if price is None or price <= 0:
        await release_credit(session, user.id, week, sizing.position_usd)
        raise HTTPException(503, "could not price token")

    fill = await executor.buy(
        mint=req.mint,
        usd_amount=sizing.deployable_usd,
        spot_price_usd=price,
        slippage_bps=sizing.slippage_bps,
        user_id=str(user.id),
    )

    if not fill.success:
        await release_credit(session, user.id, week, sizing.position_usd)
        raise HTTPException(502, f"execution failed: {fill.error}")

    # 6. Persist position
    sl = req.stop_loss_pct if req.stop_loss_pct is not None else settings.DEFAULT_STOP_LOSS_PCT
    sl = max(sl, settings.DEFAULT_STOP_LOSS_PCT)        # cannot loosen worse than -70%
    expires = datetime.now(timezone.utc) + timedelta(hours=settings.POSITION_EXPIRY_HOURS)

    pos = Position(
        user_id=user.id,
        mint=req.mint,
        entry_price_usd=fill.fill_price_usd,
        entry_amount_usd=sizing.deployable_usd,
        entry_token_amount=fill.fill_amount_token,
        platform_fee_usd=sizing.platform_fee_usd,
        stop_loss_pct=sl,
        take_profit_pct=req.take_profit_pct,
        status=PositionStatusEnum.OPEN.value,
        open_tx=fill.tx_sig,
        expires_at=expires,
    )
    session.add(pos)

    # 7. Credit fee to pool
    await pool_balance.credit_pool_fees(session, week, platform_trade_fees=sizing.platform_fee_usd)

    # 8. Audit log
    session.add(AuditLog(
        event_type="trade_open",
        actor_wallet=user.wallet,
        payload_json=json.dumps({
            "mint": req.mint,
            "position_usd": str(sizing.position_usd),
            "deployable_usd": str(sizing.deployable_usd),
            "platform_fee_usd": str(sizing.platform_fee_usd),
            "fill_price_usd": str(fill.fill_price_usd),
            "tx_sig": fill.tx_sig,
        }),
    ))

    await session.commit()
    await session.refresh(pos)
    return _to_out(pos)


@router.post("/close", response_model=PositionOut)
async def close_trade(
    req: CloseReq,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session_dep),
) -> PositionOut:
    pos = (
        await session.execute(
            select(Position).where(
                and_(Position.id == req.position_id, Position.user_id == user.id)
            )
        )
    ).scalar_one_or_none()
    if pos is None:
        raise HTTPException(404, "position not found")
    if pos.status != PositionStatusEnum.OPEN.value:
        raise HTTPException(400, "position not open")

    price = await fetch_token_price_usd(pos.mint)
    if price is None or price <= 0:
        raise HTTPException(503, "could not price token")

    fill = await executor.sell(
        mint=pos.mint,
        token_amount=pos.entry_token_amount,
        spot_price_usd=price,
        slippage_bps=settings.SLIPPAGE_MID_LIQ_BPS,
        user_id=str(user.id),
    )
    if not fill.success:
        raise HTTPException(502, f"sell failed: {fill.error}")

    week = current_week_start(pos.opened_at.date())
    close_res = close_position(
        entry_amount_usd=pos.entry_amount_usd,
        exit_amount_usd=fill.fill_amount_usd,
    )

    # 2b. LIVE hold enforcement — if user sold mid-week, they forfeit their 50%.
    # Pool keeps 100% of profit (or eats 100% of loss). This is the anti-rug rule.
    forfeit_payout = False
    live_at_close = await fetch_live_balance(user.wallet)
    if live_at_close is not None:
        wk_row = (await session.execute(
            select(CreditWeekly).where(
                and_(CreditWeekly.user_id == user.id, CreditWeekly.week_start == week)
            )
        )).scalar_one_or_none()
        if wk_row and has_dropped_below(wk_row.tier_at_week_start, live_at_close.tier):
            forfeit_payout = True
            close_res = replace(
                close_res,
                user_payout_usd=Decimal("0"),
                pool_delta_usd=close_res.realized_pnl_usd,
            )
            wk_row.in_cooldown = True
            session.add(AuditLog(
                event_type="hold_violation_close",
                actor_wallet=user.wallet,
                payload_json=json.dumps({
                    "position_id": str(pos.id),
                    "week_start_tier": wk_row.tier_at_week_start,
                    "live_tier": live_at_close.tier.value,
                    "realized_pnl_usd": str(close_res.realized_pnl_usd),
                    "forfeited_user_payout": True,
                }),
            ))

    pos.status = PositionStatusEnum.CLOSED.value
    pos.exit_price_usd = fill.fill_price_usd
    pos.exit_amount_usd = fill.fill_amount_usd
    pos.realized_pnl_usd = close_res.realized_pnl_usd
    pos.closed_at = datetime.now(timezone.utc)
    pos.close_tx = fill.tx_sig

    # Pool P&L = full realized P&L flows through pool first, then user payout is taken
    await pool_balance.apply_trading_pnl(session, week, close_res.realized_pnl_usd)

    # User payout (skipped if they sold mid-week)
    if close_res.user_payout_usd > 0 and not forfeit_payout:
        # In MVP, payout is *credited* — real on-chain transfer is done by a separate
        # payout dispatcher worker that batches transfers (cheaper + safer).
        payout = Payout(
            user_id=user.id,
            position_id=pos.id,
            amount_usd=close_res.user_payout_usd,
            tx_sig=f"PENDING-{pos.id.hex[:12]}",       # filled by dispatcher
        )
        session.add(payout)
        await pool_balance.record_payout(session, week, close_res.user_payout_usd)
        pos.payout_tx = payout.tx_sig

    # Record user-side P&L for cooldown tracking
    await record_pnl(session, user.id, week, close_res.realized_pnl_usd)

    # Audit
    session.add(AuditLog(
        event_type="trade_close",
        actor_wallet=user.wallet,
        payload_json=json.dumps({
            "position_id": str(pos.id),
            "realized_pnl": str(close_res.realized_pnl_usd),
            "user_payout": str(close_res.user_payout_usd),
            "is_win": close_res.is_win,
            "tx_sig": fill.tx_sig,
        }),
    ))

    await session.commit()
    await session.refresh(pos)
    return _to_out(
        pos,
        forfeit=forfeit_payout,
        forfeit_reason=(
            f"You sold $HYPE this week — your "
            f"${close_res.realized_pnl_usd if close_res.realized_pnl_usd > 0 else 0:.2f} "
            f"profit share was forfeited to the pool."
            if forfeit_payout else None
        ),
    )


@router.get("/positions", response_model=list[PositionOut])
async def my_positions(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session_dep),
    limit: int = 50,
) -> list[PositionOut]:
    rows = (
        await session.execute(
            select(Position)
            .where(Position.user_id == user.id)
            .order_by(Position.opened_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    return [_to_out(p) for p in rows]
