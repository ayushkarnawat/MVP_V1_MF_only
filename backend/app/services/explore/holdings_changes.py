"""Disclosure month availability and equity holdings changes."""
from calendar import monthrange
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, model_serializer
from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.services.analytics.disclosure_diff import Thresholds, clean_isin, diff_funds, display_name
from app.services.analytics.fund_xray import _read_settings
from app.services.analytics.holdings_history import history_from, holdings_for_month, months_available
from app.services.explore.holding_lines import equity_rows, stock_lines
from app.services.fund_page.schemas import plain

PICKER_MONTHS = 36
Source = Literal["main", "history"]
MissingReason = Literal["before_history_start", "not_disclosed"]


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["no_holdings", "before_history_start", "not_disclosed", "no_equity_holdings"]
    month: date | None = None

    @model_serializer(mode="wrap")
    def serialize(self, handler):
        result = handler(self)
        if self.month is None:
            result.pop("month", None)
        return result


class MonthRefOut(BaseModel):
    month: date
    held: bool
    source: Source | None
    reason: MissingReason | None


class HoldingsMonths(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    latest_month: date
    history_from: date
    held_count: int
    months: list[MonthRefOut]


class Comparison(BaseModel):
    previous_month: date
    gap_months: int


class ChangeThresholds(BaseModel):
    change_pct: str
    highlight_pct: str


class ChangeCounts(BaseModel):
    new: int | None
    exited: int | None
    increased: int | None
    decreased: int | None
    renamed: int | None
    unchanged: int | None


class StockMove(BaseModel):
    name: str
    delta: str


class ChangesSummary(BaseModel):
    stock_count: int
    top5_weight: str
    top10_weight: str
    biggest_increase: StockMove | None


class HoldingChangeRow(BaseModel):
    key: str
    isin: str | None
    name: str
    sector: str
    weight: str | None
    previous: str | None
    change: str | None
    shares: str | None
    kind: Literal["new", "exited", "increased", "decreased", "renamed", "demerger", "unchanged", "no_comparison"]
    highlighted: bool
    was_name: str | None


class ChangesResult(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    month: date
    source: Source
    disclosure_as_of: date
    comparison: Comparison | None
    thresholds: ChangeThresholds
    counts: ChangeCounts
    summary: ChangesSummary
    rows: list[HoldingChangeRow]


def _check_scheme(db: Session, scheme_id: UUID) -> None:
    if db.get(Scheme, scheme_id) is None:
        raise HTTPException(404, "Scheme not found.")


def _shift_month(month: date, offset: int) -> date:
    year, index = divmod(month.year * 12 + month.month - 1 + offset, 12)
    return date(year, index + 1, 1)


def holdings_months(db: Session, scheme_id: UUID, *, now: datetime | None = None) -> HoldingsMonths | Unavailable:
    _check_scheme(db, scheme_id)
    now = now if now is not None else datetime.now(timezone.utc)
    held = months_available(db, scheme_id)
    if not held:
        return Unavailable(reason="no_holdings")
    earliest = history_from(db, scheme_id)
    assert earliest is not None
    sources = {ref.month: ref.source for ref in held}
    entries = []
    for index in range(PICKER_MONTHS):
        month = _shift_month(held[0].month, -index)
        source = sources.get(month)
        entries.append(MonthRefOut(month=month, held=source is not None, source=source,
                                  reason=None if source else
                                  "before_history_start" if month < earliest else "not_disclosed"))
    return HoldingsMonths(scheme_id=scheme_id, as_of=now.date(), computed_at=now,
                          latest_month=held[0].month, history_from=earliest,
                          held_count=sum(entry.held for entry in entries), months=entries)


def holdings_changes(
    db: Session, scheme_id: UUID, month: date | None = None, *, now: datetime | None = None,
) -> ChangesResult | Unavailable:
    _check_scheme(db, scheme_id)
    now = now if now is not None else datetime.now(timezone.utc)
    named_month = month.replace(day=1) if month is not None else None
    held = months_available(db, scheme_id)
    if not held:
        return Unavailable(reason="no_holdings", month=named_month)
    chosen = named_month or held[0].month
    index = next((i for i, ref in enumerate(held) if ref.month == chosen), None)
    if index is None:
        return Unavailable(reason="before_history_start" if chosen < held[-1].month else "not_disclosed",
                           month=named_month)
    current_rows = holdings_for_month(db, scheme_id, chosen) or []
    current = stock_lines(db, current_rows)
    if not current:
        return Unavailable(reason="no_equity_holdings", month=named_month)
    shares: dict[str, Decimal] = {}
    for row in equity_rows(current_rows):
        key = clean_isin(row.isin) or f"name:{display_name(row.name).lower()}"
        if row.shares is not None:
            shares[key] = shares.get(key, Decimal("0")) + row.shares
    limits, actions = _read_settings(db, now.date())
    thresholds = Thresholds(limits.change_pct, limits.highlight_pct, limits.highlight_sector_pct)
    comparison = None
    rows: list[HoldingChangeRow] = []
    if index + 1 < len(held):
        older = held[index + 1].month
        comparison = Comparison(previous_month=older,
                                gap_months=(chosen.year - older.year) * 12 + chosen.month - older.month - 1)
        previous_rows = holdings_for_month(db, scheme_id, older) or []
        previous = stock_lines(db, previous_rows)
        raw_previous = stock_lines(db, previous_rows, use_master=False)
        raw_current = stock_lines(db, current_rows, use_master=False)
        for key in raw_previous.keys() & raw_current.keys():
            old, new = raw_previous[key], raw_current[key]
            if old.isin is not None and old.name.casefold() != new.name.casefold():
                previous[key] = replace(previous[key], name=old.name)
                current[key] = replace(current[key], name=new.name)
        diff = diff_funds(previous, current, thresholds, actions)
        for change in diff.rows:
            line = current.get(change.key) or previous[change.key]
            rows.append(HoldingChangeRow(
                key=change.key, isin=change.isin, name=line.name, sector=change.sector,
                weight=plain(change.current, 4) if change.current is not None else None,
                previous=plain(change.previous, 4) if change.previous is not None else None,
                change=plain(change.delta, 4), kind=change.kind.value, highlighted=change.highlighted,
                was_name=previous[change.key].name if change.was_name is not None else None,
                shares=plain(shares[change.key], 4) if change.current is not None and change.key in shares else None,
            ))
        changed = {row.key for row in diff.rows}
        for key in (previous.keys() & current.keys()) - changed:
            old, new = previous[key], current[key]
            rows.append(HoldingChangeRow(
                key=key, isin=new.isin, name=new.name, sector=new.sector, weight=plain(new.weight, 4),
                previous=plain(old.weight, 4), change=plain(new.weight - old.weight, 4), kind="unchanged",
                highlighted=False, was_name=None, shares=plain(shares[key], 4) if key in shares else None,
            ))
    else:
        for key, line in current.items():
            rows.append(HoldingChangeRow(
                key=key, isin=line.isin, name=line.name, sector=line.sector, weight=plain(line.weight, 4),
                previous=None, change=None, kind="no_comparison", highlighted=False, was_name=None,
                shares=plain(shares[key], 4) if key in shares else None,
            ))
    rows.sort(key=lambda row: (row.weight is None, -Decimal(row.weight if row.weight is not None
                                                         else row.previous or "0"), row.name))
    counts = ChangeCounts(**{kind: sum(row.kind == kind for row in rows) if comparison else None
                             for kind in ChangeCounts.model_fields})
    increases = [row for row in rows if row.kind in {"new", "increased"}
                 and row.change is not None and Decimal(row.change) > 0] if comparison else []
    biggest = min(increases, key=lambda row: (-Decimal(row.change), row.name)) if increases else None
    weights = sorted((line.weight for line in current.values()), reverse=True)
    return ChangesResult(
        scheme_id=scheme_id, as_of=now.date(), computed_at=now, month=chosen, source=held[index].source,
        disclosure_as_of=date(chosen.year, chosen.month, monthrange(chosen.year, chosen.month)[1]),
        comparison=comparison,
        thresholds=ChangeThresholds(change_pct=plain(limits.change_pct, 2), highlight_pct=plain(limits.highlight_pct, 2)),
        counts=counts, summary=ChangesSummary(
            stock_count=len(current), top5_weight=plain(sum(weights[:5], Decimal("0")), 4),
            top10_weight=plain(sum(weights[:10], Decimal("0")), 4),
            biggest_increase=StockMove(name=biggest.name, delta=biggest.change) if biggest else None,
        ), rows=rows,
    )
