# HypeCast — Claude Code Deploy Prompt

Paste this into a Claude Code session running in `~/Downloads/binance/solana-sniper`. It will SSH into the Hetzner box (where the existing sniper bot lives), install Postgres + the HypeCast backend, set up systemd, and verify everything is healthy.

---

## The prompt

```
Deploy the HypeCast project (Fee-Pool Trading Platform) to the existing
Hetzner server at root@<HETZNER_HOST>, alongside the existing solana-sniper.

The project source is at: ~/Downloads/binance/solana-sniper/hypecast/

Do these steps in order. Stop immediately if any step fails and report it.

# ─── STEP 1 — verify SSH and prior deployment ──────────────────────
ssh -o ConnectTimeout=5 root@<HETZNER_HOST> 'echo OK; uname -a; systemctl is-active sniper'
# Expect: OK, kernel info, sniper "active". If sniper isn't active, flag it but continue.

# ─── STEP 2 — tar the project, exclude secrets and caches ──────────
cd ~/Downloads/binance/solana-sniper/hypecast
tar --exclude='.env' --exclude='node_modules' --exclude='.venv' \
    --exclude='__pycache__' --exclude='.next' \
    -czf /tmp/hypecast.tar.gz .

# ─── STEP 3 — upload to server ─────────────────────────────────────
ssh root@<HETZNER_HOST> 'mkdir -p /opt/hypecast && rm -rf /opt/hypecast/*'
scp /tmp/hypecast.tar.gz root@<HETZNER_HOST>:/opt/hypecast/
ssh root@<HETZNER_HOST> 'cd /opt/hypecast && tar -xzf hypecast.tar.gz && rm hypecast.tar.gz && ls'

# ─── STEP 4 — install Postgres if not present ──────────────────────
ssh root@<HETZNER_HOST> << 'EOF'
if ! command -v psql &> /dev/null; then
  apt-get update -qq
  apt-get install -y -qq postgresql postgresql-contrib
fi
systemctl is-active postgresql || systemctl start postgresql

# Create db + user (idempotent)
sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='hypecast'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE DATABASE hypecast;"

sudo -u postgres psql -tAc "SELECT 1 FROM pg_user WHERE usename='hypecast'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE USER hypecast WITH PASSWORD '${POSTGRES_PASSWORD}';"

sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE hypecast TO hypecast;"
sudo -u postgres psql -d hypecast -c "GRANT ALL ON SCHEMA public TO hypecast;"
sudo -u postgres psql -d hypecast -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;"

# Run migrations
sudo -u postgres psql -d hypecast -f /opt/hypecast/db/migrations/0001_initial.sql
echo "✅ Postgres setup complete"
EOF

# ─── STEP 5 — Python venv + deps ───────────────────────────────────
ssh root@<HETZNER_HOST> << 'EOF'
cd /opt/hypecast
python3 -m venv .venv
.venv/bin/pip install --upgrade pip --quiet
.venv/bin/pip install -r requirements.txt --quiet
.venv/bin/pip list | grep -E "fastapi|sqlalchemy|asyncpg"
echo "✅ Python venv ready"
EOF

# ─── STEP 6 — upload .env from local ───────────────────────────────
# .env is intentionally NOT in the tarball. If it exists locally, scp it.
# Otherwise scp the .env.example as a starting point — user must edit.
if [ -f .env ]; then
  scp .env root@<HETZNER_HOST>:/opt/hypecast/.env
else
  scp .env.example root@<HETZNER_HOST>:/opt/hypecast/.env
  echo "⚠️  No local .env — uploaded .env.example. Edit /opt/hypecast/.env on the server before starting."
fi
ssh root@<HETZNER_HOST> 'chmod 600 /opt/hypecast/.env && grep -v "^#" /opt/hypecast/.env | grep -v "^$" | wc -l'

# Force DRY_RUN=true on first deploy regardless of what user had locally
ssh root@<HETZNER_HOST> "sed -i 's/^DRY_RUN=.*/DRY_RUN=true/' /opt/hypecast/.env"
ssh root@<HETZNER_HOST> "grep DRY_RUN /opt/hypecast/.env"

# Set DATABASE_URL to local Postgres
ssh root@<HETZNER_HOST> "sed -i 's|^DATABASE_URL=.*|DATABASE_URL=postgresql+asyncpg://hypecast:${POSTGRES_PASSWORD}@localhost:5432/hypecast|' /opt/hypecast/.env"

# ─── STEP 7 — install systemd unit ─────────────────────────────────
ssh root@<HETZNER_HOST> 'cp /opt/hypecast/deploy/hypecast.service /etc/systemd/system/'
ssh root@<HETZNER_HOST> 'systemctl daemon-reload && systemctl enable hypecast && systemctl restart hypecast'
sleep 3
ssh root@<HETZNER_HOST> 'systemctl status hypecast --no-pager | head -15'
ssh root@<HETZNER_HOST> 'journalctl -u hypecast --since "1 minute ago" --no-pager | tail -20'

# ─── STEP 8 — health check ─────────────────────────────────────────
ssh root@<HETZNER_HOST> 'curl -sf http://localhost:8890/healthz'

# ─── STEP 9 — open firewall + reverse proxy (Caddy) ────────────────
# Use Caddy for HTTPS termination so user can reach api.hypecast.io
# Or just bind to public IP (less secure but easier for first test)

# OPTION A (fast): bind on public port 8890
ssh root@<HETZNER_HOST> 'ss -tulnp | grep 8890'

# OPTION B (proper): add to existing Caddyfile
# Skipping for now — user can do this manually when ready for production

# ─── STEP 10 — print summary ───────────────────────────────────────
echo ""
echo "═══════════════ DEPLOYMENT SUMMARY ═══════════════"
echo "Server:        root@<HETZNER_HOST>"
echo "Service:       hypecast.service"
echo "API URL:       http://<HETZNER_HOST>:8890"
echo "Health check:  http://<HETZNER_HOST>:8890/healthz"
echo "DRY_RUN:       true (forced for first deploy)"
echo "Database:      Postgres on localhost:5432 (db: hypecast)"
echo ""
echo "Next steps:"
echo "  1. Launch host token on pump.fun, copy the mint"
echo "  2. SSH in and edit /opt/hypecast/.env to set HOST_TOKEN_MINT,"
echo "     CREATOR_FEE_WALLET, TREASURY_WALLET_PRIVATE_KEY, ADMIN_WALLETS"
echo "  3. systemctl restart hypecast"
echo "  4. Seed Week 1 pool: psql with INSERT into pool_weekly"
echo "  5. Deploy frontend to Vercel and point NEXT_PUBLIC_API_BASE at this URL"
echo "═══════════════════════════════════════════════════"
```

---

## What the prompt does in plain English

1. **Verifies SSH access** to the Hetzner box and confirms the existing sniper is still running (we don't want to break it)
2. **Tars the project** (excluding `.env`, `node_modules`, `.venv`, caches) so we don't ship secrets or junk
3. **Uploads + extracts** to `/opt/hypecast`
4. **Installs Postgres** (idempotent — won't reinstall if already there), creates the `hypecast` database + user, runs the migration
5. **Creates Python venv** and installs all dependencies
6. **Uploads `.env`** from your local Mac. If you don't have one yet, uploads `.env.example` as a placeholder. **Forces `DRY_RUN=true`** as a safety measure on first deploy.
7. **Installs the systemd unit** and starts the service
8. **Health check** — hits `/healthz` from inside the box to confirm it's up
9. **Reports the public URL** — `http://<HETZNER_HOST>:8890`
10. **Prints next steps**

## After deploy completes

You'll have:
- HypeCast backend running on `<HETZNER_HOST>:8890` in DRY_RUN
- Postgres on the same box with empty `hypecast` database
- systemd unit auto-restarts on crash
- No actual money at risk (DRY_RUN is on)

Then you do **Phase 1** of the launch playbook (`LAUNCH_PLAYBOOK.md`):
1. Launch the host token on pump.fun
2. Edit `/opt/hypecast/.env` to fill in the real mint + wallet keys
3. `systemctl restart hypecast`
4. Seed Week 1 pool with the SQL command
5. Deploy frontend to Vercel
6. Announce
