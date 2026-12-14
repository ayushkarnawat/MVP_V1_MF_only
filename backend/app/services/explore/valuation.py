"""Computed monthly equity P/E; all writes belong to the caller's transaction."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus
from app.models.reference import (
    DisclosureBatch, FundPeMonthly, IndexPeMonthly, SchemeHolding,
    SchemeHoldingHistory, StockValuationMonthly,
)
from app.services.analytics.holdings_history import HoldingRow, holdings_for_month
from app.services.analytics.valuation import VALUATION_MIN_COVERAGE
from app.services.explore.holding_lines import equity_rows

if TYPE_CHECKING:
    from app.services.explore.valuation_archive import ValuationArchive

INDEX_KEYS = ("nifty_100", "nifty_500", "nifty_largemidcap_250", "nifty_midcap_150", "nifty_smallcap_250")
BLEND_KEY = "nifty500_multicap_50_25_25"
BLEND_WEIGHTS = (Decimal("0.5"), Decimal("0.25"), Decimal("0.25"))
PE_PRECISION = Decimal("0.000001")
_ZERO = Decimal("0")
_HUNDRED = Decimal("100")


def fund_pe(holdings: Sequence[HoldingRow], stock_pe: Mapping[str, Decimal]) -> tuple[Decimal | None, Decimal]:
    """Holdings must be equity rows already filtered by the caller."""
    total = sum((row.weight_pct for row in holdings), _ZERO)
    if total <= 0:
        return None, _ZERO
    covered = inverse = _ZERO
    for row in holdings:
        pe = stock_pe.get(row.isin) if row.isin is not None else None
        if pe is not None and pe.is_finite() and pe > 0:
            covered += row.weight_pct
            inverse += row.weight_pct / pe
    fraction = covered / total
    coverage = (fraction * _HUNDRED).quantize(PE_PRECISION, rounding=ROUND_HALF_UP)
    pe = ((covered / inverse).quantize(PE_PRECISION, rounding=ROUND_HALF_UP)
          if fraction >= VALUATION_MIN_COVERAGE and covered > 0 and inverse > 0 else None)
    return pe, coverage


def multicap_blend_pe(nifty100: Decimal, midcap150: Decimal, smallcap250: Decimal) -> Decimal:
    values = (nifty100, midcap150, smallcap250)
    if any(not value.is_finite() or value <= 0 for value in values):
        raise ValueError("All three index P/Es must be positive")
    return (Decimal("1") / sum((weight / pe for weight, pe in zip(BLEND_WEIGHTS, values)), _ZERO)).quantize(
        PE_PRECISION, rounding=ROUND_HALF_UP)


def month_start(day: date) -> date:
    return day.replace(day=1)


def previous_complete_month(today: date) -> date:
    return month_start(month_start(today) - timedelta(days=1))


def months_back(today: date, count: int) -> list[date]:
    months = []
    for _ in range(count):
        today = previous_complete_month(today)
        months.append(today)
    return months


@dataclass
class StageCounts:
    written: int = 0
    null_pe: int = 0
    unmapped_symbols: int = 0
    files_missing: int = 0


@dataclass
class FundPeCounts:
    funds_seen: int = 0
    written: int = 0
    withheld: int = 0
    skipped_no_holdings: int = 0
    stock_file_missing: bool = False


def _upsert(model, values: dict, *, dialect: str):
    table = model.__table__
    statement = (sqlite_insert if dialect == "sqlite" else pg_insert)(table).values(values)
    keys = {column.name for column in table.primary_key}
    return statement.on_conflict_do_update(
        index_elements=list(table.primary_key),
        set_={key: getattr(statement.excluded, key) for key in values if key not in keys},
    )


def _write(db: Session, model, values: dict, dry_run: bool) -> None:
    if not dry_run:
        db.execute(_upsert(model, values, dialect=db.get_bind().dialect.name))


def stage_stock_month(db: Session, archive: ValuationArchive, month: date, *, now: datetime,
                      dry_run: bool) -> StageCounts:
    month = month_start(month)
    file = archive.stock_pe_file(month)
    if file is None:
        return StageCounts(files_missing=1)
    counts = StageCounts(unmapped_symbols=file.unmapped_symbols)
    for isin, pe in file.pe_by_isin.items():
        _write(db, StockValuationMonthly, dict(isin=isin, month=month, pe=pe, source="NSE",
                                              as_of_date=file.as_of, computed_at=now), dry_run)
        counts.written += 1
        counts.null_pe += pe is None
    return counts


def stage_index_month(db: Session, archive: ValuationArchive, month: date, *, now: datetime,
                      dry_run: bool) -> StageCounts:
    month = month_start(month)
    counts = StageCounts()
    staged: dict[str, tuple[date, Decimal]] = {}
    for key in INDEX_KEYS:
        result = archive.index_pe(key, month)
        if result is None or not result[1].is_finite() or result[1] <= 0:
            counts.files_missing += 1
            continue
        staged[key] = result
        when, pe = result
        _write(db, IndexPeMonthly, dict(index_key=key, month=month, pe=pe, source="NSE",
                                       as_of_date=when, computed_at=now), dry_run)
        counts.written += 1
    parts = ("nifty_100", "nifty_midcap_150", "nifty_smallcap_250")
    if all(key in staged for key in parts):
        _write(db, IndexPeMonthly, dict(index_key=BLEND_KEY, month=month,
                                       pe=multicap_blend_pe(*(staged[key][1] for key in parts)),
                                       source="computed_blend", as_of_date=min(staged[key][0] for key in parts),
                                       computed_at=now), dry_run)
        counts.written += 1
    return counts


def compute_fund_pe_month(db: Session, month: date, *, now: datetime, dry_run: bool) -> FundPeCounts:
    month = month_start(month)
    counts = FundPeCounts()
    next_month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    main = select(DisclosureBatch.scheme_id).where(
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.as_of_date >= month, DisclosureBatch.as_of_date < next_month,
        select(SchemeHolding.id).where(SchemeHolding.batch_id == DisclosureBatch.id).exists(),
    )
    history = select(SchemeHoldingHistory.scheme_id).where(SchemeHoldingHistory.month == month)
    ids = list(db.scalars(main.union(history)))
    # no fund to compute is not a missing file (H4-16, 8 Dec)
    if not ids:
        return counts
    stock_rows = db.execute(select(StockValuationMonthly.isin, StockValuationMonthly.pe).where(
        StockValuationMonthly.month == month)).all()
    if not stock_rows:
        counts.stock_file_missing = True
        return counts
    stock_pe = {isin: pe for isin, pe in stock_rows if pe is not None}
    for scheme_id in ids:
        counts.funds_seen += 1
        rows = holdings_for_month(db, scheme_id, month)
        equity = equity_rows(rows) if rows else []
        if not equity:
            counts.skipped_no_holdings += 1
            continue
        pe, coverage = fund_pe(equity, stock_pe)
        _write(db, FundPeMonthly, dict(scheme_id=scheme_id, month=month, pe=pe, coverage_pct=coverage,
                                      basis="computed", computed_at=now), dry_run)
        counts.written += 1
        counts.withheld += pe is None
    return counts
