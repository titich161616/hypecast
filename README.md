# HypeCast

> The first memecoin trading platform that pays you to hold.

**Live at [hypecast.fun](https://hypecast.fun)** · mainnet · Solana

Hold **$HYPE** → your share of the host-token supply becomes a real-money credit line from the weekly fee pool → trade Solana memecoins from a curated, anti-rug-filtered list → **50% of every winning trade is paid out as SOL directly to your wallet**.

Losses are absorbed by the pool, never the user.

---

## How it works

```
┌──────────────────┐    sign-in via SIWS    ┌──────────────────────┐
│  Next.js 14      │  ────────────────────► │  FastAPI backend     │
│  App Router      │  ◄──────────────────── │  + APScheduler jobs  │
│  Tailwind        │                        │                      │
└──────────────────┘                        └─────────┬────────────┘
                                                      │
                                       ┌──────────────┼──────────────┐
                                       ▼              ▼              ▼
                                ┌────────────┐ ┌────────────┐ ┌────────────┐
                                │ Postgres   │ │ PumpPortal │ │  Solana    │
                                │  (state)   │ │ Lightning  │ │  RPC       │
                                └────────────┘ └────────────┘ └────────────┘
```

### Tier system

Hold a fraction of supply, get a multiplier on the credit pool:

| Tier | Supply threshold | Credit multiplier |
|---|---|---|
| 🥉 Rookie | 0.05% | 1.0× |
| 🥈 Trader | 0.25% | 1.0× |
| 🥇 Whale | 1.0% | 2.0× |
| 💎 Diamond | 2.5% | 3.0× |

`weekly_credit = supply_pct × multiplier × pool_balance`

### Anti-rug enforcement

- **3-day holding lock** — must hold above tier threshold for 3 consecutive daily snapshots ending the Sunday before the trading week starts
- **Live RPC balance check** on every trade open and close — sell mid-week → credit revoked, in-flight winning trades pay 100% to pool instead of you
- **Per-trade caps** — 5% of token liquidity max, hard $500 ceiling at launch (will scale with pool size)
- **Auto stop-loss** at −70%, take-profit at user-set level
- **Token filter** — top10 holders < 70%, dev wallet < 20%, ≥100 holders, minimum liquidity

### Pool revenue streams

1. Pump.fun creator fees on $HYPE volume
2. 1% platform fee on every user trade
3. 50% of every winning trade's profit
4. PumpPortal affiliate kickbacks
5. 10% supply treasury reserve, vested over 24 months (slow-week buffer)

---

## Tech stack

- **Backend** — FastAPI · SQLAlchemy async · Postgres · APScheduler · solders/solana-py
- **Frontend** — Next.js 14 (App Router) · React 18 · Tailwind · Framer Motion · TanStack Query
- **Trading** — PumpPortal Lightning API · live Pyth/Coingecko SOL price oracle
- **Auth** — Sign-In With Solana (SIWS) → JWT
- **Hosting** — Vercel (frontend) · Hetzner CPX11 (backend + Postgres)

---

## Local dev

### Backend

```bash
cp .env.example .env
# Fill in your Solana RPC, DB URL, JWT secret, and (eventually) wallet keys.
# Required vars: POSTGRES_PASSWORD, DATABASE_URL, JWT_SECRET, SOLANA_RPC_URL.
# Optional dev var: TEST_USER_WALLET (used by scripts/devnet_smoke.py and
# scripts/refresh_my_snapshot.py).

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

psql $DATABASE_URL -f db/migrations/0001_initial.sql
uvicorn main:app --reload --port 8890
```

OpenAPI docs at `http://localhost:8890/docs`.

### Production deploy

`deploy.sh` provisions a fresh Hetzner box (Postgres + venv + systemd unit) and
ships the code over scp. It expects two env vars to be set before you run it:

```bash
HETZNER_HOST=<your-server-ip-or-hostname> \
POSTGRES_PASSWORD=<long-random-string>     \
  bash deploy.sh
```

### Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Visit `http://localhost:3001`.

### Run the tests

```bash
pytest tests/ -v
```

The core math — tier thresholds, position sizing, the 50/50 P&L split, the 1% platform fee, cooldown enforcement — is unit-tested.

---

## Code map

```
hypecast/
├── config.py              # pydantic-settings (loads .env)
├── main.py                # FastAPI app + APScheduler bootstrap
├── db/
│   ├── models.py          # SQLAlchemy async models
│   └── migrations/        # Plain SQL DDL
├── api/                   # FastAPI routes (auth, account, trade, trending, admin, leaderboard)
├── services/
│   ├── holdings/          # Daily on-chain snapshot + tier calc + live-balance enforcement
│   ├── credit/            # Credit-line math + per-week ledger + cooldown
│   ├── pool/              # Sizer, P&L accountant, payout dispatcher
│   ├── trader/            # Buy/sell executor (PumpPortal Lightning)
│   ├── trending/          # Candidate generator + rug filter + admin curation
│   └── pricing.py         # Live SOL/USD oracle with cache
├── jobs/                  # APScheduler tasks (snapshot, refresh, expiry, reconciler, fee sweeper)
└── frontend/              # Next.js app
```

---

## Security & disclaimers

**This is experimental software.** No third-party audit has been performed yet. Use at your own risk.

- Position sizes start small (`MAX_POSITION_USD=500`) and scale only as the pool grows.
- Treasury keys are held server-side; deployer key is held in cold storage.
- The platform absorbs all trading losses — your downside is your weekly credit allocation, never your wallet.
- **Memecoin trading carries extreme risk.** Yields are not guaranteed. Past results don't predict future returns.
- HypeCast is not a securities issuer, broker, or financial advisor. The $HYPE token is a utility token for accessing platform features.

---

## Roadmap

- WebSocket live updates for position P&L (currently 10–30s polling)
- Mobile-optimized PWA
- Multi-wallet support per user (delegated trading)
- On-chain governance for Diamond-tier holders
- Cross-chain expansion (Base, Hyperliquid)
- Open API for third-party dashboards

---

## License

MIT. See [LICENSE](LICENSE).

---

Built with one goal: **hold the token, trade the memes, pocket the wins.** That's it.
