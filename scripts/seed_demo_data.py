"""
Seed the database with realistic demo data so every page renders nicely.

Creates:
  - 12 fake users with varied holdings (tier distribution: 6 Rookie, 3 Trader, 2 Whale, 1 Diamond)
  - 3 days of holding snapshots so they pass the 3-day holding lock
  - Credit ledger for current week, with mixed P&L
  - 8 Trending tokens (mix of approved/pending) with realistic memecoin data
  - 25 positions (mix of open/closed, win/loss)
  - Payouts log

Run on the server:
    cd /opt/hypecast && .venv/bin/python -m scripts.seed_demo_data
"""
from __future__ import annotations

import asyncio
import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import delete, select

from config import settings
from db.models import (
    CreditWeekly,
    HoldingSnapshot,
    Payout,
    PoolWeekly,
    Position,
    PositionStatusEnum,
    TrendingStatusEnum,
    TrendingToken,
    User,
)
from db.session import get_session
from services.util import current_week_start

random.seed(42)        # deterministic demo data


# ─── Demo wallets (fake but valid base58 length) ───────────────
DEMO_WALLETS = [
    "DemoWa11et1xKqLb47sjPxQz8DwxGyHJk9PqRsT2uV3w",
    "DemoWa11et2yMpNc8YuvDQrR9z9YyZ0ABc1nOpQrS2u",
    "DemoWa11et3aBcDe5fGhIjK6lMnOp7qRsT8uVwXyZ9A",
    "DemoWa11et4xK4nP6rS8tU0vW2xY4zA6cE8gI0kM2pR",
    "DemoWa11et5pQ7rS9tU1vW3xY5zA7cE9gI1kM3pR5tU",
    "DemoWa11et6cE9gI1kM3pR5tU7vW9xY1zA3cE5gI7kM",
    "DemoWa11et7gI3kM5pR7tU9vW1xY3zA5cE7gI9kM1pR",
    "DemoWa11et8kM7pR9tU1vW3xY5zA7cE9gI1kM3pR5tU",
    "DemoWa11et9rTrump45XyZ8gOPq9rStUv7Wx2yZ4Aa6",
    "DemoWa11etADiamondHndsTo7Mn8Pq9rStUv7Wx2yZ4",
    "DemoWa11etBWha1eHo1der9P4rS5tU6vW7xY8zA9cE0",
    "DemoWa11etCRookie1234567890ABCDEFGHIJKLMNOP",
]

# Tier distribution by supply pct
# Diamond: 1, Whale: 2, Trader: 3, Rookie: 6
SUPPLY_PCT = [
    Decimal("0.040"),   # Diamond
    Decimal("0.018"),   # Whale
    Decimal("0.012"),   # Whale
    Decimal("0.005"),   # Trader
    Decimal("0.004"),   # Trader
    Decimal("0.003"),   # Trader
    Decimal("0.002"),   # Rookie (in Trader range now after threshold? check)
    Decimal("0.0015"),  # Rookie
    Decimal("0.001"),   # Rookie
    Decimal("0.0008"),  # Rookie
    Decimal("0.0006"),  # Rookie
    Decimal("0.0005"),  # Rookie (threshold)
]


DEMO_TOKENS = [
    ("PEPECAT", "PepeCat Returns", "https://placehold.co/40x40/2dd4bf/ffffff?text=🐱", Decimal("85000"), Decimal("32000"), 12, "approved"),
    ("MOON7",   "Moon Seven",      "https://placehold.co/40x40/fbbf24/ffffff?text=🌕", Decimal("245000"), Decimal("85000"), 8, "approved"),
    ("DOGE2",   "Doge 2.0",        "https://placehold.co/40x40/fb7185/ffffff?text=🐕", Decimal("125000"), Decimal("48000"), 15, "approved"),
    ("WIFHAT",  "Hat Cat",         "https://placehold.co/40x40/a78bfa/ffffff?text=🎩", Decimal("420000"), Decimal("150000"), 22, "approved"),
    ("BANANA",  "Banana Run",      "https://placehold.co/40x40/fcd34d/ffffff?text=🍌", Decimal("55000"), Decimal("21000"), 5, "approved"),
    ("ELONX",   "Elon X Token",    "https://placehold.co/40x40/00e0c4/ffffff?text=X",  Decimal("780000"), Decimal("220000"), 31, "approved"),
    ("RUGPULL", "Definitely Safe", "https://placehold.co/40x40/52525b/ffffff?text=💀", Decimal("12000"), Decimal("4500"), 1, "pending"),
    ("SCAMMY",  "Trust Me Bro",    "https://placehold.co/40x40/52525b/ffffff?text=⚠️", Decimal("8000"), Decimal("3200"), 0, "pending"),
]


def fake_mint(seed: int) -> str:
    """Generate a plausible 44-char base58 string."""
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz123456789"
    rng = random.Random(seed)
    return "".join(rng.choice(chars) for _ in range(40)) + "pump"


async def main():
    week = current_week_start()
    today = datetime.now(timezone.utc).date()

    async with get_session() as session:
        # ─── Wipe old demo data ──────────────────────────────────────
        await session.execute(delete(Payout).where(Payout.tx_sig.like("DEMO-%")))
        await session.execute(delete(Position).where(Position.open_tx.like("DEMO-%")))
        for w in DEMO_WALLETS:
            user_q = await session.execute(select(User).where(User.wallet == w))
            user = user_q.scalar_one_or_none()
            if user:
                await session.execute(delete(HoldingSnapshot).where(HoldingSnapshot.user_id == user.id))
                await session.execute(delete(CreditWeekly).where(CreditWeekly.user_id == user.id))
                await session.execute(delete(User).where(User.id == user.id))
        for sym, *_ in DEMO_TOKENS:
            await session.execute(delete(TrendingToken).where(TrendingToken.symbol == sym))
        await session.flush()
        print("Cleared previous demo rows")

        # ─── Ensure pool seed ────────────────────────────────────────
        pool = (await session.execute(select(PoolWeekly).where(PoolWeekly.week_start == week))).scalar_one_or_none()
        if pool is None:
            pool = PoolWeekly(week_start=week, starting_balance=Decimal("0"))
            session.add(pool)
        pool.treasury_topup = Decimal("5000.00")
        pool.fees_collected = Decimal("1240.50")
        pool.platform_trade_fees = Decimal("325.80")
        pool.trading_pnl = Decimal("418.20")
        pool.payouts_total = Decimal("209.10")
        pool.starting_balance = Decimal("3500.00")
        await session.flush()
        print(f"Seeded pool for week {week}: balance ${pool.starting_balance + pool.treasury_topup + pool.fees_collected + pool.platform_trade_fees + pool.trading_pnl - pool.payouts_total}")

        # ─── Users + snapshots + credit ──────────────────────────────
        from services.holdings.tier_calc import tier_for_supply_pct, credit_multiplier

        users = []
        for wallet, pct in zip(DEMO_WALLETS, SUPPLY_PCT):
            u = User(wallet=wallet)
            session.add(u)
            users.append((u, pct))
        await session.flush()

        pool_size = (
            pool.starting_balance + pool.treasury_topup + pool.fees_collected
            + pool.platform_trade_fees + pool.trading_pnl - pool.payouts_total
        )

        for u, pct in users:
            tier = tier_for_supply_pct(pct)
            mult = credit_multiplier(tier)

            # 3 days of snapshots to pass holding-lock
            for d_offset in range(3, 0, -1):
                snap_date = today - timedelta(days=d_offset)
                bal = pct * Decimal(settings.HOST_TOKEN_SUPPLY)
                session.add(HoldingSnapshot(
                    snapshot_date=snap_date,
                    user_id=u.id,
                    balance=bal,
                    supply_pct=pct,
                    tier=tier.value,
                ))

            credit = (pct * mult * pool_size).quantize(Decimal("0.01"))
            pnl_pct = random.uniform(-0.4, 0.8)        # range of -40% to +80%
            pnl = (credit * Decimal(str(pnl_pct))).quantize(Decimal("0.01"))

            session.add(CreditWeekly(
                week_start=week,
                user_id=u.id,
                credit_total=credit,
                credit_used=(credit * Decimal("0.7")).quantize(Decimal("0.01")),
                realized_pnl=pnl,
                in_cooldown=pnl_pct <= -settings.MAX_LOSS_PCT_PER_WEEK,
                tier_at_week_start=tier.value,
                supply_pct_at_week_start=pct,
            ))
        await session.flush()
        print(f"Seeded {len(users)} users with snapshots + credit")

        # ─── Trending tokens ─────────────────────────────────────────
        for i, (sym, name, img, mc, liq, kols, status) in enumerate(DEMO_TOKENS):
            mint = fake_mint(i)
            session.add(TrendingToken(
                mint=mint,
                symbol=sym,
                name=name,
                image_url=img,
                market_cap_usd=mc,
                liquidity_usd=liq,
                kol_buy_count=kols,
                top10_pct=Decimal("0.45") if status == "approved" else Decimal("0.78"),
                dev_pct=Decimal("0.15") if status == "approved" else Decimal("0.35"),
                score=Decimal(str(kols * 100 + random.randint(0, 500))),
                status=status,
                approved_by=DEMO_WALLETS[0] if status == "approved" else None,
                approved_at=datetime.now(timezone.utc) if status == "approved" else None,
            ))
        await session.flush()
        print(f"Seeded {len(DEMO_TOKENS)} trending tokens")

        # ─── Positions + payouts ─────────────────────────────────────
        approved_tokens = [t for t in DEMO_TOKENS if t[6] == "approved"]
        position_count = 0
        payout_count = 0
        for u, _pct in users[:8]:        # 8 most-engaged users get positions
            n_positions = random.randint(2, 5)
            for _ in range(n_positions):
                sym, name, img, mc, liq, kols, _ = random.choice(approved_tokens)
                mint = fake_mint(hash(sym) % 1000)
                entry_amount = Decimal(str(random.randint(20, 800)))
                fee = (entry_amount * Decimal("0.01")).quantize(Decimal("0.01"))
                deployable = entry_amount - fee
                entry_price = Decimal(str(round(random.uniform(0.0000003, 0.001), 10)))
                tokens_held = (deployable / entry_price).quantize(Decimal("0.000001"))

                # Random outcome: 35% win, 65% loss/hold
                is_open = random.random() < 0.3
                multiplier_pct = (
                    random.uniform(1.2, 3.5) if random.random() < 0.4
                    else random.uniform(0.3, 0.95)
                )
                opened_at = datetime.now(timezone.utc) - timedelta(hours=random.randint(1, 70))
                expires_at = opened_at + timedelta(hours=settings.POSITION_EXPIRY_HOURS)

                if is_open:
                    pos = Position(
                        id=uuid4(),
                        user_id=u.id, mint=mint, entry_price_usd=entry_price,
                        entry_amount_usd=deployable, entry_token_amount=tokens_held,
                        platform_fee_usd=fee, stop_loss_pct=Decimal("-0.70"),
                        take_profit_pct=Decimal(str(round(random.uniform(0.5, 3), 2))),
                        status=PositionStatusEnum.OPEN.value,
                        open_tx=f"DEMO-OPEN-{uuid4().hex[:12]}",
                        opened_at=opened_at, expires_at=expires_at,
                    )
                    session.add(pos)
                else:
                    exit_price = entry_price * Decimal(str(multiplier_pct))
                    exit_amount = (tokens_held * exit_price).quantize(Decimal("0.01"))
                    pnl = exit_amount - deployable
                    closed_at = opened_at + timedelta(minutes=random.randint(15, 1800))
                    pos = Position(
                        id=uuid4(),
                        user_id=u.id, mint=mint, entry_price_usd=entry_price,
                        entry_amount_usd=deployable, entry_token_amount=tokens_held,
                        platform_fee_usd=fee, exit_price_usd=exit_price,
                        exit_amount_usd=exit_amount, realized_pnl_usd=pnl,
                        stop_loss_pct=Decimal("-0.70"),
                        take_profit_pct=Decimal("1.0"),
                        status=PositionStatusEnum.CLOSED.value,
                        open_tx=f"DEMO-OPEN-{uuid4().hex[:12]}",
                        close_tx=f"DEMO-CLOSE-{uuid4().hex[:12]}",
                        opened_at=opened_at, closed_at=closed_at, expires_at=expires_at,
                    )
                    session.add(pos)
                    await session.flush()

                    if pnl > 0:
                        user_payout = (pnl * Decimal("0.5")).quantize(Decimal("0.01"))
                        sol_amount = (user_payout / Decimal("182.45")).quantize(Decimal("0.000001"))
                        session.add(Payout(
                            id=uuid4(),
                            user_id=u.id, position_id=pos.id,
                            amount_usd=user_payout, amount_sol=sol_amount,
                            tx_sig=f"DEMO-PAY-{uuid4().hex[:16]}",
                            paid_at=closed_at,
                        ))
                        payout_count += 1
                position_count += 1
        await session.flush()
        print(f"Seeded {position_count} positions ({payout_count} winning payouts)")

    print()
    print("═══════════ DEMO DATA READY ═══════════")
    print("Visit https://hypecast.vercel.app/ — all pages should now render with data")
    print()
    print("Note: demo users aren't tied to your real wallet. To see admin/account pages")
    print("personalized to you, also run a real snapshot via the Admin → Snapshot button.")


if __name__ == "__main__":
    asyncio.run(main())
