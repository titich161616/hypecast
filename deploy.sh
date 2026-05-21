#!/bin/bash
# ─────────────────────────────────────────────────────────────────
# HypeCast — one-shot deployment
# Required env vars:
#   HETZNER_HOST       — hostname or IP of the target server
#   POSTGRES_PASSWORD  — password for the hypecast Postgres role
# Run from the hypecast/ directory:
#   HETZNER_HOST=1.2.3.4 POSTGRES_PASSWORD=<pw> bash deploy.sh
# ─────────────────────────────────────────────────────────────────
set -e

: "${HETZNER_HOST:?must be set (export HETZNER_HOST=<your-server-host>)}"
: "${POSTGRES_PASSWORD:?must be set (export POSTGRES_PASSWORD=<your-pg-password>)}"

SERVER="root@${HETZNER_HOST}"
REMOTE_DIR="/opt/hypecast"

cd "$(dirname "$0")"     # cd into hypecast/

echo "═══════════ HypeCast deploy → ${SERVER} ═══════════"

# Step 1 — sanity check SSH
echo "── 1. Verifying SSH access ──"
ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new "$SERVER" \
  'echo OK; uname -a; echo "sniper status:"; systemctl is-active sniper 2>/dev/null || echo "sniper not running"'

# Step 2 — tar project, exclude secrets and caches
echo ""
echo "── 2. Packaging project ──"
tar --exclude='.env' --exclude='node_modules' --exclude='.venv' \
    --exclude='__pycache__' --exclude='.next' --exclude='deploy.sh' \
    -czf /tmp/hypecast.tar.gz .
ls -lh /tmp/hypecast.tar.gz

# Step 3 — upload + extract
echo ""
echo "── 3. Uploading to server ──"
ssh "$SERVER" "mkdir -p $REMOTE_DIR && find $REMOTE_DIR -mindepth 1 -not -name '.env' -not -name '.venv' -delete 2>/dev/null || true"
scp /tmp/hypecast.tar.gz "$SERVER:$REMOTE_DIR/"
ssh "$SERVER" "cd $REMOTE_DIR && tar -xzf hypecast.tar.gz && rm hypecast.tar.gz && ls"

# Step 4 — Postgres setup
echo ""
echo "── 4. Setting up Postgres ──"
ssh "$SERVER" "POSTGRES_PASSWORD='$POSTGRES_PASSWORD' bash" <<'REMOTE'
set -e
if ! command -v psql &> /dev/null; then
  echo "Installing Postgres..."
  apt-get update -qq
  apt-get install -y -qq postgresql postgresql-contrib >/dev/null
fi
systemctl is-active postgresql >/dev/null || systemctl start postgresql

if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='hypecast'" | grep -q 1; then
  sudo -u postgres psql -c "CREATE DATABASE hypecast;"
fi
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_user WHERE usename='hypecast'" | grep -q 1; then
  sudo -u postgres psql -c "CREATE USER hypecast WITH PASSWORD '$POSTGRES_PASSWORD';"
fi
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE hypecast TO hypecast;" >/dev/null
sudo -u postgres psql -d hypecast -c "GRANT ALL ON SCHEMA public TO hypecast;" >/dev/null
sudo -u postgres psql -d hypecast -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;" >/dev/null
sudo -u postgres psql -d hypecast -f /opt/hypecast/db/migrations/0001_initial.sql >/dev/null 2>&1 || true

# CRITICAL: tables created by postgres user are owned by postgres.
# Grant ALL on every table + sequence to the hypecast app user, otherwise
# the FastAPI service hits permission errors on every query and returns 500.
sudo -u postgres psql -d hypecast -c "GRANT ALL ON ALL TABLES IN SCHEMA public TO hypecast;" >/dev/null
sudo -u postgres psql -d hypecast -c "GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO hypecast;" >/dev/null
sudo -u postgres psql -d hypecast -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO hypecast;" >/dev/null
sudo -u postgres psql -d hypecast -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO hypecast;" >/dev/null
echo "✅ Postgres OK (privileges granted to hypecast role)"
REMOTE

# Step 5 — Python venv
echo ""
echo "── 5. Setting up Python venv ──"
ssh "$SERVER" bash <<'REMOTE'
set -e
cd /opt/hypecast
# Test for actual working venv, not just the directory.
# An empty .venv/ from a previous broken install would pass `-d .venv` but
# still have no `pip` inside, causing the next line to crash.
if [ ! -f .venv/bin/pip ]; then
  rm -rf .venv
  python3 -m venv .venv
fi
.venv/bin/pip install --upgrade pip --quiet
.venv/bin/pip install -r requirements.txt --quiet
echo "✅ venv ready: $(.venv/bin/python --version)"
REMOTE

# Step 6 — .env (upload local if exists, else use example with DRY_RUN forced on)
echo ""
echo "── 6. Configuring .env ──"
if [ -f .env ]; then
  scp .env "$SERVER:$REMOTE_DIR/.env"
  echo "Uploaded local .env"
else
  ssh "$SERVER" "test -f $REMOTE_DIR/.env || cp $REMOTE_DIR/.env.example $REMOTE_DIR/.env"
  echo "⚠️  No local .env — using .env.example. You'll need to edit /opt/hypecast/.env on the server with real values."
fi
# Force DRY_RUN=true on first deploy
ssh "$SERVER" "sed -i 's/^DRY_RUN=.*/DRY_RUN=true/' $REMOTE_DIR/.env"
# Set DATABASE_URL to local Postgres
ssh "$SERVER" "sed -i 's|^DATABASE_URL=.*|DATABASE_URL=postgresql+asyncpg://hypecast:${POSTGRES_PASSWORD}@localhost:5432/hypecast|' $REMOTE_DIR/.env"
ssh "$SERVER" "chmod 600 $REMOTE_DIR/.env"
ssh "$SERVER" "grep -E '^(DRY_RUN|DATABASE_URL|HOST_TOKEN_MINT|API_PORT)' $REMOTE_DIR/.env"

# Step 7 — systemd unit
echo ""
echo "── 7. Installing systemd unit ──"
ssh "$SERVER" "cp $REMOTE_DIR/deploy/hypecast.service /etc/systemd/system/"
ssh "$SERVER" "systemctl daemon-reload && systemctl enable hypecast"
ssh "$SERVER" "systemctl restart hypecast"
sleep 3
ssh "$SERVER" "systemctl status hypecast --no-pager | head -15"

# Step 8 — health check
echo ""
echo "── 8. Health check ──"
ssh "$SERVER" "curl -sf http://localhost:8890/healthz" && echo " ✅" || echo " ❌"

# Step 9 — summary
echo ""
echo "═══════════════ DEPLOYMENT DONE ═══════════════"
echo "API URL:       http://${HETZNER_HOST}:8890"
echo "Health check:  http://${HETZNER_HOST}:8890/healthz"
echo "DRY_RUN:       true (safe for testing)"
echo "Logs:          ssh ${SERVER} 'journalctl -u hypecast -f'"
echo ""
echo "▶ Next: launch token on pump.fun, then edit /opt/hypecast/.env"
echo "  on the server to set HOST_TOKEN_MINT, then restart hypecast."
echo "═══════════════════════════════════════════════"
