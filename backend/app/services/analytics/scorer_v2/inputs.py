"""Bulk, aligned monthly inputs for the Scorer V2 peer-group pipeline."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import (
    BenchmarkIndexHistory, FundPeMonthly, IndexPeMonthly, NavHistory, SchemeTer,
)
from app.services.analytics.risk_free import risk_free_month_end_mean
from app.services.analytics.risk_metrics import month_end_dates
from app.services.explore.benchmarks import CATEGORY_BENCHMARK

if TYPE_CHECKING:
    from app.services.analytics.scorer_v2.universe import PeerGroup


@dataclass
class SeriesBundle:
    month_ends: list[date]
    nav: dict[UUID, list[Decimal | None]]
    bench: list[Decimal | None]
    rf_annual: Decimal | None
    pe_fund_3m: dict[UUID, Decimal | None]
    pe_bench_3m: Decimal | None
    ter: dict[UUID, Decimal | None]
    rf_annual_provisional: Decimal | None = None


@dataclass(frozen=True)
class TerValue:
    value: Decimal
    month: date
    stale: bool


def _latest_ters(db: Session, scheme_ids: list[UUID], score_date: date) -> dict[UUID, TerValue]:
    result: dict[UUID, TerValue] = {}
    rows = db.execute(select(SchemeTer.scheme_id, SchemeTer.ter_value, SchemeTer.reference_period).where(
        SchemeTer.scheme_id.in_(scheme_ids), SchemeTer.reference_period <= score_date,
        SchemeTer.ter_value.is_not(None),
    ).order_by(SchemeTer.reference_period.desc()))
    for row in rows:
        if row.scheme_id not in result:
            result[row.scheme_id] = TerValue(row.ter_value, row.reference_period,
                                           row.reference_period < score_date.replace(day=1))
    return result


def ter_for(db: Session, scheme_id: UUID, score_date: date) -> TerValue | None:
    return _latest_ters(db, [scheme_id], score_date).get(scheme_id)


def _aligned(rows: list[tuple[date, Decimal]], anchors: list[date]) -> list[Decimal | None]:
    index = 0
    latest: tuple[date, Decimal] | None = None
    result: list[Decimal | None] = []
    for anchor in anchors:
        while index < len(rows) and rows[index][0] <= anchor:
            latest = rows[index]
            index += 1
        result.append(latest[1] if latest is not None and
                      (anchor - latest[0]).days <= 7 else None)
    return result


def _mean_three(values: dict[date, Decimal | None], months: list[date]) -> Decimal | None:
    present = [values.get(month) for month in months]
    if any(value is None for value in present):
        return None
    return sum((value for value in present if value is not None), Decimal(0)) / 3


def load_inputs(db: Session, group: PeerGroup, as_of: date) -> SeriesBundle:
    month_ends = month_end_dates(date(as_of.year - 7, as_of.month, 1), as_of)
    scheme_ids = [ref.scheme_id for ref in (*group.full, *group.provisional)]
    benchmark = CATEGORY_BENCHMARK[group.category_key].index_name
    lower = month_ends[0] - timedelta(days=7)
    nav_rows: dict[UUID, list[tuple[date, Decimal]]] = {key: [] for key in scheme_ids}
    for row in db.execute(select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id.in_(scheme_ids), NavHistory.date >= lower,
        NavHistory.date <= as_of,
    ).order_by(NavHistory.date)):
        nav_rows[row.scheme_id].append((row.date, row.nav))
    bench_rows = db.execute(select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value).where(
        BenchmarkIndexHistory.index_name == benchmark,
        BenchmarkIndexHistory.return_type == BenchmarkReturnType.TRI,
        BenchmarkIndexHistory.date >= lower, BenchmarkIndexHistory.date <= as_of,
    ).order_by(BenchmarkIndexHistory.date)).all()
    months = [anchor.replace(day=1) for anchor in month_ends[-3:]]
    fund_pe: dict[UUID, dict[date, Decimal | None]] = {key: {} for key in scheme_ids}
    for row in db.execute(select(FundPeMonthly.scheme_id, FundPeMonthly.month, FundPeMonthly.pe).where(
        FundPeMonthly.scheme_id.in_(scheme_ids), FundPeMonthly.month.in_(months),
    )):
        fund_pe[row.scheme_id][row.month] = row.pe
    index_pe = dict(db.execute(select(IndexPeMonthly.month, IndexPeMonthly.pe).where(
        IndexPeMonthly.index_key == benchmark, IndexPeMonthly.month.in_(months),
    )).all())
    ter_rows = _latest_ters(db, scheme_ids, as_of)
    return SeriesBundle(
        month_ends=month_ends,
        nav={key: _aligned(rows, month_ends) for key, rows in nav_rows.items()},
        bench=_aligned([(row.date, row.value) for row in bench_rows], month_ends),
        rf_annual=risk_free_month_end_mean(db, month_ends),
        rf_annual_provisional=risk_free_month_end_mean(db, month_ends[-37:]),
        pe_fund_3m={key: _mean_three(values, months) for key, values in fund_pe.items()},
        pe_bench_3m=_mean_three(index_pe, months),
        ter={key: ter_rows[key].value if key in ter_rows else None for key in scheme_ids},
    )
