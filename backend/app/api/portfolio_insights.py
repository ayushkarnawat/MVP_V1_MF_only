from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.api.portfolio import _envelope, _load_inputs, _members
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.dashboard.portfolio_insights import compute_portfolio_insights
from app.services.dashboard.portfolio_insights_schemas import PortfolioInsightsResponse
from app.services.dashboard.sip import compute_active_sips
from app.services.home.context import resolve_scope
from app.services.freshness import family_freshness
from app.services.freshness_schemas import FreshnessRowOut


router = APIRouter(tags=["portfolio"])


async def _insights(db: Session, user: User, member_id: uuid.UUID | None, now_ist: datetime, include_synopsis: bool = False):
    ctx = resolve_scope(db, user, member_id)
    # Same stored-price inputs as the other Portfolio routes; the "fund" view skips the sector-weights query.
    inputs = await _load_inputs(db, ctx, now_ist.date(), lookback_days=15, view="fund")
    sip_rows = compute_active_sips(db, list(ctx.member_ids), today=now_ist.date())
    result = compute_portfolio_insights(inputs.holdings, sip_rows)
    extra = {}
    if include_synopsis:
        from app.services.dashboard.synopsis import compute_synopsis

        household_inputs = inputs
        if member_id is not None:
            household_inputs = await _load_inputs(db, resolve_scope(db, user, None), now_ist.date(), lookback_days=15, view="fund")
        extra["synopsis"] = await compute_synopsis(
            db, user_id=user.id, member_id=member_id, holdings=inputs.holdings,
            household_holdings=household_inputs.holdings, insights=result.insights, now=now_ist,
        )
    return PortfolioInsightsResponse(
        **_envelope(ctx, inputs, now_ist), members=await _members(db, user, ctx, now_ist.date()), total_value=result.total_value,
        empty=result.empty, empty_reason=result.empty_reason, insights=result.insights,
        freshness=[FreshnessRowOut.from_row(row) for row in family_freshness(db, user.id, now_ist)
                   if row.member_id in ctx.member_ids],
        **extra,
    )


@router.get("/household/aggregate/portfolio-insights", response_model=PortfolioInsightsResponse, response_model_exclude_unset=True)
async def aggregate_portfolio_insights(include: str | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _insights(db, user, None, now, "synopsis" in {part.strip() for part in (include or "").split(",")})


@router.get("/household-members/{member_id}/portfolio-insights", response_model=PortfolioInsightsResponse, response_model_exclude_unset=True)
async def member_portfolio_insights(member_id: uuid.UUID, include: str | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _insights(db, user, member_id, now, "synopsis" in {part.strip() for part in (include or "").split(",")})
