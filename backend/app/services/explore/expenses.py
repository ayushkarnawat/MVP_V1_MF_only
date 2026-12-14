"""Expense history and a stated arithmetic illustration from reference data."""
from datetime import date, datetime, timezone
from decimal import Decimal
from statistics import median
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, Scheme, SchemeTer
from app.services.explore.benchmarks import ter_gap_bps
from app.services.explore.peer_rule import peer_flag
from app.services.fund_page.schemas import VariantOut, plain
from app.services.fund_page.summary import _scheme_variants

LONG_RUN_PRINCIPAL = Decimal("1000000")
LONG_RUN_YEARS = 15
LONG_RUN_GROSS_PCT = Decimal("12")
Plan = Literal["direct", "regular"]


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["no_ter_history"] = "no_ter_history"


class TerPoint(BaseModel):
    month: date
    ter: str


class PlanHistory(BaseModel):
    scheme_id: UUID
    latest: str
    latest_month: date
    series: list[TerPoint]


class CategoryExpense(BaseModel):
    plan: Plan | None
    pool_size: int = 0
    median: str | None = None
    gap_bps: str | None = None
    reason: Literal["metrics_not_ready", "pool_under_minimum"] | None = None


class ExpenseChange(BaseModel):
    value: str | None = None
    reason: Literal["history_under_12_months"] | None = "history_under_12_months"


class LongRunLine(BaseModel):
    key: Literal["this_fund", "category_median", "other_plan"]
    plan: Plan
    ter: str
    end_value: str


class LongRun(BaseModel):
    principal: str
    years: int
    gross_return_pct: str
    note: Literal["illustration_not_forecast"] = "illustration_not_forecast"
    lines: list[LongRunLine]


class ExpenseHistory(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    plan: Plan | None
    as_of: date
    computed_at: datetime
    direct: PlanHistory | None
    regular: PlanHistory | None
    history_from: date | None
    history_months: int
    category: CategoryExpense
    change_12m: ExpenseChange
    long_run: LongRun | None
    long_run_reason: Literal["plan_or_ter_unknown"] | None


def _plan_series(
    scheme: Scheme, plan: Plan, variants: list[VariantOut], rows: dict[UUID, list[SchemeTer]],
) -> PlanHistory | None:
    candidates = [variant for variant in variants if variant.plan == plan and rows.get(UUID(variant.scheme_id))]
    if scheme.plan_type is not None and scheme.plan_type.value == plan and rows.get(scheme.id):
        sid = scheme.id
    elif candidates:
        candidates.sort(key=lambda variant: (
            variant.option != "growth", -len(rows[UUID(variant.scheme_id)]), variant.scheme_id,
        ))
        sid = UUID(candidates[0].scheme_id)
    else:
        return None
    series = [TerPoint(month=row.reference_period, ter=plain(row.ter_value, 2)) for row in rows[sid]]
    return PlanHistory(scheme_id=sid, latest=series[-1].ter, latest_month=series[-1].month, series=series)


def _category(
    db: Session, scheme: Scheme, plan: Plan | None, variants: list[VariantOut],
    own: PlanHistory | None, today: date,
) -> CategoryExpense:
    metrics = db.get(ExploreFundMetrics, scheme.id)
    if metrics is None:
        for variant in variants:
            if variant.plan == plan and variant.option == "growth":
                metrics = db.get(ExploreFundMetrics, UUID(variant.scheme_id))
                if metrics is not None:
                    break
    if metrics is None:
        return CategoryExpense(plan=plan, reason="metrics_not_ready")
    pool = list(db.scalars(select(ExploreFundMetrics.ter).where(
        ExploreFundMetrics.category_key == metrics.category_key,
        ExploreFundMetrics.plan_type == plan,
        ExploreFundMetrics.is_live.is_(True), ExploreFundMetrics.eligibility == "ok",
        ExploreFundMetrics.option_kind == "growth", ExploreFundMetrics.is_index_fund.is_(False),
        ExploreFundMetrics.ter.isnot(None),
    )))
    if peer_flag(len(pool), db=db, on=today) == "not_ranked":
        return CategoryExpense(plan=plan, pool_size=len(pool), reason="pool_under_minimum")
    middle = median(pool)
    gap = metrics.ter_gap_bps
    if gap is None and own is not None:
        gap = ter_gap_bps(Decimal(own.latest), middle)
    return CategoryExpense(plan=plan, pool_size=len(pool), median=plain(middle, 4),
                           gap_bps=plain(gap, 2) if gap is not None else None)


def _line(key: Literal["this_fund", "category_median", "other_plan"], plan: Plan, ter: str) -> LongRunLine:
    end_value = LONG_RUN_PRINCIPAL * (
        Decimal("1") + LONG_RUN_GROSS_PCT / Decimal("100") - Decimal(ter) / Decimal("100")
    ) ** LONG_RUN_YEARS
    return LongRunLine(key=key, plan=plan, ter=ter, end_value=plain(end_value, 0))


def expense_history(
    db: Session, scheme_id: UUID, *, now: datetime | None = None,
) -> ExpenseHistory | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, "Scheme not found.")
    plan = scheme.plan_type.value if scheme.plan_type is not None else None
    variants = _scheme_variants(db, scheme)
    ids = {UUID(variant.scheme_id) for variant in variants} | {scheme_id}
    rows: dict[UUID, list[SchemeTer]] = {}
    for row in db.scalars(select(SchemeTer).where(
        SchemeTer.scheme_id.in_(ids), SchemeTer.ter_value.isnot(None),
    ).order_by(SchemeTer.reference_period)):
        rows.setdefault(row.scheme_id, []).append(row)
    direct = _plan_series(scheme, "direct", variants, rows)
    regular = _plan_series(scheme, "regular", variants, rows)
    if direct is None and regular is None:
        return Unavailable()
    months = {point.month for series in (direct, regular) if series for point in series.series}
    own = {"direct": direct, "regular": regular}.get(plan)
    category = _category(db, scheme, plan, variants, own, now.date())
    change = ExpenseChange()
    long_run = None
    if own is not None:
        earlier = own.latest_month.replace(year=own.latest_month.year - 1)
        previous = next((point for point in own.series if point.month == earlier), None)
        if previous is not None:
            change = ExpenseChange(value=plain(Decimal(own.latest) - Decimal(previous.ter), 2), reason=None)
        lines = [_line("this_fund", plan, own.latest)]
        if category.median is not None:
            lines.append(_line("category_median", plan, category.median))
        other_plan: Plan = "regular" if plan == "direct" else "direct"
        other = regular if other_plan == "regular" else direct
        if other is not None:
            lines.append(_line("other_plan", other_plan, other.latest))
        long_run = LongRun(principal=plain(LONG_RUN_PRINCIPAL, 0), years=LONG_RUN_YEARS,
                          gross_return_pct=plain(LONG_RUN_GROSS_PCT, 0), lines=lines)
    return ExpenseHistory(
        scheme_id=scheme_id, plan=plan, as_of=now.date(), computed_at=now,
        direct=direct, regular=regular, history_from=min(months) if months else None,
        history_months=len(months), category=category, change_12m=change, long_run=long_run,
        long_run_reason="plan_or_ter_unknown" if long_run is None else None,
    )
