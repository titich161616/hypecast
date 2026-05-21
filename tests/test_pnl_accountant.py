"""Test the 50/50 split logic."""
from decimal import Decimal

from services.pool.pnl_accountant import close_position


def test_win_50_50_split():
    r = close_position(
        entry_amount_usd=Decimal("100"),
        exit_amount_usd=Decimal("200"),
    )
    assert r.is_win is True
    assert r.realized_pnl_usd == Decimal("100.00")
    assert r.user_payout_usd == Decimal("50.00")
    assert r.pool_delta_usd == Decimal("50.00")


def test_loss_pool_eats_full_amount():
    r = close_position(
        entry_amount_usd=Decimal("100"),
        exit_amount_usd=Decimal("40"),
    )
    assert r.is_win is False
    assert r.realized_pnl_usd == Decimal("-60.00")
    assert r.user_payout_usd == Decimal("0")
    assert r.pool_delta_usd == Decimal("-60.00")


def test_break_even():
    r = close_position(
        entry_amount_usd=Decimal("100"),
        exit_amount_usd=Decimal("100"),
    )
    # Treated as loss (no profit to share). User gets 0.
    assert r.is_win is False
    assert r.realized_pnl_usd == Decimal("0.00")
    assert r.user_payout_usd == Decimal("0")
    assert r.pool_delta_usd == Decimal("0.00")


def test_small_win_rounds_cleanly():
    r = close_position(
        entry_amount_usd=Decimal("100"),
        exit_amount_usd=Decimal("101"),
    )
    assert r.user_payout_usd == Decimal("0.50")
    assert r.pool_delta_usd == Decimal("0.50")
