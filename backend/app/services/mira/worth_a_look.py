"""Worth a look (screen k4) and category list sorting (screen k5)."""
from __future__ import annotations

import asyncio
import bisect
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from statistics import median
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.folio import Folio
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.admin.degraded import record_degraded
from app.services.analytics.peer_median import _growth_representatives, peer_median_levels
from app.services.classifier_overrides import overrides_for
from app.services.analytics.scheme_universe import canonical_category
from app.services.dashboard.holdings import FifoState
from app.services.explore.fit import FitResult, portfolio_fit
from app.services.explore.held import held_scheme_ids
from app.services.explore.lists import category_funds
from app.services.fund_classification import AssetClass, classify_fund
from app.services.mira.errors import MiraError
from app.services.mira.growth import growth_twins
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_text import percent
from app.services.mira.own_limits import limit_names_fund, own_limits
from app.services.mira.schemas import Do, Open
from app.services.mira.scope_money import scope_money
from app.services.mira.skills.base import Figure, MemberIn, SkillContext
from app.services.mira.skills.overlap import compute_overlap
from app.services.mira.skills.portfolio import pack_scope
from app.services.mira.skills.shared import stored_holdings
from app.services.settings import flag_enabled

_ZERO = Decimal('0')
_IST = ZoneInfo('Asia/Kolkata')


@dataclass(frozen=True)
class Look:
    key: str
    slots: dict[str, str]
    rupees: Decimal
    do: Do | None = None


@dataclass(frozen=True)
class SortedFund:
    scheme_id: UUID
    name: str
    value: Decimal | None
    unit: str
    as_of: date | None
    overlap_pct: Decimal | None
    held: bool
    held_by_other_members: tuple[str, ...] = ()


@dataclass(frozen=True)
class SortListResult:
    category: str
    by: str
    as_of: date | None
    total: int
    funds: tuple[SortedFund, ...]
    note_key: str | None
    figures: tuple[Figure, ...]


def _nav_return_ann(rows: list[tuple[date, Decimal]], start: date, end: date) -> Decimal | None:
    if len(rows) < 2:
        return None
    dates = [d for d, _ in rows]
    idx_start = bisect.bisect_right(dates, start) - 1
    idx_end = bisect.bisect_right(dates, end) - 1
    if idx_start < 0 or idx_end <= idx_start:
        return None
    d0, v0 = rows[idx_start]
    d1, v1 = rows[idx_end]
    days = (d1 - d0).days
    if days < 365 or v0 <= _ZERO or v1 <= _ZERO:
        return None
    return ((v1 / v0) ** (Decimal('365') / Decimal(days)) - Decimal('1')) * Decimal('100')


def _latest_navs_on_or_before(
    db: Session,
    scheme_ids: list[UUID],
    on: date,
) -> dict[UUID, tuple[date, Decimal]]:
    if not scheme_ids:
        return {}
    latest_dates = (
        select(
            NavHistory.scheme_id.label('scheme_id'),
            func.max(NavHistory.date).label('max_date'),
        )
        .where(NavHistory.scheme_id.in_(scheme_ids), NavHistory.date <= on)
        .group_by(NavHistory.scheme_id)
        .subquery()
    )
    rows = db.execute(
        select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav)
        .join(
            latest_dates,
            (NavHistory.scheme_id == latest_dates.c.scheme_id)
            & (NavHistory.date == latest_dates.c.max_date),
        )
    ).all()
    return {sid: (d, nav) for sid, d, nav in rows}


def category_middle_return(
    db: Session,
    scheme: Scheme,
    start: date,
    end: date,
    *,
    years_held: Decimal,
    batch=None,
) -> Decimal | None:
    """Return the annualised category median return over [start, end] from stored prices."""
    category = canonical_category(scheme.sebi_category)
    classification = classify_fund(scheme.sebi_category, scheme.name)
    if classification.asset_class == AssetClass.DEBT and scheme.plan_type is not None:
        levels = (_debt_levels(scheme, start, end, batch) if batch is not None else
                  peer_median_levels(db, category, scheme.plan_type, start, end, on=end)[0])
        if len(levels) >= 2:
            days = (levels[-1][0] - levels[0][0]).days
            if days >= 365 and levels[0][1] > _ZERO:
                return ((levels[-1][1] / levels[0][1]) ** (Decimal('365') / Decimal(days)) - Decimal('1')) * Decimal('100')

    plan_str = scheme.plan_type.value if scheme.plan_type else None
    peer_ids = [
        s.id for s in (batch['schemes'] if batch is not None else db.scalars(
            select(Scheme).where(Scheme.is_active.is_(True), Scheme.option_kind == 'growth')
        ).all())
        if s.is_active and s.option_kind == 'growth'
        and canonical_category(s.sebi_category) == category
        and (plan_str is None or (s.plan_type and s.plan_type.value == plan_str))
        and s.id != scheme.id and 'close ended' not in (s.sebi_category or '').lower()
    ]
    if not peer_ids:
        return None

    start_navs = batch['navs'].get(start, {}) if batch is not None else _latest_navs_on_or_before(db, peer_ids, start)
    end_navs = batch['navs'].get(end, {}) if batch is not None else _latest_navs_on_or_before(db, peer_ids, end)
    cutoff_end = end - timedelta(days=10)

    peer_returns: list[Decimal] = []
    for sid in peer_ids:
        start_row = start_navs.get(sid)
        end_row = end_navs.get(sid)
        if start_row is None or end_row is None:
            continue
        d0, v0 = start_row
        d1, v1 = end_row
        if d1 < cutoff_end:
            continue
        days = (d1 - d0).days
        if days < 365 or v0 <= _ZERO or v1 <= _ZERO:
            continue
        peer_returns.append(((v1 / v0) ** (Decimal('365') / Decimal(days)) - Decimal('1')) * Decimal('100'))

    if len(peer_returns) >= 2:
        return Decimal(str(median(peer_returns)))
    return None


def _debt_levels(scheme, start, end, batch):
    category = canonical_category(scheme.sebi_category)
    peers = _growth_representatives(s for s in batch['schemes'] if s.plan_type == scheme.plan_type
        and canonical_category(s.sebi_category) == category and classify_fund(s.sebi_category, s.name,
            override=batch['overrides'].get(s.id)).asset_class == AssetClass.DEBT)
    ids = {s.id for s in peers}
    by_day = {}
    for sid, day, nav in batch['debt_history']:
        if sid in ids and start <= day <= end:
            by_day.setdefault(day, {})[sid] = nav
    days = sorted(by_day)
    if len(days) < 2:
        return []
    level, contributors = Decimal('100'), set()
    levels = [(days[0], level)]
    for previous, day in zip(days, days[1:]):
        shared = {sid for sid in by_day[previous].keys() & by_day[day].keys()
                  if by_day[previous][sid] > 0 and by_day[day][sid] >= 0}
        if shared:
            level *= 1 + median([by_day[day][sid] / by_day[previous][sid] - 1 for sid in shared])
            levels.append((day, level))
            contributors.update(shared)
    return levels if contributors else []


def _return_batch(db, schemes, starts, end, *, held=None):
    """Read held Growth twins and their category peers, once per endpoint date."""
    held = list(schemes if held is None else held)
    categories = {(canonical_category(s.sebi_category), s.plan_type) for s in held}
    debt_categories = {(canonical_category(s.sebi_category), s.plan_type) for s in held
                       if classify_fund(s.sebi_category, s.name).asset_class == AssetClass.DEBT}
    selected = [s for s in schemes if s.id in {h.id for h in held} or (
        s.is_active and s.option_kind == 'growth' and 'close ended' not in (s.sebi_category or '').lower()
        and any(canonical_category(s.sebi_category) == cat and (plan is None or s.plan_type == plan)
                for cat, plan in categories))]
    dates = sorted(set(starts) | {end})
    navs = {on: _latest_navs_on_or_before(db, [s.id for s in selected], on) for on in dates}
    overrides = overrides_for(db, on=end) if debt_categories else {}
    debt = [s for s in schemes if (canonical_category(s.sebi_category), s.plan_type) in debt_categories
            and classify_fund(s.sebi_category, s.name, override=overrides.get(s.id)).asset_class == AssetClass.DEBT]
    history = list(db.execute(select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id.in_([s.id for s in debt]), NavHistory.date >= min(dates),
        NavHistory.date <= end).order_by(NavHistory.date))) if debt else []
    return dict(schemes=schemes, navs=navs, debt_history=history, overrides=overrides)


def _first_held_purchase_dates(
    db: Session,
    member_ids: tuple[UUID, ...],
    today: date,
) -> dict[UUID, date]:
    folios = db.scalars(
        select(Folio).where(Folio.household_member_id.in_(list(member_ids)))
    ).all()
    if not folios:
        return {}
    folio_ids = [f.id for f in folios]
    txns = db.scalars(
        select(Transaction)
        .where(Transaction.folio_id.in_(folio_ids), Transaction.date <= today)
        .order_by(Transaction.date, Transaction.id)
    ).all()
    by_folio: dict[UUID, list[Transaction]] = {}
    for txn in txns:
        by_folio.setdefault(txn.folio_id, []).append(txn)

    states = FifoState.replay(db, list(folios), by_folio, as_of=today)
    earliest_by_scheme: dict[UUID, date] = {}
    for folio in folios:
        state = states.get(folio.id)
        if state is None:
            continue
        open_dates = [slot[2] for slot in state.lots if slot[0] > _ZERO and slot[2] is not None]
        if not open_dates:
            continue
        oldest = min(open_dates)
        prev = earliest_by_scheme.get(folio.scheme_id)
        if prev is None or oldest < prev:
            earliest_by_scheme[folio.scheme_id] = oldest
    return earliest_by_scheme


def worth_a_look(ctx: SkillContext) -> list[Look]:
    """At most three items standing out this month, ordered by rupees touched."""
    if not flag_enabled(ctx.db, 'mira_suggestions', account_id=ctx.user.id):
        return [Look(key='guard.no_advice', slots={}, rupees=_ZERO, do=None)]

    scope = pack_scope(ctx, MemberIn())
    if not scope.member_ids:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    schemes = list(ctx.db.scalars(select(Scheme)))
    by_id = {s.id: s for s in schemes}
    holdings = stored_holdings(ctx, scope)
    fund_values: dict[UUID, Decimal] = {}
    for row in holdings:
        if row.nav_unavailable or row.current_value is None:
            continue
        val = Decimal(row.current_value)
        if val <= _ZERO:
            continue
        sid = UUID(row.scheme_id)
        fund_values[sid] = fund_values.get(sid, _ZERO) + val

    if not fund_values:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    items: list[Look] = []
    money = scope_money(ctx, scope)
    limits = own_limits(confirmed_memory_texts(ctx.db, ctx.user))

    # 1. Sector or fund within 2 percentage points of an own limit (or over it).
    for limit in limits:
        threshold = limit.pct - Decimal('2')
        if limit.kind == 'sector':
            for s_key, holding in money.sectors.items():
                if limit.name is not None and s_key != limit.name:
                    continue
                if holding.share_pct is not None and holding.share_pct >= threshold:
                    items.append(Look(
                        key='look.own_limit',
                        slots={'sector': holding.name, 'limit': percent(limit.pct), 'share': percent(holding.share_pct)},
                        rupees=holding.amount,
                        do=Open(kind='open', href='/home', card='home-allocation'),
                    ))
        elif limit.kind == 'fund':
            for holding in money.funds.values():
                if not limit_names_fund(limit, holding.name):
                    continue
                if holding.share_pct is not None and holding.share_pct >= threshold:
                    items.append(Look(
                        key='look.own_limit',
                        slots={'sector': holding.name, 'limit': percent(limit.pct), 'share': percent(holding.share_pct)},
                        rupees=holding.amount,
                        do=Open(kind='open', href='/mutual-funds', card='mf-overview-glance'),
                    ))

    # 2. Two funds with overlap >= 50%.
    overlap_page = asyncio.run(compute_overlap(ctx.db, list(scope.member_ids)))
    if not overlap_page.hide_headlines and overlap_page.pairs_above_low:
        for pair in overlap_page.pairs_above_low:
            if pair.overlap_pct >= Decimal('50'):
                touched = fund_values.get(pair.fund_a.scheme_id, _ZERO) + fund_values.get(pair.fund_b.scheme_id, _ZERO)
                items.append(Look(
                    key='look.overlap',
                    slots={
                        'fund': pair.fund_a.scheme_name,
                        'fund_b': pair.fund_b.scheme_name,
                        'share': percent(pair.overlap_pct),
                    },
                    rupees=touched,
                    do=Open(kind='open', href='/explore/compare', card='explore-compare-overlap'),
                ))

    # 3. A fund at least 1 percentage point a year behind similar funds over the time held (>= 1 year).
    start_dates = _first_held_purchase_dates(ctx.db, scope.member_ids, ctx.today)
    twins = growth_twins(ctx.db, [by_id[sid] for sid in fund_values if sid in by_id], universe=schemes)
    comparable = [t for sid, t in twins.items() if t is not None and sid in start_dates
                  and (ctx.today-start_dates[sid]).days >= 365]
    batch = _return_batch(ctx.db, schemes, (start_dates[sid] for sid, t in twins.items()
        if t is not None and sid in start_dates and (ctx.today-start_dates[sid]).days >= 365),
        ctx.today, held=comparable)
    missing_growth = False
    for sid, val in fund_values.items():
        scheme = by_id.get(sid)
        if scheme is None:
            continue
        first_date = start_dates.get(sid)
        if first_date is None:
            continue
        days_held = (ctx.today - first_date).days
        if days_held < 365:
            continue
        growth = twins.get(sid)
        if growth is None:
            record_degraded('mira', 'comparison_unavailable', 'worth_a_look', 'Comparable Growth plan unavailable')
            missing_growth = True
            continue
        nav_rows = [rows[growth.id] for on in (first_date, ctx.today)
                    if growth.id in (rows := batch['navs'].get(on, {}))]
        if not nav_rows or (ctx.today - nav_rows[-1][0]).days > 10:
            continue                      # similar funds are read up to today, so an old last price would compare two different periods
        fund_ret = _nav_return_ann(nav_rows, first_date, ctx.today)
        if fund_ret is None:
            continue
        cat_ret = category_middle_return(
            ctx.db, growth, first_date, ctx.today, years_held=Decimal(days_held) / Decimal('365'), batch=batch
        )
        if cat_ret is not None and (cat_ret - fund_ret) >= Decimal('1'):
            items.append(Look(
                key='look.behind',
                slots={'fund': scheme.name, 'value': percent(fund_ret), 'category_value': percent(cat_ret)},
                rupees=val,
                do=Open(kind='open', href=f'/funds/{sid}', card='fund-returns'),
            ))

    items.sort(key=lambda item: (-item.rupees, item.key))
    result = items[:3]
    if missing_growth:
        result.append(Look('error.figure_check', {}, _ZERO))
    return result or [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]


def sort_list(
    ctx: SkillContext,
    category: str,
    by: Literal['return_5y', 'cost', 'smaller_falls'],
) -> SortListResult:
    """Explore's own ordered list for a category, available even with suggestions flag off."""
    sort_map: dict[str, tuple[str, str, str, str, str]] = {
        'return_5y': ('ret_5y', 'desc', 'ret_5y', 'pct', 'look.order.return_5y'),
        'cost': ('cost', 'asc', 'ter', 'pct', 'look.order.cost'),
        'smaller_falls': ('volatility', 'asc', 'volatility_3y', 'pct', 'look.order.smaller_falls'),
    }
    if by not in sort_map:
        raise MiraError('not_found', ctx.language)

    scope = pack_scope(ctx, MemberIn())
    page_scope = str(scope.member_id) if scope.member_id else 'family'
    now_dt = datetime.combine(ctx.today, time.min, _IST)
    sort_col, sort_dir, attr_name, unit, note_key = sort_map[by]

    try:
        page = category_funds(
            ctx.db, ctx.user.id, category, plan='direct',
            sort=sort_col, dir=sort_dir, page=1, size=25,
            scope=page_scope, now=now_dt,
        )
    except HTTPException:
        raise MiraError('not_found', ctx.language) from None

    all_member_ids = set(
        ctx.db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == ctx.user.id)).all()
    )
    child_excluded = scope.member_id is None and bool(all_member_ids - set(scope.member_ids))
    read_overlap = bool(scope.member_ids) and not child_excluded and bool(held_scheme_ids(ctx.db, ctx.user.id))

    sorted_funds: list[SortedFund] = []
    figures: list[Figure] = []

    for row in page.rows:
        metric_val = getattr(row, attr_name, None)
        if metric_val is None and attr_name == 'volatility_3y':
            stored = ctx.db.get(ExploreFundMetrics, row.scheme_id)
            metric_val = stored.volatility_3y if stored else None
        overlap_pct: Decimal | None = None
        if read_overlap:
            try:
                fit = portfolio_fit(ctx.db, ctx.user.id, row.scheme_id, page_scope, now=now_dt)
                if isinstance(fit, FitResult):
                    overlap_pct = Decimal(str(fit.overlap_pct))
            except HTTPException:
                overlap_pct = None
        sorted_funds.append(SortedFund(
            scheme_id=row.scheme_id,
            name=row.name,
            value=Decimal(str(metric_val)) if metric_val is not None else None,
            unit=unit,
            as_of=page.as_of,
            overlap_pct=overlap_pct,
            held=row.held,
            held_by_other_members=tuple(row.held_by_other_members),
        ))
        if metric_val is not None:
            figures.append(Figure(attr_name, Decimal(str(metric_val)), unit, scope.member_name, None, page.as_of))

    return SortListResult(
        category=category,
        by=by,
        as_of=page.as_of,
        total=page.total,
        funds=tuple(sorted_funds),
        note_key=note_key,
        figures=tuple(figures),
    )
