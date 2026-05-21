"""
Fetch top-10 holder concentration + dev wallet % for a token via Solana RPC.

Uses standard `getTokenLargestAccounts` (no Helius-specific endpoints needed).
For tokens with very few holders, returns conservative (high) values that will
fail the rug filter, which is what we want.
"""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Optional, Tuple

import httpx

from config import settings

log = logging.getLogger(__name__)


async def fetch_holder_stats(mint: str) -> Optional[Tuple[Decimal, Decimal]]:
    """
    Returns (top10_pct, dev_pct) as fractions (e.g. 0.55 = 55%).

    `top10_pct` = sum of top 10 holders / total supply
    `dev_pct`  = #1 holder / total supply (proxy for dev/creator wallet)

    Returns None if RPC fails.
    """
    largest_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTokenLargestAccounts",
        "params": [mint, {"commitment": "confirmed"}],
    }
    supply_payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "getTokenSupply",
        "params": [mint, {"commitment": "confirmed"}],
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r_largest = await client.post(settings.SOLANA_RPC_URL, json=largest_payload)
            r_supply  = await client.post(settings.SOLANA_RPC_URL, json=supply_payload)
            r_largest.raise_for_status()
            r_supply.raise_for_status()

        largest = r_largest.json().get("result", {}).get("value", [])
        supply_info = r_supply.json().get("result", {}).get("value", {})

        supply_str = supply_info.get("amount", "0")
        supply = Decimal(supply_str)
        if supply <= 0:
            return None

        # Sort by amount descending
        sorted_accounts = sorted(
            largest, key=lambda a: Decimal(a.get("amount", "0")), reverse=True
        )
        if not sorted_accounts:
            return None

        top10_sum = sum(
            Decimal(a.get("amount", "0")) for a in sorted_accounts[:10]
        )
        top10_pct = top10_sum / supply

        dev_amount = Decimal(sorted_accounts[0].get("amount", "0"))
        dev_pct = dev_amount / supply

        return top10_pct, dev_pct

    except Exception as e:
        log.debug("holder stats fetch failed for %s: %s", mint, e)
        return None
