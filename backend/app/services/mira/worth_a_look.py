"""Worth a look (screen k4) and category list sorting (screen k5)."""
from __future__ import annotations

import asyncio
import bisect
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from statistics import median
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.services.analytics.peer_median import peer_median_levels
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.fit import FitResult, portfolio_fit
from app.services.explore.held import held_scheme_ids
from app.services.explore.lists import category_funds
from app.services.fund_classification import AssetClass, classify_fund
from app.services.fund_page.returns import current_returns
from app.services.fund_page.schemas import Unavailable
from app.services.fund_page.sections import scheme_flows
from app.services.mira.errors import MiraError
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_map import MoneyMap, build_map
from app.services.mira.money_text import percent
from app.services.mira.schemas import Do, Open
from app.services.mira.skills.base import Figure, MemberIn, SkillContext
from app.services.mira.skills.fund import fund_scope
from app.services.mira.skills.overlap import compute_overlap
from app.services.mira.skills.portfolio import pack_scope
from app.services.mira.skills.shared import stored_holdings
from app.services.news.config import SECTOR_KEY_BY_RAW, SECTOR_LABELS
from app.services.news.normalise import sector_key
from app.services.settings import flag_enabled

_ZERO = Decimal('0')
_IST = ZoneInfo('Asia/Kolkata')
_HINDI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_PCT_RE = re.compile(r'(\d+(?:\.\d+)?)\s*(?:%|percent|per\s*cent|प्रतिशत)', re.I)
_MAX_LIMIT_RE = re.compile(
    r'(?:no\s+(?:single\s+|one\s+)?|never\s+|don\'?t\s+|not\s+more\s+than|max(?:imum)?|at\s+most|limit|cap|under|below|above|'
    r'se\s+zyada\s+nahi|se\s+upar\s+nahi|से\s+ज़्यादा\s+नहीं|से\s+ज्यादा\s+नहीं|से\s+ऊपर\s+नहीं)',
    re.I,
)
_FUND_WORD_RE = re.compile(r'(?:\bfunds?\b|फंड)', re.I)
_SECTOR_WORD_RE = re.compile(r'(?:\bsectors?\b|सेक्टर)', re.I)
_GENERIC_LIMIT_RE = re.compile(r'(?:\bone\b|\bany\b|\bsingle\b|एक|किसी\s+एक)', re.I)


@dataclass(frozen=True)
class Limit:
    kind: Literal['sector', 'fund']
    name: str | None
    pct: Decimal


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


def _match_sector(text: str) -> str | None:
    lowered = text.casefold()
    for raw, key in sorted(SECTOR_KEY_BY_RAW.items(), key=lambda item: -len(item[0])):
        if re.search(r'(?<![a-z])' + re.escape(raw) + r'(?![a-z])', lowered):
            return key
    for key, label in sorted(SECTOR_LABELS.items(), key=lambda item: -len(item[1])):
        if re.search(r'(?<![a-z])' + re.escape(label.casefold()) + r'(?![a-z])', lowered):
            return key
    for token in re.findall(r'[a-z]+', lowered):
        if matched := sector_key(token):
            return matched
    return None


def own_limits(texts: Iterable[tuple[str, str] | str]) -> list[Limit]:
    """Parse confirmed limit texts into structured Limit rules; unparseable lines are skipped."""
    limits: list[Limit] = []
    for entry in texts:
        if isinstance(entry, tuple):
            kind, raw = entry
            if kind != 'limit':
                continue
        else:
            raw = entry
        norm = raw.translate(_HINDI_DIGITS).strip()
        if not norm or not _MAX_LIMIT_RE.search(norm):
            continue
        pct_match = _PCT_RE.search(norm)
        if pct_match is None:
            continue
        try:
            pct = Decimal(pct_match.group(1))
        except (InvalidOperation, ValueError):
            continue
        if not pct.is_finite() or pct <= _ZERO or pct > Decimal('100'):
            continue

        matched_sector = _match_sector(norm)
        if matched_sector is not None:
            limits.append(Limit(kind='sector', name=matched_sector, pct=pct))
        elif _SECTOR_WORD_RE.search(norm):
            limits.append(Limit(kind='sector', name=None, pct=pct))
        elif _FUND_WORD_RE.search(norm):
            name = None if _GENERIC_LIMIT_RE.search(norm) else None
            limits.append(Limit(kind='fund', name=name, pct=pct))
    return limits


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


def category_middle_return(
    db: Session,
    scheme: Scheme,
    start: date,
    end: date,
    *,
    years_held: Decimal,
) -> Decimal | None:
    """Return the annualised category median return over [start, end] from stored prices."""
    category = canonical_category(scheme.sebi_category)
    classification = classify_fund(scheme.sebi_category, scheme.name)
    if classification.asset_class == AssetClass.DEBT and scheme.plan_type is not None:
        levels, _ = peer_median_levels(db, category, scheme.plan_type, start, end, on=end)
        if len(levels) >= 2:
            days = (levels[-1][0] - levels[0][0]).days
            if days >= 365 and levels[0][1] > _ZERO:
                return ((levels[-1][1] / levels[0][1]) ** (Decimal('365') / Decimal(days)) - Decimal('1')) * Decimal('100')

    plan_str = scheme.plan_type.value if scheme.plan_type else None
    peer_ids = [
        s.id for s in db.scalars(
            select(Scheme).where(Scheme.is_active.is_(True), Scheme.option_kind == 'growth')
        ).all()
        if canonical_category(s.sebi_category) == category
        and (plan_str is None or (s.plan_type and s.plan_type.value == plan_str))
    ]
    peer_returns: list[Decimal] = []
    if peer_ids:
        navs_by_scheme: dict[UUID, list[tuple[date, Decimal]]] = {}
        for sid, d, nav in db.execute(
            select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav)
            .where(NavHistory.scheme_id.in_(peer_ids), NavHistory.date <= end)
            .order_by(NavHistory.date)
        ):
            navs_by_scheme.setdefault(sid, []).append((d, nav))
        for sid in peer_ids:
            ret = _nav_return_ann(navs_by_scheme.get(sid, []), start, end)
            if ret is not None:
                peer_returns.append(ret)
    if len(peer_returns) >= 2:
        return Decimal(str(median(peer_returns)))

    metric_col = ExploreFundMetrics.ret_3y if years_held >= Decimal('3') else ExploreFundMetrics.ret_1y
    metrics_query = select(metric_col).where(
        ExploreFundMetrics.is_live.is_(True),
        ExploreFundMetrics.option_kind == 'growth',
        metric_col.is_not(None),
    )
    if plan_str is not None:
        metrics_query = metrics_query.where(ExploreFundMetrics.plan_type == plan_str)
    rows = [
        val for val, raw_cat in db.execute(
            select(metric_col, ExploreFundMetrics.category_raw).where(
                ExploreFundMetrics.is_live.is_(True),
                ExploreFundMetrics.option_kind == 'growth',
                metric_col.is_not(None),
                *([ExploreFundMetrics.plan_type == plan_str] if plan_str is not None else []),
            )
        )
        if raw_cat and canonical_category(raw_cat) == category
    ]
    if rows:
        return Decimal(str(median(rows)))
    return None


def _money_map_for_scope(ctx: SkillContext, scope) -> MoneyMap:
    if scope.member_id is not None:
        return build_map(ctx.db, ctx.user, scope.member_id, ctx.today)
    return build_map(ctx.db, ctx.user, None, ctx.today)


def worth_a_look(ctx: SkillContext) -> list[Look]:
    """At most three items standing out this month, ordered by rupees touched."""
    if not flag_enabled(ctx.db, 'mira_suggestions', account_id=ctx.user.id):
        return [Look(key='guard.no_advice', slots={}, rupees=_ZERO, do=None)]

    scope = pack_scope(ctx, MemberIn())
    if not scope.member_ids:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    holdings = stored_holdings(ctx, scope)
    fund_values: dict[UUID, Decimal] = {}
    fund_names: dict[UUID, str] = {}
    for row in holdings:
        if row.nav_unavailable or row.current_value is None:
            continue
        val = Decimal(row.current_value)
        if val <= _ZERO:
            continue
        sid = UUID(row.scheme_id)
        fund_values[sid] = fund_values.get(sid, _ZERO) + val
        fund_names[sid] = row.scheme_name

    if not fund_values:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    items: list[Look] = []
    money_map = _money_map_for_scope(ctx, scope)
    limits = own_limits(confirmed_memory_texts(ctx.db, ctx.user))

    # 1. Sector or fund within 2 percentage points of an own limit (or over it).
    for limit in limits:
        threshold = limit.pct - Decimal('2')
        if limit.kind == 'sector':
            for sector in money_map.sectors:
                if limit.name is not None and sector.key != limit.name:
                    continue
                if sector.share_pct is not None and sector.share_pct >= threshold:
                    items.append(Look(
                        key='look.own_limit',
                        slots={'sector': sector.name, 'limit': percent(limit.pct), 'share': percent(sector.share_pct)},
                        rupees=sector.amount or _ZERO,
                        do=Open(kind='open', href='/home', card='home-allocation'),
                    ))
        elif limit.kind == 'fund':
            for fund_exp in money_map.funds:
                if fund_exp.kind != 'fund':
                    continue
                if limit.name is not None and limit.name.casefold() not in fund_exp.name.casefold():
                    continue
                if fund_exp.share_pct is not None and fund_exp.share_pct >= threshold:
                    items.append(Look(
                        key='look.own_limit',
                        slots={'sector': fund_exp.name, 'limit': percent(limit.pct), 'share': percent(fund_exp.share_pct)},
                        rupees=fund_exp.amount or _ZERO,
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
    f_scope = fund_scope(ctx, scope)
    for sid, val in fund_values.items():
        scheme = ctx.db.get(Scheme, sid)
        if scheme is None:
            continue
        flows = scheme_flows(ctx.db, list(scope.member_ids), sid)
        if not flows:
            continue
        first_date = min(t.date for t in flows)
        days_held = (ctx.today - first_date).days
        if days_held < 365:
            continue
        ret_page = asyncio.run(current_returns(ctx.db, scheme, f_scope, ctx.user.id, ctx.today))
        fund_ret: Decimal | None = None
        if not isinstance(ret_page, Unavailable):
            raw_xirr = (ret_page.rows.get('holding_xirr') or {}).get('since_first_investment')
            if raw_xirr is not None:
                fund_ret = Decimal(raw_xirr)
        if fund_ret is None:
            nav_rows = list(ctx.db.execute(
                select(NavHistory.date, NavHistory.nav)
                .where(NavHistory.scheme_id == sid, NavHistory.date <= ctx.today)
                .order_by(NavHistory.date)
            ).all())
            fund_ret = _nav_return_ann(nav_rows, first_date, ctx.today)
        if fund_ret is None:
            continue
        cat_ret = category_middle_return(
            ctx.db, scheme, first_date, ctx.today, years_held=Decimal(days_held) / Decimal('365')
        )
        if cat_ret is not None and (cat_ret - fund_ret) >= Decimal('1'):
            items.append(Look(
                key='look.behind',
                slots={'fund': scheme.name, 'value': percent(fund_ret), 'category_value': percent(cat_ret)},
                rupees=val,
                do=Open(kind='open', href=f'/funds/{sid}', card='fund-returns'),
            ))

    if not items:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    items.sort(key=lambda item: (-item.rupees, item.key))
    return items[:3]


def sort_list(
    ctx: SkillContext,
    category: str,
    by: Literal['return_5y', 'cost', 'smaller_falls'],
) -> SortListResult:
    """Explore's own ordered list for a category, available even with suggestions flag off."""
    sort_map: dict[str, tuple[str, str, str, str]] = {
        'return_5y': ('ret_5y', 'desc', 'ret_5y', 'pct'),
        'cost': ('cost', 'asc', 'ter', 'pct'),
        'smaller_falls': ('volatility', 'asc', 'volatility_3y', 'pct'),
    }
    if by not in sort_map:
        raise MiraError('not_found', ctx.language)

    scope = pack_scope(ctx, MemberIn())
    page_scope = str(scope.member_id) if scope.member_id else 'family'
    now_dt = datetime.combine(ctx.today, time.min, _IST)
    sort_col, sort_dir, attr_name, unit = sort_map[by]

    try:
        page = category_funds(
            ctx.db, ctx.user.id, category, plan='direct',
            sort=sort_col, dir=sort_dir, page=1, size=25,
            scope=page_scope, now=now_dt,
        )
    except HTTPException:
        raise MiraError('not_found', ctx.language) from None

    user_holds = bool(held_scheme_ids(ctx.db, ctx.user.id))
    sorted_funds: list[SortedFund] = []
    figures: list[Figure] = []

    for row in page.rows:
        metric_val = getattr(row, attr_name, None)
        if metric_val is None and attr_name == 'volatility_3y':
            stored = ctx.db.get(ExploreFundMetrics, row.scheme_id)
            metric_val = stored.volatility_3y if stored else None
        overlap_pct: Decimal | None = None
        if user_holds:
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
        note_key='suggest.simple_rules' if by in ('cost', 'smaller_falls') else None,
        figures=tuple(figures),
    )
