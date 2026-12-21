"""Read-only report tags, stored metric context and reference-data changes."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, Scheme, SchemeFacts, SchemeFundManager, SchemeTer
from app.services.metrics import library
from app.services.analytics.ter import _latest_ter_for_scheme
from app.services.analytics.holdings_history import months_available
from app.services.explore.benchmarks import benchmark_for
from app.services.explore.holdings_changes import holdings_changes
from app.services.explore.peer_pool import Subject, pool_for, resolve_subject
from app.services.explore.peer_rule import PeerFlag, peer_flag
from app.services.explore.pool_monthly import load_pool_monthly
from app.services.fund_page.schemas import plain
from app.services.settings import get_setting
from app.services.admin import degraded

BandCode = Literal["top", "above", "middle", "below", "bottom"]
BAND_FLOORS = (("top", Decimal(90)), ("above", Decimal(65)), ("middle", Decimal(35)),
               ("below", Decimal(10)), ("bottom", Decimal(0)))
LEVEL_WORDS = {"bottom": "Low", "below": "Below avg", "middle": "Average", "above": "Above avg", "top": "High"}
SIZE_WORDS = {"bottom": "Small", "below": "Smaller", "middle": "Mid-sized", "above": "Large", "top": "Very large"}
RISKOMETER_WORDS = ("Low", "Low to Moderate", "Moderate", "Moderately High", "High", "Very High")


def riskometer_word(facts: SchemeFacts | None) -> str | None:
    return next((w for w in RISKOMETER_WORDS if facts and facts.extraction_status == "extracted"
                 and facts.riskometer and facts.riskometer.strip().casefold() == w.casefold()), None)


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["not_computed_yet", "pool_under_minimum", "no_previous_month"] = "not_computed_yet"


class MissingTag(BaseModel):
    key: Literal["returns", "consistency", "risk", "cost", "fund_size", "manager"]
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["history_under_3_years", "history_under_48_months", "no_category_benchmark",
                    "no_risk_data", "no_cost_data", "no_size_data", "no_manager_rows", "pool_under_minimum"]


class LevelTag(BaseModel):
    key: Literal["returns", "consistency", "risk", "cost", "fund_size"]
    status: Literal["ready"] = "ready"
    band: BandCode
    word: str
    pct: str
    peers: int
    small_peer_group: bool
    basis: Literal["ret_3y", "rolling_3y_vs_category_benchmark", "volatility_3y", "ter", "aum"]


class CostMissingTag(MissingTag):
    key: Literal["cost"] = "cost"
    band: None = None
    expense_ratio_value: str | None = None
    expense_ratio_as_of: str | None = None


class CostLevelTag(LevelTag):
    key: Literal["cost"] = "cost"
    expense_ratio_value: str | None = None
    expense_ratio_as_of: str | None = None


class ConsistencyTag(LevelTag):
    key: Literal["consistency"] = "consistency"
    wins: int
    total: int
    window_months: Literal[36] = 36


class RiskometerTag(BaseModel):
    key: Literal["risk"] = "risk"
    status: Literal["ready"] = "ready"
    band: None = None
    word: str
    pct: None = None
    peers: None = None
    small_peer_group: bool
    basis: Literal["riskometer"] = "riskometer"


class ManagerTag(BaseModel):
    key: Literal["manager"] = "manager"
    status: Literal["ready"] = "ready"
    tenure_years: str
    manager_count: int | None
    basis: Literal["tenure"] = "tenure"


class Pool(BaseModel):
    size: int
    flag: PeerFlag
    category_key: str | None
    plan: str | None


class Band(BaseModel):
    code: BandCode
    min_pct: str


class ReportCard(BaseModel):
    status: Literal["ready"] = "ready"
    rank_visible: bool = False
    pool: Pool
    idcw_growth_twin: bool
    bands: list[Band]
    tags: list[CostLevelTag | CostMissingTag | ConsistencyTag | LevelTag | RiskometerTag | ManagerTag | MissingTag]


class Placement(BaseModel):
    pct: str
    peers: int


class ContextItem(BaseModel):
    key: Literal["ret_3y", "sharpe_3y", "volatility_3y", "max_drawdown_3y", "ter"]
    value: str | None
    unit: Literal["percent", "ratio"]
    better: Literal["higher", "lower"]
    placement: Placement | None
    placement_reason: Literal["pool_under_minimum", "no_value"] | None
    expense_ratio_value: str | None = None
    expense_ratio_as_of: str | None = None


class NumbersWithContext(BaseModel):
    status: Literal["ready"] = "ready"
    items: list[ContextItem]


class StockChange(BaseModel):
    key: Literal["new_stocks", "exited_stocks"]
    direction: Literal["up", "down"]
    count: int


class SectorChange(BaseModel):
    key: Literal["sector"] = "sector"
    direction: Literal["up", "down"]
    sector: str
    delta_pct: str


class SameManager(BaseModel):
    key: Literal["manager"] = "manager"
    direction: Literal["same"] = "same"


class ChangedManager(BaseModel):
    key: Literal["manager"] = "manager"
    direction: Literal["changed"] = "changed"
    names_added: list[str]
    names_removed: list[str]


class CostChange(BaseModel):
    model_config = ConfigDict(serialize_by_alias=True)

    key: Literal["cost"] = "cost"
    direction: Literal["same", "up", "down"]
    from_value: str = Field(serialization_alias="from")
    to: str


ChangeLine = StockChange | SectorChange | SameManager | ChangedManager | CostChange


class WhatChanged(BaseModel):
    status: Literal["ready"] = "ready"
    month: date | None
    previous_month: date | None
    lines: list[ChangeLine]


def band_for(pct: Decimal) -> BandCode:
    return next(code for code, floor in BAND_FLOORS if pct >= floor)


def _level(db, key, basis, value, values, reason, now, words=LEVEL_WORDS):
    if value is None:
        return MissingTag(key=key, reason=reason)
    ranked = [x for x in values if x is not None]
    flag = peer_flag(len(ranked), db=db, on=now.date())
    if flag == "not_ranked":
        return MissingTag(key=key, reason="pool_under_minimum")
    if value not in ranked:
        # The value is not one of the peers' own figures (for example a published figure beside a stored peer
        # list); ranking it would raise, so show the tag as unavailable instead of failing the whole card.
        degraded.record_degraded("Explore overview", "value_not_in_peer_list", "", f"level {key}")
        return MissingTag(key=key, reason=reason)
    pct = library.percentile_average_rank(ranked, value)
    band = band_for(pct)
    return LevelTag(key=key, band=band, word=words[band], pct=plain(pct, 1), peers=len(ranked),
                    small_peer_group=flag == "small_peer_group", basis=basis)


def _consistency(db, subject, pool, now):
    fallback = benchmark_for(subject.page.sebi_category)
    key = subject.basis.benchmark_key or (fallback.index_name if fallback else None)
    if key is None:
        return MissingTag(key="consistency", reason="no_category_benchmark")
    reference = max((row.nav_date for row in pool if row.nav_date is not None), default=None)
    if reference is None:
        return MissingTag(key="consistency", reason="history_under_48_months")
    data = load_pool_monthly(db, [row.scheme_id for row in pool], benchmark_key=key,
                             tbill_series=None, reference=reference, points=73)
    scores, counts = {}, {}
    for row in pool:
        prices = data.prices[row.scheme_id]
        benchmark = data.benchmark
        if benchmark is None:
            continue
        # Use the common contiguous tail so every pair of windows has the same dates.
        start = len(data.grid)
        while start and prices[start-1] is not None and benchmark[start-1] is not None:
            start -= 1
        f = library.rolling_returns(list(zip(data.grid[start:], prices[start:])), 36)
        b = library.rolling_returns(list(zip(data.grid[start:], benchmark[start:])), 36)
        if len(f) < 12 or len(f) != len(b):
            continue
        total = len(f)
        scores[row.scheme_id] = library.hit_rate(f, b, weights=[Decimal(1)/Decimal(total)] * total)
        counts[row.scheme_id] = (sum(x > y for x, y in zip(f, b)), total)
    sid = subject.basis.scheme_id
    tag = _level(db, "consistency", "rolling_3y_vs_category_benchmark", scores.get(sid),
                 scores.values(), "history_under_48_months", now)
    if isinstance(tag, MissingTag):
        return tag
    wins, total = counts[sid]
    return ConsistencyTag(**tag.model_dump(), wins=wins, total=total)


@dataclass(frozen=True)
class Resolved:
    subject: Subject
    pool: list[ExploreFundMetrics]


def resolve(db: Session, scheme_id: UUID) -> Resolved | None:
    with db.no_autoflush:
        subject = resolve_subject(db, scheme_id)
        if subject is None:
            return None
        return Resolved(subject, pool_for(db, subject.basis))


def report_card(db: Session, scheme_id: UUID, *, now: datetime) -> ReportCard | Unavailable:
    return report_card_for(db, scheme_id, resolve(db, scheme_id), now=now,
                           expense_ratio=_latest_ter_for_scheme(db, scheme_id))


def _ratio_fields(expense_ratio: tuple[Decimal, date] | None) -> dict[str, str | None]:
    return dict(expense_ratio_value=plain(expense_ratio[0], 2) if expense_ratio else None,
                expense_ratio_as_of=expense_ratio[1].strftime("%Y-%m") if expense_ratio else None)


def report_card_for(db: Session, scheme_id: UUID, resolved: Resolved | None, *, now: datetime,
                    expense_ratio: tuple[Decimal, date] | None | Literal[False] = False) -> ReportCard | Unavailable:
    with db.no_autoflush:
        if expense_ratio is False:
            expense_ratio = _latest_ter_for_scheme(db, scheme_id)
        subject = resolved.subject if resolved else None
        pool = resolved.pool if resolved else []
        basis = subject.basis if subject else None
        flag = peer_flag(len(pool), db=db, on=now.date())
        if basis is None or flag == "not_ranked":
            if expense_ratio is None:
                return Unavailable(reason="pool_under_minimum") if resolved else Unavailable()
            return ReportCard(
                pool=Pool(size=len(pool), flag=flag, category_key=basis.category_key if basis else None,
                          plan=basis.plan_type if basis else None),
                idcw_growth_twin=subject.via_twin if subject else False,
                bands=[Band(code=k, min_pct=str(v)) for k, v in BAND_FLOORS],
                tags=[CostMissingTag(reason="pool_under_minimum", **_ratio_fields(expense_ratio))],
            )
        def level(key, column, reason, words=LEVEL_WORDS):
            return _level(db, key, column, getattr(basis, column), [getattr(r, column) for r in pool], reason, now, words)
        facts = db.get(SchemeFacts, scheme_id)
        word = riskometer_word(facts)
        risk = RiskometerTag(word=word, small_peer_group=flag == "small_peer_group") if word else level(
            "risk", "volatility_3y", "no_risk_data")
        manager = ManagerTag(tenure_years=plain(basis.longest_tenure_years, 1), manager_count=basis.manager_count
                             ) if basis.longest_tenure_years is not None else MissingTag(key="manager", reason="no_manager_rows")
        cost = level("cost", "ter", "no_cost_data")
        cost_type = CostMissingTag if isinstance(cost, MissingTag) else CostLevelTag
        cost = cost_type(**cost.model_dump(), **_ratio_fields(expense_ratio))
        return ReportCard(pool=Pool(size=len(pool), flag=flag, category_key=basis.category_key, plan=basis.plan_type),
            rank_visible=get_setting(db, "explore.rank_visible.fund_page", False, on=now.date()),
            idcw_growth_twin=subject.via_twin, bands=[Band(code=k, min_pct=str(v)) for k,v in BAND_FLOORS],
            tags=[level("returns", "ret_3y", "history_under_3_years"), _consistency(db, subject, pool, now),
                  risk, cost, level("fund_size", "aum", "no_size_data", SIZE_WORDS), manager])


def numbers_with_context(db: Session, scheme_id: UUID, *, now: datetime) -> NumbersWithContext | Unavailable:
    return numbers_with_context_for(db, resolve(db, scheme_id), now=now,
                                    expense_ratio=_latest_ter_for_scheme(db, scheme_id))


def numbers_with_context_for(db: Session, resolved: Resolved | None, *, now: datetime,
                             expense_ratio: tuple[Decimal, date] | None | Literal[False] = False) -> NumbersWithContext | Unavailable:
    with db.no_autoflush:
        if expense_ratio is False:
            expense_ratio = _latest_ter_for_scheme(db, resolved.subject.page.id) if resolved else None
        if resolved is None and expense_ratio is None:
            return Unavailable()
        pool = resolved.pool if resolved else []
        if peer_flag(len(pool), db=db, on=now.date()) == "not_ranked" and expense_ratio is None:
            return Unavailable(reason="pool_under_minimum")
        items = []
        for key, unit, better in [("ret_3y", "percent", "higher"), ("sharpe_3y", "ratio", "higher"),
                ("volatility_3y", "percent", "lower"), ("max_drawdown_3y", "percent", "higher"), ("ter", "percent", "lower")]:
            # One expense ratio on the page: the latest published figure (with its month) wins over the
            # metrics-job copy, so Key numbers and "Fund at a glance" can never disagree.
            basis_value = getattr(resolved.subject.basis, key) if resolved else None
            value = expense_ratio[0] if key == "ter" and expense_ratio else basis_value
            rank_value = basis_value if basis_value is not None else value  # the pool holds the metrics-job figure
            ranked = [getattr(r, key) for r in pool if getattr(r, key) is not None]
            placement, reason = None, None
            if value is None:
                reason = "no_value"
            elif peer_flag(len(ranked), db=db, on=now.date()) == "not_ranked":
                reason = "pool_under_minimum"
            elif rank_value not in ranked:
                degraded.record_degraded("Explore overview", "value_not_in_peer_list",
                                         str(resolved.subject.page.id) if resolved else "", f"tile {key}")
                # A published expense ratio can be missing from the metrics-job peer list (no stored figure for
                # this fund). Show the value and skip only its placement; never fail the whole card (21 Dec QA).
                reason = "no_value"
            else:
                directed = [-x for x in ranked] if better == "lower" else ranked
                placement = Placement(pct=plain(library.percentile_average_rank(
                    directed, -rank_value if better == "lower" else rank_value), 1), peers=len(ranked))
            items.append(ContextItem(key=key, value=plain(value,4) if value is not None else None,
                         unit=unit, better=better, placement=placement, placement_reason=reason,
                         **(_ratio_fields(expense_ratio) if key == "ter" else {})))
        return NumbersWithContext(items=items)


def _basis_ids(db: Session, scheme_id: UUID) -> list[UUID]:
    page = db.get(Scheme, scheme_id)
    if page is None or page.family_key is None or page.plan_type is None:
        return [scheme_id]
    twins = db.scalars(select(Scheme.id).where(Scheme.family_key == page.family_key,
        Scheme.plan_type == page.plan_type, Scheme.option_kind == "growth", Scheme.id != scheme_id).order_by(Scheme.id))
    return [scheme_id, *twins]


def what_changed(db: Session, scheme_id: UUID, month: date | None, *, now: datetime) -> WhatChanged | Unavailable:
    with db.no_autoflush:
        ids = _basis_ids(db, scheme_id)
        held, holdings_id = [], scheme_id
        for sid in ids:
            held = months_available(db, sid)
            if held:
                holdings_id = sid
                break
        chosen = month.replace(day=1) if month is not None else held[0].month if held else None
        previous = (chosen.replace(year=chosen.year-1, month=12) if chosen.month == 1 else
                    chosen.replace(month=chosen.month-1)) if chosen else None
        months = {ref.month for ref in held}
        previous = previous if chosen in months and previous in months else None
        lines: list[ChangeLine] = []
        if previous is not None:
            diff = holdings_changes(db, holdings_id, chosen, now=now)
            if diff.status == "ready":
                for key, direction, count in [("new_stocks", "up", diff.counts.new), ("exited_stocks", "down", diff.counts.exited)]:
                    if count:
                        lines.append(StockChange(key=key, direction=direction, count=count))
                sectors: dict[str, Decimal] = {}
                for row in diff.rows:
                    if row.change is not None:
                        sectors[row.sector] = sectors.get(row.sector, Decimal(0)) + Decimal(row.change)
                threshold = Decimal(str(get_setting(db, "xray.highlight_sector_pct", Decimal(2), on=now.date())))
                for direction in ("up", "down"):
                    candidates = [(sector, delta) for sector, delta in sectors.items()
                                  if abs(delta) >= threshold and (delta > 0 if direction == "up" else delta < 0)]
                    if candidates:
                        sector, delta = min(candidates, key=lambda x: (-abs(x[1]), x[0]))
                        lines.append(SectorChange(direction=direction, sector=sector, delta_pct=plain(delta,2)))
        for sid in ids:
            managers = list(db.scalars(select(SchemeFundManager).where(SchemeFundManager.scheme_id == sid)
                                      .order_by(SchemeFundManager.reference_period.desc())))
            if managers:
                periods = sorted({r.reference_period for r in managers}, reverse=True)
                if len(periods) >= 2:
                    new, old = [{r.manager_name for r in managers if r.reference_period == p} for p in periods[:2]]
                    lines.append(SameManager() if new == old else ChangedManager(
                        names_added=sorted(new-old), names_removed=sorted(old-new)))
                break
        for sid in ids:
            ters = list(db.scalars(select(SchemeTer).where(SchemeTer.scheme_id == sid, SchemeTer.ter_value.is_not(None))
                                  .order_by(SchemeTer.reference_period.desc()).limit(2)))
            if ters:
                if len(ters) == 2:
                    new, old = ters[0].ter_value, ters[1].ter_value
                    lines.append(CostChange(direction="same" if new == old else "up" if new > old else "down",
                                            from_value=plain(old,2), to=plain(new,2)))
                break
        if not lines and not held:
            return Unavailable()
        if not lines and previous is None:
            return Unavailable(reason="no_previous_month")
        return WhatChanged(month=chosen, previous_month=previous, lines=lines)
