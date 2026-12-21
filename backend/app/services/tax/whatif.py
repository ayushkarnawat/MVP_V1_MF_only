"""Read-only assembly of staged what-if calculations."""
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from collections.abc import Mapping
from uuid import UUID
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import SchemePlanType
from app.models.reference import Scheme
from app.services.tax.classes import TaxClass, tax_class_for
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.services.tax.availability import RECENT_PRICE_MISSING, SURCHARGE_NOT_INCLUDED, TAX_UNAVAILABLE, UnavailableFund
from app.services.tax.lots import build_lots, exemption_used_this_year, realised_sales, replay_warnings
from app.services.tax.profiles import member_tax_profile, TaxProfileView
from app.services.tax.replay import term_on
from app.services.tax.rules import NoTaxRule, TaxRule, rule_for
from app.services.tax.whatif_copy import (
    BLOCKED_TEXT, DISCLAIMER_LINE_1, DISCLAIMER_BANNER, STANDARD_LINE, FACT_LOAD_ENDS,
    FACT_SAME_HOUSE, FACT_REGULAR_TO_DIRECT, INCOME_BAND_TEXT,
)
from app.services.tax.whatif_exit_load import ExitLoadRule, lot_exit_load, exit_load_ends_in
from app.services.tax.whatif_lots import SellInput, WhatIfInputError, select_lots
from app.services.tax.whatif_math import (
    LotSale, TaxRates, HorizonResult, NoBreakEven, ZERO, cost_for_tax, tax_on_sale,
    gains_after_set_off, grow, reinvestable, round_rupee, compare_at_horizon,
    difference_per_year, break_even, sensitivity_grid, projection,
)
from app.services.tax.whatif_schemas import (
    WhatIfRequest, WhatIfResult, SellBlock, LotOut, BlockedOut, NeedsInput, Withheld,
    CostLines, SettingsUsed, BuyAmount, CompareRow, CompareResult,
)


def _money(value: Decimal) -> str:
    return str(round_rupee(value))


def _number(value: Decimal) -> str:
    return format(value, 'f').rstrip('0').rstrip('.') if '.' in format(value, 'f') else format(value, 'f')


def _rupees(value: Decimal) -> str:
    text = _money(abs(value))
    tail, head = text[-3:], text[:-3]
    groups = []
    while head:
        groups.append(head[-2:])
        head = head[:-2]
    return ('−' if value < ZERO else '') + '₹' + ','.join([*reversed(groups), tail])


def _required(value: Decimal | None) -> Decimal:
    if value is None:
        raise NoTaxRule('A required what-if tax-rule value is missing')
    return value


def _validate(request: WhatIfRequest) -> None:
    if request.member_id is None:
        raise WhatIfInputError('member_required')
    if not 1 <= request.horizon_years <= 30:
        raise WhatIfInputError('horizon_out_of_range')
    if len(request.buys) > 3:
        raise WhatIfInputError('too_many_buys')
    if request.buys and (sum((b.pct for b in request.buys), ZERO) != 100 or
                         any(b.pct <= ZERO for b in request.buys)):
        raise WhatIfInputError('split_not_100')
    for cagr in (request.keep_cagr, request.switch_cagr):
        if cagr is not None and not -1 < cagr <= 1:
            raise WhatIfInputError('cagr_out_of_range')
    for i, sell in enumerate(request.sells):
        for previous in request.sells[:i]:
            if sell.scheme_id == previous.scheme_id and (sell.folio_id is None or
                    previous.folio_id is None or sell.folio_id == previous.folio_id):
                raise WhatIfInputError('overlapping_sells')
    sold = {s.scheme_id for s in request.sells}
    loads = [load.scheme_id for load in request.overrides.exit_loads]
    no_loads = request.overrides.no_exit_load
    if (len(set(loads)) != len(loads) or len(set(no_loads)) != len(no_loads)
            or set(loads) & set(no_loads) or not (set(loads) | set(no_loads)) <= sold):
        raise WhatIfInputError('invalid_exit_load_override')


def _sale(lot, rule: TaxRule) -> LotSale:
    rate = rule.ltcg_rate if lot.long_term else rule.stcg_rate
    return LotSale(lot.cost, lot.value, lot.long_term, lot.grandfathered_cost,
                   'slab' if rate is None else 'equity', lot.load or ZERO)


def _rates(pairs: list[tuple[LotSale, TaxRule]], profile: TaxProfileView,
            exemption: Decimal) -> TaxRates:
    rules = [rule for _, rule in pairs]
    if not rules:
        raise WhatIfInputError('empty_sale')
    # The exemption belongs only to equity-oriented gains, once across the side.
    equity = [lot for lot, rule in pairs if rule.tax_class == TaxClass.EQUITY_ORIENTED]
    eligible = gains_after_set_off(equity).long_gain
    st_rates = {rule.stcg_rate for lot, rule in pairs if lot.rate_key != 'slab' and not lot.long_term}
    lt_rates = {rule.ltcg_rate for lot, rule in pairs if lot.rate_key != 'slab' and lot.long_term}
    if len(st_rates) > 1 or len(lt_rates) > 1:
        raise NoTaxRule('What-if fixed-rate lots have incompatible dated rates')
    surcharge = min(profile.surcharge_rate or ZERO, *(_required(r.surcharge_cap) for r in rules))
    return TaxRates(next(iter(st_rates), ZERO), next(iter(lt_rates), ZERO), min(exemption, eligible),
                    profile.slab_rate, surcharge, _required(rules[0].cess_rate),
                    _required(rules[0].stt_rate), _required(rules[0].stamp_duty_rate),
                    profile.surcharge_rate or ZERO)


def _tax(pairs: list[tuple[LotSale, TaxRule]], profile: TaxProfileView, exemption: Decimal):
    return tax_on_sale([lot for lot, _ in pairs], _rates(pairs, profile, exemption))


def _comparison(keep, buys, sale_date, profile, exemption, keep_cagr, switch_cagr, years):
    end = sale_date + relativedelta(years=years) + timedelta(days=1)
    keep_pairs, switch_pairs = [], []
    for lot, rule, purchased in keep:
        long = term_on(purchased, end, rule) == 'long'
        keep_pairs.append((replace(lot, long_term=long, exit_load=ZERO,
                                   rate_key='slab' if (rule.ltcg_rate if long else rule.stcg_rate) is None else 'equity'), rule))
    for amount, rule in buys:
        long = term_on(sale_date, end, rule) == 'long'
        switch_pairs.append((LotSale(amount, amount, long, None,
                             'slab' if (rule.ltcg_rate if long else rule.stcg_rate) is None else 'equity'), rule))
    keep_grown = [(replace(lot, value=grow(lot.value, keep_cagr, Decimal(years))), rule) for lot, rule in keep_pairs]
    switch_grown = [(replace(lot, value=grow(lot.value, switch_cagr, Decimal(years))), rule) for lot, rule in switch_pairs]
    kr, sr = _rates(keep_grown, profile, exemption), _rates(switch_grown, profile, exemption)
    raw = compare_at_horizon([lot for lot, _ in keep_pairs], [lot for lot, _ in switch_pairs],
                             keep_cagr, switch_cagr, years * 12, kr, sr)
    # Non-equity funds can have a holding-period rule other than twelve months.
    kt, st = _tax(keep_grown, profile, exemption).total, _tax(switch_grown, profile, exemption).total
    ka, sa = raw.keep_value - kt, raw.switch_value - st
    return HorizonResult(raw.keep_value, raw.switch_value, kt, st, ka, sa, sa - ka)


def run_whatif(db: Session, request: WhatIfRequest) -> WhatIfResult:
    _validate(request)
    today = datetime.now(ZoneInfo('Asia/Kolkata')).date()
    on = request.sale_date or today
    earliest = db.scalar(select(func.min(TaxRuleRow.effective_from)).where(
        TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED))))
    if on > today or earliest is not None and on < earliest or on.year + request.horizon_years >= 9999:
        raise WhatIfInputError('invalid_sale')
    empty = WhatIfResult(stage='lots', lots=[], blocked=[], needs_input=[],
        settings_used=SettingsUsed(exemption_used=None, exemption_source='unknown', income_band_text='',
                                  rates_as_on=on, rule_version=''),
        disclaimer=DISCLAIMER_BANNER, standard_line=STANDARD_LINE)
    start = date(on.year if on.month >= 4 else on.year - 1, 4, 1)
    for sale in realised_sales(db, member_ids=[request.member_id], from_date=start, to_date=on):
        if any(not part.rule_available for part in sale.parts):
            scheme = db.get(Scheme, sale.scheme_id)
            if not any(f.scheme_id == scheme.id for f in empty.unavailable_funds):
                empty.unavailable_funds.append(UnavailableFund(scheme.id, scheme.name, member_id=request.member_id))
    for item in [*request.sells, *request.buys]:
        scheme = db.get(Scheme, item.scheme_id)
        if scheme is None:
            raise WhatIfInputError('scheme_not_found')
        try:
            rule_for(db, tax_class_for(scheme, on), on, bought_on=on)
            if item in request.sells and any(not lot.rule_available for lot in
                    build_lots(db, member_id=request.member_id, scheme_id=scheme.id, as_of=on)):
                raise NoTaxRule(scheme.id)
        except NoTaxRule:
            if not any(f.scheme_id == scheme.id for f in empty.unavailable_funds):
                empty.unavailable_funds.append(UnavailableFund(scheme.id, scheme.name, member_id=request.member_id))
    if empty.unavailable_funds:
        empty.withheld = Withheld(reason='tax_rule_missing', text=TAX_UNAVAILABLE)
        return empty
    empty.warnings = replay_warnings(db, request.member_id, on, realised_from=start)
    if empty.warnings:
        empty.withheld = Withheld(reason='history_incomplete', text='not covered')
        return empty
    try:
        if request.overrides.exemption_used is None and exemption_used_this_year(db, request.member_id, on) is None:
            empty.withheld = Withheld(reason='exemption_unknown', text="1 sale can't be counted yet.")
            return empty
        return _run_whatif(db, request)
    except NoTaxRule:
        for scheme_id in dict.fromkeys(item.scheme_id for item in [*request.sells, *request.buys]):
            scheme = db.get(Scheme, scheme_id)
            empty.unavailable_funds.append(UnavailableFund(scheme.id, scheme.name, member_id=request.member_id))
        empty.withheld = Withheld(reason='tax_rule_missing', text=TAX_UNAVAILABLE)
        return empty
    except WhatIfInputError as exc:
        if exc.code != 'recent_price_missing':
            raise
        empty.withheld = Withheld(reason='recent_price_missing', text=RECENT_PRICE_MISSING)
        return empty


def _run_whatif(db: Session, request: WhatIfRequest) -> WhatIfResult:
    _validate(request)
    on = request.sale_date or datetime.now(ZoneInfo('Asia/Kolkata')).date()
    profile = member_tax_profile(db, request.member_id, on=on)
    equity_rule = rule_for(db, TaxClass.EQUITY_ORIENTED, on)
    used = (request.overrides.exemption_used if request.overrides.exemption_used is not None else
            exemption_used_this_year(db, request.member_id, on))
    exemption = max(_required(equity_rule.ltcg_exemption) - used, ZERO)
    income_band = INCOME_BAND_TEXT.get(profile.income_band, '')
    if profile.surcharge_rate is not None:
        income_band += (': no surcharge' if profile.surcharge_rate == ZERO else
                        f': {_number(profile.surcharge_rate * 100)}% surcharge')
    settings = SettingsUsed(exemption_used=_money(used), exemption_source=(
        'edited' if request.overrides.exemption_used is not None else 'tax_and_gains'),
        income_band_text=income_band, rates_as_on=on, rule_version=equity_rule.version)
    result = WhatIfResult(stage='lots', lots=[], blocked=[], needs_input=[], settings_used=settings,
                          disclaimer=DISCLAIMER_BANNER, standard_line=STANDARD_LINE)
    overrides = {r.scheme_id: ExitLoadRule(r.pct, r.days) for r in request.overrides.exit_loads}
    overrides.update({scheme_id: 'none' for scheme_id in request.overrides.no_exit_load})
    sale_pairs, keep, sell_schemes, versions, load_rules = [], [], [], [], []
    sale_value = load_total = stt = ZERO
    for sell in request.sells:
        scheme = db.get(Scheme, sell.scheme_id)
        if scheme is None:
            raise WhatIfInputError('scheme_not_found')
        sell_schemes.append(scheme)
        selection = select_lots(db, member_id=request.member_id, sell=SellInput(
            sell.scheme_id, sell.folio_id, sell.by, sell.value), sale_date=on)
        facts = list(selection.facts)
        lot_outputs = []
        for i, original in enumerate(selection.lots, 1):
            lot = original
            if sell.scheme_id in overrides:
                override = overrides[sell.scheme_id]
                lot = replace(lot, load=lot_exit_load(override, lot.purchase_date, on, lot.value),
                              load_ends_in=exit_load_ends_in(override, lot.purchase_date, on))
                old_fact = FACT_LOAD_ENDS.format(n=i, d=original.load_ends_in)
                if old_fact in facts:
                    facts.remove(old_fact)
                if lot.load_ends_in is not None:
                    facts.append(FACT_LOAD_ENDS.format(n=i, d=lot.load_ends_in))
            rule = rule_for(db, tax_class_for(scheme, on), on, bought_on=lot.purchase_date)
            versions.append(rule.version)
            item = _sale(lot, rule)
            sale_pairs.append((item, rule))
            keep.append((item, rule, lot.purchase_date))
            sale_value += lot.value
            load_total += lot.load or ZERO
            if lot.load:
                load_rules.append(f'Lot {len(sale_pairs)}: {_number(lot.load / lot.value * 100)}% × {_rupees(lot.value)}')
            if rule.tax_class == TaxClass.EQUITY_ORIENTED:
                stt += lot.value * _required(rule.stt_rate)
            cost = cost_for_tax(lot.cost, lot.grandfathered_cost, lot.value - (lot.load or ZERO))
            lot_outputs.append(LotOut(folio_id=lot.folio_id, purchase_date=lot.purchase_date,
                units=_number(lot.units), cost=_money(lot.cost), cost_for_tax=_money(cost),
                grandfathered_cost=_money(lot.grandfathered_cost) if lot.grandfathered_cost is not None else None,
                value=_money(lot.value), gain=_money(lot.value - lot.load - cost) if lot.load is not None else None,
                long_term=lot.long_term, load=_money(lot.load) if lot.load is not None else None,
                load_ends_in=lot.load_ends_in, becomes_long_in=lot.becomes_long_in))
        if any(lot.load is None for lot in selection.lots) and sell.scheme_id not in overrides:
            if not any(n.scheme_id == scheme.id for n in result.needs_input):
                result.needs_input.append(NeedsInput(scheme_id=scheme.id, scheme_name=scheme.name))
        result.lots.append(SellBlock(scheme_id=scheme.id, scheme_name=scheme.name,
            holding_value=_money(selection.holding_value), folios=selection.folios, lots=lot_outputs, facts=facts,
            nav_date=selection.nav_date, nav=_number(selection.nav)))
        result.facts.extend(f for f in facts if f not in result.facts)
        for block in selection.blocked:
            result.blocked.append(BlockedOut(scheme_id=block.scheme_id, folio_id=block.folio_id,
                units=_number(block.units), value=_money(block.value), reason=block.reason,
                until=block.until, fix=block.fix, text=BLOCKED_TEXT[block.reason].format(
                    date=block.until.strftime('%d %b %Y') if block.until else '')))
    buy_schemes, buy_rules = [], []
    for buy in request.buys:
        scheme = db.get(Scheme, buy.scheme_id)
        if scheme is None:
            raise WhatIfInputError('scheme_not_found')
        rule = rule_for(db, tax_class_for(scheme, on), on, bought_on=on)
        buy_schemes.append(scheme)
        buy_rules.append(rule)
        versions.append(rule.version)
        for sold in sell_schemes:
            if sold.amc_name == scheme.amc_name and FACT_SAME_HOUSE not in result.facts:
                result.facts.append(FACT_SAME_HOUSE)
            if (sold.base_name and sold.base_name == scheme.base_name and
                    sold.plan_type == SchemePlanType.REGULAR and scheme.plan_type == SchemePlanType.DIRECT
                    and FACT_REGULAR_TO_DIRECT not in result.facts):
                result.facts.append(FACT_REGULAR_TO_DIRECT)
    settings.rule_version = ', '.join(dict.fromkeys(versions)) or equity_rule.version
    if result.needs_input:
        result.withheld = Withheld(reason='exit_load_unknown', text='Exit load unknown')
        return result
    if not sale_pairs:
        return result
    result.stage = 'costs'
    costs = CostLines(sale_value=_money(sale_value), exit_load=_money(load_total), stt=_money(stt))
    result.costs = costs
    if profile.slab_rate is None and (any(lot.rate_key == 'slab' for lot, _ in sale_pairs) or
            any(rule.stcg_rate is None or rule.ltcg_rate is None for rule in buy_rules)):
        result.withheld = Withheld(reason='slab_missing', text='add your slab')
        return result
    rates = _rates(sale_pairs, profile, exemption)
    tax = tax_on_sale([lot for lot, _ in sale_pairs], rates)
    if profile.surcharge_rate is None and (tax.total > ZERO or request.buys):
        result.surcharge_notice = SURCHARGE_NOT_INCLUDED
    gains = gains_after_set_off([lot for lot, _ in sale_pairs])
    stamp = _required((buy_rules or [sale_pairs[0][1]])[0].stamp_duty_rate)
    reinvest = reinvestable(sale_value, load_total, stt, round_rupee(tax.total), stamp)
    if reinvest.reinvestable <= ZERO:
        raise WhatIfInputError('no_reinvestable_amount')
    for field in ('long_tax', 'short_tax', 'slab_tax', 'surcharge', 'cess'):
        setattr(costs, field, _money(getattr(tax, field)))
    costs.tax_total, costs.stamp_duty, costs.reinvestable = _money(tax.total), _money(reinvest.stamp_duty), _money(reinvest.reinvestable)
    costs.total_costs = _money(sale_value - reinvest.reinvestable)
    costs.total_costs_pct = str(((sale_value - reinvest.reinvestable) / sale_value * 100).quantize(Decimal('.1'), rounding=ROUND_HALF_UP))
    costs.rules = {
        'sale_value': f'{len(sale_pairs)} lots, FIFO',
        'exit_load': '; '.join(load_rules) or _rupees(ZERO),
        'stt': (f'{_number(_required(next(rule.stt_rate for _, rule in sale_pairs if rule.tax_class == TaxClass.EQUITY_ORIENTED)) * 100)}% on an equity fund sale'
                if any(rule.tax_class == TaxClass.EQUITY_ORIENTED for _, rule in sale_pairs) else _rupees(ZERO)),
        'long_tax': f'({_rupees(gains.long_gain)} − {_rupees(min(rates.exemption, gains.long_gain))} exempt) × {_number(rates.ltcg * 100)}%',
        'short_tax': f'{_rupees(gains.short_gain)} × {_number(rates.stcg * 100)}%',
        'slab_tax': f'{_rupees(gains.slab_gain)} × {_number((rates.slab or ZERO) * 100)}%',
        'surcharge': f'{_number(rates.surcharge * 100)}% of {_rupees(tax.long_tax + tax.short_tax + tax.slab_tax)}',
        'cess': f'{_number(rates.cess * 100)}% of {_rupees(tax.long_tax + tax.short_tax + tax.slab_tax + tax.surcharge)}',
        'tax_total': 'Tax + surcharge + cess',
        'stamp_duty': f'{_number(stamp * 100)}%',
        'reinvestable': 'Sale value − exit load − STT − tax − stamp duty',
        'total_costs': 'Sale value − reinvestable', 'total_costs_pct': 'Total costs ÷ sale value × 100',
    }
    if tax.slab_tax and rates.slab_surcharge != rates.surcharge:
        costs.rules['surcharge'] = (f'{_number(rates.surcharge * 100)}% of {_rupees(tax.long_tax + tax.short_tax)} + '
                                   f'{_number(rates.slab_surcharge * 100)}% of {_rupees(tax.slab_tax)}')
    remaining, bought = reinvest.reinvestable, []
    for i, (buy, scheme, rule) in enumerate(zip(request.buys, buy_schemes, buy_rules)):
        amount = remaining if i == len(request.buys) - 1 else round_rupee(reinvest.reinvestable * buy.pct / 100)
        remaining -= amount
        bought.append((amount, rule))
        result.buy_amounts.append(BuyAmount(scheme_id=scheme.id, scheme_name=scheme.name,
                                          pct=_number(buy.pct), amount=_money(amount)))
    if not bought or request.keep_cagr is None or request.switch_cagr is None:
        return result
    # A fresh exemption is available independently on each hypothetical future side.
    future_exemption = _required(equity_rule.ltcg_exemption)
    def compare(k, s, years=request.horizon_years):
        return _comparison(keep, bought, on, profile, future_exemption, k, s, years)
    k, s, h = request.keep_cagr, request.switch_cagr, request.horizon_years
    horizon = compare(k, s)
    try:
        be = break_even(lambda rate: compare(k, rate).difference)
    except NoBreakEven:
        be = None
    equal = compare(k, k).difference
    def row(label, a, b):
        return CompareRow(label=label, keep=_money(a), switch=_money(b), difference=_money(b - a))
    result.result = CompareResult(rows=[
        row('Invested today', sale_value, reinvest.reinvestable),
        CompareRow(label='Yearly return', keep=_number(k * 100), switch=_number(s * 100), difference=_number((s - k) * 100)),
        row(f'Value after {h} years', horizon.keep_value, horizon.switch_value),
        row(f'Tax if sold in year {h}', horizon.keep_tax, horizon.switch_tax),
        row('After-tax value', horizon.keep_after_tax, horizon.switch_after_tax),
    ], break_even_pct=str((be * 100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)) if be is not None else None,
       break_even_exact=str((be * 100).quantize(Decimal('.0001'), rounding=ROUND_HALF_UP)) if be is not None else None,
       equal_returns_keep_ahead_by=_money(-equal) if equal < ZERO else None,
       difference_per_year_pct=str((difference_per_year(horizon.difference, horizon.keep_after_tax, h) * 100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)),
       grid=[[_money(cell) for cell in cells] for cells in sensitivity_grid(lambda a, b: compare(a, b).difference, k, s)],
       grid_keep_axis=[_number(k * 100 + d) for d in range(-2, 3)],
       grid_switch_axis=[_number(s * 100 + d) for d in range(-3, 2)],
       projection=[_money(v) for v in projection(lambda y: compare(k, s, y).difference, h)])
    result.stage = 'compare'
    return result


def whatif_note_doc(request: WhatIfRequest, result: WhatIfResult,
                    names: Mapping[UUID, str], *, my_view: str | None = None) -> dict:
    if result.stage != 'compare' or result.result is None or result.costs is None:
        raise WhatIfInputError('nothing_to_save')
    def paragraph(text=''):
        return {'type': 'paragraph', **({'content': [{'type': 'text', 'text': text}]} if text else {})}
    def heading(text):
        return {'type': 'heading', 'attrs': {'level': 2}, 'content': [{'type': 'text', 'text': text}]}
    rows = {row.label: row for row in result.result.rows}
    cells = [('', 'Keep', 'Switch'),
             ('Invested today', _rupees(Decimal(rows['Invested today'].keep)), _rupees(Decimal(rows['Invested today'].switch))),
             ('Return I assumed', rows['Yearly return'].keep + '%', rows['Yearly return'].switch + '%'),
             (f'After tax, {request.horizon_years} years', _rupees(Decimal(rows['After-tax value'].keep)), _rupees(Decimal(rows['After-tax value'].switch)))]
    table = {'type': 'table', 'content': [
        {'type': 'tableRow', 'content': [{'type': 'tableHeader' if i == 0 else 'tableCell',
                                        'content': [paragraph(text)]} for text in row]}
        for i, row in enumerate(cells)]}
    summary = []
    if result.result.break_even_pct is not None:
        summary = [{'type': 'text', 'text': 'Break-even for the new funds: '},
                   {'type': 'text', 'text': result.result.break_even_pct + '% a year', 'marks': [{'type': 'bold'}]},
                   {'type': 'text', 'text': '. '}]
    summary.append({'type': 'text', 'text': f'Tax and costs today: {_rupees(Decimal(result.costs.total_costs))}.'})
    return {'type': 'doc', 'content': [heading('The comparison'), table,
            {'type': 'paragraph', 'content': summary},
            *([paragraph(result.surcharge_notice)] if result.surcharge_notice else []),
            heading('My view'), paragraph(my_view or ''),
            paragraph(DISCLAIMER_LINE_1 + ' ' + STANDARD_LINE)]}
