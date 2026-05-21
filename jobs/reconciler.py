"""
Reconciliation job — runs every hour. Compares the Treasury Wallet's actual
on-chain SOL balance against what the DB pool says it should be.

If the drift exceeds 5% or $50, logs a CRITICAL alert and writes to AuditLog.
This is the early-warning system for accounting bugs / missed sweeps / drained
treasury (e.g. compromised key).
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal

import httpx

from config import settings
from db.models import AuditLog
from db.session import get_session
from services.pool import balance as pool_balance
from services.pricing import get_sol_usd
from services.util import current_week_start

log = logging.getLogger(__name__)

LAMPORTS_PER_SOL = 1_000_000_000
DRIFT_PCT_THRESHOLD = Decimal("0.05")   # 5%
DRIFT_USD_THRESHOLD = Decimal("50")


async def _get_balance_lamports(wallet: str) -> int:
    payload = {"jsonrpc": "2.0", "id": 1, "method": "getBalance",
               "params": [wallet, {"commitment": "confirmed"}]}
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.post(settings.SOLANA_RPC_URL, json=payload)
        r.raise_for_status()
        return r.json().get("result", {}).get("value", 0)


async def job_reconcile():
    treasury = settings.HOST_TREASURY_WALLET or os.getenv("TREASURY_WALLET", "")
    if not treasury:
        return  # nothing to reconcile against

    try:
        on_chain_lamports = await _get_balance_lamports(treasury)
        on_chain_sol = Decimal(on_chain_lamports) / Decimal(LAMPORTS_PER_SOL)
        # Reconciler is the one place we want a guaranteed-fresh price
        sol_usd = await get_sol_usd(force_refresh=True)
        on_chain_usd = (on_chain_sol * sol_usd).quantize(Decimal("0.01"))

        week = current_week_start()
        async with get_session() as session:
            row = await pool_balance.get_pool_row(session, week)
            db_balance_usd = pool_balance.current_balance(row) if row else Decimal("0")

            drift_usd = (db_balance_usd - on_chain_usd).quantize(Decimal("0.01"))
            drift_pct = abs(drift_usd) / max(db_balance_usd, Decimal("1"))

            ok = (abs(drift_usd) < DRIFT_USD_THRESHOLD) or (drift_pct < DRIFT_PCT_THRESHOLD)
            event_type = "reconcile_ok" if ok else "reconcile_DRIFT"

            session.add(AuditLog(
                event_type=event_type,
                actor_wallet=treasury,
                payload_json=json.dumps({
                    "on_chain_sol": str(on_chain_sol),
                    "on_chain_usd": str(on_chain_usd),
                    "db_balance_usd": str(db_balance_usd),
                    "drift_usd": str(drift_usd),
                    "drift_pct": f"{drift_pct:.4%}",
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                }),
            ))

        if ok:
            log.info("reconcile OK — on-chain $%s vs DB $%s (drift $%s / %.2f%%)",
                     on_chain_usd, db_balance_usd, drift_usd, float(drift_pct) * 100)
        else:
            log.critical("⚠️  TREASURY DRIFT — on-chain $%s vs DB $%s (drift $%s / %.2f%%)",
                         on_chain_usd, db_balance_usd, drift_usd, float(drift_pct) * 100)

    except Exception as e:
        log.exception("reconcile failed: %s", e)
