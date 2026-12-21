"""Debt peer levels and risk cutoffs derived only from stored NAVs."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
from statistics import median
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, DebtPeerStats, NavHistory, Scheme
from app.services.admin.settings_admin import SETTING_SPECS, SettingSpec, register_setting_spec
from app.services.analytics.scheme_universe import _is_growth_option, canonical_category
from app.services.analytics.risk_metrics import years_ago
from app.services.fund_classification import AssetClass, DebtType, classify_fund
from app.services.classifier_overrides import overrides_for

if "debt.peer_min_funds" not in SETTING_SPECS:
    register_setting_spec("debt.peer_min_funds", SettingSpec("int", 1, 1000, 6))


def peer_group_state(count: int, minimum: int) -> Literal["hidden", "small", "ok"]:
    return "hidden" if count < minimum else "small" if count < 10 else "ok"


def debt_thresholds(
    db: Session, debt_type: DebtType, plan_type: SchemePlanType, metric: str,
    *, minimum: int = 6,
) -> tuple[Decimal, Decimal] | None:
    row = db.scalars(select(DebtPeerStats).where(
        DebtPeerStats.debt_type == debt_type.value,
        DebtPeerStats.plan_type == plan_type.value,
        DebtPeerStats.metric == metric,
    ).order_by(DebtPeerStats.as_of.desc()).limit(1)).first()
    if row is None or peer_group_state(row.funds, minimum) == "hidden":
        return None
    return row.p33, row.p67


def _growth_representatives(schemes) -> list:
    """One Growth series per fund. IDCW/bonus NAVs drop at each payout and would distort the level and the
    fund count, so they are left out, the same rule `get_category_peers` applies (reused, not duplicated)."""
    funds: dict[tuple[str, str], list] = {}
    for s in schemes:
        base = " ".join((s.base_name or s.name.split(" - ", 1)[0]).lower().split())
        funds.setdefault((s.amc_name, base), []).append(s)
    reps = []
    for (_, base), members in funds.items():
        growth = [s for s in members if _is_growth_option(s, None, base)]
        if growth:
            reps.append(min(growth, key=lambda s: s.amfi_code or ""))
    return reps


def peer_median_levels(db: Session, category: str, plan_type: SchemePlanType,
                       start: date, end: date, *, on: date | None = None) -> tuple[list[tuple[date, Decimal]], int]:
    category = canonical_category(category)
    overrides = overrides_for(db, on=on if on is not None else end)
    ids = [s.id for s in _growth_representatives(
        s for s in db.scalars(select(Scheme).where(Scheme.plan_type == plan_type))
        if canonical_category(s.sebi_category) == category
        and classify_fund(s.sebi_category, s.name, override=overrides.get(s.id)).asset_class == AssetClass.DEBT)]
    if not ids:
        return [], 0
    by_day = defaultdict(dict)
    for scheme_id, day, nav in db.execute(select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id.in_(ids), NavHistory.date >= start, NavHistory.date <= end,
    ).order_by(NavHistory.date)):
        by_day[day][scheme_id] = nav
    days = sorted(by_day)
    if len(days) < 2:
        return [], 0
    level = Decimal("100")
    levels = [(days[0], level)]
    contributors = set()
    for previous, day in zip(days, days[1:]):
        # A gap is neither a zero return nor a multi-day daily return.
        shared = {sid for sid in by_day[previous].keys() & by_day[day].keys()
                  if by_day[previous][sid] > 0 and by_day[day][sid] >= 0}
        if not shared:
            continue
        returns = [by_day[day][sid]/by_day[previous][sid]-1 for sid in shared]
        level *= 1+median(returns)
        levels.append((day, level))
        contributors.update(shared)
    return (levels, len(contributors)) if contributors else ([], 0)


def store_peer_median(db: Session, category: str, plan_type: SchemePlanType,
                      start: date, end: date) -> int:
    category = canonical_category(category)
    levels, _ = peer_median_levels(db, category, plan_type, start, end)
    name = f"peer_median:{category}:{plan_type.value}"
    db.execute(delete(BenchmarkIndexHistory).where(
        BenchmarkIndexHistory.index_name == name,
        BenchmarkIndexHistory.return_type == BenchmarkReturnType.PRICE,
        BenchmarkIndexHistory.date >= start, BenchmarkIndexHistory.date <= end,
    ))
    db.add_all([BenchmarkIndexHistory(index_name=name, date=day,
                return_type=BenchmarkReturnType.PRICE, value=value.quantize(Decimal(".000001")))
                for day, value in levels])
    db.flush()
    return len(levels)


def compute_debt_thresholds(db: Session, debt_type: DebtType, plan_type: SchemePlanType,
                            as_of: date) -> int:
    # Local import keeps the fund-page response and the peer reader independent.
    from app.services.fund_page.risk import daily_returns, max_drawdown, sample_std

    overrides = overrides_for(db, on=as_of)
    def is_type(s: Scheme) -> bool:
        fc = classify_fund(s.sebi_category, s.name, override=overrides.get(s.id))
        return fc.asset_class == AssetClass.DEBT and fc.debt_type == debt_type

    ids = [s.id for s in _growth_representatives(
        s for s in db.scalars(select(Scheme).where(Scheme.plan_type == plan_type)) if is_type(s))]
    history = defaultdict(list)
    if ids:
        for sid, day, nav in db.execute(select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
            NavHistory.scheme_id.in_(ids), NavHistory.date >= years_ago(as_of, 3),
            NavHistory.date <= as_of,
        ).order_by(NavHistory.date)):
            history[sid].append((day, nav))
    values = {"volatility": [], "max_drawdown": []}
    for rows in history.values():
        returns = daily_returns(rows)
        if len(returns) < 2:
            continue
        values["volatility"].append(sample_std(returns)*Decimal("252").sqrt()*100)
        values["max_drawdown"].append(-max_drawdown(rows))
    for metric, spread in values.items():
        key = (debt_type.value, plan_type.value, metric)
        row = db.get(DebtPeerStats, key)
        if not spread:
            if row is not None:
                db.delete(row)
            continue
        low, high = min(spread), max(spread)
        if row is None:
            row = DebtPeerStats(debt_type=key[0], plan_type=key[1], metric=metric)
            db.add(row)
        row.p33 = (low+(high-low)/3).quantize(Decimal(".000001"))
        row.p67 = (low+(high-low)*2/3).quantize(Decimal(".000001"))
        row.funds, row.as_of = len(spread), as_of
    db.flush()
    return len(values["volatility"])
