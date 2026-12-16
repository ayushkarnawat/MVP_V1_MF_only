"""Stored market lists. Only reference rows enter the short-lived cache."""
import re
from collections import OrderedDict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo
from time import monotonic
from threading import Lock
from typing import Literal
from uuid import UUID
from weakref import WeakKeyDictionary

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_serializer, model_serializer
from sqlalchemy import String, and_, case, cast, func, or_, select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics as Metrics
from app.models.user import HouseholdMember
from app.services.explore.category_explainers import Explainer, explainer_for
from app.services.explore.category_groups import CATEGORY_GROUPS, CategoryGroup, group_for
from app.services.explore.held import _held_members, held_by, held_scheme_ids, resolve_scope
from app.services.explore.history_status import SHORT_HISTORY, HistoryStatus, nav_counts
from app.services.classifier_overrides import overrides_for
from app.services.fund_classification import classify_fund, legacy_bucket
from app.services.fund_page.risk_bands import band_for
from app.services.fund_page.schemas import plain
from app.services.settings import get_setting
from app.services.analytics.scorer_v2.visibility import score_visible as scores_visible

Plan = Literal["direct", "regular"]
Measure = Literal["ret_3y", "ret_1y", "ret_5y", "risk_adjusted"]
SORT_COLUMNS = {
    "name": Metrics.name, "ret_1y": Metrics.ret_1y, "ret_3y": Metrics.ret_3y,
    "ret_5y": Metrics.ret_5y, "size": Metrics.aum, "cost": Metrics.ter,
    "risk_adjusted": Metrics.sharpe_3y, "volatility": Metrics.volatility_3y,
    "rank": Metrics.cat_rank, "score": Metrics.score,
}


# Returns, TER and stored volatility use percent points, never fractions.
class Row(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    scheme_id: UUID
    name: str
    amc_name: str
    category_key: str | None = None
    plan_type: str | None = None
    option_kind: str | None = None
    nav: Decimal | None = None
    nav_date: date | None = None
    ret_1y: Decimal | None = None
    ret_3y: Decimal | None = None
    ret_5y: Decimal | None = None
    aum: Decimal | None = None
    ter: Decimal | None = None
    sharpe_3y: Decimal | None = None
    rank: int | None = None
    score: Decimal | None = None
    held: bool = False
    held_by_other_members: list[str] = Field(default_factory=list)
    data_flags: list[str] = Field(default_factory=list)
    # Additive (15 Dec 2026): set only on a fund with too little price history (history_status.py). On the
    # wire a row with enough history leaves the key out, so every existing row contract stays byte-identical.
    history_status: HistoryStatus | None = None

    @field_serializer("nav", "aum", "ter", "ret_1y", "ret_3y", "ret_5y", "sharpe_3y", "score", when_used="json")
    def decimal_string(self, value, info):
        return plain(value, 4 if info.field_name in ("nav", "aum", "ter") else 6) if value is not None else None

    @model_serializer(mode="wrap")
    def _omit_empty_history(self, handler, info):
        data = handler(self)
        if info.mode_is_json() and isinstance(data, dict) and data.get("history_status", ...) is None:
            data.pop("history_status")
        return data


class Variant(BaseModel):
    scheme_id: UUID
    name: str
    amc_name: str
    plan: Plan | None
    option: Literal["growth", "idcw_payout", "idcw_reinvest", "bonus", "other"]
    ret_1y: Decimal | None
    ret_3y: Decimal | None
    held: bool
    rank_scope: Literal["this_list", "other_plan", "not_ranked"]

    @field_serializer("ret_1y", "ret_3y", when_used="json")
    def decimal_string(self, value):
        return plain(value, 6) if value is not None else None


class ListRow(Row):
    holdings_as_of: date | None = None
    risk_band: Literal["Low", "Moderate", "High"] | None = None
    risk_tone: Literal["pos", "warn", "neg"] | None = None
    variants: list[Variant] = Field(default_factory=list)


class Sibling(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    scheme_id: UUID
    name: str
    amc_name: str
    plan_type: str | None
    option_kind: str | None
    ret_1y: Decimal | None
    ret_3y: Decimal | None


class StoredRow(Row):
    family_key: str | None = None
    volatility_3y: Decimal | None = None
    holdings_as_of: date | None = None
    category_raw: str | None = None
    is_index_fund: bool
    eligibility: str
    first_nav_date: date | None = None
    cat_rank: int | None = None
    cat_size: int | None = None
    peer_flag: str | None = None
    flags: list[str] | None = None
    missing_inputs: list[str] | None = None
    source_nav_date: date | None = None
    benchmark_key: str | None = None
    computed_at: datetime


class Envelope(BaseModel):
    as_of: date | None = None
    computed_at: datetime | None = None
    category: str | None = None
    plan: Plan = "direct"
    stale: bool = False


class FundList(Envelope):
    rows: list[ListRow] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 25


class CategoryFundList(FundList):
    explainer: Explainer | None = None


class Summary(BaseModel):
    key: str
    name: str
    fund_count: int
    average_ret_3y: Decimal | None = None
    total_aum: Decimal | None = None
    data_flags: list[str] = Field(default_factory=list)

    @field_serializer("average_ret_3y", "total_aum", when_used="json")
    def decimal_string(self, value, info):
        return plain(value, 4 if info.field_name == "total_aum" else 6) if value is not None else None


class Directory(Envelope):
    rows: list[Summary] = Field(default_factory=list)


class CategorySummary(Summary):
    held_count: int = 0
    group: str = "other"
    criterion: Measure = "ret_3y"
    top_funds: list[Row] = Field(default_factory=list)
    notes: list[Literal["young_fund", "index_fund"]] = Field(default_factory=list)


class Categories(Envelope):
    rows: list[CategorySummary] = Field(default_factory=list)
    groups: list[CategoryGroup] = Field(default_factory=lambda: list(CATEGORY_GROUPS))
    unknown_categories: list[str] = Field(default_factory=list)


class Snapshot(BaseModel):
    siblings: dict[str, list[Sibling]] = Field(default_factory=dict)
    rows: list[StoredRow]
    total: int
    as_of: date | None
    computed_at: datetime | None


_cache = WeakKeyDictionary()
_cache_lock = Lock()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def key_for(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _visible(plan: str | None = None):
    flags = func.lower(func.coalesce(cast(Metrics.flags, String), ""))
    name = func.lower(Metrics.name)
    return (Metrics.is_live.is_(True), *((Metrics.plan_type == plan,) if plan is not None else ()),
            ~name.like("%segregated%"), ~name.like("%side_pocket%"),
            ~flags.like("%segregated%"), ~flags.like("%side_pocket%"),
            ~Metrics.eligibility.in_(("side_pocket", "segregated", "is_segregated")))


def _validate(plan: str, sort: str, dir: str, page: int, size: int) -> None:
    if plan not in ("direct", "regular") or sort not in SORT_COLUMNS or dir not in ("asc", "desc") or not 1 <= page <= 10000 or not 25 <= size <= 50:
        raise HTTPException(422, "Invalid list parameters.")


def _siblings(db: Session, rows: list[StoredRow]) -> dict[str, list[Sibling]]:
    result: dict[str, list[Sibling]] = {}
    families = {row.family_key for row in rows if row.family_key is not None}
    if families:
        query = select(Metrics.family_key, Metrics.scheme_id, Metrics.name, Metrics.amc_name,
                       Metrics.plan_type, Metrics.option_kind, Metrics.ret_1y, Metrics.ret_3y).where(
                           Metrics.family_key.in_(families), *_visible())
        for sibling in db.execute(query):
            result.setdefault(sibling.family_key, []).append(Sibling.model_validate(sibling))
    return result


def _read(db: Session, kind: str, key: str | None, plan: str, sort: str = "ret_3y",
          dir: str = "desc", page: int = 1, size: int | None = 25, group: str | None = None, q: str | None = None) -> Snapshot:
    where = list(_visible(plan))
    if kind == "category":
        where.append(Metrics.category_key == key)
        if group is not None:
            candidates = db.execute(select(Metrics.scheme_id, Metrics.category_raw, Metrics.name,
                                           Metrics.benchmark_key).where(*where))
            ids = [row.scheme_id for row in candidates
                   if group_for(row.category_raw, row.name, row.benchmark_key) == group]
            where.append(Metrics.scheme_id.in_(ids))
    elif kind == "amc":
        names = db.scalars(select(Metrics.amc_name).distinct())
        where.append(Metrics.amc_name.in_([name for name in names if key_for(name) == key or name == key]))
    metadata = db.execute(select(func.count(), func.min(Metrics.source_nav_date),
                                 func.min(Metrics.computed_at), func.max(Metrics.computed_at))
                          .select_from(Metrics).where(*where)).one()
    cache_key = (kind, key, plan, sort, dir, page, size, group, tuple(metadata))
    tick = monotonic()
    if q is None:
        with _cache_lock:
            cache = _cache.setdefault(db.get_bind(), OrderedDict())
            cached = cache.get(cache_key)
            if cached is not None and tick - cached[0] < 60:
                cache.move_to_end(cache_key)
                return cached[1].model_copy(deep=True)
    total = metadata[0]
    if q is not None:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        where.append(func.lower(Metrics.name).like(f"%{escaped}%", escape="\\"))
        total = db.scalar(select(func.count()).select_from(Metrics).where(*where))
    column = SORT_COLUMNS[sort]
    if sort in ("rank", "score"):
        eligible = and_(Metrics.option_kind == "growth", Metrics.eligibility == "ok",
                        Metrics.is_index_fund.is_(False),
                        or_(Metrics.peer_flag.is_(None), Metrics.peer_flag != "not_ranked"),
                        or_(Metrics.cat_size.is_(None), Metrics.cat_size >= 6))
        column = case((eligible, column), else_=None)
    order = column.asc() if dir == "asc" else column.desc()
    query = select(Metrics).where(*where).order_by(order.nulls_last(), Metrics.scheme_id)
    if size is not None:
        query = query.offset((page - 1) * size).limit(size)
    result = Snapshot(rows=[StoredRow.model_validate(row) for row in db.scalars(query)],
                      total=total, as_of=metadata[1],
                      computed_at=_utc(metadata[2]) if metadata[2] else None)
    if size is not None:
        result.siblings = _siblings(db, result.rows)
    if q is None:
        with _cache_lock:
            cache = _cache.setdefault(db.get_bind(), OrderedDict())
            cache[cache_key] = (tick, result.model_copy(deep=True))
            while len(cache) > 128:
                cache.popitem(last=False)
    return result


def _envelope(snapshot: Snapshot, plan: Plan, now: datetime, category: str | None = None) -> dict:
    return dict(as_of=snapshot.as_of, computed_at=snapshot.computed_at, category=category, plan=plan,
                stale=snapshot.computed_at is None or _utc(now) - snapshot.computed_at > timedelta(hours=36))


_IST = ZoneInfo("Asia/Kolkata")
# Flags the Scorer writes into the stored row; they say how a score was built, so they stay hidden with the score.
_SCORER_FLAGS = ("provisional", "pe_data_check", "low_confidence")


def ist_today(now: datetime) -> date:
    """Flag and staleness settings take effect on the IST calendar day, not the UTC one."""
    return _utc(now).astimezone(_IST).date()


def _scorer_flag(flag: str) -> bool:
    return flag in _SCORER_FLAGS or flag.startswith("data_incomplete:")


def _data_flags(row: StoredRow, score_visible: bool = False) -> list[str]:
    stored = [flag for flag in (row.flags or []) if score_visible or not _scorer_flag(flag)]
    return list(dict.fromkeys(stored + (row.missing_inputs or []) +
                             ([row.eligibility] if row.eligibility != "ok" else [])))


def _member_for(db: Session, user_id: UUID, scope: str) -> HouseholdMember | None:
    return resolve_scope(db, user_id, scope)


def _scope_held(db: Session, user_id: UUID, scope: str) -> frozenset[UUID]:
    member = _member_for(db, user_id, scope)
    if member is None:
        return held_scheme_ids(db, user_id)
    members = _held_members(user_id).subquery()
    return frozenset(db.scalars(select(members.c.scheme_id).where(members.c.member_id == member.id)))


def _decorate(db: Session, user_id: UUID, rows: list[StoredRow], now: datetime,
              page_key: str, scope: str, *, held: frozenset[UUID] | None = None,
              siblings: dict[str, list[Sibling]] | None = None) -> list[Row]:
    member = _member_for(db, user_id, scope)
    ids = [row.scheme_id for row in rows]
    names = held_by(db, user_id, ids) if member else {}
    if held is None:
        if member:
            sibling_ids = [s.scheme_id for family in (siblings or {}).values() for s in family]
            members = _held_members(user_id, ids + sibling_ids).subquery()
            held = frozenset(db.scalars(select(members.c.scheme_id).where(members.c.member_id == member.id)))
        else:
            held = held_scheme_ids(db, user_id)
    overrides = overrides_for(db, on=ist_today(now)) if siblings is not None else {}
    # AMC lists use the category rank flag because settings.py has no AMC key.
    rank_visible = get_setting(db, f"explore.rank_visible.{page_key}", False, on=ist_today(now))
    score_visible = scores_visible(db, ist_today(now))
    # Only the funds the metrics job marked short are counted; one grouped read over their few prices.
    short = nav_counts(db, [r.scheme_id for r in rows if r.eligibility == SHORT_HISTORY], ist_today(now))
    result = []
    for stored in rows:
        data = stored.model_dump(include=set(Row.model_fields))
        if stored.eligibility == SHORT_HISTORY:
            count, first = short.get(stored.scheme_id, (0, None))
            data["history_status"] = HistoryStatus(sufficient=False, nav_days=count, since=first)
        eligible = (stored.option_kind == "growth" and stored.eligibility == "ok" and
                    not stored.is_index_fund and stored.peer_flag != "not_ranked" and
                    (stored.cat_size is None or stored.cat_size >= 6))
        data.update(rank=stored.cat_rank if rank_visible and eligible else None,
                    score=stored.score if score_visible and eligible else None,
                    held=stored.scheme_id in held, data_flags=_data_flags(stored, score_visible),
                    held_by_other_members=names.get(stored.scheme_id, []) if stored.scheme_id not in held else [])
        if siblings is None:
            result.append(Row(**data))
            continue
        band = None
        if stored.volatility_3y is not None:
            fund_class = legacy_bucket(classify_fund(stored.category_raw, stored.name,
                                       override=overrides.get(stored.scheme_id)))
            if fund_class == "Equity":
                band = band_for("volatility", stored.volatility_3y, fund_class)
        variants = []
        for sibling in siblings.get(stored.family_key, []):
            if sibling.scheme_id == stored.scheme_id:
                continue
            plan = sibling.plan_type if sibling.plan_type in ("direct", "regular") else None
            option = sibling.option_kind or "other"
            rank_scope = ("not_ranked" if option != "growth" or plan is None else
                          "this_list" if plan == stored.plan_type else "other_plan")
            variants.append(Variant(scheme_id=sibling.scheme_id, name=sibling.name, amc_name=sibling.amc_name,
                plan=plan, option=option, ret_1y=sibling.ret_1y, ret_3y=sibling.ret_3y,
                held=sibling.scheme_id in held, rank_scope=rank_scope))
        variants.sort(key=lambda v: (v.option != "growth", {"direct": 0, "regular": 1}.get(v.plan, 2),
                                     v.option, str(v.scheme_id)))
        result.append(ListRow(**data, holdings_as_of=stored.holdings_as_of,
                              risk_band=band[0] if band else None, risk_tone=band[1] if band else None,
                              variants=variants))
    return result


def _funds(db: Session, user_id: UUID, kind: str, key: str, *, plan: Plan = "direct",
           sort: str = "ret_3y", dir: str = "desc", page: int = 1, size: int = 25,
           scope: str = "family", group: str | None = None, q: str | None = None, now: datetime) -> FundList:
    _validate(plan, sort, dir, page, size)
    if q is not None:
        q = q.strip()
        if kind != "category" or not 2 <= len(q) <= 60:
            raise HTTPException(422, "Invalid list parameters.")
        q = " ".join(q.split()).lower()
    if sort in ("rank", "score"):
        setting = "explore.rank_visible.category" if sort == "rank" else "explore.score_visible"
        if not (scores_visible(db, ist_today(now)) if setting == "explore.score_visible" else
                get_setting(db, setting, False, on=ist_today(now))):
            raise HTTPException(422, "Sort is unavailable.")
    snapshot = _read(db, kind, key, plan, sort, dir, page, size, group, q)
    return FundList(**_envelope(snapshot, plan, now, key if kind == "category" else None),
                    rows=_decorate(db, user_id, snapshot.rows, now, "category", scope, siblings=snapshot.siblings),
                    total=snapshot.total, page=page, size=size)


def category_funds(db: Session, user_id: UUID, category_key: str, *, now: datetime, **kwargs) -> CategoryFundList:
    funds = _funds(db, user_id, "category", category_key, now=now, **kwargs)
    raw = db.scalar(select(Metrics.category_raw).where(
        Metrics.category_key == category_key, Metrics.category_raw.is_not(None))
        .order_by(Metrics.scheme_id).limit(1))
    return CategoryFundList(**funds.model_dump(),
                            explainer=explainer_for(db, category_key, raw, on=ist_today(now)))


def amc_funds(db: Session, user_id: UUID, amc_key: str, *, now: datetime, **kwargs) -> FundList:
    return _funds(db, user_id, "amc", amc_key, now=now, **kwargs)


def _summaries(rows: list[StoredRow], kind: str, score_visible: bool = False) -> list[Summary]:
    grouped: dict[str, list[StoredRow]] = {}
    for row in rows:
        key = row.category_key if kind == "category" else key_for(row.amc_name)
        if key:
            grouped.setdefault(key, []).append(row)
    summaries = []
    for key, funds in sorted(grouped.items()):
        returns = [r.ret_3y for r in funds if r.option_kind == "growth" and r.ret_3y is not None and
                   r.first_nav_date is not None and r.source_nav_date is not None and
                   r.first_nav_date <= _years_ago(r.source_nav_date, 3)]
        sizes = [r.aum for r in funds if r.aum is not None]
        summaries.append(Summary(key=key, name=(funds[0].category_raw or key) if kind == "category" else funds[0].amc_name,
                                 fund_count=len(funds), average_ret_3y=sum(returns, Decimal(0)) / len(returns) if returns else None,
                                 total_aum=sum(sizes, Decimal(0)) if sizes else None,
                                 data_flags=list(dict.fromkeys(flag for row in funds for flag in _data_flags(row, score_visible)))))
    return summaries


def _years_ago(on: date, years: int) -> date:
    try:
        return on.replace(year=on.year - years)
    except ValueError:
        return on.replace(year=on.year - years, day=28)


def _top_selection(rows: list[StoredRow], measure: Measure, n: int) -> tuple[list[StoredRow], list[str]]:
    if measure not in ("ret_1y", "ret_3y", "ret_5y", "risk_adjusted") or not 1 <= n <= 50:
        raise HTTPException(422, "Invalid top funds parameters.")
    years = {"ret_1y": 1, "ret_3y": 3, "ret_5y": 5, "risk_adjusted": 3}[measure]
    field = "sharpe_3y" if measure == "risk_adjusted" else measure
    selected = []
    notes = set()
    for row in rows:
        if row.option_kind != "growth":
            continue
        if (row.category_raw or row.category_key or "").strip().casefold() == "elss":
            continue
        young = row.first_nav_date is None or row.source_nav_date is None or row.first_nav_date > _years_ago(row.source_nav_date, years)
        if young:
            notes.add("young_fund")
        if row.is_index_fund:
            notes.add("index_fund")
        if young or row.is_index_fund or getattr(row, field) is None:
            continue
        selected.append(row)
    selected.sort(key=lambda row: (-getattr(row, field), row.scheme_id))
    return selected[:n], [code for code in ("young_fund", "index_fund") if code in notes]


def top_funds(db: Session, category_key: str, plan: Plan = "direct", measure: Measure = "ret_3y", n: int = 5) -> list[Row]:
    _validate(plan, "ret_3y", "desc", 1, 25)
    snapshot = _read(db, "category", category_key, plan, size=None)
    rows, _ = _top_selection(snapshot.rows, measure, n)
    return [Row(**row.model_dump(include=set(Row.model_fields), exclude={"score", "rank", "data_flags"}),
                score=None, rank=None, data_flags=_data_flags(row)) for row in rows]  # top picks carry no score, so Scorer flags stay hidden


def categories(db: Session, user_id: UUID, *, plan: Plan = "direct", now: datetime,
               measure: Measure = "ret_3y", scope: str = "family") -> Categories:
    _validate(plan, "ret_3y", "desc", 1, 25)
    snapshot = _read(db, "all", None, plan, size=None)
    _top_selection([], measure, 5)
    grouped: dict[tuple[str, str], list[StoredRow]] = {}
    unknown = set()
    for row in snapshot.rows:
        group = group_for(row.category_raw, row.name, row.benchmark_key)
        if group == "other":
            unknown.add(row.category_raw or row.category_key or "unknown")
        if row.category_key:
            grouped.setdefault((group, row.category_key), []).append(row)
    summaries = []
    selections = []
    for (group, key), funds in sorted(grouped.items()):
        summary = _summaries(funds, "category", scores_visible(db, ist_today(now)))[0]
        top, notes = _top_selection(funds, measure, 5)
        summaries.append(CategorySummary(**summary.model_dump(), group=group, criterion=measure, notes=notes))
        selections.append(top)
    # Count held families across all plans and options after the cached reference read.
    held = _scope_held(db, user_id, scope)
    held_funds: dict[str, set[str | UUID]] = {}
    if held:
        query = select(Metrics.category_key, Metrics.family_key, Metrics.scheme_id).where(
            Metrics.scheme_id.in_(held), *_visible())
        for category_key, family_key, scheme_id in db.execute(query):
            if category_key is not None:
                held_funds.setdefault(category_key, set()).add(family_key if family_key is not None else scheme_id)
    for summary in summaries:
        summary.held_count = len(held_funds.get(summary.key, ()))
    decorated = iter(_decorate(db, user_id, [r for selected in selections for r in selected], now, "home", scope, held=held))
    for summary, selected in zip(summaries, selections):
        summary.top_funds = [next(decorated) for _ in selected]
    return Categories(**_envelope(snapshot, plan, now), rows=summaries, unknown_categories=sorted(unknown))


def amcs(db: Session, *, plan: Plan = "direct", now: datetime) -> Directory:
    _validate(plan, "ret_3y", "desc", 1, 25)
    snapshot = _read(db, "all", None, plan, size=None)
    return Directory(**_envelope(snapshot, plan, now), rows=_summaries(snapshot.rows, "amc", scores_visible(db, ist_today(now))))
