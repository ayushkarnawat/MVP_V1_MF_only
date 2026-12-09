"""Uncached, allow-listed filters over stored market metrics."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics as Metrics
from app.services.classifier_overrides import overrides_for
from app.services.explore import lists
from app.services.fund_classification import classify_fund, legacy_bucket
from app.services.settings import get_setting
from app.services.analytics.scorer_v2.visibility import score_visible as scores_visible


@dataclass
class ScreenFilters:
    category: str | None = None
    amc: str | None = None
    plan: str = "direct"
    cost_max: Decimal | None = None
    size_min: Decimal | None = None
    ret3y_min: Decimal | None = None
    risk: str | None = None
    history_min: int | None = None
    sort: str = "ret_3y"
    dir: str = "desc"
    page: int = 1
    size: int = 25
    scope: str = "family"


class ScreenResult(lists.FundList):
    hint: Literal["loosen_filters", "no_funds"] | None = None
    applied_filters: list[str] = Field(default_factory=list)


def _validate(f: ScreenFilters) -> None:
    lists._validate(f.plan, f.sort, f.dir, f.page, f.size)
    if f.risk is not None and f.risk not in ("low", "moderate", "high"):
        raise HTTPException(422, "Invalid risk band.")
    if f.history_min is not None and (type(f.history_min) is not int or not 1 <= f.history_min <= 30):
        raise HTTPException(422, "Invalid history minimum.")
    for name, minimum, maximum in (("cost_max", 0, 10), ("size_min", 0, 10_000_000), ("ret3y_min", -100, 500)):
        value = getattr(f, name)
        if value is None:
            continue
        try:
            value = Decimal(value)
            valid = value.is_finite() and value >= minimum and (maximum is None or value <= maximum)
        except (InvalidOperation, TypeError, ValueError):
            valid = False
        if not valid:
            raise HTTPException(422, f"Invalid {name}.")


def screen(db: Session, user_id: UUID, f: ScreenFilters, *, now: datetime) -> ScreenResult:
    _validate(f)
    if f.sort in ("rank", "score"):
        setting = "explore.rank_visible.screener" if f.sort == "rank" else "explore.score_visible"
        if not (scores_visible(db, lists.ist_today(now)) if setting == "explore.score_visible" else
                get_setting(db, setting, False, on=lists.ist_today(now))):
            raise HTTPException(422, "Sort is unavailable.")
    visible = lists._visible(f.plan)
    where = list(visible)
    applied = [name for name in ("category", "amc", "cost_max", "size_min", "ret3y_min", "risk", "history_min")
               if getattr(f, name) is not None]
    if f.category is not None:
        where.append(Metrics.category_key == f.category)
    if f.amc is not None:
        names = db.scalars(select(Metrics.amc_name).distinct())
        where.append(Metrics.amc_name.in_([name for name in names if lists.key_for(name) == f.amc or name == f.amc]))
    for name, column, minimum in (("cost_max", Metrics.ter, False), ("ret3y_min", Metrics.ret_3y, True)):
        value = getattr(f, name)
        if value is not None:
            where.append(column >= value if minimum else column <= value)
    if f.size_min is not None:
        # size_min arrives in crore (S5 slider); aum is stored in rupees lakh as AMFI sends it (owner, 8 Dec): 1 crore = 100 lakh.
        where.append(Metrics.aum >= f.size_min * 100)
    if f.history_min is not None:
        where.append(Metrics.history_days >= f.history_min * 365)
    # Stored volatility uses equity bands; these are not debt-aware, hence equity-only below.
    if f.risk == "low":
        where.append(Metrics.volatility_3y < Decimal("12"))
    elif f.risk == "moderate":
        where.append(Metrics.volatility_3y.between(Decimal("12"), Decimal("18")))
    elif f.risk == "high":
        where.append(Metrics.volatility_3y > Decimal("18"))
    if f.risk is not None:
        # The bands are equity bands, so the filter is equity-only (item 14): the same classifier and
        # overrides lists._decorate uses for risk_band. Classification is Python-side, so narrow to ids.
        overrides = overrides_for(db, on=lists.ist_today(now))
        candidates = db.execute(select(Metrics.scheme_id, Metrics.category_raw, Metrics.name).where(*where)).all()
        where.append(Metrics.scheme_id.in_([
            sid for sid, category_raw, name in candidates
            if legacy_bucket(classify_fund(category_raw, name, override=overrides.get(sid))) == "Equity"]))
    total = db.scalar(select(func.count()).select_from(Metrics).where(*where))
    metadata = db.execute(select(func.min(Metrics.source_nav_date), func.min(Metrics.computed_at)).where(*visible)).one()
    column = lists.SORT_COLUMNS[f.sort]
    if f.sort in ("rank", "score"):
        # Keep this eligibility expression in step with lists._read.
        eligible = and_(Metrics.option_kind == "growth", Metrics.eligibility == "ok",
                        Metrics.is_index_fund.is_(False),
                        or_(Metrics.peer_flag.is_(None), Metrics.peer_flag != "not_ranked"),
                        or_(Metrics.cat_size.is_(None), Metrics.cat_size >= 6))
        column = case((eligible, column), else_=None)
    order = column.asc() if f.dir == "asc" else column.desc()
    query = select(Metrics).where(*where).order_by(order.nulls_last(), Metrics.scheme_id).offset((f.page - 1) * f.size).limit(f.size)
    rows = [lists.StoredRow.model_validate(row) for row in db.scalars(query)]
    siblings = lists._siblings(db, rows)
    snapshot = lists.Snapshot(rows=rows, total=total, as_of=metadata[0],
                              computed_at=lists._utc(metadata[1]) if metadata[1] else None)
    return ScreenResult(**lists._envelope(snapshot, f.plan, now, f.category),
                        rows=lists._decorate(db, user_id, rows, now, "screener", f.scope, siblings=siblings),
                        total=total, page=f.page, size=f.size, applied_filters=applied,
                        hint=("loosen_filters" if applied else "no_funds") if total == 0 else None)
