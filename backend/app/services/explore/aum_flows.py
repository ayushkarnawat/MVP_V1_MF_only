"""Reference-only AUM history and estimated flows, with money returned in rupees.

AMFI scheme_aaum.aaum_value (also explore_fund_metrics.aum) stores rupees lakh,
verified 8 Dec 2026. Convert explicitly here: rupees = lakh * 100000;
crore = stored lakh / 100; lakh crore = stored lakh / 10000000.
Disclosure market_value already stores rupees. Monthly net assets are derived
from the rows, guarded by their summed weights, never rescaled to 100 percent.
"""
from bisect import bisect_right
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus
from app.models.reference import (
    DisclosureBatch, NavHistory, Scheme, SchemeAaum, SchemeHolding, SchemeHoldingHistory,
)
from app.services.fund_page.schemas import Unavailable, plain

AAUM_STORED_TO_RUPEES = Decimal("100000")
MONTHLY_MIN_POINTS = 6
NAV_TOLERANCE_DAYS = 7


class AumPoint(BaseModel):
    period: date
    aum: str


class Growth1y(BaseModel):
    value: str | None
    reason: Literal["history_under_12_months"] | None


class Outflow(BaseModel):
    period: date
    flow: str
    estimate: Literal[True] = True


class FlowPoint(AumPoint):
    change: str | None
    growth_pct: str | None
    market_move: str | None
    flow: str | None
    estimate: Literal[True] = True
    flow_reason: Literal[
        "first_point", "no_price_history", "gap_over_quarter", "no_price_near_period_end",
    ] | None


class AumFlows(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    basis: Literal["amfi_quarterly", "disclosure_monthly"]
    unit: Literal["rupees"] = "rupees"
    flows_are_estimates: Literal[True] = True
    method: Literal["change_minus_market_return"] = "change_minus_market_return"
    latest: AumPoint
    growth_1y_pct: Growth1y
    highest: AumPoint
    biggest_outflow: Outflow | None
    series: list[FlowPoint]


def _month_end(day: date) -> date:
    return day.replace(day=monthrange(day.year, day.month)[1])


def _source_id(page_id: UUID, counts: dict[UUID, int]) -> UUID | None:
    if counts.get(page_id, 0):
        return page_id
    return min(counts, key=lambda sid: (-counts[sid], str(sid))) if counts else None


def _monthly(db: Session, ids: list[UUID], page_id: UUID, today: date) -> list[tuple[date, Decimal]]:
    # One aggregate per table for all variants; newest retained batch wins,
    # even if its weights later fail validation (do not resurrect history).
    history = db.execute(select(
        SchemeHoldingHistory.scheme_id, SchemeHoldingHistory.month,
        func.sum(SchemeHoldingHistory.market_value), func.sum(SchemeHoldingHistory.weight_pct),
        func.count(),
    ).where(SchemeHoldingHistory.scheme_id.in_(ids), SchemeHoldingHistory.month <= today)
        .group_by(SchemeHoldingHistory.scheme_id, SchemeHoldingHistory.month)).all()
    main = db.execute(select(
        DisclosureBatch.scheme_id, DisclosureBatch.as_of_date,
        func.sum(SchemeHolding.market_value), func.sum(SchemeHolding.pct_to_nav), func.count(),
    ).join(SchemeHolding, SchemeHolding.batch_id == DisclosureBatch.id).where(
        DisclosureBatch.scheme_id.in_(ids), DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.as_of_date <= today,
    ).group_by(DisclosureBatch.scheme_id, DisclosureBatch.id, DisclosureBatch.as_of_date)
        .order_by(DisclosureBatch.as_of_date)).all()
    months: dict[tuple[UUID, date], tuple[Decimal, Decimal, int]] = {}
    for sid, day, total, weights, count in [*history, *main]:
        end = _month_end(day)
        if end <= today:
            months[(sid, end)] = (total, weights, count)
    counts: dict[UUID, int] = {}
    for (sid, _), (_, _, count) in months.items():
        counts[sid] = counts.get(sid, 0) + count
    source = _source_id(page_id, counts)
    return sorted((day, total) for (sid, day), (total, weights, _) in months.items()
                  if sid == source and Decimal("95") <= weights <= Decimal("105") and total > 0)[-36:]


def _quarterly(db: Session, ids: list[UUID], page_id: UUID, today: date) -> list[tuple[date, Decimal]]:
    rows = db.execute(select(SchemeAaum.scheme_id, SchemeAaum.reference_period, SchemeAaum.aaum_value)
                      .where(SchemeAaum.scheme_id.in_(ids), SchemeAaum.reference_period <= today,
                             SchemeAaum.aaum_value > 0).order_by(SchemeAaum.reference_period)).all()
    counts: dict[UUID, int] = {}
    for sid, _, _ in rows:
        counts[sid] = counts.get(sid, 0) + 1
    source = _source_id(page_id, counts)
    return [(day, value * AAUM_STORED_TO_RUPEES) for sid, day, value in rows if sid == source][-12:]


def _prices(db: Session, page: Scheme, family: list[Scheme], points: list[tuple[date, Decimal]]) -> list[tuple[date, Decimal]]:
    ids = [page.id] if page.option_kind == "growth" else [
        s.id for s in family if s.option_kind == "growth" and s.plan_type == page.plan_type
    ]
    # One range read supplies every period-end lookup; IDCW prices are never used.
    rows = db.execute(select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id.in_(ids),
        NavHistory.date >= points[0][0] - timedelta(days=NAV_TOLERANCE_DAYS),
        NavHistory.date <= points[-1][0],
    ).order_by(NavHistory.date)).all()
    source = min((sid for sid, _, _ in rows), key=str, default=None)
    return [(day, value) for sid, day, value in rows if sid == source]


def aum_flows(db: Session, scheme_id: UUID, *, now: datetime | None = None) -> AumFlows | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    page = db.get(Scheme, scheme_id)
    if page is None:
        raise HTTPException(404, "Scheme not found.")
    family = list(db.scalars(select(Scheme).where(
        Scheme.family_key == page.family_key, Scheme.is_active.is_(True),
    ))) if page.family_key is not None else [page]
    ids = sorted({page.id, *(s.id for s in family)}, key=str)
    monthly = _monthly(db, ids, page.id, now.date())
    quarterly = _quarterly(db, ids, page.id, now.date())
    basis: Literal["amfi_quarterly", "disclosure_monthly"]
    if len(monthly) >= MONTHLY_MIN_POINTS or (monthly and not quarterly):
        points, basis = monthly, "disclosure_monthly"
    elif quarterly:
        points, basis = quarterly, "amfi_quarterly"
    else:
        return Unavailable(reason="no_aum")

    prices = _prices(db, page, family, points)
    price_dates = [day for day, _ in prices]

    def nav(day: date) -> Decimal | None:
        idx = bisect_right(price_dates, day) - 1
        if idx < 0:
            return None
        price_day, value = prices[idx]
        return value if (day - price_day).days <= NAV_TOLERANCE_DAYS and value > 0 else None

    series: list[FlowPoint] = []
    outflows: list[tuple[Decimal, date]] = []
    for i, (day, amount) in enumerate(points):
        change = growth = market = flow = None
        reason = None
        if i == 0:
            reason = "first_point"
        else:
            previous_day, previous = points[i - 1]
            change = amount - previous
            growth = change / previous * 100 if previous else None
            if (day - previous_day).days > 93:
                reason = "gap_over_quarter"
            elif not prices:
                reason = "no_price_history"
            else:
                before, after = nav(previous_day), nav(day)
                if before is None or after is None:
                    reason = "no_price_near_period_end"
                else:
                    market = previous * (after / before - 1)
                    flow = change - market
                    if flow < 0:
                        outflows.append((flow, day))
        series.append(FlowPoint(
            period=day, aum=plain(amount, 2), change=plain(change, 2) if change is not None else None,
            growth_pct=plain(growth, 4) if growth is not None else None,
            market_move=plain(market, 2) if market is not None else None,
            flow=plain(flow, 2) if flow is not None else None, flow_reason=reason,
        ))
    latest_day, latest_aum = points[-1]
    year_ago = latest_day.replace(year=latest_day.year - 1, day=min(
        latest_day.day, monthrange(latest_day.year - 1, latest_day.month)[1]))
    # month-end periods match by month, so 29 Feb pairs with 28 Feb (FIX-BE B4).
    if latest_day.day == monthrange(latest_day.year, latest_day.month)[1]:
        year_ago = year_ago.replace(day=monthrange(year_ago.year, year_ago.month)[1])
    base = dict(points).get(year_ago)
    highest_day, highest_aum = max(points, key=lambda p: p[1])
    worst = min(outflows) if outflows else None
    return AumFlows(
        scheme_id=scheme_id, as_of=now.date(), computed_at=now, basis=basis,
        latest=AumPoint(period=latest_day, aum=plain(latest_aum, 2)),
        growth_1y_pct=Growth1y(value=plain((latest_aum / base - 1) * 100, 4) if base else None,
                             reason=None if base else "history_under_12_months"),
        highest=AumPoint(period=highest_day, aum=plain(highest_aum, 2)),
        biggest_outflow=Outflow(period=worst[1], flow=plain(worst[0], 2)) if worst else None,
        series=series,
    )
