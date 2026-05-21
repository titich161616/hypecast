"""
Live on-chain balance check for a single user.

Called by:
  - api/trade.py before opening a position (refuse if user sold mid-week)
  - api/trade.py before paying out a close (forfeit profit if sold)
  - jobs/sell_detector.py to bulk-detect mid-week sellers

This is the single source of truth for "do they currently hold what they
claimed at week start?" The daily snapshot is a record; this is reality.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

import httpx

from config import settings
from db.models import TierEnum
from services.holdings.snapshot import HOST_TOKEN_DECIMALS
from services.holdings.tier_calc import tier_for_supply_pct

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class LiveBalance:
    wallet: str
    balance: Decimal           # human units (not raw lamports)
    supply_pct: Decimal        # 0.0123 = 1.23%
    tier: TierEnum
    fetched_at_block: Optional[int] = None


async def fetch_live_balance(wallet: str) -> Optional[LiveBalance]:
    """
    Returns the user's current host-token balance from a fresh RPC call.
    None if HOST_TOKEN_MINT isn't set or the RPC fails.
    """
    mint = settings.HOST_TOKEN_MINT
    if not mint:
        return None

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTokenAccountsByOwner",
        "params": [
            wallet,
            {"mint": mint},
            {"encoding": "jsonParsed", "commitment": "confirmed"},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(settings.SOLANA_RPC_URL, json=payload)
            r.raise_for_status()
            data = r.json()
    except Exception as e:
        log.warning("live balance RPC failed for %s: %s", wallet, e)
        return None

    accounts = data.get("result", {}).get("value", [])
    total_raw = Decimal("0")
    for acct in accounts:
        amt = (
            acct.get("account", {})
            .get("data", {})
            .get("parsed", {})
            .get("info", {})
            .get("tokenAmount", {})
            .get("amount", "0")
        )
        total_raw += Decimal(amt)

    balance = total_raw / Decimal(10 ** HOST_TOKEN_DECIMALS)
    supply = Decimal(settings.HOST_TOKEN_SUPPLY)
    pct = balance / supply if supply > 0 else Decimal("0")
    tier = tier_for_supply_pct(pct)

    return LiveBalance(
        wallet=wallet,
        balance=balance,
        supply_pct=pct,
        tier=tier,
    )


# Rank tiers from low to high so we can compare
_TIER_RANK = {
    TierEnum.NONE: 0,
    TierEnum.ROOKIE: 1,
    TierEnum.TRADER: 2,
    TierEnum.WHALE: 3,
    TierEnum.DIAMOND: 4,
}


def tier_rank(t: TierEnum) -> int:
    return _TIER_RANK.get(t, 0)


def has_dropped_below(week_start_tier: str, live_tier: TierEnum) -> bool:
    """True if the user has dropped tier since week start (i.e. sold)."""
    try:
        ws = TierEnum(week_start_tier)
    except ValueError:
        return False
    return tier_rank(live_tier) < tier_rank(ws)
