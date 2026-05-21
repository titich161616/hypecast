"""
Position sizing — bounds every trade by three independent caps:

    position_usd = min(
        remaining_credit,
        MAX_POSITION_PCT_OF_LIQ × token_liquidity_usd,
        MAX_POSITION_USD,
    )

Also returns the slippage cap (bps) appropriate for the token's liquidity.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from config import settings


@dataclass(frozen=True)
class SizingResult:
    position_usd: Decimal
    slippage_bps: int
    platform_fee_usd: Decimal      # 1% of position_usd, deducted from buy
    deployable_usd: Decimal        # position_usd - platform_fee_usd
    capped_by: str                 # which cap kicked in: "credit"|"liquidity"|"hard"|"none"


def size_position(
    *,
    remaining_credit_usd: Decimal,
    token_liquidity_usd: Decimal,
    requested_usd: Decimal | None = None,
) -> SizingResult:
    """
    Determine the actual USD position size + slippage cap.

    If `requested_usd` is given, treats it as the user's intent and clamps
    to the smallest of (requested, credit, liquidity-cap, hard-cap).
    Otherwise sizes up to the maximum available.
    """
    cap_credit = remaining_credit_usd
    cap_liq = token_liquidity_usd * settings.MAX_POSITION_PCT_OF_LIQ
    cap_hard = settings.MAX_POSITION_USD

    intent = requested_usd if requested_usd is not None else min(cap_credit, cap_liq, cap_hard)
    final = min(intent, cap_credit, cap_liq, cap_hard)
    final = final.quantize(Decimal("0.01"))

    # Identify which constraint was binding (informational)
    if final <= 0:
        capped_by = "credit"
    elif final == cap_credit:
        capped_by = "credit"
    elif final == cap_liq:
        capped_by = "liquidity"
    elif final == cap_hard:
        capped_by = "hard"
    else:
        capped_by = "none"

    # Slippage cap based on token liquidity tier
    if token_liquidity_usd >= settings.LIQ_HIGH_THRESHOLD_USD:
        slip = settings.SLIPPAGE_HIGH_LIQ_BPS
    elif token_liquidity_usd >= settings.LIQ_MID_THRESHOLD_USD:
        slip = settings.SLIPPAGE_MID_LIQ_BPS
    else:
        slip = settings.SLIPPAGE_LOW_LIQ_BPS

    # Platform fee — 1% of the position size, routed to pool
    fee = (final * Decimal(settings.PLATFORM_TRADE_FEE_BPS) / Decimal(10000)).quantize(Decimal("0.01"))
    deployable = final - fee

    return SizingResult(
        position_usd=final,
        slippage_bps=slip,
        platform_fee_usd=fee,
        deployable_usd=deployable,
        capped_by=capped_by,
    )
