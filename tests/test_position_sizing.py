"""Test position sizing — confirms all 3 caps are honored."""
from decimal import Decimal

from services.pool.sizer import size_position


def test_capped_by_credit():
    r = size_position(
        remaining_credit_usd=Decimal("50"),
        token_liquidity_usd=Decimal("100000"),
        requested_usd=Decimal("100"),
    )
    assert r.position_usd == Decimal("50.00")
    assert r.capped_by == "credit"


def test_capped_by_liquidity():
    # 5% of $1000 = $50; request $100 with $200 credit
    r = size_position(
        remaining_credit_usd=Decimal("200"),
        token_liquidity_usd=Decimal("1000"),
        requested_usd=Decimal("100"),
    )
    assert r.position_usd == Decimal("50.00")
    assert r.capped_by == "liquidity"


def test_capped_by_hard_cap():
    r = size_position(
        remaining_credit_usd=Decimal("100000"),
        token_liquidity_usd=Decimal("10000000"),
        requested_usd=Decimal("999999"),
    )
    assert r.position_usd == Decimal("2500.00")
    assert r.capped_by == "hard"


def test_platform_fee_one_pct():
    r = size_position(
        remaining_credit_usd=Decimal("1000"),
        token_liquidity_usd=Decimal("100000"),
        requested_usd=Decimal("1000"),
    )
    assert r.position_usd == Decimal("1000.00")
    assert r.platform_fee_usd == Decimal("10.00")
    assert r.deployable_usd == Decimal("990.00")


def test_slippage_tier_high():
    r = size_position(
        remaining_credit_usd=Decimal("100"),
        token_liquidity_usd=Decimal("200000"),
        requested_usd=Decimal("100"),
    )
    assert r.slippage_bps == 200      # 2%


def test_slippage_tier_mid():
    r = size_position(
        remaining_credit_usd=Decimal("100"),
        token_liquidity_usd=Decimal("50000"),
        requested_usd=Decimal("100"),
    )
    assert r.slippage_bps == 500      # 5%


def test_slippage_tier_low():
    r = size_position(
        remaining_credit_usd=Decimal("100"),
        token_liquidity_usd=Decimal("10000"),
        requested_usd=Decimal("100"),
    )
    assert r.slippage_bps == 1000     # 10%
