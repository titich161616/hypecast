"""
Daily holding snapshot job.

Runs at 00:00 UTC. For every known user wallet, queries the on-chain
balance of the host token, computes supply_pct + tier, and writes a row
to holding_snapshots.

Uses Helius getTokenAccountsByOwner via standard RPC.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Iterable

import httpx
from sqlalchemy import select

from config import settings
from db.models import HoldingSnapshot, User
from db.session import get_session
from services.holdings.tier_calc import tier_for_supply_pct

log = logging.getLogger(__name__)

# pump.fun tokens use 6 decimals by default; configurable per token in future
HOST_TOKEN_DECIMALS = 6


async def fetch_token_balance(wallet: str, mint: str, rpc_url: str) -> Decimal:
    """
    Returns raw token balance (not divided by decimals) for wallet+mint, 0 if none.
    """
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTokenAccountsByOwner",
        "params": [
            wallet,
            {"mint": mint},
            {"encoding": "jsonParsed"},
        ],
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.post(rpc_url, json=payload)
        r.raise_for_status()
        data = r.json()
    accounts = data.get("result", {}).get("value", [])
    total = Decimal("0")
    for acct in accounts:
        amount_str = (
            acct.get("account", {})
            .get("data", {})
            .get("parsed", {})
            .get("info", {})
            .get("tokenAmount", {})
            .get("amount", "0")
        )
        total += Decimal(amount_str)
    # Divide by decimals to get human-readable units
    return total / Decimal(10**HOST_TOKEN_DECIMALS)


async def snapshot_one(wallet: str, mint: str, rpc_url: str, supply: Decimal) -> tuple[Decimal, Decimal, str]:
    """Returns (balance, supply_pct, tier)."""
    balance = await fetch_token_balance(wallet, mint, rpc_url)
    pct = balance / supply if supply > 0 else Decimal("0")
    tier = tier_for_supply_pct(pct).value
    return balance, pct, tier


async def run_daily_snapshot(today: date | None = None) -> int:
    """
    Snapshot every user's holding. Returns count of users snapshotted.
    Idempotent — uses primary key (date, user_id), upserts.
    """
    if today is None:
        today = datetime.now(timezone.utc).date()

    if not settings.HOST_TOKEN_MINT:
        log.warning("HOST_TOKEN_MINT not set; skipping snapshot")
        return 0

    supply = Decimal(settings.HOST_TOKEN_SUPPLY)
    rpc_url = settings.SOLANA_RPC_URL
    mint = settings.HOST_TOKEN_MINT

    count = 0
    async with get_session() as session:
        result = await session.execute(select(User))
        users: Iterable[User] = result.scalars().all()

        # Snapshot concurrently in batches of 20 to avoid hammering RPC
        users_list = list(users)
        for i in range(0, len(users_list), 20):
            batch = users_list[i : i + 20]
            tasks = [
                snapshot_one(u.wallet, mint, rpc_url, supply)
                for u in batch
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for user, res in zip(batch, results):
                if isinstance(res, Exception):
                    log.warning("Snapshot failed for %s: %s", user.wallet, res)
                    continue
                balance, pct, tier = res

                # Upsert via merge
                snap = HoldingSnapshot(
                    snapshot_date=today,
                    user_id=user.id,
                    balance=balance,
                    supply_pct=pct,
                    tier=tier,
                )
                await session.merge(snap)
                count += 1

    log.info("Daily snapshot complete: %d users", count)
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_daily_snapshot())
