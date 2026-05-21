"""Shared utilities — week math, price fetching."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

import httpx

from config import settings


def current_week_start(today: date | None = None) -> date:
    """
    Returns the Monday of the current UTC week (or whatever day is configured).
    """
    if today is None:
        today = datetime.now(timezone.utc).date()
    day_map = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
               "friday": 4, "saturday": 5, "sunday": 6}
    target = day_map[settings.WEEK_START_UTC_DAY.lower()]
    offset = (today.weekday() - target) % 7
    return today - timedelta(days=offset)


async def fetch_token_price_usd(mint: str) -> Optional[Decimal]:
    """Fetch current spot price via DexScreener. Returns None on failure."""
    url = f"{settings.DEXSCREENER_BASE}/tokens/{mint}"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
        pairs = data.get("pairs") or []
        if not pairs:
            return None
        # Pick the highest-liq pair
        pairs.sort(key=lambda p: (p.get("liquidity") or {}).get("usd") or 0, reverse=True)
        price = pairs[0].get("priceUsd")
        return Decimal(str(price)) if price else None
    except Exception:
        return None
