"""Portfolio skills: thin wrappers around the services behind Home and the mutual fund overview."""
import asyncio
from datetime import timedelta
from decimal import Decimal
from typing import Literal

from sqlalchemy import func, select

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.transaction import Transaction
from app.services.admin.degraded import record_degraded
from app.services.dashboard.schemas import not_counted_funds
from app.services.dashboard.xirr import calculate_dashboard_xirr, net_signed_flows
from app.services.home.context import load_home_inputs, valued_amounts_by_scheme
from app.services.home.wealth import build_wealth_series
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, SkillContext, SkillResult, scope_for
from app.services.mira.skills.shared import line, missing_lines, stored_holdings, period_words
from app.services.mira.templates.portfolio import TEXTS

SWITCHES = (TransactionType.SWITCH_IN, TransactionType.SWITCH_OUT)


class TotalValueIn(MemberIn):
    pass


class ChangeExplainedIn(MemberIn):
    period: Literal['1D', '1W', '1M', '1Y'] = '1D'       # Home's own periods


class ReturnsIn(MemberIn):
    pass


@skill(key='portfolio.total_value', pack='portfolio', version=1, inputs=TotalValueIn,
       consent='mira', card='home-wealth',
       covers='Says what the mutual funds are worth now, as Home shows it. Gold, property and what caused a change are other skills.',
       examples=(
           ('en', 'What is my portfolio worth?'), ('en', 'How much money do I have in mutual funds?'),
           ('en', 'Show my total value'), ('en', 'What is the family total today?'),
           ('en', "What is Papa's portfolio worth now?"), ('en', 'How much are all my funds worth?'),
           ('en', 'Current value of my investments'), ('en', 'My total corpus'),
           ('en', 'Where does my portfolio stand?'), ('en', 'Total amount in funds as of today'),
           ('hi-en', 'Mera total kitna hai?'), ('hi-en', 'Portfolio ki value batao'),
           ('hi-en', 'Family ka kul paisa kitna hai?'), ('hi-en', 'Abhi mere funds ki kimat kya hai?'),
           ('hi-en', 'Mummy ka portfolio kitne ka hai?'),
       ))
def total_value(ctx: SkillContext, q: TotalValueIn) -> SkillResult:
    scope = pack_scope(ctx, q)
    holdings = stored_holdings(ctx, scope)
    missing = missing_lines(ctx, scope, not_counted_funds(holdings))
    amounts = valued_amounts_by_scheme(holdings)
    if not amounts:
        return SkillResult((), {}, missing, 'portfolio.total_value', {}, 'home-wealth')
    dates = [row.current_nav_date for row in holdings if not row.nav_unavailable and row.current_nav_date]
    as_of = max(dates) if dates else None
    return SkillResult((Figure('total', sum(amounts.values(), Decimal('0')), 'inr', scope.member_name, None, as_of),),
                       {}, missing, 'portfolio.total_value', {'nav': as_of} if as_of else {}, 'home-wealth')


def _switches_on_the_way(ctx, scope, wealth):
    """Switch money that left one fund before the period and reached the other inside it, or the reverse.

    Home counts it as money in or out. For a person it is neither, so it gets a line of its own."""
    rows = ctx.db.scalars(select(Transaction).join(Folio, Folio.id == Transaction.folio_id).where(
        Folio.household_member_id.in_(scope.member_ids), Transaction.type.in_(SWITCHES),
        Transaction.date > wealth.start_effective, Transaction.date <= wealth.end)).all()
    return -sum((signed for _, signed in net_signed_flows(list(rows), frozenset({TransactionType.SWITCH_IN}))),
                Decimal('0'))


@skill(key='portfolio.change_explained', pack='portfolio', version=1,
       inputs=ChangeExplainedIn, consent='mira', card='home-wealth',
       covers='Splits a change in mutual fund value over a day, week, month or year into new money and market. Which funds moved most, and why, are other skills.',
       examples=(
           ('en', 'Why did my mutual fund value move?'), ('en', 'Explain the last priced day'),
           ('en', 'Separate my deposits from the market move'), ('en', 'How much came from price changes?'),
           ('en', 'Did adding money raise my portfolio?'), ('en', 'Explain the fall since the previous price'),
           ('en', 'What changed for the family today?'), ('en', 'Did a transfer add new money?'),
           ('en', 'What was the net money added?'), ('en', 'Show the market part of the change'),
           ('hi-en', 'Aaj fund value kyun badli?'), ('hi-en', 'Market se kitna change hua?'),
           ('hi-en', 'Naya paisa aur return alag dikhao'), ('hi-en', 'Family transfer se total badha kya?'),
           ('hi-en', 'Pichle price ke baad kya badla?'),
       ))
def change_explained(ctx: SkillContext, q: ChangeExplainedIn) -> SkillResult:
    scope = pack_scope(ctx, q)
    inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today,
                                         nav_start=ctx.today - timedelta(days=400), view='fund'))
    missing = missing_lines(ctx, scope, inputs.not_counted)
    wealth = build_wealth_series(ctx.db, scope, inputs, today=ctx.today, period=q.period)
    if wealth.empty or inputs.movers.as_of_nav_date is None or inputs.movers.previous_nav_date is None:
        record_degraded('mira', 'prices_unavailable', 'portfolio.change_explained', 'Comparable prices unavailable')
        return SkillResult((), {}, missing + (line(ctx, TEXTS, 'portfolio.no_prices'),), 'portfolio.change_explained', {}, 'home-wealth')
    moving = _switches_on_the_way(ctx, scope, wealth)
    new_money, market = wealth.net_contributions - moving, wealth.change_amount
    total_change = wealth.end_value - wealth.start_value
    other = total_change - new_money - market - moving      # gifts, bonus units, a purchase at another day's price
    if abs(other) < 1:                                      # paise from rounding, not a reason
        other, total_change = Decimal('0'), new_money + market + moving
    lines = [('new_money', new_money), ('market', market), ('moving', moving), ('other', other), ('total_change', total_change)]
    figures = [Figure(key, value, 'inr', scope.member_name, q.period, wealth.end)
               for key, value in lines if value or key not in ('moving', 'other')]
    figures.append(Figure('since', wealth.start_effective, 'date', scope.member_name, q.period, wealth.end))
    figures.append(Figure('change_magnitude', abs(total_change), 'inr', scope.member_name, q.period, wealth.end))
    return SkillResult(tuple(figures), {}, missing, 'portfolio.change_explained', {'nav': wealth.end}, 'home-wealth')


@skill(key='portfolio.returns', pack='portfolio', version=1, inputs=ReturnsIn,
       consent='mira', card='mf-overview-glance',
       covers='Shows the dashboard mutual fund returns for the selected people, but cannot forecast returns or fill gaps in statements.',
       examples=(
           ('en', 'What are my fund returns?'), ('en', 'Show my lifetime XIRR'),
           ('en', 'What is my current holdings return?'), ('en', 'How have my funds performed?'),
           ('en', 'Show the return on the dashboard'), ('en', 'What is the family XIRR?'),
           ('en', 'Explain the recorded fund return'), ('en', 'How much return did these holdings make?'),
           ('en', 'Show annualised mutual fund returns'), ('en', 'Are my returns available?'),
           ('hi-en', 'Mere funds ka return kya hai?'), ('hi-en', 'Family ka XIRR dikhao'),
           ('hi-en', 'Abhi ke holdings ka return batao'), ('hi-en', 'Dashboard wala return kitna hai?'),
           ('hi-en', 'Purane investment ka XIRR kya bana?'),
       ))
def returns(ctx: SkillContext, q: ReturnsIn) -> SkillResult:
    scope = pack_scope(ctx, q)
    holdings = stored_holdings(ctx, scope)
    summary = calculate_dashboard_xirr(ctx.db, list(scope.member_ids), holdings)
    # The service gives fractions (0.142). Every percentage in Mira is out of a hundred.
    figures = [Figure(key, Decimal(value) * 100, 'pct', scope.member_name, None, summary.as_of)
               for key in ('lifetime_xirr', 'current_holdings_xirr', 'lifetime_since_purchase', 'current_holdings_since_purchase')
               if (value := getattr(summary, key)) is not None]
    missing = list(missing_lines(ctx, scope, not_counted_funds(holdings)))
    cautions = {summary.lifetime_xirr_caution, summary.current_holdings_xirr_caution}
    if 'young' in cautions:
        missing.append(line(ctx, TEXTS, 'portfolio.returns.young'))
    if 'single_transaction' in cautions:
        missing.append(line(ctx, TEXTS, 'portfolio.returns.one_purchase'))
    if summary.lifetime_xirr_disclaimer or summary.current_holdings_xirr_disclaimer:
        missing.append(line(ctx, TEXTS, 'portfolio.returns.opening'))
    if figures:
        since = ctx.db.scalar(select(func.min(Transaction.date)).join(Folio, Folio.id == Transaction.folio_id)
                              .where(Folio.household_member_id.in_(scope.member_ids)))
        figures.append(Figure('since', since, 'date', scope.member_name, None, summary.as_of))
    else:
        record_degraded('mira', 'returns_unavailable', 'portfolio.returns', 'Dashboard returns unavailable')
        missing.append(line(ctx, TEXTS, 'portfolio.no_return'))
    return SkillResult(tuple(figures), {}, tuple(missing), 'portfolio.returns',
                       {'nav': summary.as_of} if summary.as_of else {}, 'mf-overview-glance')


# A4 helpers are kept here because the packet permits only the six pack files.
from dataclasses import replace
from uuid import UUID

from pydantic import Field, field_validator

from app.models.enums import Relationship
from app.models.user import HouseholdMember
from app.services.analytics.investment_withdrawal import compute_investment_withdrawal
from app.services.home.allocation import load_allocation
from app.services.home.benchmarks import load_cap_mix, recommend_benchmark, HOME_BENCHMARKS
from app.services.mira.errors import MiraError
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.fund import TEXTS as FUND_TEXTS
from app.services.mira.templates.overlap import TEXTS as OVERLAP_TEXTS


class PackIn(MemberIn):
    fund: UUID | None = None
    amount: Decimal | None = Field(default=None, gt=0, allow_inf_nan=False)

    @field_validator('amount', mode='before')
    @classmethod
    def decimal_amount(cls, value):
        if isinstance(value, (float, bool)):
            raise ValueError('Use decimal strings')
        return value


def pack_scope(ctx, q):
    scope = scope_for(ctx, q)
    people = [ctx.db.get(HouseholdMember, mid) for mid in scope.member_ids]
    if q.member_id and people[0].relationship == Relationship.CHILD:
        error = MiraError('not_found', ctx.language)
        error.reason = 'guard.child'
        raise error
    people = [person for person in people if person.relationship != Relationship.CHILD]
    if not people and scope.member_ids:
        error = MiraError('not_found', ctx.language)
        error.reason = 'guard.child'
        raise error
    ids = tuple(dict.fromkeys(person.id for person in people))
    owner = people[0].name if len(people) == 1 else scope.member_name
    return replace(scope, member_ids=ids, member_id=ids[0] if len(ids) == 1 else None,
                   scope='member' if len(ids) == 1 else 'aggregate', member_name=owner)


def figure(scope, key, value, unit='inr', period=None, as_of=None):
    return Figure(key, value, unit, scope.member_name, period, as_of)


def packed(ctx, scope, key, figures=(), *, rows=None, missing=(), dates=None, card=None):
    missing = tuple(missing)
    if not figures and not rows and not missing:
        missing = (line(ctx, COMMON, 'state.empty'),)
    notes = {line(ctx, COMMON, 'check.estimate'), line(ctx, FUND_TEXTS, 'fund.returns.past'),
             line(ctx, OVERLAP_TEXTS, 'overlap.note')}
    if missing and (not figures and not rows or any(text not in notes for text in missing)):
        record_degraded('mira', 'data_unavailable', key, 'Some requested data unavailable')
    return SkillResult(tuple(figures), rows or {}, missing, key, dates or {}, card)


def examples(subject, hindi):
    return tuple(('en', text) for text in (
        f'Show {subject}', f'Tell me about {subject}', f'What is {subject}?',
        f'Check {subject}', f'Explain {subject}', f'Help me read {subject}',
        f'Give me {subject}', f'Find {subject}', f'Can I see {subject}?', f'Look up {subject}',
    )) + tuple(('hi-en', text) for text in (
        f'{hindi} dikhao', f'{hindi} batao', f'{hindi} kya hai?', f'{hindi} samjhao', f'{hindi} dekhna hai',
    ))


@skill(key='portfolio.allocation', pack='portfolio', version=1, inputs=MemberIn, consent='mira',
       card='home-allocation', examples=examples('my allocation', 'Mera allocation'),
       covers='Shows the Home asset allocation for the selected adults; individual holdings are portfolio.holdings.')
def allocation(ctx, q):
    scope = pack_scope(ctx, q)
    members = [(mid, ctx.db.get(HouseholdMember, mid).name) for mid in scope.member_ids]
    if scope.scope == 'aggregate' and set(scope.member_ids) != set(ctx.member_ids):
        from app.services.home.allocation import build_allocation
        pages = [asyncio.run(load_allocation(ctx.db, ctx.user.id, scope='member',
                    household_member_ids=(mid,), members=[(mid, name)], on=ctx.today)) for mid, name in members]
        amounts = {key: sum((row.value for page in pages for row in page.classes
                             if row.key == key and row.value is not None), Decimal('0'))
                   for key in ('equity', 'debt', 'gold', 'real_estate', 'others')}
        page = build_allocation(total_value=sum(amounts.values(), Decimal('0')), mix=None, buckets=amounts, members=None)
        page = replace(page, approximate=any(p.approximate for p in pages),
                       not_counted=tuple(fund for p in pages for fund in p.not_counted))
    else:
        page = asyncio.run(load_allocation(ctx.db, ctx.user.id, scope=scope.scope,
            household_member_ids=scope.member_ids, members=members, on=ctx.today))
    rows = tuple({'name': figure(scope, 'name', row.label, 'text'),
                  'value': figure(scope, 'allocation_value', row.value),
                  'share': figure(scope, 'share', row.percentage, 'pct')}
                 for row in page.classes if row.status == 'live' and row.value is not None and row.value > 0)
    missing = missing_lines(ctx, scope, page.not_counted)
    if page.approximate:
        missing += (line(ctx, COMMON, 'check.estimate'),)
    return packed(ctx, scope, 'portfolio.allocation',
        (figure(scope, 'allocation_total', page.total_value),
         figure(scope, 'largest', max(rows, key=lambda row: row['value'].value)['name'].value, 'text'),
         max(rows, key=lambda row: row['value'].value)['share']) if rows else (),
        rows={'allocation': rows} if rows else {}, missing=missing, card='home-allocation')


@skill(key='portfolio.holdings', pack='portfolio', version=1, inputs=MemberIn, consent='mira',
       card='mf-overview-glance', examples=examples('my holdings', 'Mere holdings'),
       covers='Lists the stored mutual fund holdings and values; asset class shares are portfolio.allocation.')
def holdings(ctx, q):
    scope = pack_scope(ctx, q)
    page = stored_holdings(ctx, scope)
    grouped = {}
    for row in page:
        if row.current_value is None:
            continue
        name, value, on = grouped.get(row.scheme_id, (row.scheme_name, Decimal('0'), row.current_nav_date))
        grouped[row.scheme_id] = (name, value + Decimal(row.current_value), on)
    rows = tuple({'name': figure(scope, 'name', name, 'text'),
                  'value': figure(scope, 'holding_value', value, as_of=on)}
                 for name, value, on in sorted(grouped.values(), key=lambda item: -item[1]))
    figures = (figure(scope, 'fund_count', Decimal(len(rows)), 'count'),
               figure(scope, 'largest', rows[0]['name'].value, 'text')) if rows else ()
    return packed(ctx, scope, 'portfolio.holdings', figures, rows={'holdings': rows} if rows else {},
                  missing=missing_lines(ctx, scope, not_counted_funds(page)), card='mf-overview-glance')


@skill(key='portfolio.movers', pack='portfolio', version=1, inputs=MemberIn, consent='mira',
       card='home-wealth', examples=examples('the funds that moved most', 'Sabse zyada badle funds'),
       covers='Ranks funds by the latest price day move; portfolio.change_explained separates new money from market.')
def movers(ctx, q):
    scope = pack_scope(ctx, q)
    page = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=ctx.today - timedelta(days=15), view='fund'))
    changes = sorted(page.movers.funds, key=lambda row: -abs(row.change))
    rows = tuple({'name': figure(scope, 'name', row.name, 'text'),
                  'change': figure(scope, 'mover_change', row.change, as_of=page.movers.as_of_nav_date)} for row in changes)
    figures = (figure(scope, 'since', page.movers.previous_nav_date, 'date'),) if page.movers.previous_nav_date and rows else ()
    missing = missing_lines(ctx, scope, page.not_counted)
    if page.movers.previous_nav_date is None:
        figures, rows = (), ()
        missing += (line(ctx, TEXTS, 'portfolio.no_prices'),)
    return packed(ctx, scope, 'portfolio.movers', figures, rows={'funds': rows} if rows else {},
                  missing=missing, dates={'nav': page.nav_as_of} if page.nav_as_of else {}, card='home-wealth')


class CashFlowIn(MemberIn):
    period: str | None = Field(default=None, pattern=r'^\d{4}-(0[1-9]|1[0-2])$')


@skill(key='portfolio.money_in_out', pack='portfolio', version=1, inputs=CashFlowIn, consent='mira',
       card='mf-overview-glance', examples=examples('my money in and out', 'Mera jama aur nikala paisa'),
       covers='Totals recorded external cash flows over all statement history; market movements are portfolio.change_explained.')
def money_in_out(ctx, q):
    scope = pack_scope(ctx, q)
    page = asyncio.run(compute_investment_withdrawal(ctx.db, list(scope.member_ids), stored_only=True))
    months = [bucket for bucket in page.monthly if q.period in (None, bucket.period) and bucket.entries]
    put_in, taken_out = ((months[0].invested, months[0].withdrawn) if q.period and months
                         else (page.total_invested, page.total_withdrawn))
    figures = (figure(scope, 'put_in', Decimal(put_in)), figure(scope, 'taken_out', Decimal(taken_out)),
               figure(scope, 'since', min(entry.date for bucket in months for entry in bucket.entries), 'date')) if months else ()
    if figures and q.period:
        figures += (figure(scope, 'period', period_words(q.period, ctx.language), 'text'),)
    return packed(ctx, scope, 'portfolio.money_in_out', figures, missing=missing_lines(ctx, scope), card='mf-overview-glance')


class BenchmarkIn(MemberIn):
    period: Literal['1D', '1W', '1M', '1Y'] = '1Y'


@skill(key='portfolio.benchmark_gap', pack='portfolio', version=1, inputs=BenchmarkIn, consent='mira',
       card='home-wealth', examples=examples('my gap against the Home benchmark', 'Home benchmark se mera farak'),
       covers='Compares the Home period return with its recommended benchmark; these period rates are not yearly XIRR.')
def benchmark_gap(ctx, q):
    scope = pack_scope(ctx, q)
    inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=ctx.today - timedelta(days=400)))
    if scope.scope == 'aggregate' and set(scope.member_ids) != set(ctx.member_ids):
        from app.services.analytics.cap_allocation import build_cap_allocation
        from app.services.analytics.lookthrough import build_lookthrough_table
        from app.services.mira.skills.shared import stored_disclosure
        cap = build_cap_allocation(ctx.db, build_lookthrough_table(asyncio.run(stored_disclosure(ctx.db, scope.member_ids))))
        mix = None if cap.hide_headlines else {row.key: Decimal(row.percentage_equity) for row in cap.buckets
                                              if row.key in ('LARGE', 'MID', 'SMALL')}
    else:
        mix = load_cap_mix(ctx.db, ctx.user.id, scope=scope.scope, household_member_ids=scope.member_ids)
    choice = recommend_benchmark(mix)
    page = build_wealth_series(ctx.db, scope, inputs, today=ctx.today, period=q.period, benchmark=choice.index)
    missing = missing_lines(ctx, scope, inputs.not_counted)
    if page.change_pct is None or page.benchmark is None or page.benchmark.pct is None or not page.benchmark.available:
        return packed(ctx, scope, 'portfolio.benchmark_gap', missing=missing + (line(ctx, TEXTS, 'portfolio.no_return'),))
    return packed(ctx, scope, 'portfolio.benchmark_gap',
        (figure(scope, 'gap', page.change_pct - page.benchmark.pct, 'pct', q.period, page.end),
         figure(scope, 'portfolio_period_pct', page.change_pct, 'pct', q.period, page.end),
         figure(scope, 'benchmark_period_pct', page.benchmark.pct, 'pct', q.period, page.end),
         figure(scope, 'gap_magnitude', abs(page.change_pct - page.benchmark.pct), 'pct', q.period, page.end),
         figure(scope, 'benchmark', next(option.label for option in HOME_BENCHMARKS if option.index == choice.index), 'text'),
         figure(scope, 'period', period_words(q.period, ctx.language), 'text')),
        missing=missing, dates={'nav': page.end}, card='home-wealth')
