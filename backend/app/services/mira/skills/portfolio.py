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
from app.services.mira.skills.shared import line, missing_lines, stored_holdings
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
    scope = scope_for(ctx, q)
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
    scope = scope_for(ctx, q)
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
    scope = scope_for(ctx, q)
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
