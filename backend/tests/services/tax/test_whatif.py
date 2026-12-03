from datetime import date, datetime, timezone
from decimal import Decimal as D
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import event, func, select

from app.db.base import Base
from app.models.enums import SchemePlanType, TransactionType as T
from app.models.folio import Folio
from app.models.tax import MemberTaxProfile
from app.models.user import HouseholdMember
from app.services.tax.whatif import run_whatif, WhatIfInputError
from app.services.tax.whatif_schemas import WhatIfRequest
from app.services.tax.whatif_copy import DISCLAIMER_BANNER, STANDARD_LINE, FACT_SAME_HOUSE, FACT_REGULAR_TO_DIRECT
from tests.services.tax.test_whatif_lots import whatif_book, ON


def request(b, **updates):
    values = dict(member_id=b.member.id, sale_date=ON,
                  sells=[dict(scheme_id=b.beacon.id, by='amount', value='1000000')])
    values.update(updates)
    return WhatIfRequest(**values)


def replacements(b, **updates):
    crest, _ = b.fund('Crest Flexi Cap Fund')
    delta, _ = b.fund('Delta Large & Mid Cap Fund')
    values = dict(buys=[dict(scheme_id=crest.id, pct='60'), dict(scheme_id=delta.id, pct='40')],
                  keep_cagr='.11', switch_cagr='.13')
    values.update(updates)
    return request(b, **values)


def test_pdf_example_end_to_end(whatif_book):
    b = whatif_book
    r = run_whatif(b.db, replacements(b))
    c = r.costs
    assert (c.exit_load, c.stt, c.long_tax, c.short_tax, c.cess, c.stamp_duty) == ('1300', '10', '20625', '5740', '1055', '49')
    assert (c.tax_total, c.reinvestable, c.total_costs) == ('27420', '971221', '28779')
    assert [x.amount for x in r.buy_amounts] == ['582733', '388488']
    rows = {x.label: x for x in r.result.rows}
    assert (rows['Value after 10 years'].keep, rows['Value after 10 years'].switch) == ('2839421', '3296875')
    assert (rows['Tax if sold in year 10'].keep, rows['Tax if sold in year 10'].switch) == ('264475', '286085')
    assert rows['After-tax value'].difference == '435844'
    assert r.result.break_even_pct == '11.15'
    assert r.result.break_even_exact == '11.1528'
    assert r.result.equal_returns_keep_ahead_by == '33234'
    assert r.result.grid[2][3] == '435844' and len(r.result.projection) == 10
    assert r.result.grid_keep_axis == ['9', '10', '11', '12', '13']
    assert r.result.grid_switch_axis == ['10', '11', '12', '13', '14']
    assert r.disclaimer == DISCLAIMER_BANNER and r.standard_line == STANDARD_LINE
    assert c.rules['tax_total'] and r.settings_used.rule_version == 'v2026.1'
    assert c.rules['stt'] == '0.001% on an equity fund sale'
    assert c.rules['exit_load'] == 'Lot 3: 1% × ₹1,30,000'
    assert c.rules['long_tax'] == '(₹2,90,000 − ₹1,25,000 exempt) × 12.5%'
    assert c.rules['short_tax'] == '₹28,700 × 20%'
    assert c.rules['cess'] == '4% of ₹26,365'
    assert c.rules['stamp_duty'] == '0.005%'
    assert isinstance(r.model_dump(mode='json')['costs']['reinvestable'], str)


def test_stage_lots_then_costs_then_compare(whatif_book):
    b = whatif_book
    r = run_whatif(b.db, request(b))
    assert r.stage == 'costs' and r.result is None and r.buy_amounts == []
    req = replacements(b, keep_cagr=None, switch_cagr=None)
    assert run_whatif(b.db, req).result is None
    req.keep_cagr, req.switch_cagr = D('.11'), D('.13')
    assert run_whatif(b.db, req).stage == 'compare'


@pytest.mark.parametrize('keep,switch', [(None, None), ('.11', None), (None, '.13')])
def test_result_is_null_until_returns_present(whatif_book, keep, switch):
    b = whatif_book
    assert run_whatif(b.db, replacements(b, keep_cagr=keep, switch_cagr=switch)).result is None


def test_unknown_exit_load_asks_the_user(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Crest unknown load')
    b.add(folio, '2026-10-01', '5000', '400000')
    req = request(b, sells=[dict(scheme_id=scheme.id, by='amount', value='500000')])
    r = run_whatif(b.db, req)
    assert r.stage == 'lots' and r.costs is None and r.result is None
    assert r.needs_input[0].kind == 'exit_load' and r.needs_input[0].scheme_id == scheme.id
    assert r.withheld.reason == 'exit_load_unknown'
    assert all(l.load is None for l in r.lots[0].lots)
    req.overrides.no_exit_load = [scheme.id]
    r = run_whatif(b.db, req)
    assert r.costs.exit_load == '0' and r.needs_input == []
    req = request(b, sells=req.sells, overrides=dict(exit_loads=[dict(scheme_id=scheme.id, pct='1', days=365)]))
    assert run_whatif(b.db, req).costs.exit_load == '5000'
    assert b.db.query(__import__('app.models.app_settings', fromlist=['AppSetting']).AppSetting).count() == 1


def debt_request(b):
    scheme, folio = b.fund('Delta Short Duration', 'Debt Scheme - Short Duration')
    b.add(folio, '2025-01-01', '4000', '200000')
    b.setting(scheme, {'none': True})
    return request(b, sells=[dict(scheme_id=scheme.id, by='amount', value='400000')])


def test_missing_slab_withholds_result(whatif_book):
    b = whatif_book
    r = run_whatif(b.db, debt_request(b))
    assert r.withheld.reason == 'slab_missing' and r.withheld.text == 'add your slab'
    assert r.costs.tax_total is None and r.costs.reinvestable is None and r.result is None


def test_debt_fund_at_slab(whatif_book):
    b = whatif_book
    req = debt_request(b)
    b.db.add(MemberTaxProfile(member_id=b.member.id, regime='new', slab_rate=D('.30')))
    b.db.flush()
    c = run_whatif(b.db, req).costs
    assert (c.slab_tax, c.long_tax, c.short_tax, c.tax_total, c.stt) == ('60000', '0', '0', '62400', '0')


def test_slab_surcharge_is_uncapped_in_a_mixed_sale(whatif_book):
    b = whatif_book
    req = debt_request(b)
    req.sells.extend(request(b).sells)
    b.db.add(MemberTaxProfile(member_id=b.member.id, regime='old', slab_rate=D('.30'), income_band='above_5cr'))
    b.db.flush()
    costs = run_whatif(b.db, req).costs
    # 60,000 slab tax at 37%; 26,365 fixed-rate tax at 15%.
    assert costs.surcharge == '26155'
    assert costs.tax_total == '117021'


def test_replacement_slab_missing_also_withholds_comparison(whatif_book):
    b = whatif_book
    debt, _ = b.fund('Replacement Debt', 'Debt Scheme - Short Duration')
    req = request(b, buys=[dict(scheme_id=debt.id, pct='100')], keep_cagr='.11', switch_cagr='.13')
    r = run_whatif(b.db, req)
    assert r.withheld.reason == 'slab_missing' and r.result is None


def test_loss_set_off_inside_the_sale(whatif_book):
    b = whatif_book
    loss, folio = b.fund('Loss fund')
    b.add(folio, '2026-10-01', '100', '20000')
    b.setting(loss, {'none': True})
    req = request(b, sells=[dict(scheme_id=b.beacon.id, by='amount', value='1000000'),
                            dict(scheme_id=loss.id, by='amount', value='10000')])
    assert run_whatif(b.db, req).costs.short_tax == '3740'


def test_grandfathering_on_and_off(whatif_book):
    b = whatif_book
    r = run_whatif(b.db, request(b))
    assert r.lots[0].lots[0].cost_for_tax == '260000'
    assert r.lots[0].lots[1].cost_for_tax == r.lots[0].lots[1].cost


def test_exemption_used_is_editable_and_defaults_from_tax_and_gains(whatif_book):
    b = whatif_book
    assert run_whatif(b.db, request(b)).settings_used.exemption_source == 'tax_and_gains'
    r = run_whatif(b.db, request(b, overrides=dict(exemption_used='125000')))
    assert r.settings_used.exemption_source == 'edited'
    assert r.costs.long_tax == '36250'


def test_exemption_default_reads_realised_gains_for_this_member(whatif_book):
    b = whatif_book
    _, folio = b.fund('Earlier realised gain')
    b.add(folio, '2024-05-01', '1000', '50000')
    b.add(folio, '2026-06-01', '1000', '150000', T.REDEMPTION)
    r = run_whatif(b.db, request(b))
    assert r.settings_used.exemption_used == '100000'
    assert r.costs.long_tax == '33125' and r.costs.tax_total == '40420'
    r = run_whatif(b.db, request(b, overrides=dict(exemption_used='999999')))
    assert r.costs.long_tax == '36250'


def test_surcharge_is_capped_by_the_rule_table(whatif_book):
    b = whatif_book
    b.db.add(MemberTaxProfile(member_id=b.member.id, regime='new', income_band='2cr_5cr'))
    b.db.flush()
    c = run_whatif(b.db, request(b)).costs
    assert c.surcharge == '3955' and c.tax_total == '31533'


def test_income_band_text_is_readable(whatif_book):
    b = whatif_book
    b.db.add(MemberTaxProfile(member_id=b.member.id, regime='new', income_band='up_to_50l'))
    b.db.flush()
    r = run_whatif(b.db, request(b))
    assert r.settings_used.income_band_text == 'Up to ₹50 lakh: no surcharge'


@pytest.mark.parametrize('updates,code', [
    ({'horizon_years': 0}, 'horizon_out_of_range'),
    ({'horizon_years': 31}, 'horizon_out_of_range'),
    ({'keep_cagr': '5'}, 'cagr_out_of_range'),
    ({'switch_cagr': '-1'}, 'cagr_out_of_range'),
    ({'buys': [{'scheme_id': uuid4(), 'pct': '99'}]}, 'split_not_100'),
    ({'buys': [{'scheme_id': uuid4(), 'pct': '25'} for _ in range(4)]}, 'too_many_buys'),
])
def test_horizon_bounds_and_no_partial_result(whatif_book, updates, code):
    b = whatif_book
    with pytest.raises(WhatIfInputError) as e:
        run_whatif(b.db, request(b, **updates))
    assert e.value.code == code


def test_negative_return_is_allowed_and_no_break_even_is_null(whatif_book):
    b = whatif_book
    r = run_whatif(b.db, replacements(b, keep_cagr='-.01', switch_cagr='-.01'))
    assert r.result is not None
    r = run_whatif(b.db, replacements(b, keep_cagr='.90'))
    assert r.result.break_even_pct is None and r.result.break_even_exact is None


def test_same_house_and_regular_to_direct_facts(whatif_book):
    b = whatif_book
    b.beacon.plan_type = SchemePlanType.REGULAR
    direct, _ = b.fund('Beacon Direct')
    direct.base_name = b.beacon.base_name
    direct.plan_type = SchemePlanType.DIRECT
    b.db.flush()
    r = run_whatif(b.db, request(b, buys=[dict(scheme_id=direct.id, pct='100')]))
    assert FACT_SAME_HOUSE in r.facts and FACT_REGULAR_TO_DIRECT in r.facts


@pytest.mark.parametrize('links', [(0,), (1,), (0, 1)])
def test_both_ways_in_cas_mfc_and_mixed(whatif_book, links):
    b = whatif_book
    scheme, folio = b.fund('Source-neutral')
    b.add(folio, '2026-05-01', '1000', '50000', links=links)
    b.setting(scheme, {'none': True})
    if 1 in links:
        b.fact(folio, 'lien', {'pledged': False})
        b.fact(folio, 'redeem_allowed', True)
    r = run_whatif(b.db, request(b, sells=[dict(scheme_id=scheme.id, by='pct', value='100')]))
    assert r.costs.tax_total == '10400' and r.blocked == []


def test_run_whatif_writes_nothing(whatif_book):
    b = whatif_book
    req = replacements(b)
    def counts():
        return {t.name: b.db.scalar(select(func.count()).select_from(t)) for t in Base.metadata.sorted_tables}
    before = counts()
    writes = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().split()[0].upper() in ('INSERT', 'UPDATE', 'DELETE'):
            writes.append(statement)
    event.listen(b.db.get_bind(), 'before_cursor_execute', capture)
    try:
        run_whatif(b.db, req)
    finally:
        event.remove(b.db.get_bind(), 'before_cursor_execute', capture)
    assert counts() == before and writes == []
    assert not b.db.new and not b.db.dirty and not b.db.deleted


def test_other_member_data_never_read(whatif_book):
    b = whatif_book
    other = HouseholdMember(user_id=b.user.id, name='Other Example', created_at=datetime.now(timezone.utc))
    b.db.add(other)
    b.db.flush()
    scheme, folio = b.fund('Other holding', owner=other)
    b.add(folio, '2026-06-01', '100', '10000')
    # A different member's holding cannot satisfy this member's sell request.
    with pytest.raises(WhatIfInputError):
        run_whatif(b.db, request(b, sells=[dict(scheme_id=scheme.id, by='amount', value='100')]))
    shared = Folio(household_member_id=other.id, scheme_id=b.beacon.id, folio_number='SYN-OTHER')
    b.db.add(shared)
    b.db.flush()
    b.add(shared, '2026-06-01', '99999', '9999900')
    assert run_whatif(b.db, request(b)).lots[0].holding_value == '1482600'


def test_overlapping_sells_cannot_spend_the_same_units_twice(whatif_book):
    b = whatif_book
    sell = dict(scheme_id=b.beacon.id, by='amount', value='1000000')
    with pytest.raises(WhatIfInputError):
        run_whatif(b.db, request(b, sells=[sell, sell]))


def test_request_rejects_float_money_and_nonfinite_rates(whatif_book):
    b = whatif_book
    with pytest.raises(ValidationError):
        request(b, keep_cagr=float('nan'))
    with pytest.raises(ValidationError):
        request(b, sells=[dict(scheme_id=b.beacon.id, by='amount', value=1.5)])


def test_three_buy_amounts_take_remainder_and_share_one_exemption(whatif_book):
    b = whatif_book
    schemes = [b.fund(name)[0] for name in ('Crest', 'Delta', 'Alpha')]
    req = request(b, buys=[dict(scheme_id=s.id, pct=p) for s, p in zip(schemes, ('33.33', '33.33', '33.34'))],
                  keep_cagr='.11', switch_cagr='.13')
    r = run_whatif(b.db, req)
    assert [a.amount for a in r.buy_amounts] == ['323708', '323708', '323805']
    assert sum(D(a.amount) for a in r.buy_amounts) == D(r.costs.reinvestable)
    assert r.result.rows[-1].difference == '435844'


def test_non_equity_long_term_gain_never_uses_equity_exemption(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Old Debt', 'Debt Scheme - Short Duration')
    b.add(folio, '2023-03-31', '4000', '200000')
    b.setting(scheme, {'none': True})
    c = run_whatif(b.db, request(b, sells=[dict(scheme_id=scheme.id, by='amount', value='400000')])).costs
    assert (c.long_tax, c.slab_tax, c.tax_total) == ('25000', '0', '26000')


def test_replacement_holding_period_comes_from_its_rule(whatif_book):
    b = whatif_book
    hybrid, _ = b.fund('Hybrid replacement', 'Hybrid Scheme - Conservative Hybrid')
    b.db.add(MemberTaxProfile(member_id=b.member.id, regime='new', slab_rate=D('.30')))
    b.db.flush()
    req = request(b, buys=[dict(scheme_id=hybrid.id, pct='100')], keep_cagr='.11', switch_cagr='.13', horizon_years=1)
    r = run_whatif(b.db, req)
    tax_row = next(row for row in r.result.rows if row.label == 'Tax if sold in year 1')
    assert tax_row.switch == '39393'
