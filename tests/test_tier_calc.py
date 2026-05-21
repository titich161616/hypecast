"""Test tier calculation — pure function, no I/O."""
from decimal import Decimal

from db.models import TierEnum
from services.holdings.tier_calc import credit_multiplier, tier_for_supply_pct


def test_below_rookie_is_none():
    assert tier_for_supply_pct(Decimal("0.0001")) == TierEnum.NONE
    assert tier_for_supply_pct(Decimal("0.0004999")) == TierEnum.NONE


def test_rookie_threshold_inclusive():
    assert tier_for_supply_pct(Decimal("0.0005")) == TierEnum.ROOKIE
    assert tier_for_supply_pct(Decimal("0.001")) == TierEnum.ROOKIE


def test_trader_threshold():
    assert tier_for_supply_pct(Decimal("0.0025")) == TierEnum.TRADER
    assert tier_for_supply_pct(Decimal("0.005")) == TierEnum.TRADER
    assert tier_for_supply_pct(Decimal("0.0024999")) == TierEnum.ROOKIE


def test_whale_threshold():
    assert tier_for_supply_pct(Decimal("0.01")) == TierEnum.WHALE
    assert tier_for_supply_pct(Decimal("0.02")) == TierEnum.WHALE


def test_diamond_threshold():
    assert tier_for_supply_pct(Decimal("0.025")) == TierEnum.DIAMOND
    assert tier_for_supply_pct(Decimal("0.10")) == TierEnum.DIAMOND


def test_multipliers():
    assert credit_multiplier(TierEnum.NONE) == Decimal("0")
    assert credit_multiplier(TierEnum.ROOKIE) == Decimal("1.0")
    assert credit_multiplier(TierEnum.WHALE) == Decimal("2.0")
    assert credit_multiplier(TierEnum.DIAMOND) == Decimal("3.0")
