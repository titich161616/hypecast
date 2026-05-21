"""
Auto-close positions that:
  - Hit their stop-loss
  - Hit their take-profit
  - Hit the 7-day expiry
"""
import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from db.models import Position, PositionStatusEnum
from db.session import get_session
from services.pool import balance as pool_balance
from services.pool.pnl_accountant import close_position
from services.credit.ledger import record_pnl
from services.trader import executor
from services.util import current_week_start, fetch_token_price_usd

log = logging.getLogger(__name__)


async def job_position_expiry():
    now = datetime.now(timezone.utc)
    closed_count = 0

    async with get_session() as session:
        stmt = select(Position).where(Position.status == PositionStatusEnum.OPEN.value)
        rows = (await session.execute(stmt)).scalars().all()

        for pos in rows:
            try:
                price = await fetch_token_price_usd(pos.mint)
                if price is None or price <= 0:
                    continue

                pct_change = (price - pos.entry_price_usd) / pos.entry_price_usd
                should_close = False
                reason = None

                if pct_change <= pos.stop_loss_pct:
                    should_close = True
                    reason = "stop_loss"
                elif pos.take_profit_pct is not None and pct_change >= pos.take_profit_pct:
                    should_close = True
                    reason = "take_profit"
                elif now >= pos.expires_at:
                    should_close = True
                    reason = "expiry"

                if not should_close:
                    continue

                fill = await executor.sell(
                    mint=pos.mint,
                    token_amount=pos.entry_token_amount,
                    spot_price_usd=price,
                    slippage_bps=500,
                    user_id=str(pos.user_id),
                )
                if not fill.success:
                    log.warning("auto-close %s failed: %s", pos.id, fill.error)
                    continue

                close_res = close_position(
                    entry_amount_usd=pos.entry_amount_usd,
                    exit_amount_usd=fill.fill_amount_usd,
                )

                pos.status = (
                    PositionStatusEnum.EXPIRED.value
                    if reason == "expiry"
                    else PositionStatusEnum.CLOSED.value
                )
                pos.exit_price_usd = fill.fill_price_usd
                pos.exit_amount_usd = fill.fill_amount_usd
                pos.realized_pnl_usd = close_res.realized_pnl_usd
                pos.closed_at = now
                pos.close_tx = fill.tx_sig

                week = current_week_start(pos.opened_at.date())
                await pool_balance.apply_trading_pnl(session, week, close_res.realized_pnl_usd)
                if close_res.user_payout_usd > 0:
                    await pool_balance.record_payout(session, week, close_res.user_payout_usd)
                await record_pnl(session, pos.user_id, week, close_res.realized_pnl_usd)

                closed_count += 1
                log.info("auto-closed %s (%s) pnl=%s", pos.id, reason, close_res.realized_pnl_usd)
            except Exception as e:
                log.exception("position_expiry error on %s: %s", pos.id, e)

    if closed_count:
        log.info("position_expiry ok — closed %d", closed_count)
