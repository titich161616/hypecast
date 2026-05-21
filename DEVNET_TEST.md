# Devnet smoke test — validate real SOL signing without real money

This walks through testing HypeCast's signing + payout pipeline on Solana
**devnet**. The goal: confirm that when a position closes in profit, real SOL
actually leaves the treasury wallet and arrives in the user's wallet —
verifiable on Solana Devnet Explorer — without risking mainnet funds.

Devnet validates: snapshot reads, payout signing, fee sweeper signing,
reconciler, treasury keypair loading. It does NOT validate PumpPortal swaps,
DexScreener trending, or pump.fun integration (all mainnet-only).

---

## Prerequisites

- Solana CLI installed on your Mac: `brew install solana` or `sh -c "$(curl -sSfL https://release.anza.xyz/stable/install)"`
- A funded devnet wallet for the treasury (we'll create one below)

---

## Step 1 — Generate a devnet treasury keypair (on your Mac)

```bash
mkdir -p ~/hypecast-devnet
cd ~/hypecast-devnet

# Create the treasury keypair
solana-keygen new --outfile treasury.json --no-bip39-passphrase --force
# Save the public key
solana-keygen pubkey treasury.json > treasury.pub
cat treasury.pub

# Point the CLI at devnet
solana config set --url https://api.devnet.solana.com
solana config set --keypair $(pwd)/treasury.json

# Airdrop 2 devnet SOL
solana airdrop 2
solana balance
# Expect: 2 SOL
```

If the airdrop is rate-limited, try https://faucet.solana.com instead.

---

## Step 2 — Mint a test $HYPETEST token on devnet (free, no pump.fun needed)

```bash
# Create the mint
spl-token create-token --decimals 6 > mint.txt
HYPE_MINT=$(grep -oE '[A-HJ-NP-Za-km-z1-9]{32,44}' mint.txt | head -1)
echo "HYPE_MINT=$HYPE_MINT"

# Create a token account for the treasury wallet
spl-token create-account $HYPE_MINT

# Mint 1 billion tokens to yourself (same supply as pump.fun standard)
spl-token mint $HYPE_MINT 1000000000

# Verify
spl-token balance $HYPE_MINT
# Expect: 1000000000
```

Save `$HYPE_MINT` somewhere — you'll need it for `.env`.

---

## Step 3 — Send some $HYPETEST to a test user wallet

Use any Phantom wallet you control (your normal one is fine — receiving an
SPL token doesn't risk anything):

```bash
TEST_USER=<YOUR_WALLET>  # your wallet
spl-token transfer $HYPE_MINT 30000000 $TEST_USER --fund-recipient --allow-unfunded-recipient
# 30M tokens = 3% of supply = Diamond tier
```

---

## Step 4 — Configure the backend for devnet

SSH to the server and update `.env`:

```bash
ssh root@<HETZNER_HOST>
cd /opt/hypecast

# Get the base58-encoded private key (Phantom-compatible format)
# On your Mac, this command shows the raw secret key bytes:
#   cat ~/hypecast-devnet/treasury.json
# It's a JSON array — we need to convert it. The simplest path:

cat <<'PY' > /tmp/to_b58.py
import json, sys, base58
with open(sys.argv[1]) as f:
    arr = json.load(f)
print(base58.b58encode(bytes(arr)).decode())
PY
# Run that on YOUR MAC against ~/hypecast-devnet/treasury.json — paste the
# resulting base58 string into the .env below.

# On the server, update .env:
sed -i 's|^SOLANA_RPC_URL=.*|SOLANA_RPC_URL=https://api.devnet.solana.com|'      /opt/hypecast/.env
sed -i "s|^HOST_TOKEN_MINT=.*|HOST_TOKEN_MINT=<YOUR_HYPE_MINT>|"                  /opt/hypecast/.env
sed -i "s|^HOST_TREASURY_WALLET=.*|HOST_TREASURY_WALLET=<TREASURY_PUBKEY>|"        /opt/hypecast/.env
sed -i "s|^TREASURY_WALLET_PRIVATE_KEY=.*|TREASURY_WALLET_PRIVATE_KEY=<B58_SECRET>|" /opt/hypecast/.env
sed -i 's|^EXEC_PAYOUT=.*|EXEC_PAYOUT=force_live|'                                /opt/hypecast/.env
# Keep DRY_RUN=true — we don't want PumpPortal involved
# EXEC_PAYOUT=force_live makes payouts go on-chain despite DRY_RUN

systemctl restart hypecast
sleep 3
journalctl -u hypecast -n 20 --no-pager
```

---

## Step 5 — Run the smoke test

```bash
ssh root@<HETZNER_HOST> 'cd /opt/hypecast && .venv/bin/python -m scripts.devnet_smoke'
```

What it does:
1. Creates a test user with your wallet
2. Inserts a fake holding snapshot (so they have credit)
3. Inserts a CreditWeekly row with $500 credit
4. Manually inserts a CLOSED position that "won" $40 (so user_payout = $20)
5. Inserts a PENDING payout row
6. Triggers `dispatch_pending()` ONCE
7. Watches the payout row for the real tx signature
8. Prints the Devnet Explorer link

---

## Step 6 — Verify on Devnet Explorer

The script will print something like:

```
✅ Payout dispatched
Amount: $20.00 (~0.110 SOL)
Tx:     5J9k...mNoP
Explorer: https://explorer.solana.com/tx/5J9k...mNoP?cluster=devnet
```

Open the explorer link — you should see:
- `From: <TREASURY_PUBKEY>`
- `To: <YOUR_WALLET>`
- `Lamports: 110000000` (or thereabouts)
- Status: Success

Your Phantom wallet (if you switch it to devnet) will show the incoming SOL.

---

## Step 7 — Revert to mainnet config

When you're done validating:

```bash
ssh root@<HETZNER_HOST>
sed -i 's|^SOLANA_RPC_URL=.*|SOLANA_RPC_URL=https://mainnet.helius-rpc.com/?api-key=YOUR_KEY|' /opt/hypecast/.env
sed -i 's|^EXEC_PAYOUT=.*|EXEC_PAYOUT=auto|'                                                   /opt/hypecast/.env
sed -i 's|^HOST_TOKEN_MINT=.*|HOST_TOKEN_MINT=|'                                               /opt/hypecast/.env
# Wipe the devnet treasury keypair from the file before going live:
sed -i 's|^TREASURY_WALLET_PRIVATE_KEY=.*|TREASURY_WALLET_PRIVATE_KEY=|'                       /opt/hypecast/.env
systemctl restart hypecast
```

---

## What this PROVES if it passes

✅ Treasury keypair loads correctly from base58 in `.env`
✅ `solders` builds + signs a `VersionedTransaction` correctly
✅ `sendTransaction` RPC call succeeds
✅ The dispatcher loop picks up PENDING payouts and processes them
✅ Audit log records the payout with real tx signature
✅ The full money flow works end-to-end

## What this DOES NOT prove

❌ PumpPortal swap latency / behavior (different vendor, mainnet only)
❌ DexScreener trending feed accuracy
❌ Real memecoin liquidity / slippage / MEV behavior
❌ Pump.fun host-token creator fee flow

Those need a small mainnet test (~$5 of real SOL, single trade, observe) as
a separate validation step after this devnet pass succeeds.
