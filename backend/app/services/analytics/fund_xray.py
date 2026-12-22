"""Selection of the largest equity-oriented funds in a member scope."""

from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal
import uuid

from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster
from app.services.analytics.disclosure_diff import (
    ChangeKind, CorporateAction, MasterEntry, RawLine, StockLine, Thresholds,
    biggest_moves, clean_isin, collapse_lines, diff_funds, display_name,
    sector_deltas, sector_trends, sector_weights,
)
from app.services.analytics import fund_xray_schemas as out
from app.services.analytics.equity_universe import is_equity_fund, net_domestic_equity_pct
from app.services.analytics.lookthrough import scheme_values
from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS, DisclosureResolverKind
from app.services.dashboard.holdings import compute_holdings
from app.services.home.allocation import bucket_class
from app.services.settings import get_setting


_ZERO = Decimal("0")
_HUNDRED = Decimal("100")


@dataclass(frozen=True)
class XrayScheme:
    scheme_id: uuid.UUID
    name: str
    amc_name: str
    sebi_category: str
    net_domestic_equity_pct: Decimal | None
    value: Decimal

    @property
    def is_debt(self) -> bool:
        return bucket_class(self.sebi_category) == "debt"

    @property
    def category(self) -> str:
        return self.sebi_category


def is_equity_oriented(scheme: XrayScheme) -> bool:
    return is_equity_fund(scheme.sebi_category, scheme.net_domestic_equity_pct)


@dataclass(frozen=True)
class TopThree:
    funds: tuple[XrayScheme, ...]
    skipped_debt: XrayScheme | None
    scope_total: Decimal
    scope_schemes: int


def pick_top_three(schemes: Sequence[XrayScheme]) -> TopThree:
    valued = sorted((s for s in schemes if s.value > 0),
                    key=lambda s: (-s.value, s.name, s.scheme_id))
    equity = {s.scheme_id: is_equity_oriented(s) for s in valued}
    funds = tuple(s for s in valued if equity[s.scheme_id])[:3]
    skipped = next((s for s in valued if not equity[s.scheme_id] and s.is_debt
                    and (len(funds) < 3 or s.value > funds[2].value)), None)
    return TopThree(funds, skipped, sum((s.value for s in valued), Decimal("0")), len(valued))


async def schemes_in_scope(db: Session, member_ids: Sequence[uuid.UUID]) -> list[XrayScheme]:
    holdings = await compute_holdings(db, list(member_ids), allow_stale_today=True, stored_only=True)
    values, _, missing = scheme_values(holdings)
    unvalued = set(missing)
    metadata = {uuid.UUID(row.scheme_id): row for row in holdings}
    return [XrayScheme(scheme_id, metadata[scheme_id].scheme_name, metadata[scheme_id].amc_name,
                       metadata[scheme_id].sebi_category or "", net_domestic_equity_pct(db, scheme_id), value)
            for scheme_id, value in values.items() if value > 0 and scheme_id not in unvalued]


def month_label(as_of_date: date) -> date:
    return _shift_month(as_of_date.replace(day=1), 1)


def _shift_month(month: date, offset: int) -> date:
    index = month.year * 12 + month.month - 1 + offset
    return date(index // 12, index % 12 + 1, 1)


def load_batches(db: Session, scheme_id: uuid.UUID) -> list[DisclosureBatch]:
    return db.query(DisclosureBatch).filter(
        DisclosureBatch.scheme_id == scheme_id, DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
    ).order_by(DisclosureBatch.as_of_date.desc()).limit(5).all()


def _load_holdings(db: Session, batch_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, list[SchemeHolding]]:
    result: dict[uuid.UUID, list[SchemeHolding]] = {i: [] for i in batch_ids}
    if batch_ids:
        for row in db.query(SchemeHolding).filter(SchemeHolding.batch_id.in_(batch_ids)).all():
            result[row.batch_id].append(row)
    return result


def _load_master(db: Session, rows: Sequence[SchemeHolding]) -> dict[str, MasterEntry]:
    isins = {isin for row in rows if (isin := clean_isin(row.isin)) is not None}
    if not isins:
        return {}
    return {row.isin: MasterEntry(row.name, row.sector)
            for row in db.query(StockMaster).filter(StockMaster.isin.in_(isins)).all()}


def _stocks(rows: Sequence[SchemeHolding], master: dict[str, MasterEntry]) -> dict[str, StockLine]:
    return collapse_lines((RawLine(r.isin, r.instrument_name, r.sector_raw, r.asset_type, r.pct_to_nav)
                           for r in rows), master)


def _top_holdings(rows: Sequence[SchemeHolding], master: dict[str, MasterEntry]) -> tuple[list[out.TopHolding], int]:
    combined: dict[str, tuple[str, Decimal]] = {}
    for row in rows:
        isin = clean_isin(row.isin)
        name = display_name(master[isin].name if isin in master else row.instrument_name)
        key = isin or f"name:{name.lower()}"
        combined[key] = (name, combined.get(key, (name, _ZERO))[1] + row.pct_to_nav)
    ordered = sorted(combined.values(), key=lambda item: (-item[1], item[0]))
    return [out.TopHolding(name=name, weight=weight) for name, weight in ordered[:3]], len(combined)


def _sector_table(
    batches: Sequence[DisclosureBatch], stocks: dict[uuid.UUID, dict[str, StockLine]], thresholds: Thresholds,
) -> tuple[out.SectorTable, out.SectorTrends]:
    chronological = list(reversed(batches))
    history = [sector_weights(stocks[b.id]) for b in chronological]
    deltas = sector_deltas(history)
    months = [month_label(b.as_of_date) for b in chronological[1:]]
    while len(months) < 4:
        months.insert(0, _shift_month(months[0] if months else month_label(batches[0].as_of_date), -1))
    previous, current = stocks[batches[1].id], stocks[batches[0].id]
    sectors = {s for weights in history for s in weights}
    rows = []
    for sector in sorted(sectors, key=lambda s: (-history[-1].get(s, _ZERO), s)):
        cells = [None] * (4 - len(deltas)) + [d.get(sector, _ZERO) for d in deltas]
        moves = [out.StockMove(name=(current.get(k) or previous[k]).name,
                              delta=(current[k].weight if k in current else _ZERO)
                              - (previous[k].weight if k in previous else _ZERO))
                 for k in current.keys() | previous.keys() if (current.get(k) or previous[k]).sector == sector]
        moves.sort(key=lambda r: (-abs(r.delta), r.name))
        rows.append(out.SectorRow(sector=sector, weight_now=history[-1].get(sector, _ZERO), cells=cells,
                                 highlighted=[v is not None and abs(v) >= thresholds.highlight_sector_pct for v in cells],
                                 behind_move=moves[:2]))
    trends = out.SectorTrends.model_validate(sector_trends(history, thresholds))
    if trends.newest is not None:
        sector = trends.newest.sector
        moves = next(r.behind_move for r in rows if r.sector == sector)
        trends.newest.top_stock = next((r.name for r in moves if r.delta > _ZERO), None)
    return out.SectorTable(months=months, rows=rows), trends


def _unavailable_reason(amc_name: str, published_amcs: Collection[str] = ()) -> str:
    entry = AMC_DISCLOSURE_RESOLVERS.get(amc_name)
    # A by-hand house whose other funds are stored does publish a file we can read (same rule as lookthrough).
    if entry is None or (entry.kind == DisclosureResolverKind.MANUAL and amc_name not in published_amcs):
        return f"{amc_name} does not publish its holdings in a file we can read yet."
    return f"No stored holdings are available from {amc_name} yet."


def _exposure(
    selection: TopThree, pairs: dict[uuid.UUID, tuple[dict[str, StockLine], dict[str, StockLine]]], threshold: Decimal,
) -> tuple[list[out.ExposureRow], dict[str, out.ExposureRow], dict[str, Decimal]]:
    combined: dict[str, out.ExposureRow] = {}
    sector_moves: dict[str, Decimal] = {}
    for scheme in selection.funds:
        if scheme.scheme_id not in pairs:
            continue
        previous, current = pairs[scheme.scheme_id]
        for key in sorted(previous.keys() | current.keys()):
            old, new = previous.get(key), current.get(key)
            stock = new or old
            assert stock is not None
            before = (old.weight if old else _ZERO) * scheme.value / selection.scope_total
            after = (new.weight if new else _ZERO) * scheme.value / selection.scope_total
            if key not in combined:
                combined[key] = out.ExposureRow(name=stock.name, isin=stock.isin, sector=stock.sector,
                                                before=_ZERO, after=_ZERO, delta=_ZERO)
            row = combined[key]
            row.before += before
            row.after += after
            row.delta += after - before
            if before != after:
                row.caused_by.append(out.ExposureCause(fund_name=scheme.name,
                    flag="new" if old is None else "exited" if new is None else None))
            if old:
                sector_moves[old.sector] = sector_moves.get(old.sector, _ZERO) - before
            if new:
                sector_moves[new.sector] = sector_moves.get(new.sector, _ZERO) + after
    rows = sorted((r for r in combined.values() if abs(r.delta) >= threshold), key=lambda r: (-abs(r.delta), r.name))
    return rows, combined, sector_moves


def _read_settings(db: Session, on: date) -> tuple[out.XrayThresholds, list[CorporateAction]]:
    thresholds = out.XrayThresholds(
        change_pct=get_setting(db, "xray.change_pct", Decimal("0.25"), on=on),
        highlight_pct=get_setting(db, "xray.highlight_pct", Decimal("1"), on=on),
        highlight_sector_pct=get_setting(db, "xray.highlight_sector_pct", Decimal("2"), on=on),
        exposure_pct=get_setting(db, "xray.exposure_pct", Decimal("0.1"), on=on),
    )
    actions = TypeAdapter(list[CorporateAction]).validate_python(
        get_setting(db, "xray.corporate_actions", [], on=on))
    return thresholds, actions


async def build_fund_xray(
    db: Session, *, member_ids: Sequence[uuid.UUID], member_name: str | None, now: datetime,
) -> out.FundXrayResponse:
    thresholds, actions = _read_settings(db, now.date())
    schemes = await schemes_in_scope(db, member_ids)
    selection = pick_top_three(schemes)
    selected_ids = {s.scheme_id for s in selection.funds}
    batches = {s.scheme_id: load_batches(db, s.scheme_id) for s in schemes}
    used = {b.id: b for scheme_id, history in batches.items()
            for b in (history if scheme_id in selected_ids else history[:1])}
    holdings = _load_holdings(db, list(used))
    master = _load_master(db, [r for rows in holdings.values() for r in rows])
    without = {s.amc_name for s in selection.funds if not batches[s.scheme_id]}
    published = {name for (name,) in db.query(DisclosureBatch.amc_name).filter(
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN, DisclosureBatch.amc_name.in_(without)).distinct()} if without else set()
    return _assemble_response(schemes, batches, holdings, master, thresholds, actions,
                              member_ids=member_ids, member_name=member_name, now=now, published_amcs=published)


def _assemble_response(
    schemes: Sequence[XrayScheme], batches: dict[uuid.UUID, list[DisclosureBatch]],
    holdings: dict[uuid.UUID, list[SchemeHolding]], master: dict[str, MasterEntry],
    thresholds: out.XrayThresholds, actions: Sequence[CorporateAction], *,
    member_ids: Sequence[uuid.UUID], member_name: str | None, now: datetime,
    published_amcs: Collection[str] = (),
) -> out.FundXrayResponse:
    selection = pick_top_three(schemes)
    limits = Thresholds(thresholds.change_pct, thresholds.highlight_pct, thresholds.highlight_sector_pct)
    stocks = {batch_id: _stocks(rows, master) for batch_id, rows in holdings.items()}
    funds: list[out.FundXray] = []
    pairs: dict[uuid.UUID, tuple[dict[str, StockLine], dict[str, StockLine]]] = {}
    dates: list[date] = []
    pair_counts: Counter[tuple[date, date]] = Counter()
    for rank, scheme in enumerate(selection.funds, 1):
        history = batches[scheme.scheme_id]
        fund = out.FundXray(rank=rank, scheme_id=scheme.scheme_id, name=scheme.name,
            category=scheme.category, amc_name=scheme.amc_name, value=scheme.value,
            share_pct=scheme.value / selection.scope_total * _HUNDRED, state="holdings_not_available")
        funds.append(fund)
        if not history:
            fund.reason = _unavailable_reason(scheme.amc_name, published_amcs)
            continue
        newest = history[0]
        dates.append(newest.as_of_date)
        fund.published_on = newest.written_at.date() if newest.written_at else None
        fund.current_month = month_label(newest.as_of_date)
        fund.total_holdings = len(stocks[newest.id])
        if len(history) == 1:
            fund.state = "one_month"
            fund.next_month_label = _shift_month(fund.current_month, 1)
            continue
        fund.previous_month = month_label(history[1].as_of_date)
        pair_counts[(fund.previous_month, fund.current_month)] += 1
        previous, current = dict(stocks[history[1].id]), dict(stocks[newest.id])
        raw_previous = _stocks(holdings[history[1].id], {})
        raw_current = _stocks(holdings[newest.id], {})
        # The current master name must not rewrite the name printed in an older file.
        for key in raw_previous.keys() & raw_current.keys():
            old, new = raw_previous[key], raw_current[key]
            if old.isin is not None and old.name.casefold() != new.name.casefold():
                previous[key] = replace(previous[key], name=old.name)
                current[key] = replace(current[key], name=new.name)
        pairs[scheme.scheme_id] = (previous, current)
        diff = diff_funds(previous, current, limits, actions)
        fund.state = "ready" if diff.rows else "no_changes"
        fund.counts = out.ChangeCounts(new=diff.new_count, exited=diff.exited_count, moved=diff.moved_count)
        fund.rows = [out.ChangeRow.model_validate(row) for row in diff.rows]
        fund.bars = [out.ChangeRow.model_validate(row) for row in biggest_moves(diff.rows)]
        fund.unchanged_count = diff.unchanged_count
        fund.summary = out.FundSummary(added=diff.new_count, exited=diff.exited_count,
            biggest_increase=out.StockMove(name=diff.biggest_increase.name, delta=diff.biggest_increase.delta)
                if diff.biggest_increase else None,
            same_count=diff.unchanged_count, small_moves=[out.ChangeRow.model_validate(r) for r in diff.small_moves])
        fund.sector_table, fund.trends = _sector_table(history, stocks, limits)

    exposure_rows, combined, sector_moves = _exposure(selection, pairs, thresholds.exposure_pct)
    strip_sectors = sorted(sector_moves, key=lambda s: (-abs(sector_moves[s]), s))[:5]
    for fund in funds:
        if fund.scheme_id not in pairs:
            continue
        previous, current = pairs[fund.scheme_id]
        before, after = sector_weights(previous), sector_weights(current)
        fund.sector_strip = [out.SectorMove(sector=s, delta=after.get(s, _ZERO) - before.get(s, _ZERO)) for s in strip_sectors]
        highlighted = [r for r in fund.rows if r.highlighted]
        if highlighted:
            row = min(highlighted, key=lambda r: (-abs(r.delta), r.name))
            stock = combined[row.key]
            fund.exposure_banner = out.ExposureBanner(stock=row.name, direction="rose" if stock.delta > _ZERO else "fell",
                before=stock.before, after=stock.after, value=fund.value, fund_name=fund.name,
                weight=row.current if row.current is not None else _ZERO)
    hero = out.XrayHero(changes_total=sum(f.counts.new + f.counts.exited + f.counts.moved for f in funds),
                       funds_ready=len(pairs), chips=exposure_rows[:3])
    rises = [s for s, delta in sector_moves.items() if delta > _ZERO and delta >= thresholds.exposure_pct]
    falls = [s for s, delta in sector_moves.items() if delta < _ZERO and -delta >= thresholds.exposure_pct]
    if rises:
        s = min(rises, key=lambda s: (-sector_moves[s], s))
        hero.sector_up = out.SectorMove(sector=s, delta=sector_moves[s])
    if falls:
        s = min(falls, key=lambda s: (sector_moves[s], s))
        hero.sector_down = out.SectorMove(sector=s, delta=sector_moves[s])
    by_fund = []
    funds_by_id = {f.scheme_id: f for f in funds}
    ordered = sorted((s for s in schemes if s.value > _ZERO), key=lambda s: (-s.value, s.name, s.scheme_id))
    for scheme in ordered:
        history = batches[scheme.scheme_id]
        top, count = _top_holdings(holdings[history[0].id], master) if history else ([], 0)
        fund = funds_by_id.get(scheme.scheme_id)
        if scheme.is_debt:
            state = "debt_fund"
        elif fund is None:
            state = "not_in_top3"
        elif fund.state == "ready":
            state = f"changes:{fund.counts.new + fund.counts.exited + fund.counts.moved}"
        else:
            state = "not_available" if fund.state == "holdings_not_available" else fund.state
        by_fund.append(out.ByFund(scheme_id=scheme.scheme_id, name=scheme.name, value=scheme.value,
                                 top_three=top, holdings_count=count, this_month=state))
    common_pair = max(pair_counts, key=lambda p: (pair_counts[p], p[1], p[0])) if pair_counts else None
    skipped = selection.skipped_debt
    return out.FundXrayResponse(scope="member" if member_name is not None else "aggregate",
        member_id=member_ids[0] if member_name is not None and len(member_ids) == 1 else None,
        member_name=member_name, computed_at=now, data_as_of=max(dates) if dates else None,
        pair=out.MonthPair(previous_month=common_pair[0], current_month=common_pair[1]) if common_pair else None,
        funds=funds, skipped_debt=out.SkippedDebt(scheme_id=skipped.scheme_id, name=skipped.name, value=skipped.value,
            rank=next(i for i, s in enumerate(ordered, 1) if s.scheme_id == skipped.scheme_id)) if skipped else None,
        hero=hero, exposure=out.Exposure(rows=exposure_rows, count=len(exposure_rows), threshold=thresholds.exposure_pct),
        thresholds=thresholds, by_fund=by_fund)
