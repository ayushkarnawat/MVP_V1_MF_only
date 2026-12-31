"""Read Explore's own ordered results; never rank or calculate a second answer."""
from datetime import datetime, time
from dataclasses import replace
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import select

from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.admin.degraded import record_degraded
from app.services.explore import compare as comparison, lists, search, similar, stock_funds
from app.services.explore.held import _held_members
from app.services.explore.screener import ScreenFilters, screen
from app.services.mira.errors import MiraError
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, SkillResult, scope_for
from app.services.mira.skills.shared import line
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.explore import TEXTS


class FindIn(MemberIn):
    text: str = Field(min_length=1, max_length=500)


class FilterIn(MemberIn):
    category: str | None = None
    amc: str | None = None
    plan: Literal['direct', 'regular'] = 'direct'
    cost_max: Decimal | None = None
    size_min: Decimal | None = None
    ret3y_min: Decimal | None = None
    risk: Literal['low', 'moderate', 'high'] | None = None
    history_min: int | None = None
    sort: Literal['name', 'ret_1y', 'ret_3y', 'ret_5y', 'size', 'cost', 'risk_adjusted', 'volatility'] = 'ret_3y'
    dir: Literal['asc', 'desc'] = 'desc'
    page: int = Field(default=1, ge=1)
    size: int = Field(default=25, ge=25, le=50)


class CompareIn(MemberIn):
    scheme_ids: list[UUID] = Field(min_length=1, max_length=3)


class SimilarIn(MemberIn):
    scheme_id: UUID


class CategoryIn(MemberIn):
    category: str


class StockIn(MemberIn):
    isin: str
    direct: bool = False


def _register(key, inputs, topic, covers, card=None):
    examples = tuple(('en', f'{prefix} {topic}?') for prefix in (
        'Show', 'Find', 'Can I see', 'Please show', 'Where can I see', 'Help me find',
        'Let me see', 'Tell me about', 'I want to see', 'Could you show')) + tuple(
        ('hi-en', f'{topic} {suffix}?') for suffix in ('dikhao', 'batao', 'kahan hai', 'dekhna hai', 'mil sakta hai'))
    return skill(key=f'explore.{key}', pack='explore', version=1, inputs=inputs,
                 consent='mira', card=card, examples=examples, covers=covers)


def _now(ctx):
    return datetime.combine(ctx.today, time.min, ZoneInfo('Asia/Kolkata'))


def _scope(ctx, q):
    scope = scope_for(ctx, q)
    all_members = set(ctx.db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == ctx.user.id)).all())
    partial_family = scope.member_id is None and bool(all_members) and set(scope.member_ids) != all_members
    return scope, str(scope.member_id) if scope.member_id else 'family', partial_family


def _held_for_scope(ctx, scope) -> frozenset[UUID]:
    members = _held_members(ctx.user.id).subquery()
    return frozenset(ctx.db.scalars(select(members.c.scheme_id).where(members.c.member_id.in_(scope.member_ids))))


def _missing_line(ctx, key: str, **slots) -> str:
    if key in TEXTS:
        return line(ctx, TEXTS, key, **slots)
    return line(ctx, COMMON, 'state.empty')


def _call_page(ctx, fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except HTTPException as exc:
        if exc.status_code == 404:
            raise MiraError('not_found', ctx.language) from None
        raise MiraError('failed', ctx.language) from None


def _result(ctx, scope, key, rows, as_of, *, card=None, total=None, partial_family=False,
            extra_figures=(), empty_key=None, stale=False, extra_missing=()):
    facts, missing = [], list(extra_missing)
    if stale:
        missing.append(_missing_line(ctx, 'explore.missing.stale'))
    unknown_flag = False
    for row in rows:
        def figure(name, value, unit='text'):
            return Figure(name, value, unit, scope.member_name, None, as_of)
        data = {'scheme_id': figure('scheme_id', str(row.scheme_id)), 'name': figure('name', row.name)}
        for field, unit in (('nav', 'inr'), ('ret_1y', 'pct'), ('ret_3y', 'pct'), ('ret_5y', 'pct'),
                            ('ter', 'pct'), ('weight', 'pct'), ('aum', 'inr'), ('volatility_3y', 'pct'),
                            ('max_drawdown_3y', 'pct'), ('top10_weight', 'pct'), ('beta_3y', 'text'),
                            ('sharpe_3y', 'text'), ('history_days', 'count')):
            value = getattr(row, field, None)
            if value is not None:
                data[field] = figure(field, Decimal(value) * (100000 if field == 'aum' else 1), unit)
        for field in ('nav_date', 'holdings_as_of'):
            value = getattr(row, field, None)
            if value is not None:
                data[field] = figure(field, value, 'date')
        overlap = getattr(row, 'portfolio_overlap', None)
        if not partial_family and overlap is not None:
            if overlap.overlap_pct is not None:
                data['portfolio_overlap_pct'] = figure('portfolio_overlap_pct', Decimal(overlap.overlap_pct), 'pct')
            if overlap.partial or overlap.caveats:
                missing.append(line(ctx, TEXTS, 'explore.missing.overlap_partly', fund=row.name))
        facts.append(data)
        if getattr(row, 'history_status', None) is not None:
            missing.append(line(ctx, TEXTS, 'explore.missing.too_new', fund=row.name))
        for flag in (getattr(row, 'data_flags', None) or ()):
            flag_key = {'stale': 'explore.missing.old_figures',
                        'short_history': 'explore.missing.too_new',
                        'no_metrics': 'explore.missing.not_published'}.get(flag)
            if flag_key is not None:
                missing.append(line(ctx, TEXTS, flag_key, fund=row.name))
            else:
                unknown_flag = True
    if unknown_flag:
        record_degraded('mira', 'explore_flag', f'explore.{key}', 'Unmapped Explore data flag')
    figures = ()
    if rows:
        total_count = total if total is not None else len(rows)
        figures = (Figure('count', Decimal(total_count), 'count', scope.member_name, None, as_of), *extra_figures)
    else:
        reason_key = empty_key or ('explore.find.none' if key == 'find' else 'explore.filter.none' if key == 'filter' else f'explore.{key}.none')
        missing.append(_missing_line(ctx, reason_key))
        record_degraded('mira', 'explore_empty', f'explore.{key}', 'Stored Explore result unavailable')
    return SkillResult(figures, {'funds': tuple(facts)}, tuple(dict.fromkeys(missing)), f'explore.{key}',
                       {'nav': as_of} if as_of else {}, card)


@_register('find', FindIn, 'funds by name', 'Finds mutual funds by name using Explore search, in page order.')
def find(ctx, q):
    scope, _, partial_family = _scope(ctx, q)
    result = _call_page(ctx, search.search_funds, ctx.db, ctx.user.id, q.text, now=_now(ctx))
    rows = result.your_funds + result.all_funds
    if partial_family:
        held_ids = _held_for_scope(ctx, scope)
        rows = [r for r in rows if r.scheme_id in held_ids] + [r for r in rows if r.scheme_id not in held_ids]
    return _result(ctx, scope, 'find', rows, result.as_of, total=result.total_matches, partial_family=partial_family)


@_register('filter', FilterIn, 'funds with these filters', 'Applies Explore filters with the same facts, pagination and order as its page.')
def filter_funds(ctx, q):
    scope, page_scope, partial_family = _scope(ctx, q)
    result = _call_page(ctx, screen, ctx.db, ctx.user.id, ScreenFilters(**q.model_dump(exclude={'member_id'}), scope=page_scope), now=_now(ctx))
    base = _result(ctx, scope, 'filter', result.rows, result.as_of, total=result.total,
                   partial_family=partial_family, stale=result.stale)
    filter_rows = []
    for name in ('category', 'amc', 'cost_max', 'size_min', 'ret3y_min', 'risk', 'history_min'):
        val = getattr(q, name)
        if val is not None:
            filter_rows.append({'label': Figure('label', name, 'text', scope.member_name, None, None),
                                'value': Figure('value', str(val), 'text', scope.member_name, None, None)})
    if q.plan != 'direct':
        filter_rows.append({'label': Figure('label', 'plan', 'text', scope.member_name, None, None),
                            'value': Figure('value', q.plan, 'text', scope.member_name, None, None)})
    if filter_rows:
        return replace(base, rows={**base.rows, 'filters': tuple(filter_rows)})
    return base


@_register('compare', CompareIn, 'these funds side by side', 'Compares up to three explicit mutual funds on Explore; no recommendation.', 'explore-compare-overlap')
def compare(ctx, q):
    scope, page_scope, partial_family = _scope(ctx, q)
    result = _call_page(ctx, comparison.compare, ctx.db, ctx.user.id, q.scheme_ids, page_scope, now=_now(ctx))
    base = _result(ctx, scope, 'compare', result.rows, result.as_of, card='explore-compare-overlap',
                   partial_family=partial_family, stale=result.stale, empty_key='explore.compare.none')
    overlaps = []
    for row in result.pair_overlaps:
        data = {key: Figure(key, str(getattr(row, key)), 'text', scope.member_name, None, row.as_of)
                for key in ('a', 'b')}
        for key, unit in (('overlap_pct', 'pct'), ('common_stock_count', 'count')):
            value = getattr(row, key)
            if value is not None:
                data[key] = Figure(key, Decimal(value), unit, scope.member_name, None, row.as_of)
        overlaps.append(data)
    return replace(base, rows={**base.rows, 'overlaps': tuple(overlaps)})


@_register('similar', SimilarIn, 'funds with similar holdings', 'Reads the similar funds listed by the fund page, in its stored order.')
def similar_funds(ctx, q):
    scope, page_scope, partial_family = _scope(ctx, q)
    result = _call_page(ctx, similar.similar_funds, ctx.db, ctx.user.id, q.scheme_id, now=_now(ctx), scope=page_scope)
    scheme = ctx.db.get(Scheme, q.scheme_id)
    extra = (Figure('fund', scheme.name, 'text', scope.member_name, None, result.as_of),) if scheme else ()
    empty_key = 'explore.similar.metrics_not_ready' if result.reason == 'metrics_not_ready' else 'explore.similar.none'
    return _result(ctx, scope, 'similar', result.rows, result.as_of, partial_family=partial_family,
                   extra_figures=extra, empty_key=empty_key)


@_register('category', CategoryIn, 'funds in this category', 'Reads the category fund page in page order, without inventing a category median.')
def category(ctx, q):
    scope, page_scope, partial_family = _scope(ctx, q)
    result = _call_page(ctx, lists.category_funds, ctx.db, ctx.user.id, q.category, now=_now(ctx), scope=page_scope)
    category_name = result.explainer.title if result.explainer else (result.category or q.category).replace('_', ' ').title()
    extra = (Figure('category', category_name, 'text', scope.member_name, None, result.as_of),)
    return _result(ctx, scope, 'category', result.rows, result.as_of, total=result.total,
                   partial_family=partial_family, stale=result.stale, extra_figures=extra,
                   empty_key='explore.category.none')


@_register('holds_stock', StockIn, 'funds holding this stock', 'Lists published fund holdings of a stock. Directly owned stocks are not supported.')
def holds_stock(ctx, q):
    scope, page_scope, partial_family = _scope(ctx, q)
    if q.direct:
        return SkillResult((), {}, (line(ctx, COMMON, 'guard.no_direct_stocks'),), 'explore.holds_stock', {}, None)
    result = _call_page(ctx, stock_funds.funds_holding, ctx.db, ctx.user.id, q.isin, now=_now(ctx), scope=page_scope)
    extra = [Figure('company', result.stock_name or result.isin, 'text', scope.member_name, None, result.as_of)]
    if result.as_of:
        extra.append(Figure('date', result.as_of, 'date', scope.member_name, None, result.as_of))
    empty_key = 'explore.holds_stock.unknown_isin' if result.reason == 'unknown_isin' else 'explore.holds_stock.no_published_holdings'
    return _result(ctx, scope, 'holds_stock', result.rows, result.as_of, total=result.total,
                   partial_family=partial_family, extra_figures=tuple(extra), empty_key=empty_key)
