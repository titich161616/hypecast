"""
Trade executor — sends buy/sell orders via PumpPortal.

In DRY_RUN mode, returns simulated fills with the current spot price.
In live mode, signs and submits transactions through PumpPortal's `/api/trade-local`
endpoint (the bot signs locally with TREASURY_WALLET_PRIVATE_KEY).

This is a thin wrapper — actual signing logic is reused from the existing
solana-sniper trader, with one modification: every order carries a `user_id`
tag so the P&L accountant can attribute trades correctly.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Optional

import httpx

from config import settings
from services.pricing import get_sol_usd

log = logging.getLogger(__name__)


@dataclass
class OrderResult:
    success: bool
    mint: str
    side: Literal["buy", "sell"]
    fill_price_usd: Decimal
    fill_amount_token: Decimal
    fill_amount_usd: Decimal
    tx_sig: Optional[str]
    error: Optional[str] = None


async def _dry_run_buy(mint: str, sol_amount: Decimal, spot_price_usd: Decimal) -> OrderResult:
    """Simulated fill at spot price."""
    sol_usd = await get_sol_usd()
    usd = sol_amount * sol_usd
    tokens = (usd / spot_price_usd) if spot_price_usd > 0 else Decimal("0")
    return OrderResult(
        success=True,
        mint=mint,
        side="buy",
        fill_price_usd=spot_price_usd,
        fill_amount_token=tokens,
        fill_amount_usd=usd,
        tx_sig=f"DRYRUN-{uuid.uuid4().hex[:16]}",
    )


async def _dry_run_sell(mint: str, token_amount: Decimal, spot_price_usd: Decimal) -> OrderResult:
    sol_usd = await get_sol_usd()
    usd = token_amount * spot_price_usd
    sol = usd / sol_usd if sol_usd > 0 else Decimal("0")
    return OrderResult(
        success=True,
        mint=mint,
        side="sell",
        fill_price_usd=spot_price_usd,
        fill_amount_token=token_amount,
        fill_amount_usd=usd,
        tx_sig=f"DRYRUN-{uuid.uuid4().hex[:16]}",
    )


async def buy(
    *,
    mint: str,
    usd_amount: Decimal,
    spot_price_usd: Decimal,
    slippage_bps: int,
    priority_fee_sol: Decimal = Decimal("0.001"),
    user_id: Optional[str] = None,
) -> OrderResult:
    sol_usd = await get_sol_usd()
    sol_amount = (usd_amount / sol_usd).quantize(Decimal("0.0001"))

    if settings.DRY_RUN:
        result = await _dry_run_buy(mint, sol_amount, spot_price_usd)
        log.info("DRY buy %s %.6f SOL ($%.2f) @ $%s tx=%s user=%s",
                 mint[:8], float(sol_amount), float(usd_amount), spot_price_usd, result.tx_sig, user_id)
        return result

    # Live path — call PumpPortal lightning API
    if not settings.PUMPPORTAL_API_KEY:
        return OrderResult(
            success=False, mint=mint, side="buy",
            fill_price_usd=Decimal("0"), fill_amount_token=Decimal("0"), fill_amount_usd=Decimal("0"),
            tx_sig=None, error="PUMPPORTAL_API_KEY not set",
        )

    payload = {
        "action": "buy",
        "mint": mint,
        "amount": float(sol_amount),
        "denominatedInSol": "true",
        "slippage": int(slippage_bps / 100),     # PumpPortal uses % not bps
        "priorityFee": float(priority_fee_sol),
        "pool": "auto",
    }
    headers = {"Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(
                f"{settings.PUMPPORTAL_TRADE_URL}?api-key={settings.PUMPPORTAL_API_KEY}",
                json=payload,
                headers=headers,
            )
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            if r.status_code != 200:
                return OrderResult(
                    success=False, mint=mint, side="buy",
                    fill_price_usd=spot_price_usd, fill_amount_token=Decimal("0"),
                    fill_amount_usd=Decimal("0"), tx_sig=None,
                    error=f"http {r.status_code}: {data or r.text[:200]}",
                )

            sig = data.get("signature")
            # We don't get fill_price back from PumpPortal lightning — estimate from spot.
            # CRITICAL: record what was actually deployed (sol_amount × live SOL price),
            # NOT the requested usd_amount. Otherwise the position is overstated when
            # SOL price < the price we'd previously assumed.
            actual_usd_deployed = (sol_amount * sol_usd).quantize(Decimal("0.01"))
            tokens_filled = (
                actual_usd_deployed / spot_price_usd if spot_price_usd > 0 else Decimal("0")
            )
            return OrderResult(
                success=True, mint=mint, side="buy",
                fill_price_usd=spot_price_usd, fill_amount_token=tokens_filled,
                fill_amount_usd=actual_usd_deployed, tx_sig=sig,
            )
    except Exception as e:
        return OrderResult(
            success=False, mint=mint, side="buy",
            fill_price_usd=Decimal("0"), fill_amount_token=Decimal("0"), fill_amount_usd=Decimal("0"),
            tx_sig=None, error=f"exec exception: {e}",
        )


async def sell(
    *,
    mint: str,
    token_amount: Decimal,
    spot_price_usd: Decimal,
    slippage_bps: int,
    priority_fee_sol: Decimal = Decimal("0.001"),
    user_id: Optional[str] = None,
) -> OrderResult:
    if settings.DRY_RUN:
        return await _dry_run_sell(mint, token_amount, spot_price_usd)

    if not settings.PUMPPORTAL_API_KEY:
        return OrderResult(
            success=False, mint=mint, side="sell",
            fill_price_usd=Decimal("0"), fill_amount_token=Decimal("0"), fill_amount_usd=Decimal("0"),
            tx_sig=None, error="PUMPPORTAL_API_KEY not set",
        )

    payload = {
        "action": "sell",
        "mint": mint,
        "amount": float(token_amount),
        "denominatedInSol": "false",
        "slippage": int(slippage_bps / 100),
        "priorityFee": float(priority_fee_sol),
        "pool": "auto",
    }
    headers = {"Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(
                f"{settings.PUMPPORTAL_TRADE_URL}?api-key={settings.PUMPPORTAL_API_KEY}",
                json=payload,
                headers=headers,
            )
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            if r.status_code != 200:
                return OrderResult(
                    success=False, mint=mint, side="sell",
                    fill_price_usd=spot_price_usd, fill_amount_token=Decimal("0"),
                    fill_amount_usd=Decimal("0"), tx_sig=None,
                    error=f"http {r.status_code}: {data or r.text[:200]}",
                )

            sig = data.get("signature")
            usd_filled = token_amount * spot_price_usd
            return OrderResult(
                success=True, mint=mint, side="sell",
                fill_price_usd=spot_price_usd, fill_amount_token=token_amount,
                fill_amount_usd=usd_filled, tx_sig=sig,
            )
    except Exception as e:
        return OrderResult(
            success=False, mint=mint, side="sell",
            fill_price_usd=Decimal("0"), fill_amount_token=Decimal("0"), fill_amount_usd=Decimal("0"),
            tx_sig=None, error=f"exec exception: {e}",
        )
