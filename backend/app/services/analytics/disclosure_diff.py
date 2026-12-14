"""Pure comparisons of equity holdings in fund-house disclosures."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from enum import Enum
import re
from typing import Literal

from app.models.enums import AssetType


@dataclass(frozen=True)
class Thresholds:
    change_pct: Decimal
    highlight_pct: Decimal
    highlight_sector_pct: Decimal


@dataclass(frozen=True)
class RawLine:
    isin: str | None
    instrument_name: str
    sector_raw: str | None
    asset_type: AssetType
    pct_to_nav: Decimal


@dataclass(frozen=True)
class MasterEntry:
    name: str
    sector: str | None


@dataclass(frozen=True)
class StockLine:
    key: str
    isin: str | None
    name: str
    sector: str
    weight: Decimal


@dataclass(frozen=True)
class CorporateAction:
    kind: Literal["demerger"]
    from_isin: str
    to_isins: tuple[str, ...]
    effective: date


class ChangeKind(str, Enum):
    NEW = "new"
    EXITED = "exited"
    INCREASED = "increased"
    DECREASED = "decreased"
    RENAMED = "renamed"
    DEMERGER = "demerger"


@dataclass(frozen=True)
class ChangeRow:
    key: str
    isin: str | None
    name: str
    sector: str
    previous: Decimal | None
    current: Decimal | None
    delta: Decimal
    kind: ChangeKind
    highlighted: bool
    was_name: str | None
    demerger_from: str | None
    demerger_to: tuple[str, ...]
    effective: date | None


@dataclass(frozen=True)
class FundDiff:
    rows: tuple[ChangeRow, ...]
    new_count: int
    exited_count: int
    moved_count: int
    unchanged_count: int
    total_holdings: int
    biggest_increase: ChangeRow | None
    small_moves: tuple[ChangeRow, ...]


@dataclass(frozen=True)
class SteadyTrend:
    sector: str
    months: int
    direction: Literal["rose", "fell"]
    from_weight: Decimal
    to_weight: Decimal


@dataclass(frozen=True)
class NewestSector:
    sector: str
    from_weight: Decimal
    to_weight: Decimal
    top_stock: str | None


@dataclass(frozen=True)
class SectorTrends:
    steady: SteadyTrend | None
    newest: NewestSector | None


_ZERO = Decimal("0")


def clean_isin(raw: str | None) -> str | None:
    cleaned = raw.strip().upper() if raw is not None else ""
    return cleaned if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", cleaned) else None


def display_name(raw: str) -> str:
    cleaned = " ".join(raw.split())
    return re.sub(r"\s+(?:Ltd\.?|Limited)$", "", cleaned, flags=re.IGNORECASE)


def collapse_lines(lines: Iterable[RawLine], master: Mapping[str, MasterEntry], *,
                   keep_suffix: bool = False) -> dict[str, StockLine]:
    result: dict[str, StockLine] = {}
    for line in lines:
        if line.asset_type not in (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL):
            continue
        isin = clean_isin(line.isin)
        entry = master.get(isin) if isin is not None else None
        raw = entry.name if entry else line.instrument_name
        # Explore shows holding names as the source writes them, with Ltd (owner decision 8 Dec evening, item 8).
        name = " ".join(raw.split()) if keep_suffix else display_name(raw)
        key = isin or f"name:{display_name(raw).lower()}"
        sector = (entry.sector if entry else None) or line.sector_raw or "Unclassified"
        if key in result:
            result[key] = replace(result[key], weight=result[key].weight + line.pct_to_nav)
        else:
            result[key] = StockLine(key, isin, name, sector, line.pct_to_nav)
    return result


def _row_order(row: ChangeRow) -> tuple[bool, Decimal, str]:
    return not row.highlighted, -abs(row.delta), row.name


def diff_funds(
    previous: Mapping[str, StockLine], current: Mapping[str, StockLine],
    thresholds: Thresholds, actions: Sequence[CorporateAction] = (),
) -> FundDiff:
    rows: dict[str, ChangeRow] = {}
    unchanged: list[ChangeRow] = []
    for key in sorted(previous.keys() | current.keys()):
        old, new = previous.get(key), current.get(key)
        line = new if new is not None else old
        assert line is not None
        before = old.weight if old is not None else None
        after = new.weight if new is not None else None
        delta = (after if after is not None else _ZERO) - (before if before is not None else _ZERO)
        was_name = None
        if old is None:
            kind = ChangeKind.NEW
        elif new is None:
            kind = ChangeKind.EXITED
        elif old.isin is not None and old.isin == new.isin and display_name(old.name).casefold() != display_name(new.name).casefold():
            kind = ChangeKind.RENAMED
            was_name = display_name(old.name)
        else:
            kind = ChangeKind.INCREASED if delta >= _ZERO else ChangeKind.DECREASED
        row = ChangeRow(key, line.isin, display_name(line.name), line.sector, before, after,
                        delta, kind, abs(delta) >= thresholds.highlight_pct, was_name,
                        None, (), None)
        if old is not None and new is not None and kind != ChangeKind.RENAMED and abs(delta) < thresholds.change_pct:
            unchanged.append(row)
        else:
            rows[key] = row

    for action in actions:
        source = next((r for r in rows.values() if r.isin == action.from_isin and r.kind == ChangeKind.EXITED), None)
        targets = [next((r for r in rows.values() if r.isin == isin and r.kind == ChangeKind.NEW), None)
                   for isin in action.to_isins]
        if source is None or not targets or any(r is None for r in targets):
            continue
        for row in (source, *targets):
            assert row is not None
            rows[row.key] = replace(row, kind=ChangeKind.DEMERGER, demerger_from=action.from_isin,
                                    demerger_to=action.to_isins, effective=action.effective)

    ordered = tuple(sorted(rows.values(), key=_row_order))
    increases = [r for r in ordered if r.kind == ChangeKind.INCREASED]
    return FundDiff(
        ordered,
        sum(r.kind == ChangeKind.NEW for r in ordered),
        sum(r.kind == ChangeKind.EXITED for r in ordered),
        sum(r.kind in (ChangeKind.INCREASED, ChangeKind.DECREASED) for r in ordered),
        len(unchanged), len(current),
        min(increases, key=_row_order) if increases else None,
        tuple(sorted(unchanged, key=lambda r: (-abs(r.delta), r.name))[:3]),
    )


def sector_weights(lines: Mapping[str, StockLine]) -> dict[str, Decimal]:
    result: dict[str, Decimal] = {}
    for line in lines.values():
        result[line.sector] = result.get(line.sector, _ZERO) + line.weight
    return result


def sector_deltas(history: Sequence[Mapping[str, Decimal]]) -> list[dict[str, Decimal | None]]:
    sectors = sorted({sector for month in history for sector in month})
    return [{sector: new.get(sector, _ZERO) - old.get(sector, _ZERO) for sector in sectors}
            for old, new in zip(history, history[1:])]


def biggest_moves(rows: Sequence[ChangeRow], limit: int = 6) -> tuple[ChangeRow, ...]:
    counted = [r for r in rows if r.kind in (
        ChangeKind.NEW, ChangeKind.EXITED, ChangeKind.INCREASED, ChangeKind.DECREASED,
    )]
    selected = sorted(counted, key=lambda r: (-abs(r.delta), r.name))[:limit]
    return tuple(sorted(selected, key=lambda r: (r.delta < _ZERO, -r.delta, r.name)))


def sector_trends(history: Sequence[Mapping[str, Decimal]], thresholds: Thresholds) -> SectorTrends:
    if len(history) < 2:
        return SectorTrends(None, None)
    steady: list[SteadyTrend] = []
    newest: list[NewestSector] = []
    for sector in sorted({sector for month in history for sector in month}):
        weights = [month.get(sector, _ZERO) for month in history]
        changes = [new - old for old, new in zip(weights, weights[1:])]
        latest = changes[-1]
        if latest >= thresholds.highlight_sector_pct and latest > _ZERO:
            newest.append(NewestSector(sector, weights[-2], weights[-1], None))
        if latest == _ZERO:
            continue
        months = 0
        for change in reversed(changes):
            if change == _ZERO or (change > _ZERO) != (latest > _ZERO):
                break
            months += 1
        if months >= 3:
            steady.append(SteadyTrend(sector, months, "rose" if latest > _ZERO else "fell",
                                      weights[-months - 1], weights[-1]))
    return SectorTrends(
        min(steady, key=lambda t: (-t.months, -abs(t.to_weight - t.from_weight), t.sector)) if steady else None,
        min(newest, key=lambda t: (-(t.to_weight - t.from_weight), t.sector)) if newest else None,
    )
