# HypeCast — Launch Playbook

Step-by-step from "I have code on my Mac" to "users are paying me to use the platform."

---

## Phase 0 — Pre-launch checklist (do this BEFORE token launch)

You can run all of this in DRY_RUN mode with no real money.

### Code

- [ ] Push `hypecast/` to a private GitHub repo (e.g. `github.com/titich161616/hypecast`)
- [ ] Add Headria as collaborator if he's still helping
- [ ] Confirm tests pass locally: `cd hypecast && python -m pytest tests/ -v`

### Hetzner server

- [ ] Postgres installed and running (CPX11 has the RAM for it — barely)
- [ ] `hypecast` database + user created
- [ ] Caddy installed for HTTPS reverse proxy
- [ ] DNS: point `api.hypecast.io` (or whatever domain you pick) → `<HETZNER_HOST>`
- [ ] Firewall: only ports 22, 80, 443, 8889 (sniper dashboard), 8890 (hypecast api), 51820/udp (VPN) open

### Wallets

- [ ] **Treasury Wallet** — a fresh Solana wallet you fully control. Will hold all pool capital + sign all platform trades. Back up the seed phrase 3 different ways. Never reuse for anything else.
- [ ] **Creator Fee Wallet** — the wallet that receives pump.fun creator fees. Can be the same as Treasury Wallet to skip the sweeper, OR separate for clean accounting.
- [ ] **Admin Wallet(s)** — your personal Phantom/Solflare wallet. Used to approve Trending tokens and sign in to the dashboard.
- [ ] Fund Treasury Wallet with **5–10 SOL** for initial pool seed (so Week 1 has real credit available even before fees accrue)

### Pre-launch DRY_RUN test

- [ ] Deploy the backend in DRY_RUN with a placeholder `HOST_TOKEN_MINT`
- [ ] Manually `INSERT` a test row into `users` (your wallet)
- [ ] Manually `INSERT` a test row into `holding_snapshots` for 3 consecutive days at Whale tier
- [ ] Hit `/account/me` — confirm tier, credit calculate correctly
- [ ] Manually approve a token on Trending
- [ ] Open a position via the UI — confirm size, fee, credit usage
- [ ] Close the position — confirm 50/50 split posts to `payouts` table
- [ ] Cooldown test: lose 50%+ of credit, confirm next trade is blocked
- [ ] Week reset test: change `WEEK_START_UTC_DAY` to tomorrow, trigger reset job, confirm credit ledger resets

---

## Phase 1 — Token launch (Day 0)

### Pre-launch (T-1 hour)

- [ ] Final test: backend healthy, frontend live at production URL
- [ ] Telegram group / Discord ready
- [ ] X account ready, pinned tweet drafted (see §Announcement Copy below)
- [ ] First-buyer Telegram DMs ready (10–20 friends pre-warned + given the link)
- [ ] Screenshot of dashboard taken for the launch tweet

### Launch sequence

1. **Go to pump.fun** with your launch wallet (NOT the Treasury Wallet)
2. **Create the token:**
   - Name: `[YOUR FINAL NAME]`
   - Ticker: `[3-6 chars, memorable]`
   - Description: "Trade memecoins with your share of the fee pool. Hold to earn. hypecast.io"
   - Image: clean logo, 512x512 PNG
   - Twitter: `https://x.com/yourhandle`
   - Telegram: invite link
   - Website: production URL
   - **Enable creator fees**
3. **Initial buy**: do the first buy yourself (0.1–0.5 SOL) so you have ≥ Diamond tier from minute 0
4. **Copy the mint address** the moment it's deployed
5. **Update server `.env`**: `HOST_TOKEN_MINT=<new mint>` and `CREATOR_FEE_WALLET=<your fee wallet>`
6. **Restart sniper service**: `systemctl restart hypecast`
7. **Insert pool seed row** (gives Week 1 real credit before fees accrue):
   ```sql
   INSERT INTO pool_weekly (week_start, starting_balance, treasury_topup)
   VALUES (date_trunc('week', now())::date, 1000.00, 1000.00);
   ```
   (`1000.00` = your seed amount in USD. Adjust based on what you deposited.)
8. **Run first snapshot manually** so you show up as a user:
   ```bash
   python -m services.holdings.snapshot
   ```
9. **Announce the token** (see §Announcement Copy)

### Within 60 minutes of launch

- [ ] Confirm Trending page is populating (algo runs every 15 min)
- [ ] Approve 5–10 tokens manually to seed the Trending page with content
- [ ] Test buy from your own wallet (small — $25 position) to make sure flow works
- [ ] Test close — confirm payout shows in your account page
- [ ] Watch journal logs: `journalctl -u hypecast -f`

---

## Phase 2 — First 24 hours

### Monitoring (every 1–2 hours)

- [ ] Pool balance not crashing: query `SELECT * FROM pool_weekly ORDER BY week_start DESC LIMIT 1`
- [ ] No unauthorized trades: `SELECT count(*) FROM positions WHERE status='open'`
- [ ] No errors in journal: `journalctl -u hypecast --since "1 hour ago" | grep -i error`
- [ ] Trending refresh running: `journalctl -u hypecast --since "1 hour ago" | grep trending_refresh`
- [ ] Token volume + price tracker (use Dexscreener)

### User support

- [ ] Telegram group: respond to "credit not showing" with the 3-day holding lock explanation
- [ ] Common issue: user buys token but doesn't show up — they need to wait for the next 00:00 UTC snapshot (or you can trigger one manually)
- [ ] Have a `/howitworks` Telegram pinned message ready

### Things you'll want to tweak in first 24h

- `MAX_POSITION_USD` — start at $100, raise if pool grows fast
- `TIER_ROOKIE_PCT` — if too few users qualify, lower it; if too many sybils, raise
- Trending approvals — be aggressive in approving good tokens, ruthless in removing rugs

---

## Phase 3 — First 7 days (the make-or-break week)

### What success looks like

- Pool is *growing*, not shrinking, week over week
- ≥ 50% of holders have used their credit at least once
- ≥ 10% of trades are net positive
- No drama in Telegram, no major rugs slipped through Trending

### What disaster looks like

- Pool collapses to 0 within Day 1-2 (users picking only losers, or a coordinated rug pool drain)
- Users complain about not getting paid (payout dispatcher not running)
- Token price tanks 80%+ in first 24h (initial hype dump)
- Trending gets gamed (someone wash-trading a worthless token onto the page)

### Defensive moves you can make instantly

| Problem | Mitigation |
|---|---|
| Pool draining fast | Lower `MAX_POSITION_USD` immediately; tighten `TRENDING_MIN_LIQ_USD` |
| Token price tanking | Buy back from Treasury — supports floor + accrues to pool |
| Bad Trending pick | `POST /trending/{mint}/remove` from admin panel — instant |
| Sybil farm detected | Raise `TIER_ROOKIE_PCT` to e.g. 0.001 (0.1% of supply, ~$1000+ buy) |
| Whales game the system | Lower `TIER_DIAMOND_MULT` from 3× to 2× to limit their leverage |

---

## Announcement copy

### Tweet 1 — token launch announcement
```
🚀 HypeCast is live.

The first memecoin trading platform where YOUR fees become YOUR trading capital.

→ Hold $TICKER → earn credit from the fee pool
→ Use credit to trade memecoins from our curated Trending page  
→ 50/50 profit share — every win pays you in real SOL

Real upside. No "yield farming" lies.

CA: [PASTE_MINT_HERE]
pump.fun: [LINK]
Trade: hypecast.io

[IMAGE: dashboard screenshot]
```

### Tweet 2 — how it works (thread continuation)
```
How it works in 4 steps:

1️⃣ Buy $TICKER on pump.fun → become a holder
2️⃣ Hold ≥ 0.05% to unlock trading credit
3️⃣ Use your credit to trade tokens from our Trending page
4️⃣ Win? 50% of profit hits your wallet in SOL. Lose? Pool eats it.

The more you hold, the more credit you get.

Higher tiers = bigger multiplier (up to 3× as Diamond).
```

### Tweet 3 — tier breakdown (with images of each tier card)
```
The tier system:

🥉 Rookie (0.05%+) — 1× credit, basic trading
🥈 Trader (0.25%+) — limit orders, custom SL/TP
👹 Whale (1%+)  — 2× multiplier, priority routing
💎 Diamond (2.5%+) — 3× multiplier, governance vote

Best part: this is just Phase 1.

Phase 2 = $TICKER also unlocks our sniper bot + narrative tracker. 
Phase 3 = governance + treasury revenue share.

This is an ecosystem pass, not just a fee farm.
```

### Telegram pinned post
```
📌 HypeCast — How It Works

You hold $TICKER → you get a credit line from the fee pool → you trade memecoins → you keep 50% of winning trades.

⚡ Tiers
- 0.05%+ supply = Rookie
- 0.25%+ = Trader
- 1%+ = Whale (2× credit)
- 2.5%+ = Diamond (3× credit)

📅 How credit works
- Pool refills every Monday from creator fees + trading fees
- Hold for 3 days minimum to qualify
- Snapshot at 00:00 UTC each day
- Your credit = (your supply %) × (tier multiplier) × (pool size)

🎯 Trading
- Only tokens on our Trending page are tradeable
- Max position: 5% of token liquidity OR $2,500
- Auto stop-loss at -70% (platform-enforced)
- Win 50% of profit (real SOL to your wallet)
- Lose 100% of position (pool absorbs)

💎 Diamond tier perks coming
- Vote on Trending curation
- Free sniper bot access
- Live narrative tracker signals

LFG.
```

### Discord welcome message
Same as Telegram pinned, plus:
```
React with 🚀 to get the @holder role (verified via wallet sign-in)
React with 💎 if you've reached Diamond tier — exclusive channel access
```

---

## Phase 4 — Week 2+

### Things to add in order of impact

1. **Payout dispatcher** — background worker that batches SOL transfers for pending payouts (currently UI says "PENDING-xxxx"). Without this, profits don't actually leave the treasury.
2. **WebSocket live updates** — real-time pool balance, real-time positions. Reduces server load vs polling.
3. **Referral program** — 5% of referred user payouts kicks back to referrer. Strong viral mechanic.
4. **Sniper + narrative tier-gating** — wire Phase F + G from the brief. The token becomes an "ecosystem pass."
5. **Premium subscription** — $20/mo for extras (tighter SL, bigger positions, custom alerts).
6. **Buyback bot** — auto-buys $TICKER on the open market with a % of weekly pool, burns it. Price support.
7. **Mobile app** — repackage frontend as PWA, then native if traction.

---

## Emergency runbook

### "Someone drained the pool to zero"

1. Pause new trades: `UPDATE pool_weekly SET starting_balance = 0 WHERE week_start = date_trunc('week', now())::date;`
2. Find the culprit: `SELECT user_id, sum(realized_pnl_usd) FROM positions WHERE opened_at > now() - interval '24 hours' GROUP BY user_id ORDER BY 2 DESC;`
3. Investigate trades, check for coordinated wash pumping
4. Rollback (worst case): restore from yesterday's Postgres snapshot

### "Server is down"

1. Check Hetzner status
2. SSH in: `systemctl status hypecast postgresql caddy`
3. Check disk: `df -h` (Postgres can fill disk over time)
4. Check journal: `journalctl -u hypecast -n 200`
5. Restart: `systemctl restart hypecast`

### "User claims they got paid less than they should"

1. Look up their position: `SELECT * FROM positions WHERE id = 'POS_ID';`
2. Look up their payout: `SELECT * FROM payouts WHERE position_id = 'POS_ID';`
3. Verify: `payout.amount_usd = (position.exit_amount_usd - position.entry_amount_usd) × 0.5` if pnl > 0
4. Cross-reference against audit_log entries
5. If discrepancy → manual correction + post-mortem

### "Trending page has obvious rug on it"

`curl -X POST -H "Authorization: Bearer $ADMIN_JWT" https://api.hypecast.io/trending/<MINT>/remove`

Or run from psql: `UPDATE trending_tokens SET status = 'removed', removed_at = NOW() WHERE mint = '<MINT>';`

---

## Bottom-line success metrics for first 30 days

| Metric | Target | Stretch |
|---|---|---|
| Active holders (≥Rookie tier) | 200 | 1,000 |
| Daily trades placed | 50 | 500 |
| Pool size end of day 30 | $5,000 | $50,000 |
| Token market cap | $100K | $1M |
| Payouts processed (no disputes) | 95% | 100% |
| Average user profit (winners) | +50% | +100% |
| % of trades that win | 30% | 40% |

If you hit "Target" you have a real product. If you hit "Stretch" you have an empire.

---

*End of playbook.*
