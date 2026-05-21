"""
P&L accountant — closes a position and computes the 50/50 split.

Inputs:
  - Position (entry price/amount, deployed token amount, platform fee already paid)
  - Exit fill (price + USD value received)

Outputs:
  - realized PnL (USD)
  - user payout (USD) — 50% of profit if profit > 0, else 0
  - pool delta (USD) — 50% of profit OR -loss (negative for losses)
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from config import settings


@dataclass(frozen=True)
class CloseResult:
    realized_pnl_usd: Decimal
    user_payout_usd: Decimal
    pool_delta_usd: Decimal           # +ve = pool grows, -ve = pool shrinks
    is_win: bool


def close_position(
    *,
    entry_amount_usd: Decimal,        # what the user's deployed capital was (already after platform fee)
    exit_amount_usd: Decimal,         # USD received from sell
) -> CloseResult:
    """
    Profit = exit - entry.
    Win: 50% to user, 50% stays in pool.
    Loss: 100% absorbed by pool.

    Note: platform_fee_usd was already collected at order-open time and lives
    in pool. It's NOT part of P&L attribution here.
    """
    realized = (exit_amount_usd - entry_amount_usd).quantize(Decimal("0.01"))

    if realized > 0:
        user_share_bps = Decimal(settings.PROFIT_SHARE_USER_BPS)
        user_payout = (realized * user_share_bps / Decimal(10000)).quantize(Decimal("0.01"))
        pool_delta = (realized - user_payout).quantize(Decimal("0.01"))
        return CloseResult(
            realized_pnl_usd=realized,
            user_payout_usd=user_payout,
            pool_delta_usd=pool_delta,
            is_win=True,
        )
    else:
        # Loss case: pool absorbs the full loss, user gets nothing
        return CloseResult(
            realized_pnl_usd=realized,
            user_payout_usd=Decimal("0"),
            pool_delta_usd=realized,            # negative
            is_win=False,
        )
