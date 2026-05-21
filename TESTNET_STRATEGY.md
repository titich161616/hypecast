# HypeCast — Testing strategy (why "literal devnet" is wrong + what to do instead)

## The problem with Solana devnet for our use case

- **pump.fun doesn't exist on devnet/testnet.** They only operate on mainnet. So any test that involves real token launching, real pump.fun fees, or real bonding curve graduation can't happen on devnet at all.
- **PumpPortal (our execution layer) is mainnet-only.** Same reason.
- **DexScreener data is mainnet-only.** Our Trending generator pulls from it.
- **Real KOL wallets are mainnet wallets.** Snapshot job needs them to actually hold tokens.

A literal devnet test would require us to **mock 70% of the platform** — at which point we're not really testing what runs in production.

---

## The right approach: "production-mainnet-paper" testing

We test on **real mainnet** but with **fake money**, using three layers of safety:

### Layer 1 — `DRY_RUN=true` (already enabled)

- Every buy / sell is simulated at the current spot price
- Trades return `DRYRUN-<random>` as the tx signature
- No SOL leaves the Treasury Wallet
- Position records, P&L accounting, payout records — all written to DB as if real
- Pool balance moves as if real

This means we can test the entire trading flow end-to-end without ever spending real money on swaps. The math, the credit allocations, the cooldown, the payouts — all exercised.

### Layer 2 — Test host token launched cheaply on real pump.fun

Cost: ~0.5 SOL total
- Launch a "test" token on pump.fun with a name like `$HCTEST` or `$DEMO`
- This is a real SPL token on mainnet, real bonding curve, real holders, real fees
- You do the first buy (~0.1–0.3 SOL) — gives you Diamond tier
- Friends/beta testers buy small amounts (0.05 SOL each) to get Rookie tier
- The host token is "throwaway" — you'll abandon it when going live with the real token, or keep it as the production token if it gets traction
- This lets us test the **holding snapshot** flow with real on-chain balances

### Layer 3 — Demo seed data for everything else

For UI testing / showing investors / press kit screenshots: the seed script I just wrote (`scripts/seed_demo_data.py`) creates 12 fake users, 8 trending tokens, 25 positions, and payouts. Run it once and every page has realistic content.

---

## Phased rollout

### Phase A — Pure demo (Day 1, 10 minutes)

```bash
# On the server
ssh root@<HETZNER_HOST>
cd /opt/hypecast
.venv/bin/python -m scripts.seed_demo_data
```

Now visit https://hypecast.vercel.app — every page has fake-but-realistic data. Click through dashboard, trending, positions, leaderboard, admin. Validate the UI shows what we want.

**Verify:** All pages load, no console errors, numbers add up, layout looks clean.

### Phase B — Launch test token + real users (Day 2-3, $20 of SOL)

1. Launch `$HCTEST` on pump.fun (one click)
2. Update `/opt/hypecast/.env`:
   ```
   HOST_TOKEN_MINT=<test_token_mint>
   ```
3. Restart: `systemctl restart hypecast`
4. Trigger snapshot via Admin → Snapshot now
5. Have 5–10 friends/beta-testers buy small amounts of $HCTEST
6. Next day's snapshot should show them with Rookie tier and small credit lines

**Verify:**
- Real wallets show up in `/admin` with correct tier
- Credit lines computed from holdings × tier mult × pool size
- Sign-in (SIWS) works
- They can place dry-run trades on a manually-approved Trending token
- 50/50 split appears in DB
- Payouts show as `DRYRUN-PAY-*` in `payouts` table

### Phase C — Limited live trading ($50 of SOL, 1 week)

1. Set `DRY_RUN=false` in `/opt/hypecast/.env`
2. Restart hypecast
3. Override `MAX_POSITION_USD=20` (tiny positions only)
4. Whitelist just yourself + 2 trusted users as eligible
5. Manually approve only 2-3 well-known Trending tokens
6. Place real trades — watch each one carefully
7. Confirm payouts ACTUALLY hit the user wallets via Solscan

**Verify:**
- Real PumpPortal trades land
- Treasury Wallet's SOL balance changes
- Payouts are real SOL transfers with valid signatures
- Stop-loss triggers correctly
- No silent failures, no double-spends

### Phase D — Public launch (Day 7+)

Once Phase C is clean for 7 days straight:
1. Raise `MAX_POSITION_USD` to $250
2. Launch the **real** production token on pump.fun
3. Migrate `HOST_TOKEN_MINT` to the new token
4. Announce per the Launch Playbook

---

## What I cannot test in DRY_RUN

These need real mainnet money:
- Actual fill prices vs estimated (slippage in practice)
- Jito bundle landing rate
- PumpPortal latency under load
- Solana congestion-priority-fee tuning

These are why Phase C exists — you do small live trades to calibrate.

---

## Bottom line

Run the seed script first → screenshot the UI → if you like what you see, launch $HCTEST for $20 → run real-but-DRY-RUN testing for 24-48 hours → then do tiny live trades for a week → then launch the real token.

You'll have ~10 days of confidence before any of your audience knows the real platform exists.
