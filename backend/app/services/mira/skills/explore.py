"""Read Explore's own ordered results; never rank or calculate a second answer."""
from datetime import datetime, time
from dataclasses import replace
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import Field

from app.services.admin.degraded import record_degraded
from app.services.explore import compare as comparison, lists, search, similar, stock_funds
from app.services.explore.screener import ScreenFilters, screen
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
    size: int = Field(default=25, ge=1, le=100)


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
    return scope, str(scope.member_id) if scope.member_id else 'family'


def _result(ctx, scope, key, rows, as_of, card=None):
    facts, missing = [], []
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
        if overlap is not None and overlap.overlap_pct is not None:
            data['portfolio_overlap_pct'] = figure('portfolio_overlap_pct', Decimal(overlap.overlap_pct), 'pct')
        facts.append(data)
        if getattr(row, 'history_status', None) is not None:
            missing.append(line(ctx, TEXTS, 'explore.missing.too_new', fund=row.name))
    if not rows:
        missing.append(line(ctx, TEXTS, 'explore.find.none' if key == 'find' else 'explore.filter.none'))
        record_degraded('mira', 'explore_empty', f'explore.{key}', 'Stored Explore result unavailable')
    return SkillResult((), {'funds': tuple(facts)}, tuple(missing), f'explore.{key}',
                       {'nav': as_of} if as_of else {}, card)


@_register('find', FindIn, 'funds by name', 'Finds mutual funds by name using Explore search, in page order.')
def find(ctx, q):
    scope, _ = _scope(ctx, q)
    result = search.search_funds(ctx.db, ctx.user.id, q.text, now=_now(ctx))
    return _result(ctx, scope, 'find', result.your_funds + result.all_funds, result.as_of)


@_register('filter', FilterIn, 'funds with these filters', 'Applies Explore filters with the same facts, pagination and order as its page.')
def filter_funds(ctx, q):
    scope, page_scope = _scope(ctx, q)
    result = screen(ctx.db, ctx.user.id, ScreenFilters(**q.model_dump(exclude={'member_id'}), scope=page_scope), now=_now(ctx))
    return _result(ctx, scope, 'filter', result.rows, result.as_of)


@_register('compare', CompareIn, 'these funds side by side', 'Compares up to three explicit mutual funds on Explore; no recommendation.', 'explore-compare-overlap')
def compare(ctx, q):
    scope, page_scope = _scope(ctx, q)
    result = comparison.compare(ctx.db, ctx.user.id, q.scheme_ids, page_scope, now=_now(ctx))
    base = _result(ctx, scope, 'compare', result.rows, result.as_of, 'explore-compare-overlap')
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
    scope, page_scope = _scope(ctx, q)
    result = similar.similar_funds(ctx.db, ctx.user.id, q.scheme_id, now=_now(ctx), scope=page_scope)
    return _result(ctx, scope, 'similar', result.rows, result.as_of)


@_register('category', CategoryIn, 'funds in this category', 'Reads the category fund page in page order, without inventing a category median.')
def category(ctx, q):
    scope, page_scope = _scope(ctx, q)
    result = lists.category_funds(ctx.db, ctx.user.id, q.category, now=_now(ctx), scope=page_scope)
    return _result(ctx, scope, 'category', result.rows, result.as_of)


@_register('holds_stock', StockIn, 'funds holding this stock', 'Lists published fund holdings of a stock. Directly owned stocks are not supported.')
def holds_stock(ctx, q):
    scope, page_scope = _scope(ctx, q)
    if q.direct:
        return SkillResult((), {}, (line(ctx, COMMON, 'guard.no_direct_stocks'),), 'explore.holds_stock', {}, None)
    result = stock_funds.funds_holding(ctx.db, ctx.user.id, q.isin, now=_now(ctx), scope=page_scope)
    return _result(ctx, scope, 'holds_stock', result.rows, result.as_of)
