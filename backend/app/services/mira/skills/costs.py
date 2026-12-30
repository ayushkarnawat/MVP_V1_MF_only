"""Read-only cost estimates from Analytics and the existing FIFO sale selector."""
import asyncio
from decimal import Decimal
from uuid import UUID

from pydantic import Field

from app.models.reference import Scheme
from app.models.enums import PlanType
from app.services.analytics.ter import _direct_ter_gaps, _latest_ter_for_scheme, _weighted_ter_for_holdings
from app.services.dashboard.schemas import not_counted_funds
from app.services.mira.errors import MiraError
from app.services.mira.registry import skill
from app.services.mira.skills.portfolio import PackIn, examples, figure, pack_scope, packed
from app.services.mira.skills.shared import line, missing_lines, stored_holdings
from app.services.mira.templates.costs import TEXTS
from app.services.mira.templates.fund import TEXTS as FUND_TEXTS
from app.services.mira.money_text import rupees
from app.services.tax.rules import NoTaxRule
from app.services.tax.whatif_exit_load import exit_load_for
from app.services.tax.whatif_lots import SellInput, WhatIfInputError, select_lots


class ExitIn(PackIn):
    fund: UUID
    amount: Decimal = Field(gt=0, allow_inf_nan=False)


@skill(key='costs.expense', pack='costs', version=1, inputs=PackIn, consent='mira', card='mf-overview-glance',
       examples=examples('my yearly fund costs', 'Mere funds ka salana kharch'),
       covers='Shows Analytics weighted TER and annual rupee costs; exit charges belong to costs.exit_load_today.')
def expense(ctx, q):
    scope = pack_scope(ctx, q)
    holdings = stored_holdings(ctx, scope)
    page = asyncio.run(_weighted_ter_for_holdings(ctx.db,
        [row for row in holdings if row.current_value is not None and (q.fund is None or row.scheme_id == str(q.fund))]))
    missing = missing_lines(ctx, scope, not_counted_funds(holdings))
    if page.uncovered_schemes:
        missing += (line(ctx, TEXTS, 'costs.missing', years=str(ctx.today.year)),)
    if page.cost_1y is None or page.weighted_ter is None:
        return packed(ctx, scope, 'costs.expense', missing=missing + (line(ctx, TEXTS, 'costs.missing', years=str(ctx.today.year)),))
    return packed(ctx, scope, 'costs.expense',
        (figure(scope, 'annual_cost', Decimal(page.cost_1y)), figure(scope, 'expense', Decimal(page.weighted_ter), 'pct')),
        missing=missing, dates={'reference': page.reference_period} if page.reference_period else {})


@skill(key='costs.regular_vs_direct', pack='costs', version=1, inputs=PackIn, consent='mira', card='mf-overview-glance',
       examples=examples('what my regular plans cost me extra', 'Regular plan ka extra kharch'),
       covers='The yearly cost difference between the regular plans held and the direct plans of the same funds; total costs are costs.expense.')
def regular_vs_direct(ctx, q):
    scope = pack_scope(ctx, q)
    holdings = [row for row in stored_holdings(ctx, scope) if q.fund is None or row.scheme_id == str(q.fund)]
    if not holdings:
        return packed(ctx, scope, 'costs.regular_vs_direct')
    missing = missing_lines(ctx, scope, not_counted_funds(holdings))
    regular = [row for row in holdings if row.plan_type == PlanType.REGULAR]
    if not regular:
        return packed(ctx, scope, 'costs.regular_vs_direct', (figure(scope, 'kind', PlanType.DIRECT.value, 'text'),), missing=missing)
    ters = {row.scheme_id: ter for row in regular if (ter := _latest_ter_for_scheme(ctx.db, UUID(row.scheme_id)))}
    # A fund held in both plans is left out of the page's gap; here only its regular part counts.
    gaps = _direct_ter_gaps(ctx.db, regular, ters, held=PlanType.REGULAR)
    counted = [row for row in regular if row.scheme_id in gaps and row.current_value is not None]
    if len(counted) < len(regular):
        missing += (line(ctx, TEXTS, 'costs.missing', years=str(ctx.today.year)),)
    if not counted:
        return packed(ctx, scope, 'costs.regular_vs_direct', missing=missing)
    extra = sum((Decimal(row.current_value) * gaps[row.scheme_id] / 100 for row in counted), Decimal('0')).quantize(Decimal('0.01'))
    return packed(ctx, scope, 'costs.regular_vs_direct', (figure(scope, 'extra', extra),), missing=missing,
                  dates={'reference': max(ters[row.scheme_id][1] for row in counted)})


@skill(key='costs.exit_load_today', pack='costs', version=1, inputs=ExitIn, consent='mira', card='mf-tax-working',
       examples=examples('exit load on a sale today', 'Aaj bechne ka exit load'),
       covers='Uses the dated exit rule and FIFO selector for a chosen adult and amount; tax is tax.sale_what_if.')
def exit_load_today(ctx, q):
    scope = pack_scope(ctx, q)
    scheme = ctx.db.get(Scheme, q.fund)
    if scheme is None:
        raise MiraError('not_found', ctx.language)
    rule = exit_load_for(ctx.db, scheme.id, ctx.today)
    if rule is None:
        return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, TEXTS, 'costs.exit_load_today.unknown', fund=scheme.name),))
    if scope.member_id is None:
        return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, TEXTS, 'costs.exit_load_today.pick_person'),))
    holdings = [row for row in stored_holdings(ctx, scope) if row.scheme_id == str(scheme.id)]
    if not holdings or any(row.current_value is None for row in holdings):
        return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, FUND_TEXTS, 'fund.no_price', fund=scheme.name),))
    value = sum((Decimal(row.current_value) for row in holdings), Decimal('0'))
    if q.amount > value:
        return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, TEXTS, 'costs.exit_load_today.too_much',
                      fund=scheme.name, value=rupees(value)),))
    try:
        page = select_lots(ctx.db, member_id=scope.member_id, sell=SellInput(scheme.id, None, 'amount', q.amount),
                           sale_date=ctx.today)
    except WhatIfInputError as error:
        if error.code == 'recent_price_missing':
            return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, FUND_TEXTS, 'fund.no_price', fund=scheme.name),))
        reason = 'costs.exit_load_today.locked' if error.code == 'sale_over_holding' else 'costs.exit_load_today.unknown'
        return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, TEXTS, reason, fund=scheme.name),))
    except NoTaxRule:
        return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, TEXTS, 'costs.missing', years=str(ctx.today.year)),))
    if not page.lots or any(lot.load is None for lot in page.lots):
        return packed(ctx, scope, 'costs.exit_load_today', missing=(line(ctx, TEXTS, 'costs.exit_load_today.unknown', fund=scheme.name),))
    return packed(ctx, scope, 'costs.exit_load_today',
        (figure(scope, 'exit_load', sum((lot.load for lot in page.lots), Decimal('0'))),
         figure(scope, 'sale_value', q.amount), figure(scope, 'fund', scheme.name, 'text')),
        missing=missing_lines(ctx, scope))
