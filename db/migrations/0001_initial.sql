-- HypeCast initial schema
-- Run with: psql $DATABASE_URL -f 0001_initial.sql

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    wallet          VARCHAR(64) UNIQUE NOT NULL,
    email           VARCHAR(255),
    referral_code   VARCHAR(32) UNIQUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_users_wallet ON users(wallet);

CREATE TABLE IF NOT EXISTS holding_snapshots (
    snapshot_date   DATE NOT NULL,
    user_id         UUID REFERENCES users(id) ON DELETE CASCADE,
    balance         NUMERIC(38, 9) NOT NULL,
    supply_pct      NUMERIC(10, 8) NOT NULL,
    tier            VARCHAR(16) NOT NULL,
    PRIMARY KEY (snapshot_date, user_id)
);
CREATE INDEX idx_snap_date ON holding_snapshots(snapshot_date);

CREATE TABLE IF NOT EXISTS trending_tokens (
    mint            VARCHAR(64) PRIMARY KEY,
    symbol          VARCHAR(32),
    name            VARCHAR(128),
    image_url       VARCHAR(512),
    market_cap_usd  NUMERIC(20, 4),
    liquidity_usd   NUMERIC(20, 4),
    kol_buy_count   INTEGER NOT NULL DEFAULT 0,
    top10_pct       NUMERIC(5, 4),
    dev_pct         NUMERIC(5, 4),
    added_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    approved_by     VARCHAR(64),
    approved_at     TIMESTAMPTZ,
    removed_at      TIMESTAMPTZ,
    status          VARCHAR(16) NOT NULL DEFAULT 'pending',
    score           NUMERIC(20, 4)
);
CREATE INDEX idx_trending_status ON trending_tokens(status);

CREATE TABLE IF NOT EXISTS positions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    mint                VARCHAR(64) NOT NULL,
    side                VARCHAR(8) NOT NULL DEFAULT 'long',
    entry_price_usd     NUMERIC(30, 12) NOT NULL,
    entry_amount_usd    NUMERIC(20, 4) NOT NULL,
    entry_token_amount  NUMERIC(38, 9) NOT NULL,
    platform_fee_usd    NUMERIC(20, 4) NOT NULL DEFAULT 0,
    exit_price_usd      NUMERIC(30, 12),
    exit_amount_usd     NUMERIC(20, 4),
    realized_pnl_usd    NUMERIC(20, 4),
    stop_loss_pct       NUMERIC(6, 4) NOT NULL DEFAULT -0.70,
    take_profit_pct     NUMERIC(6, 4),
    status              VARCHAR(16) NOT NULL DEFAULT 'open',
    open_tx             VARCHAR(128),
    close_tx            VARCHAR(128),
    payout_tx           VARCHAR(128),
    opened_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at           TIMESTAMPTZ,
    expires_at          TIMESTAMPTZ NOT NULL
);
CREATE INDEX idx_positions_user ON positions(user_id);
CREATE INDEX idx_positions_mint ON positions(mint);
CREATE INDEX idx_positions_status ON positions(status);

CREATE TABLE IF NOT EXISTS credit_weekly (
    week_start                  DATE NOT NULL,
    user_id                     UUID REFERENCES users(id) ON DELETE CASCADE,
    credit_total                NUMERIC(20, 4) NOT NULL,
    credit_used                 NUMERIC(20, 4) NOT NULL DEFAULT 0,
    realized_pnl                NUMERIC(20, 4) NOT NULL DEFAULT 0,
    in_cooldown                 BOOLEAN NOT NULL DEFAULT FALSE,
    tier_at_week_start          VARCHAR(16) NOT NULL,
    supply_pct_at_week_start    NUMERIC(10, 8) NOT NULL,
    PRIMARY KEY (week_start, user_id)
);

CREATE TABLE IF NOT EXISTS pool_weekly (
    week_start              DATE PRIMARY KEY,
    starting_balance        NUMERIC(20, 4) NOT NULL,
    fees_collected          NUMERIC(20, 4) NOT NULL DEFAULT 0,
    platform_trade_fees     NUMERIC(20, 4) NOT NULL DEFAULT 0,
    treasury_topup          NUMERIC(20, 4) NOT NULL DEFAULT 0,
    trading_pnl             NUMERIC(20, 4) NOT NULL DEFAULT 0,
    payouts_total           NUMERIC(20, 4) NOT NULL DEFAULT 0,
    ending_balance          NUMERIC(20, 4),
    finalized_at            TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS payouts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id),
    position_id     UUID NOT NULL REFERENCES positions(id),
    amount_usd      NUMERIC(20, 4) NOT NULL,
    amount_sol      NUMERIC(20, 9),
    tx_sig          VARCHAR(128) NOT NULL,
    paid_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_payouts_user ON payouts(user_id);

CREATE TABLE IF NOT EXISTS audit_log (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type      VARCHAR(32) NOT NULL,
    actor_wallet    VARCHAR(64),
    payload_json    TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_audit_event ON audit_log(event_type);
CREATE INDEX idx_audit_time ON audit_log(created_at DESC);
