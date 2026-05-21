"""
Live SOL/USD price oracle with in-process caching.

Replaces the previous hardcoded `SOL_USD_REF = Decimal("182.45")` constants
sprinkled through executor, payout_dispatch, fee_sweeper, and reconciler.

Primary source:  Coingecko public API (no key required, free tier)
Fallback:        Birdeye public price endpoint (uses BIRDEYE_API_KEY if set)
Last-resort:     Cached last-good value, or a conservative floor

Cache TTL: 30 seconds. Concurrent callers share a single in-flight fetch
via an asyncio.Lock so we don't hammer the price API.
"""
from __future__ import annotations

import asyncio
import logging
import time
from decimal import Decimal
from typing import Optional

import httpx

from config import settings

log = logging.getLogger(__name__)

# Solana's native mint (wrapped SOL) — Birdeye uses this
SOL_MINT = "So11111111111111111111111111111111111111112"

# Last-resort floor if every source fails. Picked low enough that we'd
# rather refuse a trade than send too much SOL.
EMERGENCY_FALLBACK_USD = Decimal("80")

# Cache state
_cache_price: Optional[Decimal] = None
_cache_fetched_at: float = 0.0
_cache_ttl_seconds: float = 30.0
_fetch_lock = asyncio.Lock()


async def _fetch_coingecko() -> Optional[Decimal]:
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": "solana", "vs_currencies": "usd"}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            data = r.json()
            price = data.get("solana", {}).get("usd")
            if price is None:
                return None
            return Decimal(str(price))
    except Exception as e:
        log.warning("Coingecko SOL price fetch failed: %s", e)
        return None


async def _fetch_birdeye() -> Optional[Decimal]:
    if not settings.BIRDEYE_API_KEY:
        return None
    url = "https://public-api.birdeye.so/defi/price"
    headers = {"X-API-KEY": settings.BIRDEYE_API_KEY, "accept": "application/json"}
    params = {"address": SOL_MINT}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(url, params=params, headers=headers)
            r.raise_for_status()
            data = r.json()
            price = data.get("data", {}).get("value")
            if price is None:
                return None
            return Decimal(str(price))
    except Exception as e:
        log.warning("Birdeye SOL price fetch failed: %s", e)
        return None


async def get_sol_usd(force_refresh: bool = False) -> Decimal:
    """
    Returns the current SOL/USD price.

    Cached for 30s. On full failure returns last-good cached value, or
    EMERGENCY_FALLBACK_USD if nothing has ever been cached.

    Set `force_refresh=True` to bypass the cache (e.g. for reconciler).
    """
    global _cache_price, _cache_fetched_at

    now = time.monotonic()
    if (
        not force_refresh
        and _cache_price is not None
        and (now - _cache_fetched_at) < _cache_ttl_seconds
    ):
        return _cache_price

    async with _fetch_lock:
        # Re-check after acquiring lock — another coroutine may have just fetched
        now = time.monotonic()
        if (
            not force_refresh
            and _cache_price is not None
            and (now - _cache_fetched_at) < _cache_ttl_seconds
        ):
            return _cache_price

        # Try Coingecko first (no key), then Birdeye
        price = await _fetch_coingecko()
        if price is None:
            price = await _fetch_birdeye()

        if price is not None and price > 0:
            _cache_price = price
            _cache_fetched_at = now
            log.info("SOL/USD refreshed: $%s", price)
            return price

        # All sources failed. Return last-good cache if available, else floor.
        if _cache_price is not None:
            log.warning(
                "SOL price fetch failed everywhere — using stale cached value $%s (age %.1fs)",
                _cache_price,
                now - _cache_fetched_at,
            )
            return _cache_price

        log.error("SOL price fetch failed everywhere and no cache — using emergency fallback $%s", EMERGENCY_FALLBACK_USD)
        return EMERGENCY_FALLBACK_USD


def get_cached_sol_usd_sync() -> Decimal:
    """
    Synchronous accessor for the last-fetched cached value, without
    triggering a network call. Returns EMERGENCY_FALLBACK_USD if no
    fetch has happened yet. Use only where async is impossible.
    """
    return _cache_price if _cache_price is not None else EMERGENCY_FALLBACK_USD
