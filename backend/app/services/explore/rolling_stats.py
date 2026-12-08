"""Rolling return statistics and independent price facts from cached reference data."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import statistics
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme
from app.services.analytics.risk_metrics import month_end_dates, years_ago
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.benchmarks import benchmark_for
from app.services.explore.calc_series import SeriesPoint, _aligned
from app.services.fund_page.benchmark_select import BENCHMARK_LABELS
from app.services.fund_page.returns import _return_pct
from app.services.fund_page.schemas import plain
from app.services.fund_page.summary import _latest_cached_on_or_before
from app.services.home.movers import STALE_FEED_DAYS
from app.services.metrics import hit_rate, rolling_returns

ROLLING_WINDOWS = (12, 36, 60, 84, 120)
MIN_ROLLING_WINDOWS = 12


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["no_prices", "prices_stale", "price_data_invalid", "no_prices_in_52_weeks"]


class HistoryShort(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["history_too_short"] = "history_too_short"
    months_needed: int
    months_held: int


class TenYearShort(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["history_under_10_years"] = "history_under_10_years"
    first_price_date: date


BenchmarkReason = Literal["no_category_benchmark", "benchmark_history_short", "benchmark_stale"]


class BenchmarkUnavailable(BaseModel):
    key: None = None
    label: None = None
    status: Literal["unavailable"] = "unavailable"
    reason: BenchmarkReason


class BenchmarkReady(BaseModel):
    key: str
    label: str
    status: Literal["ready"] = "ready"


class RollingReady(BaseModel):
    status: Literal["ready"] = "ready"
    window_months: int
    windows_counted: int
    first_window_end: date
    last_window_end: date
    average: str
    best: str
    worst: str
    median: str
    share_positive: str
    share_beating_benchmark: str | None
    benchmark: BenchmarkReady | BenchmarkUnavailable
    category_median: None = None
    category_median_reason: Literal["not_available"] = "not_available"


class TenYearReady(BaseModel):
    status: Literal["ready"] = "ready"
    start_date: date
    end_date: date
    fund_pct: str
    benchmark_pct: str | None
    difference_pts: str | None
    benchmark_reason: BenchmarkReason | None


class NavRangeReady(BaseModel):
    status: Literal["ready"] = "ready"
    nav: str
    nav_date: date
    low_52_week: str
    low_date: date
    high_52_week: str
    high_date: date
    pct_below_high: str


class RollingStats(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    rolling: RollingReady | HistoryShort | Unavailable
    ten_year: TenYearReady | TenYearShort | Unavailable
    nav_range: NavRangeReady | Unavailable


def _usable(point: SeriesPoint) -> bool:
    return point.value is not None and "stale" not in point.data_flags


def _suffix(points: list[SeriesPoint]) -> list[tuple[date, Decimal]]:
    start = len(points)
    while start and _usable(points[start - 1]):
        start -= 1
    return [(point.date, point.value) for point in points[start:] if point.value is not None]


def _benchmark_prices(db: Session, key: str, targets: list[date], today: date) -> list[tuple[date, Decimal]]:
    if not targets:
        return []
    lower = targets[0] - timedelta(days=31)
    query = select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value).where(
        BenchmarkIndexHistory.index_name == key,
        BenchmarkIndexHistory.return_type == BenchmarkReturnType.TRI,
    )
    seed = db.execute(query.where(BenchmarkIndexHistory.date < lower)
                      .order_by(BenchmarkIndexHistory.date.desc()).limit(1)).first()
    prices = [(seed.date, seed.value)] if seed is not None else []
    prices.extend(db.execute(query.where(BenchmarkIndexHistory.date >= lower,
                                        BenchmarkIndexHistory.date <= today)
                             .order_by(BenchmarkIndexHistory.date)).tuples())
    return prices


def _rolling(db: Session, rows: list[tuple[date, Decimal]], today: date, window: int,
             key: str | None) -> RollingReady | HistoryShort | Unavailable:
    targets = month_end_dates(rows[0][0], today)
    points = _aligned(rows, targets)
    if points and not _usable(points[-1]):
        return Unavailable(reason="prices_stale")
    prices = _suffix(points)
    if len(prices) < window + MIN_ROLLING_WINDOWS:
        return HistoryShort(months_needed=window + MIN_ROLLING_WINDOWS, months_held=len(prices))
    windows = rolling_returns(prices, window)
    if not windows:
        return Unavailable(reason="price_data_invalid")
    if len(windows) < MIN_ROLLING_WINDOWS:
        return HistoryShort(months_needed=window + MIN_ROLLING_WINDOWS, months_held=len(prices))

    benchmark: BenchmarkReady | BenchmarkUnavailable = BenchmarkUnavailable(reason="no_category_benchmark")
    share = None
    if key is not None:
        bench_points = _aligned(_benchmark_prices(db, key, targets, today), targets)
        benchmark = BenchmarkUnavailable(reason="benchmark_history_short")
        if bench_points and bench_points[-1].value is not None and not _usable(bench_points[-1]):
            benchmark = BenchmarkUnavailable(reason="benchmark_stale")
        else:
            bench_prices = _suffix(bench_points)
            bench_windows = rolling_returns(bench_prices, window)
            by_end = {bench_prices[window + i][0]: value for i, value in enumerate(bench_windows)}
            pairs = [(value, by_end[prices[window + i][0]]) for i, value in enumerate(windows)
                     if prices[window + i][0] in by_end]
            if len(pairs) >= MIN_ROLLING_WINDOWS:
                rate = hit_rate([f for f, _ in pairs], [b for _, b in pairs],
                                [Decimal(1) / Decimal(len(pairs))] * len(pairs))
                if rate is not None:
                    share = plain(rate * Decimal(100), 2)
                    benchmark = BenchmarkReady(key=key, label=BENCHMARK_LABELS.get(key, key))
    count = len(windows)
    # an even count takes the average of the two middle windows (owner decision 8 Dec evening, item 8).
    median = statistics.median(windows)
    return RollingReady(
        window_months=window, windows_counted=count, first_window_end=prices[window][0],
        last_window_end=prices[window + count - 1][0],
        average=plain(sum(windows, Decimal(0)) / Decimal(count) * Decimal(100), 4),
        best=plain(max(windows) * Decimal(100), 4), worst=plain(min(windows) * Decimal(100), 4),
        median=plain(median * Decimal(100), 4),
        share_positive=plain(Decimal(sum(value > 0 for value in windows)) / Decimal(count) * Decimal(100), 2),
        share_beating_benchmark=share, benchmark=benchmark,
    )


def _ten_year(db: Session, scheme_id: UUID, first: date, today: date,
              key: str | None) -> TenYearReady | TenYearShort | Unavailable:
    return vs_benchmark(db, scheme_id, first, today, key, years=10)


def vs_benchmark(db: Session, scheme_id: UUID, first: date, today: date,
                 key: str | None, years: int) -> TenYearReady | TenYearShort | Unavailable:
    latest = _latest_cached_on_or_before(db, scheme_id, today)
    assert latest is not None
    start = years_ago(latest.date, years)
    if first > start:
        return TenYearShort(first_price_date=first)
    base = _latest_cached_on_or_before(db, scheme_id, start)
    if base is None or base.nav <= 0 or latest.nav <= 0:
        return Unavailable(reason="price_data_invalid")
    fund_pct = _return_pct((base.date, base.nav), (latest.date, latest.nav), annualised=True)
    assert fund_pct is not None
    bench_pct = difference = None
    reason: BenchmarkReason | None = "no_category_benchmark"
    if key is not None:
        query = select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value).where(
            BenchmarkIndexHistory.index_name == key,
            BenchmarkIndexHistory.return_type == BenchmarkReturnType.TRI,
        ).order_by(BenchmarkIndexHistory.date.desc()).limit(1)
        b_start = db.execute(query.where(BenchmarkIndexHistory.date <= start)).first()
        b_end = db.execute(query.where(BenchmarkIndexHistory.date <= latest.date)).first()
        reason = "benchmark_history_short"
        if (b_start is not None and b_end is not None and b_end.date > start
                and b_start.value > 0 and b_end.value > 0):
            if ((latest.date - b_end.date).days > STALE_FEED_DAYS
                    or (start - b_start.date).days > STALE_FEED_DAYS):
                return TenYearReady(start_date=base.date, end_date=latest.date, fund_pct=fund_pct,
                                    benchmark_pct=None, difference_pts=None, benchmark_reason="benchmark_stale")
            bench_pct = _return_pct((b_start.date, b_start.value), (b_end.date, b_end.value), annualised=True)
            # Subtract before rounding; each series uses its actual stored dates.
            fund_raw = ((latest.nav / base.nav) ** (Decimal(365) / Decimal((latest.date - base.date).days)) - 1) * 100
            bench_days = (b_end.date - b_start.date).days
            bench_raw = ((b_end.value / b_start.value) ** (Decimal(365) / Decimal(bench_days)) - 1) * 100 if bench_days else Decimal(0)
            difference = plain(fund_raw - bench_raw, 4)
            reason = None
    return TenYearReady(start_date=base.date, end_date=latest.date, fund_pct=fund_pct,
                        benchmark_pct=bench_pct, difference_pts=difference, benchmark_reason=reason)


def _nav_range(rows: list[tuple[date, Decimal]], today: date) -> NavRangeReady | Unavailable:
    recent = [(day, nav) for day, nav in rows if day >= today - timedelta(days=365)]
    if not recent:
        return Unavailable(reason="no_prices_in_52_weeks")
    nav_date, nav = recent[-1]
    low_date, low = min(recent, key=lambda row: (row[1], -row[0].toordinal()))
    high_date, high = max(recent, key=lambda row: (row[1], row[0]))
    if high <= 0:
        return Unavailable(reason="price_data_invalid")
    return NavRangeReady(nav=plain(nav, 4), nav_date=nav_date, low_52_week=plain(low, 4), low_date=low_date,
                         high_52_week=plain(high, 4), high_date=high_date,
                         pct_below_high=plain((high - nav) / high * Decimal(100), 2))


def rolling_stats(db: Session, scheme_id: UUID, window_months: int, *,
                  now: datetime | None = None) -> RollingStats | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, "Scheme not found.")
    if window_months not in ROLLING_WINDOWS:
        raise ValueError("Unsupported rolling window.")
    rows = list(db.execute(select(NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id == scheme_id, NavHistory.date <= now.date(),
    ).order_by(NavHistory.date)).tuples())
    if not rows:
        return Unavailable(reason="no_prices")
    choice = benchmark_for(canonical_category(scheme.sebi_category))
    key = choice.index_name if choice is not None else None
    return RollingStats(
        scheme_id=scheme_id, as_of=now.date(), computed_at=now,
        rolling=_rolling(db, rows, now.date(), window_months, key),
        ten_year=_ten_year(db, scheme_id, rows[0][0], now.date(), key),
        nav_range=_nav_range(rows, now.date()),
    )
