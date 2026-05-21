"""
Tier calculator — pure function: supply_pct -> Tier.

Thresholds are inclusive of lower bound.
"""
from __future__ import annotations

from decimal import Decimal

from config import settings
from db.models import TierEnum


def tier_for_supply_pct(supply_pct: Decimal) -> TierEnum:
    """
    Decide tier from holder's % of total supply.

    Thresholds (from settings):
      < ROOKIE       -> NONE
      >= ROOKIE      -> ROOKIE
      >= TRADER      -> TRADER
      >= WHALE       -> WHALE
      >= DIAMOND     -> DIAMOND
    """
    if supply_pct < settings.TIER_ROOKIE_PCT:
        return TierEnum.NONE
    if supply_pct < settings.TIER_TRADER_PCT:
        return TierEnum.ROOKIE
    if supply_pct < settings.TIER_WHALE_PCT:
        return TierEnum.TRADER
    if supply_pct < settings.TIER_DIAMOND_PCT:
        return TierEnum.WHALE
    return TierEnum.DIAMOND


def credit_multiplier(tier: TierEnum) -> Decimal:
    """Credit-line multiplier for a tier."""
    return {
        TierEnum.NONE: Decimal("0"),
        TierEnum.ROOKIE: settings.TIER_ROOKIE_MULT,
        TierEnum.TRADER: settings.TIER_TRADER_MULT,
        TierEnum.WHALE: settings.TIER_WHALE_MULT,
        TierEnum.DIAMOND: settings.TIER_DIAMOND_MULT,
    }[tier]
