"""Stored fund page figures, without substituting missing values."""
import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select

from app.models.reference import NavHistory, Scheme
from app.services.analytics.ter import _weighted_ter_for_holdings, _latest_ter_for_scheme
from app.services.dashboard.schemas import not_counted_funds
from app.services.fund_page.composition import build_composition
from app.services.fund_page.manager import build_manager
from app.services.fund_page.returns import inception_returns
from app.services.fund_page.risk import compute_risk
from app.services.fund_page.schemas import Unavailable
from app.services.fund_page.scope import resolve_scope
from app.services.explore.scheme_details import scheme_details
from app.services.explore.overview import overview
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day
from app.services.mira.registry import skill
from app.services.mira.skills.portfolio import PackIn, examples, figure, pack_scope, packed
from app.services.mira.skills.shared import line, missing_lines, stored_holdings, period_words
from app.services.mira.templates.fund import TEXTS
from app.services.mira.templates.common import TEXTS as COMMON


class FundIn(PackIn):
    fund: UUID
    period: Literal['1M', '3M', '6M', '1Y', '3Y', '5Y', 'since_inception'] = '1Y'


def fund_for(ctx, q):
    scope = pack_scope(ctx, q)
    scheme = ctx.db.get(Scheme, q.fund)
    if scheme is None:
        raise MiraError('not_found', ctx.language)
    return scope, scheme


def fund_scope(ctx, scope):
    # Resolve each checked person, never "combined", which would widen a narrowed context.
    from app.services.fund_page.scope import ScopeContext
    people = [resolve_scope(ctx.db, ctx.user.id, str(mid)) for mid in scope.member_ids]
    return ScopeContext([mid for person in people for mid in person.member_ids],
                        str(scope.member_id) if scope.member_id else 'combined', scope.member_id is None)


def unavailable(ctx, scope, scheme, key, fact):
    if fact in ('returns', 'risk'):
        return packed(ctx, scope, key, missing=(line(ctx, TEXTS, 'fund.no_history', fund=scheme.name),))
    return packed(ctx, scope, key, missing=(line(ctx, COMMON, 'error.not_found'),))


@skill(key='fund.facts', pack='fund', version=1, inputs=FundIn, consent='mira', card='fund-returns',
       examples=examples('this fund fact sheet', 'Is fund ki jankari'),
       covers='Shows the fund identity from its summary; returns and risk are separate fund skills.')
def facts(ctx, q):
    scope, scheme = fund_for(ctx, q)
    details = scheme_details(ctx.db, scheme.id, on=ctx.today)
    page = overview(ctx.db, ctx.user.id, scheme.id, now=datetime.combine(ctx.today, datetime.min.time(), timezone.utc))
    figures = (figure(scope, 'fund', scheme.name, 'text'), figure(scope, 'category', scheme.sebi_category, 'text'),
               figure(scope, 'house', scheme.amc_name, 'text'))
    if details.facts.status == 'ready' and details.facts.launch_date.value is not None:
        figures += (figure(scope, 'started', details.facts.launch_date.value, 'date'),)
    if page.facts.size is not None:
        figures += (figure(scope, 'size', page.facts.size * Decimal('100000'), as_of=page.facts.size_date),)
    return packed(ctx, scope, 'fund.facts', figures, card='fund-returns')


@skill(key='fund.returns', pack='fund', version=1, inputs=FundIn, consent='mira', card='fund-returns',
       examples=examples('this fund historical returns', 'Is fund ka pichla return'),
       covers='Shows the fund page inception return for one period and its benchmark; personal XIRR is portfolio.returns.')
def returns(ctx, q):
    scope, scheme = fund_for(ctx, q)
    page = inception_returns(ctx.db, scheme, ctx.today)
    if isinstance(page, Unavailable):
        return unavailable(ctx, scope, scheme, 'fund.returns', 'returns')
    value = (page.rows.get('fund') or {}).get(q.period)
    if value is None:
        started = ctx.db.scalar(select(func.min(NavHistory.date)).where(NavHistory.scheme_id == scheme.id, NavHistory.date <= ctx.today))
        if started is not None:
            return packed(ctx, scope, 'fund.returns', missing=(line(ctx, TEXTS, 'fund.returns.too_new',
                fund=scheme.name, period=period_words(q.period, ctx.language), started=day(started, ctx.language, year=True)),))
        return unavailable(ctx, scope, scheme, 'fund.returns', 'returns')
    period = q.period
    if period == 'since_inception':
        first = ctx.db.scalar(select(func.min(NavHistory.date)).where(NavHistory.scheme_id == scheme.id))
        last = ctx.db.scalar(select(func.max(NavHistory.date)).where(NavHistory.scheme_id == scheme.id, NavHistory.date <= ctx.today))
        if first and last and (last - first).days <= 365:
            period = 'short'
    figures = [figure(scope, 'return_pct', Decimal(value), 'pct', period),
               figure(scope, 'fund', scheme.name, 'text'),
               figure(scope, 'period', period_words(q.period, ctx.language), 'text')]
    benchmark = (page.rows.get('benchmark') or {}).get(q.period)
    if benchmark is not None:
        figures.append(figure(scope, 'benchmark_return_pct', Decimal(benchmark), 'pct', q.period))
        if page.benchmark_label or page.declared_benchmark_name:
            figures.append(figure(scope, 'benchmark', page.benchmark_label or page.declared_benchmark_name, 'text',
                                  as_of=page.printed_as_of))
    end = page.printed_as_of or ctx.db.scalar(select(func.max(NavHistory.date)).where(
        NavHistory.scheme_id == scheme.id, NavHistory.date <= ctx.today))
    return packed(ctx, scope, 'fund.returns', figures, missing=(line(ctx, TEXTS, 'fund.returns.past'),),
                  dates={'nav': end} if end else {}, card='fund-returns')


@skill(key='fund.risk', pack='fund', version=1, inputs=FundIn, consent='mira', card='fund-returns',
       examples=examples('this fund risk', 'Is fund ka risk'),
       covers='Shows the fund page risk window and drawdown; it does not forecast risk or recommend a fund.')
def risk(ctx, q):
    scope, scheme = fund_for(ctx, q)
    page = compute_risk(ctx.db, scheme, ctx.today)
    if isinstance(page, Unavailable) or page.max_drawdown.value is None:
        return unavailable(ctx, scope, scheme, 'fund.risk', 'risk')
    return packed(ctx, scope, 'fund.risk',
        (figure(scope, 'fall', Decimal(page.max_drawdown.value), 'pct', as_of=page.window_end),
         figure(scope, 'since', page.window_start, 'date', as_of=page.window_end),
         figure(scope, 'fund', scheme.name, 'text'),
         figure(scope, 'period', day(page.window_start, ctx.language) + ' - ' + day(page.window_end, ctx.language), 'text')),
        dates={'nav': page.window_end}, card='fund-returns')


@skill(key='fund.holds', pack='fund', version=1, inputs=FundIn, consent='mira', card='fund-returns',
       examples=examples('what this fund holds', 'Is fund ke andar kya hai'),
       covers='Shows the fund page disclosed stocks and largest holdings; personal overlap is in the overlap pack.')
def holds(ctx, q):
    scope, scheme = fund_for(ctx, q)
    page = build_composition(ctx.db, scheme, ctx.today)
    if isinstance(page, Unavailable) or page.holdings_as_of is None:
        return unavailable(ctx, scope, scheme, 'fund.holds', 'holdings')
    debt = getattr(page, 'kind', 'equity') == 'debt'
    holdings = [(row.instrument_name, row.percentage) for row in page.bond_top10] if debt else [(row.name, row.weight) for row in page.top10]
    if not holdings:
        return unavailable(ctx, scope, scheme, 'fund.holds', 'holdings')
    rows = tuple({'name': figure(scope, 'name', name, 'text'),
                  'share': figure(scope, 'share', Decimal(weight), 'pct', as_of=page.holdings_as_of)} for name, weight in holdings)
    largest = max(rows, key=lambda row: row['share'].value)
    return packed(ctx, scope, 'fund.holds',
                  (() if debt else (figure(scope, 'stock_count', Decimal(page.stock_count), 'count'),))
                  + (figure(scope, 'fund', scheme.name, 'text'),
                   figure(scope, 'largest', largest['name'].value, 'text'), largest['share'],
                   figure(scope, 'kind', 'debt' if debt else 'equity', 'text')),
                  rows={'holdings': rows}, dates={'holdings': page.holdings_as_of}, card='fund-returns')


@skill(key='fund.manager', pack='fund', version=1, inputs=FundIn, consent='mira', card='fund-returns',
       examples=examples('this fund managers', 'Is fund ke manager'),
       covers='Lists the fund page managers and recorded start dates; manager performance is outside this skill.')
def manager(ctx, q):
    scope, scheme = fund_for(ctx, q)
    page = build_manager(ctx.db, scheme, ctx.today)
    if isinstance(page, Unavailable) or not page.managers:
        return unavailable(ctx, scope, scheme, 'fund.manager', 'manager')
    rows = tuple({**{'name': figure(scope, 'manager', row.name, 'text')},
                  **({'since': figure(scope, 'since', row.managing_since, 'date')} if row.managing_since else {})}
                 for row in page.managers)
    return packed(ctx, scope, 'fund.manager', (rows[0]['name'], figure(scope, 'fund', scheme.name, 'text')),
                  rows={'managers': rows}, dates={'reference': page.reference_period})


@skill(key='fund.costs', pack='fund', version=1, inputs=FundIn, consent='mira', card='fund-returns',
       examples=examples('this fund expense ratio', 'Is fund ka kharch'),
       covers='Shows this held fund TER and yearly rupee cost from Analytics; portfolio costs are costs.expense.')
def costs(ctx, q):
    scope, scheme = fund_for(ctx, q)
    holdings = stored_holdings(ctx, scope)
    held = [row for row in holdings if row.scheme_id == str(scheme.id) and row.current_value is not None]
    if not held:
        ter = _latest_ter_for_scheme(ctx.db, scheme.id)
        if ter is None:
            return unavailable(ctx, scope, scheme, 'fund.costs', 'costs')
        return packed(ctx, scope, 'fund.costs',
            (figure(scope, 'fund', scheme.name, 'text'), figure(scope, 'expense', ter[0], 'pct', as_of=ter[1])),
            dates={'reference': ter[1]})
    page = asyncio.run(_weighted_ter_for_holdings(ctx.db, held))
    if page.weighted_ter is None or page.cost_1y is None:
        return unavailable(ctx, scope, scheme, 'fund.costs', 'costs')
    return packed(ctx, scope, 'fund.costs',
        (figure(scope, 'expense', Decimal(page.weighted_ter), 'pct'), figure(scope, 'annual_cost', Decimal(page.cost_1y)),
         figure(scope, 'fund', scheme.name, 'text'),
         figure(scope, 'holding_value', sum((Decimal(row.current_value) for row in held), Decimal('0')))),
        missing=missing_lines(ctx, scope, not_counted_funds(holdings)), dates={'reference': page.reference_period} if page.reference_period else {})


@skill(key='fund.changes', pack='fund', version=1, inputs=FundIn, consent='mira', card='fund-returns',
       examples=examples('changes in this fund', 'Is fund mein badlav'),
       covers='Compares the last two holdings files and lists managers who started after the older file; price movements are portfolio.movers.')
def changes(ctx, q):
    from app.services.explore.holdings_changes import holdings_changes, Unavailable as ChangesUnavailable
    scope, scheme = fund_for(ctx, q)
    page = holdings_changes(ctx.db, scheme.id, now=datetime.combine(ctx.today, datetime.min.time(), timezone.utc))
    if isinstance(page, ChangesUnavailable) or page.comparison is None:
        return unavailable(ctx, scope, scheme, 'fund.changes', 'holdings')
    since = page.comparison.previous_month
    from app.models.reference import DisclosureBatch
    from app.models.enums import DisclosureBatchStatus
    older = ctx.db.scalar(select(func.max(DisclosureBatch.as_of_date)).where(
        DisclosureBatch.scheme_id == scheme.id, DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.as_of_date >= since, DisclosureBatch.as_of_date < page.disclosure_as_of.replace(day=1)))
    since = older or since
    rows = [{'name': figure(scope, 'name', row.name, 'text'),
             'change': figure(scope, 'transaction_type', row.kind, 'text')}
            for row in page.rows if row.kind in ('new', 'exited')]
    managers = build_manager(ctx.db, scheme, ctx.today)
    if not isinstance(managers, Unavailable):
        rows.extend({'name': figure(scope, 'manager', row.name, 'text'),
                     'since': figure(scope, 'since', row.managing_since, 'date')}
                    for row in managers.managers if row.managing_since and since < row.managing_since <= ctx.today)
    return packed(ctx, scope, 'fund.changes',
        (figure(scope, 'change_count', Decimal(len(rows)), 'count'), figure(scope, 'fund', scheme.name, 'text'),
         figure(scope, 'since', since, 'date')), rows={'changes': tuple(rows)} if rows else {},
        dates={'holdings': page.disclosure_as_of}, card='fund-returns')
