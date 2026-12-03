from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from uuid import UUID

import pytest

from app.models.enums import TransactionType as T
from app.services.tax.classes import TaxClass as C
from app.services.tax.rules import NoTaxRule, TaxRule
from app.services.tax.replay import LotRow, replay, term_on, long_term_on
from app.services.tax.case_suite import CASES, run_case_suite


def rules_v2026_1(tax_class, on, bought_on=None):
    """Independent, in-memory snapshot of the seeded v2026.1 case inputs."""
    if on < date(2026, 4, 1) or tax_class in (C.OTHER, C.OTHER_DEBT):
        raise NoTaxRule(tax_class)
    equity = tax_class == C.EQUITY_ORIENTED
    specified_new = tax_class == C.SPECIFIED and (bought_on or on) >= date(2023, 4, 1)
    months = None if specified_new else 12 if equity or tax_class == C.GOLD else 24
    return TaxRule(tax_class, 'v2026.1', 1, '2026-27', date(2026, 4, 1), None,
                   date(2023, 4, 1) if specified_new else None,
                   date(2023, 4, 1) if tax_class == C.SPECIFIED and not specified_new else None,
                   months, D('.20') if equity else None, None if specified_new else D('.125'),
                   specified_new, D('125000') if equity else None,
                   date(2018, 1, 31) if equity else None, D('.15'), D('.04'),
                   D('.00001') if equity else D('0'), D('.00005'), 3 if equity else None,
                   '196' if equity else None, '198' if equity else None)


@pytest.mark.parametrize('case', [c for c in CASES if not c.id.startswith('X')], ids=lambda c: c.id)
def test_case_suite(case):
    result = next(r for r in run_case_suite(rules_v2026_1) if r.id == case.id)
    assert result.passed, result.got


def test_case_ids():
    assert len(CASES) == 27
    assert len({c.id for c in CASES}) == 27
    assert (CASES[0].id, CASES[-1].id) == ('L1', 'X3')
    assert [r.passed for r in run_case_suite(rules_v2026_1) if r.id.startswith('X')] == [None] * 3


@pytest.mark.parametrize('cls', [C.EQUITY_ORIENTED, C.HYBRID])
def test_replay_parts_preserve_tax_class(cls):
    case = CASES[0]
    _, sales, _ = replay(case.rows, tax_class=cls, rules=rules_v2026_1, gf_nav={})
    assert {part.tax_class for sale in sales for part in sale.parts} == {cls}


def test_x3_equity_gains_produce_approved_tax_without_slab_gains():
    case = next(c for c in CASES if c.id == 'X3')
    _, sales, warnings = replay(case.rows, tax_class=case.tax_class,
                               rules=rules_v2026_1, gf_nav=case.gf_nav)
    parts = [p for sale in sales for p in sale.parts]
    assert [(p.term, p.gain, p.slab_based) for p in parts] == [
        ('long', D('218400'), False), ('short', D('42300'), False)]
    rule = rules_v2026_1(case.tax_class, case.as_of)
    assert case.expect['ltcg_exemption'] == rule.ltcg_exemption == D('125000')
    assert case.expect['ltcg_rate'] == rule.ltcg_rate == D('.125')
    assert case.expect['stcg_rate'] == rule.stcg_rate == D('.20')
    assert case.expect['cess_rate'] == rule.cess_rate == D('.04')
    tax = ((parts[0].gain - rule.ltcg_exemption) * rule.ltcg_rate
           + parts[1].gain * rule.stcg_rate) * (D('1') + rule.cess_rate)
    assert tax.quantize(D('1')) == case.expect['tax'] == D('20940')
    assert not warnings


F, A, B = UUID(int=1), UUID(int=2), UUID(int=3)


def row(n, when, kind, units, amount='0', nav='0', *, scheme=A, folio=F, description=None):
    return LotRow(UUID(int=n), folio, scheme, date.fromisoformat(when), kind,
                  D(units), D(amount), D(nav), None, description, (UUID(int=90),))


def run(rows, rules=rules_v2026_1):
    return replay(rows, tax_class=C.EQUITY_ORIENTED, rules=rules, gf_nav={})


def test_l1_corrected_fifo_parts_and_input_order():
    rows = [row(1, '2024-04-01', T.PURCHASE, '100', '10000', '100'),
            row(2, '2025-04-01', T.PURCHASE, '100', '12000', '120'),
            row(3, '2026-06-02', T.REDEMPTION, '150', '19500', '130')]
    lots, sales, warnings = run(list(reversed(rows)))
    assert [(p.sale_value, p.cost, p.gain, p.term) for p in sales[0].parts] == [
        (D('13000'), D('10000'), D('3000'), 'long'), (D('6500'), D('6000'), D('500'), 'long')]
    assert [(l.units, l.cost) for l in lots] == [(D('50'), D('6000'))]
    assert not warnings
    assert rows[0].units == D('100')


def test_sale_value_remainder_and_lot_provenance():
    rows = [row(i, f'2024-04-0{i}', T.PURCHASE, '1', '1', '1') for i in (1, 2, 3)]
    lots, sales, _ = run(rows + [row(4, '2026-06-01', T.REDEMPTION, '3', '1')])
    assert not lots
    assert sum((p.sale_value for p in sales[0].parts), D('0')) == D('1')
    assert len(sales[0].parts) == 3
    lots, _, _ = run(rows)
    assert lots[0].import_ids == (UUID(int=90),)


def test_merger_preserves_multiple_dates_costs_and_imports():
    rows = [row(1, '2022-04-01', T.PURCHASE, '100', '10000', '100'),
            row(2, '2023-04-01', T.PURCHASE, '100', '12000', '120'),
            row(3, '2026-06-01', T.SWITCH_OUT, '150', description='merger'),
            row(4, '2026-06-01', T.SWITCH_IN, '120', scheme=B, folio=B, description='merger')]
    lots, sales, warnings = run(rows)
    moved = [l for l in lots if l.scheme_id == B]
    assert [(l.purchase_date, l.units, l.cost) for l in moved] == [
        (date(2022, 4, 1), D('80'), D('10000')), (date(2023, 4, 1), D('40'), D('6000'))]
    assert sum((l.cost for l in lots), D('0')) == D('22000')
    assert all(l.import_ids == (UUID(int=90),) for l in moved)
    assert not sales and not warnings


def test_ambiguous_merger_has_unknown_incoming_lots_and_warning():
    rows = [row(1, '2022-04-01', T.PURCHASE, '100', '10000', '100'),
            row(2, '2026-06-01', T.SWITCH_OUT, '100', '15000', '150', description='merger'),
            row(3, '2026-06-01', T.SWITCH_IN, '40', '6000', '150', scheme=B, description='merger'),
            row(4, '2026-06-01', T.SWITCH_IN, '60', '9000', '150', scheme=B, description='merger')]
    lots, sales, warnings = run(rows)
    assert sales == []
    assert [l.purchase_date for l in lots] == [None, None]
    assert all(not lot.cost_known for lot in lots)
    assert warnings == ['merger not paired: 2026-06-01']


def test_rules_are_looked_up_by_sale_date_and_each_purchase():
    calls = []
    def lookup(cls, on, bought):
        calls.append((cls, on, bought))
        return replace(rules_v2026_1(cls, on, bought), version='dated')
    rows = [row(1, '2024-01-01', T.PURCHASE, '1', '100', '100'),
            row(2, '2026-07-01', T.REDEMPTION, '1', '150', '150')]
    _, sales, _ = run(rows, lookup)
    assert calls == [(C.EQUITY_ORIENTED, date(2026, 7, 1), date(2024, 1, 1))]
    assert sales[0].parts[0].rule_version == 'dated'


def test_missing_grandfather_nav_keeps_tax_gain_unknown():
    rows = [row(1, '2017-01-01', T.PURCHASE, '1', '100', '100'),
            row(2, '2026-07-01', T.REDEMPTION, '1', '250', '250')]
    _, sales, warnings = run(rows)
    part = sales[0].parts[0]
    assert part.cost == D('100') and part.cost_known
    assert part.grandfathered_value is None and part.cost_for_tax is None and part.gain is None
    assert warnings


def test_unknown_purchase_and_always_slab_terms():
    rule = rules_v2026_1(C.SPECIFIED, date(2026, 9, 1), date(2023, 4, 1))
    assert long_term_on(date(2023, 4, 1), rule) is None
    assert term_on(date(2023, 4, 1), date(2026, 9, 1), rule) == 'short'
    assert term_on(None, date(2026, 9, 1), rule) == 'unknown'


def test_merger_preserves_exact_cost_with_recurring_conversion_price():
    rows = [row(1, '2022-04-01', T.PURCHASE, '1', '1', '1'),
            row(2, '2026-06-01', T.SWITCH_OUT, '1', description='merger'),
            row(3, '2026-06-01', T.SWITCH_IN, '3', scheme=B, description='merger')]
    lots, _, _ = run(rows)
    assert lots[0].cost == D('1')
    _, sales, _ = run(rows + [row(4, '2026-07-01', T.REDEMPTION, '3', '2', scheme=B)])
    assert sales[0].parts[0].cost == D('1')
    assert sales[0].parts[0].gain == D('1')


def test_sale_without_enough_history_keeps_unknown_part():
    _, sales, warnings = run([row(1, '2026-07-01', T.REDEMPTION, '3', '300', '100')])
    part = sales[0].parts[0]
    assert part.units == D('3') and part.sale_value == D('300')
    assert part.term == 'unknown' and not part.cost_known and part.gain is None
    assert warnings


def test_merger_cost_remains_unknown_for_opening_balance():
    lots, sales, _ = run([
        row(1, '2026-04-01', T.OPENING_BALANCE, '100', '9000', '90'),
        row(2, '2026-06-01', T.SWITCH_OUT, '100', description='merger'),
        row(3, '2026-06-01', T.SWITCH_IN, '80', scheme=B, description='merger')])
    assert not sales and lots[0].purchase_date is None
    assert lots[0].cost == D('9000') and not lots[0].cost_known


def test_same_day_destination_sale_uses_merged_lots():
    rows = [row(1, '2022-04-01', T.PURCHASE, '100', '10000', '100'),
            row(20, '2026-06-01', T.SWITCH_OUT, '100', description='merger'),
            row(30, '2026-06-01', T.SWITCH_IN, '80', scheme=B, description='merger'),
            row(10, '2026-06-01', T.REDEMPTION, '40', '7500', scheme=B)]
    lots, sales, warnings = run(rows)
    assert [(l.units, l.cost) for l in lots] == [(D('40'), D('5000'))]
    assert sales[0].parts[0].gain == D('2500')
    assert not warnings
