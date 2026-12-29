import asyncio
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select

from app.models.folio import Folio
from app.services.admin.degraded import record_degraded
from app.services.dashboard.holdings import compute_holdings
from app.services.dashboard.xirr import calculate_dashboard_xirr
from app.services.home.context import load_home_inputs
from app.services.home.movers import compute_movers
from app.services.home.wealth import build_wealth_series
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, SkillContext, SkillResult, scope_for
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.portfolio import TEXTS


class ChangeExplainedIn(MemberIn):
    pass


class ReturnsIn(MemberIn):
    pass


def _missing(ctx, scope):
    months = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
              'September', 'October', 'November', 'December')
    folios = ctx.db.scalars(select(Folio).where(
        Folio.household_member_id.in_(scope.member_ids), Folio.has_coverage_gap.is_(True),
    ).order_by(Folio.folio_number)).all()
    return tuple(TEXTS['portfolio.missing'][ctx.language][0].format(
        folio=folio.folio_number, date=f'{folio.last_seen_as_of.day} {months[folio.last_seen_as_of.month - 1]}',
    ) for folio in folios if folio.last_seen_as_of is not None)


@skill(key='portfolio.change_explained', pack='portfolio', version=1,
       inputs=ChangeExplainedIn, consent='mira', card='home-wealth',
       covers='Explains the last priced day of mutual fund changes and net new money, but cannot explain changes without comparable prices.',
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
    movers = compute_movers(inputs.funds, ctx.today, view='fund')
    missing = _missing(ctx, scope)
    if movers.as_of_nav_date is None or movers.previous_nav_date is None or movers.partial:
        record_degraded('mira', 'prices_unavailable', 'portfolio.change_explained', 'Comparable prices unavailable')
        return SkillResult((), {}, missing + (COMMON['error.figure_check'][ctx.language][0],),
                           '', {}, 'home-wealth')
    wealth = build_wealth_series(ctx.db, scope, inputs, today=ctx.today, period='1D')
    day = movers.as_of_nav_date
    new_money, market = wealth.net_contributions, movers.net_change
    return SkillResult(tuple(Figure(key, value, 'inr', ctx.member_label, '1D', day) for key, value in (
        ('new_money', new_money), ('market', market), ('total_change', new_money + market),
    )), {}, missing, 'new_money + market = total_change', {'nav': day}, 'home-wealth')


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
    holdings = asyncio.run(compute_holdings(ctx.db, list(scope.member_ids),
                                           allow_stale_today=True, stored_only=True))
    summary = calculate_dashboard_xirr(ctx.db, list(scope.member_ids), holdings)
    figures = tuple(Figure(key, Decimal(value), 'pct', ctx.member_label, None, summary.as_of)
                    for key, value in (('lifetime_xirr', summary.lifetime_xirr),
                                       ('current_holdings_xirr', summary.current_holdings_xirr)) if value is not None)
    missing = _missing(ctx, scope)
    if not figures:
        record_degraded('mira', 'returns_unavailable', 'portfolio.returns', 'Dashboard returns unavailable')
        missing += (COMMON['error.figure_check'][ctx.language][0],)
    return SkillResult(figures, {}, missing, 'calculate_dashboard_xirr',
                       {'nav': summary.as_of} if summary.as_of else {}, 'mf-overview-glance')
