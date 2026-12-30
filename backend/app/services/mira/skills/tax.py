"""Thin, read-only adapters to the dated Tax & Gains and what-if engines."""
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import Field
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day
from app.services.mira.registry import skill
from app.services.mira.skills.portfolio import PackIn, examples, figure, pack_scope, packed
from app.services.mira.skills.shared import line, missing_lines
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.tax import TEXTS
from app.services.tax.classes import TaxClass
from app.services.tax.lots import build_lots, exemption_used_this_year, lots_turning_long_term, realised_sales
from app.services.tax.report import tax_report
from app.services.tax.report import tax_year_bounds
from app.services.tax.rules import NoTaxRule, rule_for
from app.services.tax.whatif import run_whatif
from app.services.tax.whatif_lots import WhatIfInputError
from app.services.tax.whatif_schemas import SellIn, WhatIfRequest


class TaxIn(PackIn):
    period: str | None = Field(default=None, pattern=r'^\d{4}-\d{2}$')
    days: int = Field(default=30, ge=1, le=3660)


def _year(ctx, q):
    first = ctx.today.year if ctx.today.month >= 4 else ctx.today.year - 1
    year = q.period or f'{first}-{str(first + 1)[-2:]}'
    try:
        tax_year_bounds(year)
    except ValueError:
        raise MiraError('not_found', ctx.language) from None
    return year


def _people(ctx, scope):
    return [replace(scope, member_id=mid, member_ids=(mid,), scope='member',
                    member_name=ctx.db.get(HouseholdMember, mid).name) for mid in scope.member_ids]


def _excluded(ctx, names):
    return (line(ctx, TEXTS, 'tax.missing', items=', '.join(dict.fromkeys(names))),) if names else ()


def _report(ctx, scope, q):
    return tax_report(ctx.db, member_ids=scope.member_ids, tax_year=_year(ctx, q), today=ctx.today)


def _warnings(ctx, scope, page):
    missing = list(missing_lines(ctx, scope) + _excluded(ctx, [item.fund for item in page.not_included]))
    for name in page.slab_missing_names:
        missing.append(line(ctx, TEXTS, 'tax.no_slab', who=name))
    if page.warnings or page.partial:
        missing.append(line(ctx, TEXTS, 'tax.no_history'))
    if any(part.estimate.surcharge_notice for part in page.parts):
        missing.append(line(ctx, TEXTS, 'tax.no_surcharge'))
    return tuple(missing)


@skill(key='tax.gains_this_year', pack='tax', version=1, inputs=TaxIn, consent='mira', card='mf-tax-tab',
       examples=examples('my tax on recorded sales', 'Meri bikri ka tax'),
       covers='Shows the Tax & Gains realised tax estimate for a financial year; a hypothetical sale uses tax.sale_what_if.')
def gains_this_year(ctx, q):
    scope = pack_scope(ctx, q)
    _year(ctx, q)
    try:
        page = _report(ctx, scope, q)
    except NoTaxRule:
        return packed(ctx, scope, 'tax.gains_this_year')
    missing = _warnings(ctx, scope, page)
    if page.estimated_tax is None or page.slab_missing_names:
        return packed(ctx, scope, 'tax.gains_this_year', missing=missing or (line(ctx, COMMON, 'state.empty'),))
    return packed(ctx, scope, 'tax.gains_this_year',
        (figure(scope, 'estimated_tax', page.estimated_tax, period=page.tax_year),
         figure(scope, 'year', page.tax_year, 'text')),
        missing=missing + (line(ctx, COMMON, 'check.estimate'),), dates={'nav': page.nav_date} if page.nav_date else {}, card='mf-tax-tab')


@skill(key='tax.allowance_left', pack='tax', version=1, inputs=TaxIn, consent='mira', card='mf-tax-tab',
       examples=examples('unused tax free allowance', 'Bachi hui tax free seema'),
       covers='Shows each adult equity capital gains allowance separately for the current financial year; never pools family allowances.')
def allowance_left(ctx, q):
    scope = pack_scope(ctx, q)
    year = _year(ctx, q)
    if q.period is not None and q.period != _year(ctx, TaxIn()):
        raise MiraError('not_found', ctx.language)
    rows, missing = [], list(missing_lines(ctx, scope))
    try:
        limit = rule_for(ctx.db, TaxClass.EQUITY_ORIENTED, ctx.today).ltcg_exemption
        for person in _people(ctx, scope):
            used = exemption_used_this_year(ctx.db, person.member_id, ctx.today)
            if used is None or limit is None:
                missing.append(line(ctx, COMMON, 'state.empty'))
                continue
            rows.append({'name': figure(person, 'name', person.member_name, 'text'),
                         'left': figure(person, 'allowance_left', max(limit - used, Decimal('0'))),
                         'limit': figure(person, 'allowance_limit', limit),
                         'year': figure(person, 'year', year, 'text')})
    except NoTaxRule:
        missing.append(line(ctx, COMMON, 'state.empty'))
    figures = (rows[0]['left'], rows[0]['limit']) if len(scope.member_ids) == 1 and rows else ()
    if figures:
        figures += (figure(scope, 'year', year, 'text'),)
    return packed(ctx, scope, 'tax.allowance_left', figures, rows={'members': tuple(
        {'name': row['name'], 'allowance_left': row['left'], 'limit': row['limit'], 'year': row['year']}
        for row in rows)} if rows else {}, missing=missing)


@skill(key='tax.lots', pack='tax', version=1, inputs=TaxIn, consent='mira', card='mf-tax-working',
       examples=examples('my purchase lots', 'Mere kharid ke lots'),
       covers='Lists open FIFO tax lots, units and known costs; approaching long term dates use tax.turning_long_term.')
def lots(ctx, q):
    scope = pack_scope(ctx, q)
    _year(ctx, q)
    rows, excluded = [], []
    for person in _people(ctx, scope):
        for lot in build_lots(ctx.db, member_id=person.member_id, scheme_id=q.fund, as_of=ctx.today):
            row = {'name': figure(person, 'name', ctx.db.get(Scheme, lot.scheme_id).name, 'text'),
                   'units': figure(person, 'lot_units', lot.units, 'units')}
            if lot.purchase_date:
                row['date'] = figure(person, 'purchase_date', lot.purchase_date, 'date')
            if lot.cost_known:
                row['cost'] = figure(person, 'lot_cost', lot.cost)
            if not lot.cost_known or not lot.rule_available or lot.warnings:
                excluded.append(ctx.db.get(Scheme, lot.scheme_id).name)
            rows.append(row)
    figures = (figure(scope, 'lot_count', Decimal(len(rows)), 'count'),) if rows else ()
    if rows and q.fund:
        figures += (figure(scope, 'fund', ctx.db.get(Scheme, q.fund).name, 'text'),)
    return packed(ctx, scope, 'tax.lots', figures,
                  rows={'lots': tuple(rows)} if rows else {}, missing=missing_lines(ctx, scope) + _excluded(ctx, excluded))


@skill(key='tax.turning_long_term', pack='tax', version=1, inputs=TaxIn, consent='mira', card='mf-tax-working',
       examples=examples('lots becoming long term', 'Long term hone wale lots'),
       covers='Lists eligible lots crossing the dated tax rule threshold within the requested days; this is not a sale recommendation.')
def turning_long_term(ctx, q):
    scope = pack_scope(ctx, q)
    _year(ctx, q)
    rows, unavailable = [], False
    for person in _people(ctx, scope):
        lots = build_lots(ctx.db, member_id=person.member_id, scheme_id=q.fund, as_of=ctx.today)
        unavailable = unavailable or any(not lot.rule_available or not lot.cost_known for lot in lots)
        page = lots_turning_long_term(lots, ctx.today, q.days)
        rows.extend({'name': figure(person, 'name', ctx.db.get(Scheme, lot.scheme_id).name, 'text'),
                     'date': figure(person, 'long_term_date', lot.long_term_on, 'date'),
                     'units': figure(person, 'lot_units', lot.units, 'units')} for lot in page)
    missing = missing_lines(ctx, scope)
    if not rows:
        missing += (line(ctx, TEXTS, 'tax.cannot_work_out') if unavailable else
                    line(ctx, TEXTS, 'tax.turning_long_term.none', date=day(ctx.today + timedelta(days=q.days), ctx.language)),)
    return packed(ctx, scope, 'tax.turning_long_term',
                  (figure(scope, 'lot_count', Decimal(len(rows)), 'count'),
                   figure(scope, 'until', ctx.today + timedelta(days=q.days), 'date')) if rows else (),
                  rows={'lots': tuple(rows)} if rows else {}, missing=missing)


@skill(key='tax.sale_what_if', pack='tax', version=1, inputs=TaxIn, consent='mira', card='mf-tax-working',
       examples=examples('tax on a possible sale', 'Bechne par kitna tax'),
       covers='Calls the existing what-if calculator for one adult and amount; saves nothing and does not execute a sale.')
def sale_what_if(ctx, q):
    scope = pack_scope(ctx, q)
    _year(ctx, q)
    if scope.member_id is None or q.fund is None or q.amount is None:
        raise MiraError('not_found', ctx.language)
    try:
        page = run_whatif(ctx.db, WhatIfRequest(member_id=scope.member_id, sale_date=ctx.today,
            sells=[SellIn(scheme_id=q.fund, by='amount', value=q.amount)]))
    except (NoTaxRule, WhatIfInputError):
        return packed(ctx, scope, 'tax.sale_what_if')
    names = [item.scheme_name for item in page.unavailable_funds] + [item.scheme_name for item in page.needs_input]
    names += [ctx.db.get(Scheme, item.scheme_id).name for item in page.blocked]
    missing = missing_lines(ctx, scope) + _excluded(ctx, names) + (line(ctx, COMMON, 'check.estimate'),)
    if page.warnings:
        missing += (line(ctx, TEXTS, 'tax.no_history'),)
    if page.surcharge_notice:
        missing += (line(ctx, TEXTS, 'tax.no_surcharge'),)
    if page.withheld:
        missing += (page.withheld.text,)
        if page.withheld.reason == 'slab_missing':
            missing += (line(ctx, TEXTS, 'tax.no_slab', who=scope.member_name),)
    if page.withheld or page.costs is None or page.costs.reinvestable is None:
        return packed(ctx, scope, 'tax.sale_what_if', missing=missing)
    stt = Decimal(page.costs.stt)
    receive = Decimal(page.costs.sale_value) - Decimal(page.costs.exit_load) - stt - Decimal(page.costs.tax_total)
    return packed(ctx, scope, 'tax.sale_what_if',
        tuple(figure(scope, key, Decimal(value)) for key, value in (
            ('receive', receive), ('tax', page.costs.tax_total),
            ('exit_load', page.costs.exit_load), ('sale_value', page.costs.sale_value)) if value is not None),
        missing=missing, dates={'tax': page.settings_used.rates_as_on}, card='mf-tax-working')


@skill(key='tax.report', pack='tax', version=1, inputs=TaxIn, consent='mira', card='mf-tax-tab',
       examples=examples('my tax report', 'Meri tax report'),
       covers='Prepares read-only tax report figures; generating or saving a report job requires the separate confirmation flow.')
def report(ctx, q):
    scope = pack_scope(ctx, q)
    _year(ctx, q)
    try:
        page = _report(ctx, scope, q)
    except NoTaxRule:
        return packed(ctx, scope, 'tax.report')
    return packed(ctx, scope, 'tax.report',
        tuple(figure(scope, key, value, period=page.tax_year) for key, value in (
            ('estimated_tax', None if page.slab_missing_names else page.estimated_tax),
            ('realised_st', page.realised_st), ('realised_lt', page.realised_lt)) if value is not None)
        + (figure(scope, 'year', page.tax_year, 'text'),),
        missing=_warnings(ctx, scope, page) + (line(ctx, COMMON, 'check.estimate'),),
        dates={'nav': page.nav_date} if page.nav_date else {}, card='mf-tax-tab')
