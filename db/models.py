"""
SQLAlchemy models for HypeCast.

Schema matches FEE_POOL_TRADING_BRIEF.md §9.
All money values stored as Numeric to avoid float drift.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# ─── Enums (stored as strings) ─────────────────────────────────


class TierEnum(str, Enum):
    NONE = "None"
    ROOKIE = "Rookie"
    TRADER = "Trader"
    WHALE = "Whale"
    DIAMOND = "Diamond"


class PositionStatusEnum(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    EXPIRED = "expired"


class TrendingStatusEnum(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REMOVED = "removed"


class PositionSideEnum(str, Enum):
    LONG = "long"
    # short is not supported in MVP


# ─── Tables ────────────────────────────────────────────────────


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    wallet: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    referral_code: Mapped[Optional[str]] = mapped_column(String(32), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    snapshots = relationship("HoldingSnapshot", back_populates="user")
    positions = relationship("Position", back_populates="user")
    credit_weeks = relationship("CreditWeekly", back_populates="user")
    payouts = relationship("Payout", back_populates="user")


class HoldingSnapshot(Base):
    __tablename__ = "holding_snapshots"

    snapshot_date: Mapped[date] = mapped_column(Date, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True
    )
    balance: Mapped[Decimal] = mapped_column(Numeric(38, 9), nullable=False)
    supply_pct: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False)
    tier: Mapped[str] = mapped_column(String(16), nullable=False)

    user = relationship("User", back_populates="snapshots")


class TrendingToken(Base):
    __tablename__ = "trending_tokens"

    mint: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    market_cap_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 4), nullable=True)
    liquidity_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 4), nullable=True)
    kol_buy_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    top10_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), nullable=True)
    dev_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), nullable=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=func.now())
    approved_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    removed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default=TrendingStatusEnum.PENDING.value, nullable=False)
    score: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 4), nullable=True)


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    mint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(8), default=PositionSideEnum.LONG.value, nullable=False)
    entry_price_usd: Mapped[Decimal] = mapped_column(Numeric(30, 12), nullable=False)
    entry_amount_usd: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    entry_token_amount: Mapped[Decimal] = mapped_column(Numeric(38, 9), nullable=False)
    platform_fee_usd: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    exit_price_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(30, 12), nullable=True)
    exit_amount_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 4), nullable=True)
    realized_pnl_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 4), nullable=True)
    stop_loss_pct: Mapped[Decimal] = mapped_column(Numeric(6, 4), default=Decimal("-0.70"), nullable=False)
    take_profit_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default=PositionStatusEnum.OPEN.value, nullable=False, index=True)
    open_tx: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    close_tx: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    payout_tx: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user = relationship("User", back_populates="positions")


class CreditWeekly(Base):
    __tablename__ = "credit_weekly"

    week_start: Mapped[date] = mapped_column(Date, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True
    )
    credit_total: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    credit_used: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    realized_pnl: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    in_cooldown: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tier_at_week_start: Mapped[str] = mapped_column(String(16), nullable=False)
    supply_pct_at_week_start: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False)

    user = relationship("User", back_populates="credit_weeks")


class PoolWeekly(Base):
    __tablename__ = "pool_weekly"

    week_start: Mapped[date] = mapped_column(Date, primary_key=True)
    starting_balance: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    fees_collected: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    platform_trade_fees: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    treasury_topup: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    trading_pnl: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    payouts_total: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=0, nullable=False)
    ending_balance: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 4), nullable=True)
    finalized_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Payout(Base):
    __tablename__ = "payouts"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    position_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("positions.id"), nullable=False
    )
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    amount_sol: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 9), nullable=True)
    tx_sig: Mapped[str] = mapped_column(String(128), nullable=False)
    paid_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user = relationship("User", back_populates="payouts")


class AuditLog(Base):
    """Append-only log of every credit allocation, trade, payout for transparency."""

    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)   # e.g. "trade_open"
    actor_wallet: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    payload_json: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
