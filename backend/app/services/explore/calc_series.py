"""Aligned month-end calculator inputs, without fetching or computing peers."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme
from app.services.analytics.risk_metrics import month_end_dates
from app.services.fund_page.benchmark_select import benchmark_for_scheme
from app.services.home.movers import STALE_FEED_DAYS


class SeriesPoint(BaseModel):
    date: date
    value: Decimal | None = None
    data_flags: list[Literal["stale"]] = Field(default_factory=list)


class CalcSeriesResult(BaseModel):
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    category: str
    plan: str | None = None
    first_price_date: date | None = None
    longest_period_months: int = 0
    fund: list[SeriesPoint] = Field(default_factory=list)
    benchmark: list[SeriesPoint] | None = None
    category_average: list[SeriesPoint] | None = None
    category_average_reason: Literal["not_available"] | None = "not_available"


def _aligned(rows: list[tuple[date, Decimal]], targets: list[date]) -> list[SeriesPoint]:
    result = []
    position = 0
    latest: tuple[date, Decimal] | None = None
    for target in targets:
        while position < len(rows) and rows[position][0] <= target:
            latest = rows[position]
            position += 1
        result.append(SeriesPoint(
            date=target, value=latest[1] if latest else None,
            data_flags=["stale"] if latest and (target - latest[0]).days > STALE_FEED_DAYS else [],
        ))
    return result


def calc_series(db: Session, user_id: UUID, scheme_id: UUID, *, now: datetime | None = None) -> CalcSeriesResult:
    now = now if now is not None else datetime.now(timezone.utc)
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, "Scheme not found.")
    rows = list(db.execute(select(NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id == scheme_id, NavHistory.date <= now.date(),
    ).order_by(NavHistory.date)).tuples())
    first = rows[0][0] if rows else None
    targets = month_end_dates(first, now.date()) if first else []
    longest = 0
    if first is not None and targets:
        last = targets[-1]
        longest = (last.year - first.year) * 12 + last.month - first.month - (last.day < first.day)
    choice = benchmark_for_scheme(db, scheme_id)
    benchmark = None
    if choice.index_key is not None:
        prices = []
        if targets:
            lower_bound = targets[0] - timedelta(days=31)
            query = select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value).where(
                BenchmarkIndexHistory.index_name == choice.index_key,
                BenchmarkIndexHistory.return_type == BenchmarkReturnType.TRI,
            )
            seed = db.execute(query.where(BenchmarkIndexHistory.date < lower_bound)
                              .order_by(BenchmarkIndexHistory.date.desc()).limit(1)).first()
            if seed is not None:
                prices.append((seed.date, seed.value))
            prices.extend(db.execute(query.where(
                BenchmarkIndexHistory.date >= lower_bound,
                BenchmarkIndexHistory.date <= now.date(),
            ).order_by(BenchmarkIndexHistory.date)).tuples())
        benchmark = _aligned(prices, targets)
    # There is no persisted category price series in this schema. The fund-page
    # peer series is computed on demand, which this endpoint must never trigger.
    return CalcSeriesResult(
        scheme_id=scheme_id, as_of=now.date(), computed_at=now, category=scheme.sebi_category,
        plan=scheme.plan_type.value if scheme.plan_type else None, first_price_date=first,
        longest_period_months=longest, fund=_aligned(rows, targets), benchmark=benchmark,
    )
