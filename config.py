"""
HypeCast — Fee-Pool Trading Platform
Centralised configuration loaded from .env.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ── Runtime ───────────────────────────────────────────────────────
    ENV: str = "dev"
    DRY_RUN: bool = True
    LOG_LEVEL: str = "INFO"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8890
    ALLOWED_ORIGINS: str = "*"

    # ── Execution overrides (for devnet smoke testing) ────────────────
    # auto       — payouts follow DRY_RUN (DRY_RUN=true → simulated payouts)
    # force_live — payouts ALWAYS execute as real signed SOL transfers even
    #              when DRY_RUN=true. Used in devnet testing to validate the
    #              signing pipeline end-to-end without involving PumpPortal.
    EXEC_PAYOUT: str = "auto"

    # ── Solana RPC ────────────────────────────────────────────────────
    SOLANA_RPC_URL: str = "https://api.mainnet-beta.solana.com"
    HELIUS_API_KEY: Optional[str] = None
    JITO_BLOCK_ENGINE_URL: str = "https://mainnet.block-engine.jito.wtf"

    # ── Database ──────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://hypecast:hypecast@localhost:5432/hypecast"

    # ── Host token ────────────────────────────────────────────────────
    HOST_TOKEN_MINT: str = ""                  # set after launch
    HOST_TOKEN_SUPPLY: int = 1_000_000_000     # standard pump.fun supply
    CREATOR_FEE_WALLET: str = ""
    TREASURY_WALLET_PRIVATE_KEY: str = ""      # signs all platform trades
    HOST_TREASURY_WALLET: str = ""             # holds vested platform supply
    ADMIN_WALLETS: str = ""                    # comma-separated, can curate trending

    # ── Pool & credit ─────────────────────────────────────────────────
    WEEK_START_UTC_DAY: str = "monday"
    HOLDING_SNAPSHOT_HOUR_UTC: int = 0
    HOLDING_LOCK_DAYS: int = 3

    # Tier thresholds — fraction of total supply
    TIER_ROOKIE_PCT: Decimal = Decimal("0.0005")
    TIER_TRADER_PCT: Decimal = Decimal("0.0025")
    TIER_WHALE_PCT: Decimal = Decimal("0.01")
    TIER_DIAMOND_PCT: Decimal = Decimal("0.025")

    # Tier credit multipliers
    TIER_ROOKIE_MULT: Decimal = Decimal("1.0")
    TIER_TRADER_MULT: Decimal = Decimal("1.0")
    TIER_WHALE_MULT: Decimal = Decimal("2.0")
    TIER_DIAMOND_MULT: Decimal = Decimal("3.0")

    # ── Trading rules ─────────────────────────────────────────────────
    MAX_POSITION_PCT_OF_LIQ: Decimal = Decimal("0.05")    # 5% of liquidity
    MAX_POSITION_USD: Decimal = Decimal("2500")
    DEFAULT_STOP_LOSS_PCT: Decimal = Decimal("-0.70")
    POSITION_EXPIRY_HOURS: int = 168                        # 7 days
    SLIPPAGE_HIGH_LIQ_BPS: int = 200                        # 2% > $100k liq
    SLIPPAGE_MID_LIQ_BPS: int = 500                         # 5% $20k-$100k
    SLIPPAGE_LOW_LIQ_BPS: int = 1000                        # 10% < $20k
    LIQ_HIGH_THRESHOLD_USD: Decimal = Decimal("100000")
    LIQ_MID_THRESHOLD_USD: Decimal = Decimal("20000")

    # ── Profit + platform fees ────────────────────────────────────────
    PROFIT_SHARE_USER_BPS: int = 5000              # 50% to user
    PROFIT_SHARE_POOL_BPS: int = 5000              # 50% to pool
    PLATFORM_TRADE_FEE_BPS: int = 100              # 1% on every position to pool

    # ── Cooldown ──────────────────────────────────────────────────────
    MAX_LOSS_PCT_PER_WEEK: Decimal = Decimal("0.50")

    # ── Trending page ─────────────────────────────────────────────────
    TRENDING_MIN_LIQ_USD: Decimal = Decimal("20000")
    TRENDING_MIN_HOLDERS: int = 100
    TRENDING_MIN_BUYERS_24H: int = 50
    TRENDING_TOP10_MAX_PCT: Decimal = Decimal("0.70")
    TRENDING_DEV_MAX_PCT: Decimal = Decimal("0.20")
    TRENDING_REFRESH_MIN: int = 3      # was 15, lowered so trending reflects what's actually pumping

    # ── Treasury vesting ──────────────────────────────────────────────
    HOST_TREASURY_SUPPLY_PCT: Decimal = Decimal("0.10")          # 10% of supply
    HOST_TREASURY_VEST_MONTHS: int = 24
    HOST_TREASURY_MAX_WEEKLY_DRAW: Decimal = Decimal("0.005")    # 0.5% of supply / wk

    # ── External integrations ─────────────────────────────────────────
    PUMPPORTAL_API_KEY: str = ""
    PUMPPORTAL_TRADE_URL: str = "https://pumpportal.fun/api/trade"
    BIRDEYE_API_KEY: Optional[str] = None
    DEXSCREENER_BASE: str = "https://api.dexscreener.com/latest/dex"

    # ── Auth (SIWS) ───────────────────────────────────────────────────
    JWT_SECRET: str = "change_me_in_env"
    JWT_ALG: str = "HS256"
    JWT_EXP_HOURS: int = 24

    @property
    def admin_wallet_list(self) -> list[str]:
        return [w.strip() for w in self.ADMIN_WALLETS.split(",") if w.strip()]


settings = Settings()
