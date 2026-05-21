"""
Trending candidate generator — every 15 min:

  1. Pull recent pump.fun / Raydium activity from DexScreener
  2. Apply safety filters (liquidity, holders, concentration, age)
  3. Rank by (volume_24h × kol_buy_count) / age_minutes
  4. Output top N candidates → trending_tokens table with status='pending'
  5. Admin approves/rejects via the API
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import List, Optional

import asyncio

import httpx

from config import settings
from services.trending.holder_concentration import fetch_holder_stats

log = logging.getLogger(__name__)


@dataclass
class Candidate:
    mint: str
    symbol: str
    name: str
    image_url: Optional[str]
    market_cap_usd: Decimal
    liquidity_usd: Decimal
    volume_24h_usd: Decimal
    age_minutes: int
    buyers_24h: int
    holders: int                          # may be 0 if not exposed
    top10_pct: Optional[Decimal]
    dev_pct: Optional[Decimal]
    score: Decimal


async def fetch_dexscreener_solana_tokens() -> list[dict]:
    """
    DexScreener has a public endpoint for recently-active Solana pairs.
    No auth required, ~30 req/min rate limit.
    """
    url = f"{settings.DEXSCREENER_BASE}/search?q=SOL"
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    return data.get("pairs", [])


def passes_safety_filters(c: Candidate) -> tuple[bool, Optional[str]]:
    """Returns (passes, reason_if_not)."""
    if c.liquidity_usd < settings.TRENDING_MIN_LIQ_USD:
        return False, f"liquidity ${c.liquidity_usd:.0f} < ${settings.TRENDING_MIN_LIQ_USD:.0f}"
    if c.buyers_24h < settings.TRENDING_MIN_BUYERS_24H:
        return False, f"buyers_24h {c.buyers_24h} < {settings.TRENDING_MIN_BUYERS_24H}"
    if c.age_minutes < 5:
        return False, "token too young (<5min)"
    if c.top10_pct is not None and c.top10_pct > settings.TRENDING_TOP10_MAX_PCT:
        return False, f"top10 {c.top10_pct:.0%} > {settings.TRENDING_TOP10_MAX_PCT:.0%}"
    if c.dev_pct is not None and c.dev_pct > settings.TRENDING_DEV_MAX_PCT:
        return False, f"dev {c.dev_pct:.0%} > {settings.TRENDING_DEV_MAX_PCT:.0%}"
    return True, None


def _parse_dexscreener_pair(p: dict) -> Optional[Candidate]:
    """Convert one DexScreener pair record into a Candidate, or None if unparseable."""
    try:
        # DexScreener nests these under baseToken
        base = p.get("baseToken", {})
        mint = base.get("address")
        if not mint:
            return None

        chain_id = p.get("chainId", "")
        if chain_id != "solana":
            return None

        symbol = base.get("symbol", "")
        name = base.get("name", "")
        image = (p.get("info") or {}).get("imageUrl")

        mc = Decimal(str(p.get("fdv") or p.get("marketCap") or 0))
        liq_usd = Decimal(str((p.get("liquidity") or {}).get("usd") or 0))
        vol = Decimal(str((p.get("volume") or {}).get("h24") or 0))
        txns = p.get("txns") or {}
        buyers = int((txns.get("h24") or {}).get("buys") or 0)

        # age
        pair_ts_ms = p.get("pairCreatedAt", 0)
        if pair_ts_ms:
            created = datetime.fromtimestamp(pair_ts_ms / 1000, tz=timezone.utc)
            age_min = int((datetime.now(timezone.utc) - created).total_seconds() / 60)
        else:
            age_min = 9999

        # Score: higher volume × age penalty
        if age_min <= 0:
            return None
        score = (vol / Decimal(max(age_min, 5))).quantize(Decimal("0.01"))

        return Candidate(
            mint=mint,
            symbol=symbol,
            name=name,
            image_url=image,
            market_cap_usd=mc,
            liquidity_usd=liq_usd,
            volume_24h_usd=vol,
            age_minutes=age_min,
            buyers_24h=buyers,
            holders=0,           # not in DexScreener API, fill later
            top10_pct=None,      # ditto — needs Helius or Birdeye
            dev_pct=None,
            score=score,
        )
    except Exception as e:
        log.debug("parse failed: %s", e)
        return None


async def _enrich_with_holder_stats(c: Candidate) -> Candidate:
    """Fetch top10/dev concentration from RPC and stamp it on the candidate."""
    stats = await fetch_holder_stats(c.mint)
    if stats is None:
        # Unknown concentration = treat as suspicious
        c = Candidate(
            **{**c.__dict__, "top10_pct": Decimal("1.0"), "dev_pct": Decimal("1.0")}
        )
        return c
    top10_pct, dev_pct = stats
    return Candidate(**{**c.__dict__, "top10_pct": top10_pct, "dev_pct": dev_pct})


async def generate_candidates(limit: int = 50) -> list[Candidate]:
    raw = await fetch_dexscreener_solana_tokens()
    pre: list[Candidate] = []
    for p in raw:
        c = _parse_dexscreener_pair(p)
        if c is None:
            continue
        # Run cheap (no-RPC) filters first
        ok, _reason = passes_safety_filters(c)
        if ok:
            pre.append(c)

    # Take top ~30 by score and enrich with on-chain holder stats (slow path)
    pre.sort(key=lambda c: c.score, reverse=True)
    enriched_targets = pre[: min(30, limit * 2)]
    enriched = await asyncio.gather(*(_enrich_with_holder_stats(c) for c in enriched_targets))

    # Now apply final filters (incl. concentration thresholds)
    final: list[Candidate] = []
    for c in enriched:
        ok, reason = passes_safety_filters(c)
        if ok:
            final.append(c)
        else:
            log.debug("rejected %s: %s", c.symbol, reason)
    final.sort(key=lambda c: c.score, reverse=True)
    return final[:limit]
