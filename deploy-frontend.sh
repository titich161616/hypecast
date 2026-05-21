#!/bin/bash
# ─────────────────────────────────────────────────────────────────
# HypeCast frontend → Vercel
# Run from ~/Downloads/binance/solana-sniper/ on your Mac:
#   bash hypecast/deploy-frontend.sh
# ─────────────────────────────────────────────────────────────────
set -eo pipefail   # pipefail = pipe-stage failures propagate (so `cmd | tail` aborts if cmd fails)

cd "$(dirname "$0")/frontend"

echo "═══════════ HypeCast frontend → Vercel ═══════════"
echo ""

# 1. Sanity check
echo "── 1. Verifying Node + Vercel CLI ──"
if ! command -v node &> /dev/null; then
  echo "❌ Node.js not found. Install from https://nodejs.org first."
  exit 1
fi
echo "Node version: $(node --version)"

# 2. Install deps
echo ""
echo "── 2. Installing dependencies ──"
if [ ! -d node_modules ]; then
  npm install --silent
else
  echo "node_modules exists, skipping install"
fi

# 3. Local build test (catches errors before pushing to Vercel)
echo ""
echo "── 3. Test build locally ──"
# Stream full output to a log + show last lines. Aborts immediately if build fails
# (set -eo pipefail above ensures non-zero exit from npm causes script to exit).
npm run build 2>&1 | tee /tmp/hypecast-local-build.log | tail -30
if ! grep -q "Compiled successfully" /tmp/hypecast-local-build.log; then
  echo ""
  echo "❌ Local build FAILED — Vercel deploy aborted. Full log:"
  echo "   /tmp/hypecast-local-build.log"
  echo "── Tail of error ──"
  tail -50 /tmp/hypecast-local-build.log
  exit 1
fi

# 4. Deploy via Vercel CLI
echo ""
echo "── 4. Deploying to Vercel ──"
echo "If this is your first time, Vercel will prompt you to log in."
npx --yes vercel@latest --prod --yes --name hypecast 2>&1 | tee /tmp/vercel-out.txt

# 5. Extract URL
URL=$(grep -oE 'https://[a-zA-Z0-9.-]+\.vercel\.app' /tmp/vercel-out.txt | tail -1)

echo ""
echo "═══════════════ DEPLOYMENT DONE ═══════════════"
echo "Frontend live at: ${URL:-check Vercel dashboard}"
echo "Backend:          http://${HETZNER_HOST:-<HETZNER_HOST>}:8890 (proxied through Next.js /api/*)"
echo ""
echo "Open in browser:"
echo "  ${URL:-vercel.com/dashboard}"
echo "═══════════════════════════════════════════════"
