"""Public leaderboard — top earners this week."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import CreditWeekly, User
from db.session import get_session_dep
from services.util import current_week_start

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


class LeaderEntry(BaseModel):
    rank: int
    wallet_short: str
    tier: str
    realized_pnl_usd: float
    credit_total_usd: float
    return_pct: float


@router.get("", response_model=list[LeaderEntry])
async def top_traders(
    limit: int = 50,
    session: AsyncSession = Depends(get_session_dep),
) -> list[LeaderEntry]:
    week = current_week_start()
    stmt = (
        select(CreditWeekly, User)
        .join(User, CreditWeekly.user_id == User.id)
        .where(CreditWeekly.week_start == week)
        .order_by(CreditWeekly.realized_pnl.desc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()

    out: list[LeaderEntry] = []
    for rank, (cw, u) in enumerate(rows, start=1):
        ret_pct = float(cw.realized_pnl / cw.credit_total) if cw.credit_total > 0 else 0.0
        out.append(LeaderEntry(
            rank=rank,
            wallet_short=u.wallet[:4] + "…" + u.wallet[-4:],
            tier=cw.tier_at_week_start,
            realized_pnl_usd=float(cw.realized_pnl),
            credit_total_usd=float(cw.credit_total),
            return_pct=ret_pct,
        ))
    return out
