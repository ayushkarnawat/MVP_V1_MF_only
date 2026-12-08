"""Read-only, aligned month-end prices and yields for a reference-data pool."""
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, localcontext
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics.risk_metrics import _walk_series, build_monthly_series_bulk, month_end_dates


@dataclass(frozen=True)
class PoolMonthly:
    grid: list[date]
    prices: dict[UUID, list[Decimal | None]]
    benchmark: list[Decimal | None] | None
    tbill_pct: list[Decimal | None] | None


def month_grid(reference: date, points: int) -> list[date]:
    if points < 1:
        return []
    return month_end_dates(date(reference.year - (points + 11) // 12, 1, 1), reference)[-points:]


def load_pool_monthly(
    db: Session, scheme_ids: Sequence[UUID], *, benchmark_key: str | None,
    tbill_series: str | None, reference: date, points: int,
) -> PoolMonthly:
    grid = month_grid(reference, points)
    with db.no_autoflush:
        prices = build_monthly_series_bulk(db, list(scheme_ids), grid)

        def walk(key: str | None, kind: BenchmarkReturnType, lookback: int) -> list[Decimal | None] | None:
            if key is None:
                return None
            if not grid:
                return []
            rows = db.execute(select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value).where(
                BenchmarkIndexHistory.index_name == key, BenchmarkIndexHistory.return_type == kind,
                BenchmarkIndexHistory.date >= grid[0] - timedelta(days=lookback),
                BenchmarkIndexHistory.date <= grid[-1],
            ).order_by(BenchmarkIndexHistory.date)).all()
            return _walk_series([(row.date, row.value) for row in rows], grid)

        benchmark = walk(benchmark_key, BenchmarkReturnType.TRI, 40)
        tbill = walk(tbill_series, BenchmarkReturnType.PRICE, 120)
    return PoolMonthly(grid, prices, benchmark, tbill)


def monthly_returns(prices: Sequence[Decimal | None]) -> list[Decimal | None]:
    with localcontext() as ctx:
        ctx.prec = 50
        return [current / previous - Decimal(1)
                if previous is not None and current is not None and previous > 0 else None
                for previous, current in zip(prices, prices[1:])]


def effective_annual_from_tbill(pct: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 50
        return (Decimal(1) + pct / Decimal(100) * Decimal(91) / Decimal(365)) ** (
            Decimal(365) / Decimal(91)) - Decimal(1)
