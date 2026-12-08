"""Explore period returns and same-plan peer means, computed without writes."""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.services.explore.growth import PerfUnavailable, _benchmark_rows, _prices, _target
from app.services.explore.peer_pool import pool_for, resolve_subject
from app.services.explore.peer_rule import peer_flag
from app.services.explore.rolling_stats import BenchmarkReady, BenchmarkUnavailable
from app.services.fund_page.benchmark_select import BENCHMARK_LABELS
from app.services.fund_page.returns import _return_pct
from app.services.fund_page.schemas import plain
from app.services.home.movers import STALE_FEED_DAYS
from app.services.fund_page.summary import _latest_cached_on_or_before

ReturnsKey = Literal["1M", "6M", "1Y", "3Y", "5Y", "10Y", "since_launch"]
KEYS: tuple[ReturnsKey, ...] = ("1M", "6M", "1Y", "3Y", "5Y", "10Y", "since_launch")

class ReturnsPeriod(BaseModel):
    key: ReturnsKey
    annualised: bool
    start_date: date | None
    fund_pct: str | None
    benchmark_pct: str | None
    category_pct: str | None
    difference_pts: str | None

class ReturnsTable(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    plan: Literal["direct", "regular"] | None
    end_date: date
    periods: list[ReturnsPeriod]
    benchmark: BenchmarkReady | BenchmarkUnavailable
    category_pool_size: int | None
    category_as_of: date | None
    category_reason: Literal["metrics_not_ready", "pool_under_minimum"] | None


def _raw(start, end, annualised: bool) -> Decimal:
    ratio = end[1] / start[1]
    days = (end[0] - start[0]).days
    return (ratio ** (Decimal(365) / Decimal(days)) - 1) * 100 if annualised and days > 0 else (ratio - 1) * 100


def returns_table(db: Session, scheme_id: UUID, *, now: datetime | None = None) -> ReturnsTable | PerfUnavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    scheme, rows = _prices(db, scheme_id, now.date())
    if not rows:
        reason = "no_prices" if _latest_cached_on_or_before(db, scheme_id, now.date()) is None else "price_data_invalid"
        return PerfUnavailable(reason=reason)
    if any(nav <= 0 for _, nav in rows):
        return PerfUnavailable(reason="price_data_invalid")
    first, end = rows[0], rows[-1]
    key, levels = _benchmark_rows(db, scheme, end[0])
    benchmark = BenchmarkUnavailable(reason="no_category_benchmark" if key is None else "benchmark_history_short")
    subject = resolve_subject(db, scheme_id)
    pool = pool_for(db, subject.basis) if subject else []
    category_reason = "metrics_not_ready" if subject is None else ("pool_under_minimum" if peer_flag(len(pool), db=db, on=now.date()) == "not_ranked" else None)
    dates = [row.source_nav_date for row in pool if row.source_nav_date is not None]
    periods = []
    for period in KEYS:
        target = first[0] if period == "since_launch" else _target(end[0], period)
        annualised = period in ("3Y", "5Y", "10Y") or (period == "since_launch" and (end[0]-first[0]).days > 365)
        base = next((row for row in reversed(rows) if row[0] <= target), None)
        fund_pct = bench_pct = difference = None
        if base is not None:
            fund_pct = _return_pct(base, end, annualised=annualised)
            b_start = next((row for row in reversed(levels) if row[0] <= target), None)
            b_end = levels[-1] if levels else None
            if b_start and b_end and b_end[0] > target and b_start[1] > 0 and b_end[1] > 0:
                if (end[0] - b_end[0]).days > STALE_FEED_DAYS or (target - b_start[0]).days > STALE_FEED_DAYS:
                    # Same B3 stale-feed rule as rolling_stats; checked once history is otherwise sufficient.
                    benchmark = BenchmarkUnavailable(reason="benchmark_stale")
                else:
                    bench_pct = _return_pct(b_start, b_end, annualised=annualised)
                    difference = plain(_raw(base, end, annualised)-_raw(b_start, b_end, annualised), 4)
                    benchmark = BenchmarkReady(key=key, label=BENCHMARK_LABELS.get(key, key))
        category_pct = None
        if category_reason is None and period not in ("10Y", "since_launch"):
            values = [getattr(row, f"ret_{period.lower()}") for row in pool]
            values = [value for value in values if value is not None]
            if values:
                category_pct = plain(sum(values, Decimal(0))/Decimal(len(values)), 4)
        periods.append(ReturnsPeriod(key=period, annualised=annualised, start_date=base[0] if base else None,
                                     fund_pct=fund_pct, benchmark_pct=bench_pct, difference_pts=difference, category_pct=category_pct))
    return ReturnsTable(scheme_id=scheme_id, as_of=now.date(), computed_at=now,
                        plan=scheme.plan_type.value if scheme.plan_type else None, end_date=end[0], periods=periods,
                        benchmark=benchmark, category_pool_size=len(pool) if subject else None,
                        category_as_of=max(dates) if dates else None, category_reason=category_reason)
