"""
Push the 9 featured pairs into the backend's trending_tokens table as
APPROVED, so the platform's trade flow actually works for them.

Resolves each DexScreener pair address → token mint + metadata, then upserts
into trending_tokens with status='approved'.

Run on the server:
    cd /opt/hypecast && .venv/bin/python -m scripts.seed_featured
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from decimal import Decimal

import httpx

from db.models import TrendingStatusEnum, TrendingToken
from db.session import get_session

log = logging.getLogger(__name__)

FEATURED_PAIRS = [
    "4w2cysotx6czaugmmwg13hdpy4qemg2czekyeqyk9ama",
    "gc1utsxrrlauwby3uwsemjuxhjmjhhv1sxj9a1jhvyxp",
    "hngjllzkwx2mnwhwdkfycmowz8fth2bxxdpj1vbvkjnb",
    "bwfzkx1pmpvwxammwtrizvowzzzgifeyuyw6ee51shly",
    "3kfcgj5r3zshw8htdbzjsrrksrymkvsmfhc4vo4iddxd",
    "hvimk99ygssdnwz9esqumdthrfz4dade7j6phmfms6at",
    "afayrfh7huynkv5mbvbnrhwx29m9jzul3ysgtqz69auv",
    "5tyfvifwqrkv9bjsthgitbdqeyc1bgugrudnsaduxqjp",
    "5wnu5qhdprgrl37ffcd6tmmqzugqgxwafgz477rshthy",
]


async def fetch_pair_data() -> list[dict]:
    """One request to DexScreener for all 9 pairs."""
    addrs = ",".join(FEATURED_PAIRS)
    url = f"https://api.dexscreener.com/latest/dex/pairs/solana/{addrs}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    return data.get("pairs") or []


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    pairs = await fetch_pair_data()
    log.info("Fetched %d pairs from DexScreener", len(pairs))

    upserted = 0
    async with get_session() as session:
        for p in pairs:
            mint = (p.get("baseToken") or {}).get("address")
            if not mint:
                log.warning("No baseToken.address for pair %s, skipping", p.get("pairAddress"))
                continue

            symbol = (p.get("baseToken") or {}).get("symbol", "?")
            name = (p.get("baseToken") or {}).get("name", "")
            image_url = (p.get("info") or {}).get("imageUrl")
            mc = p.get("fdv") or p.get("marketCap") or 0
            liq = ((p.get("liquidity") or {}).get("usd")) or 0
            volume_24h = ((p.get("volume") or {}).get("h24")) or 0

            row = TrendingToken(
                mint=mint,
                symbol=symbol,
                name=name,
                image_url=image_url,
                market_cap_usd=Decimal(str(mc)) if mc else None,
                liquidity_usd=Decimal(str(liq)) if liq else None,
                kol_buy_count=0,
                top10_pct=None,
                dev_pct=None,
                added_at=datetime.now(timezone.utc),
                approved_by="seed_featured",
                approved_at=datetime.now(timezone.utc),
                removed_at=None,
                status=TrendingStatusEnum.APPROVED.value,
                score=Decimal(str(volume_24h or 0)),
            )
            await session.merge(row)
            upserted += 1
            log.info("Approved %s (%s) — mc=$%s liq=$%s", symbol, mint[:8], mc, liq)

    log.info("Done — %d featured pairs seeded as APPROVED in trending_tokens", upserted)


if __name__ == "__main__":
    asyncio.run(main())
