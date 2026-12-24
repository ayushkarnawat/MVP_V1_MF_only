from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.home import get_now_ist, _zero_value_duplicate_ids
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.dashboard.holdings import compute_realized_summary
from app.services.dashboard.instrument_allocation import compute_instrument_allocation
from app.services.dashboard.household_wealth import household_wealth
from app.schemas.qa_fixes import ContractBWealth
from app.services.assets.flag_gate import enabled_classes
from app.services.dashboard.portfolio_schemas import (
    MemberTotalOut,
    PortfolioAllocationResponse,
    PortfolioSummaryResponse,
    PortfolioValueSeriesResponse,
    zero_unsigned,
)
from app.services.dashboard.portfolio_summary import compute_portfolio_summary, holdings_total
from app.services.dashboard.schemas import HoldingRow
from app.services.dashboard.value_series import build_portfolio_value_series
from app.services.dashboard.xirr import calculate_dashboard_xirr
from app.services.home.context import HomeInputs, ScopeContext, load_home_inputs, resolve_scope
from app.services.home.allocation import Allocation, load_allocation


router = APIRouter(tags=["portfolio"])


def _envelope(ctx: ScopeContext, inputs: HomeInputs, now_ist: datetime) -> dict:
    return {
        "scope": ctx.scope,
        "member_id": None if ctx.member_id is None else str(ctx.member_id),
        "nav_as_of": inputs.nav_as_of,
        "partial": inputs.partial,
        "missing_funds": list(inputs.missing_funds),
        "not_counted": list(inputs.not_counted),
        "computed_at": now_ist.astimezone(timezone.utc),
    }


async def _members(db: Session, user: User, ctx: ScopeContext, on: date,
                   allocation: Allocation | None = None) -> list | None:
    if ctx.scope != 'aggregate':
        return None
    if allocation is None:
        allocation = await load_allocation(db, user.id, scope=ctx.scope,
            household_member_ids=ctx.member_ids,
            members=[(uuid.UUID(m.id), m.name) for m in ctx.members], on=on)
    hidden = _zero_value_duplicate_ids(db, user.id, allocation)
    return [member for member in ctx.members if member.id not in hidden]


async def _load_inputs(
    db: Session, ctx: ScopeContext, today: date, *, lookback_days: int,
    view: Literal["fund", "category", "sector"],
) -> HomeInputs:
    """Home's inputs for the scope. The price window follows the newest stored price of the funds still held:
    `load_home_inputs` shifts it back by the feed gap itself (HB8/HB9), once, so a dead feed still gets a full
    window and Portfolio adds no anchoring of its own (re-review M1/M2: a second shift gave a false `partial`)."""
    return await load_home_inputs(
        db, ctx, today, nav_start=today - timedelta(days=lookback_days), view=view,
    )


class WealthPortfolioAllocationResponse(PortfolioAllocationResponse):
    wealth: ContractBWealth | None = None


async def _allocation(db: Session, user: User, member_id: uuid.UUID | None, now_ist: datetime):
    ctx = resolve_scope(db, user, member_id)
    # View "fund": Portfolio uses none of the movers' per-view output, so skip the disclosure-weights query that
    # the "sector" view runs (review L5).
    inputs = await _load_inputs(db, ctx, now_ist.date(), lookback_days=15, view="fund")
    xirr_summary = calculate_dashboard_xirr(db, list(ctx.member_ids), list(inputs.holdings))
    allocation = await load_allocation(db, user.id, scope=ctx.scope,
        household_member_ids=ctx.member_ids,
        members=[(uuid.UUID(m.id), m.name) for m in ctx.members] if ctx.scope == 'aggregate' else [],
        on=now_ist.date())
    wealth = await household_wealth(db, user.id, ctx, on=now_ist.date(), inputs=inputs, allocation=allocation)
    buckets = compute_instrument_allocation(inputs.holdings, xirr_summary, wealth=wealth,
                                           allocation=allocation, enabled_assets=enabled_classes(db, user.id))
    return WealthPortfolioAllocationResponse(
        **_envelope(ctx, inputs, now_ist), members=await _members(db, user, ctx, now_ist.date(), allocation), buckets=buckets, wealth=wealth,
    )


async def _summary(db: Session, user: User, member_id: uuid.UUID | None, now_ist: datetime):
    ctx = resolve_scope(db, user, member_id)
    inputs = await _load_inputs(db, ctx, now_ist.date(), lookback_days=15, view="fund")
    xirr_summary = calculate_dashboard_xirr(db, list(ctx.member_ids), list(inputs.holdings))
    realized_summary = compute_realized_summary(db, list(ctx.member_ids))
    summary = compute_portfolio_summary(inputs.holdings, xirr_summary, realized_summary, inputs.movers)
    members = await _members(db, user, ctx, now_ist.date())
    member_totals = None
    if ctx.scope == "aggregate":
        by_member: dict[str, list[HoldingRow]] = {}
        for row in inputs.holdings:
            by_member.setdefault(row.household_member_id, []).append(row)
        member_totals = [MemberTotalOut(id=m.id, value=holdings_total(by_member.get(m.id, [])))
                         for m in members or []]
    return PortfolioSummaryResponse(
        **(_envelope(ctx, inputs, now_ist) | summary.__dict__), members=members, member_totals=member_totals,
    )


async def _value_series(
    db: Session, user: User, member_id: uuid.UUID | None, now_ist: datetime, days: int,
):
    ctx = resolve_scope(db, user, member_id)
    today = now_ist.date()
    inputs = await _load_inputs(db, ctx, today, lookback_days=days + 15, view="fund")
    series = build_portfolio_value_series(db, ctx, inputs, today=today, days=days)
    return PortfolioValueSeriesResponse(
        **_envelope(ctx, inputs, now_ist), members=await _members(db, user, ctx, now_ist.date()),
        days=series.days, start=series.start, end=series.end,
        empty=series.empty, points=[{"date": point.date, "value": zero_unsigned(point.value)} for point in series.points],
    )


@router.get("/household/aggregate/portfolio-allocation", response_model=WealthPortfolioAllocationResponse)
async def aggregate_portfolio_allocation(user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _allocation(db, user, None, now)


@router.get("/household-members/{member_id}/portfolio-allocation", response_model=WealthPortfolioAllocationResponse)
async def member_portfolio_allocation(member_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _allocation(db, user, member_id, now)


@router.get("/household/aggregate/portfolio-summary", response_model=PortfolioSummaryResponse)
async def aggregate_portfolio_summary(user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _summary(db, user, None, now)


@router.get("/household-members/{member_id}/portfolio-summary", response_model=PortfolioSummaryResponse)
async def member_portfolio_summary(member_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _summary(db, user, member_id, now)


@router.get("/household/aggregate/portfolio-value-series", response_model=PortfolioValueSeriesResponse)
async def aggregate_portfolio_value_series(days: int = Query(30, ge=2, le=366), user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _value_series(db, user, None, now, days)


@router.get("/household-members/{member_id}/portfolio-value-series", response_model=PortfolioValueSeriesResponse)
async def member_portfolio_value_series(member_id: uuid.UUID, days: int = Query(30, ge=2, le=366), user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    return await _value_series(db, user, member_id, now, days)
