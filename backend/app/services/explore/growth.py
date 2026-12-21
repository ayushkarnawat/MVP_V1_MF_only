"""DB-only growth of a fixed principal against the Explore category benchmark."""
from datetime import date, datetime, timezone
from decimal import Decimal
from itertools import dropwhile
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme
from app.services.analytics.risk_metrics import years_ago
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.benchmarks import benchmark_for
from app.services.explore.rolling_stats import BenchmarkReady, BenchmarkUnavailable
from app.services.fund_page.benchmark_select import BENCHMARK_LABELS
from app.services.fund_page.performance import MAX_POINTS, _align_on_or_before, _thin, _weekly, months_back
from app.services.fund_page.schemas import plain
from app.services.home.movers import STALE_FEED_DAYS
from app.services.fund_page.summary import _latest_cached_on_or_before

GrowthPeriod = Literal["1M", "3M", "6M", "1Y", "3Y", "5Y", "10Y", "max"]

class PerfUnavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["no_prices", "price_data_invalid"]

class GrowthPoint(BaseModel):
    date: date
    fund: str
    benchmark: str | None

class GrowthReady(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    period: GrowthPeriod
    start_date: date
    end_date: date
    clamped: bool
    principal: str = "10000"
    points: list[GrowthPoint]
    benchmark: BenchmarkReady | BenchmarkUnavailable
    category_average: None = None
    category_average_reason: Literal["not_available"] = "not_available"


def _target(end: date, period: str) -> date:
    return months_back(end, int(period[:-1])) if period.endswith("M") else years_ago(end, int(period[:-1]))


def _prices(db: Session, scheme_id: UUID, today: date):
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, "Scheme not found.")
    latest = _latest_cached_on_or_before(db, scheme_id, today)
    if latest is None:
        return scheme, []
    rows = list(db.execute(select(NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id == scheme_id, NavHistory.date <= latest.date,
    ).order_by(NavHistory.date)).tuples())
    return scheme, list(dropwhile(lambda row: row[1] <= 0, rows))


def _benchmark_rows(db: Session, scheme: Scheme, end: date):
    choice = benchmark_for(canonical_category(scheme.sebi_category))
    if choice is None:
        return None, []
    rows = list(db.execute(select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value).where(
        BenchmarkIndexHistory.index_name == choice.index_name,
        BenchmarkIndexHistory.return_type == BenchmarkReturnType.TRI,
        BenchmarkIndexHistory.date <= end,
    ).order_by(BenchmarkIndexHistory.date)).tuples())
    return choice.index_name, rows


def growth(db: Session, scheme_id: UUID, period: GrowthPeriod = "1Y", *, now: datetime | None = None) -> GrowthReady | PerfUnavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    scheme, rows = _prices(db, scheme_id, now.date())
    if not rows:
        reason = "no_prices" if _latest_cached_on_or_before(db, scheme_id, now.date()) is None else "price_data_invalid"
        return PerfUnavailable(reason=reason)
    end = rows[-1][0]
    target = rows[0][0] if period == "max" else _target(end, period)
    clamped = rows[0][0] > target
    base = next((row for row in reversed(rows) if row[0] <= target), rows[0])
    window = [row for row in rows if row[0] >= base[0]]
    if any(nav <= 0 for _, nav in window):
        return PerfUnavailable(reason="price_data_invalid")
    sampled = _thin(window if period in ("1M", "3M", "6M", "1Y") else _weekly(window), MAX_POINTS)
    key, levels = _benchmark_rows(db, scheme, end)
    benchmark = BenchmarkUnavailable(reason="no_category_benchmark" if key is None else "benchmark_history_short")
    aligned = _align_on_or_before(levels, [day for day, _ in sampled])
    if aligned is not None and levels and (
            (end - levels[-1][0]).days > STALE_FEED_DAYS or (sampled[0][0] - aligned[0][0]).days > STALE_FEED_DAYS):
        # Same stale-feed rule as rolling_stats: a lagging TRI feed must not read as a live comparison.
        benchmark = BenchmarkUnavailable(reason="benchmark_stale")
        aligned = None
    elif aligned is not None and all(value > 0 for _, value in aligned):
        benchmark = BenchmarkReady(key=key, label=BENCHMARK_LABELS.get(key, key))
    else:
        aligned = None
    return GrowthReady(scheme_id=scheme_id, as_of=now.date(), computed_at=now, period=period,
                       start_date=base[0], end_date=end, clamped=clamped, benchmark=benchmark,
                       points=[GrowthPoint(date=day, fund=plain(Decimal(10000)*nav/base[1], 2),
                           benchmark=plain(Decimal(10000)*aligned[i][1]/aligned[0][1], 2) if aligned else None)
                           for i, (day, nav) in enumerate(sampled)])
