"""Executable CA case inputs and expected answers; X cases await downstream engines."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal as D
from uuid import UUID, NAMESPACE_URL, uuid5

from app.models.enums import TransactionType as T
from app.services.tax.classes import TaxClass as C
from app.services.tax.replay import LotRow, RuleLookup, long_term_on, replay, term_on
from app.services.tax.rules import NoTaxRule

ALPHA, BEACON = UUID(int=101), UUID(int=102)
AS_OF = date(2026, 12, 1)


@dataclass(frozen=True)
class TaxCase:
    id: str
    title: str
    tax_class: C
    rows: tuple[LotRow, ...]
    gf_nav: dict[UUID, D]
    as_of: date
    expect: dict[str, object]


@dataclass(frozen=True)
class CaseResult:
    id: str
    title: str
    passed: bool | None
    got: dict[str, object]


def _row(key, on, kind, units, amount='0', nav='0', *, scheme=ALPHA, stamp=None, description=None):
    return LotRow(uuid5(NAMESPACE_URL, f'unifolio:ca:{key}'), scheme, scheme, date.fromisoformat(on),
                  kind, D(units), D(amount), D(nav), D(stamp) if stamp else None, description, ())


def _case(id, title, rows, expect, *, cls=C.EQUITY_ORIENTED, gf=None, on=AS_OF):
    return TaxCase(id, title, cls, tuple(rows), gf or {}, on, expect)


def _round_trip(key, bought, sold, *, cost='150000', proceeds='250000', scheme=BEACON):
    return [_row(key+'b', bought, T.PURCHASE, '1000', cost, str(D(cost)/D('1000')), scheme=scheme),
            _row(key+'s', sold, T.REDEMPTION, '1000', proceeds, str(D(proceeds)/D('1000')), scheme=scheme)]


def _boundary(key, bought, first, second, cls=C.EQUITY_ORIENTED):
    return _case(key, 'Holding-period boundary', [
        _row(key+'b', bought, T.PURCHASE, '2', '200', '100'),
        _row(key+'s1', first, T.REDEMPTION, '1', '120', '120'),
        _row(key+'s2', second, T.REDEMPTION, '1', '120', '120')], {'terms': ['short', 'long']}, cls=cls)


CASES = (
    _case('L1', 'FIFO across two purchases', [
        _row('L1b1', '2024-04-01', T.PURCHASE, '100', '10000', '100'),
        _row('L1b2', '2025-04-01', T.PURCHASE, '100', '12000', '120'),
        _row('L1s', '2026-06-02', T.REDEMPTION, '150', '19500', '130')],
        {'gains': [D('3000'), D('500')], 'terms': ['long', 'long'], 'open_units': D('50'), 'open_cost': D('6000')}),
    _case('L2', 'Stamp duty is acquisition cost', [
        _row('L2', '2026-04-01', T.PURCHASE, '100', '10000', '100', stamp='.50')], {'open_cost': D('10000.50')}),
    _boundary('L3', '2025-06-15', '2026-06-15', '2026-06-16'),
    _boundary('L4', '2024-02-29', '2025-02-28', '2025-03-01'),
    _case('G1', 'FMV between cost and sale', _round_trip('G1', '2017-01-01', '2026-06-01'),
          {'tax_costs': [D('180000')], 'gains': [D('70000')]}, gf={BEACON: D('180')}),
    _case('G2', 'Sale below FMV', _round_trip('G2', '2017-01-01', '2026-06-01', proceeds='170000'),
          {'gains': [D('0')]}, gf={BEACON: D('180')}),
    _case('G3', 'Cost above FMV', _round_trip('G3', '2017-01-01', '2026-06-01', cost='200000'),
          {'gains': [D('50000')]}, gf={BEACON: D('180')}),
    _case('G4', 'Bought on grandfather date', _round_trip('G4', '2018-01-31', '2026-06-01'),
          {'grandfathered_values': [D('180000')]}, gf={BEACON: D('180')}),
    _case('G5', 'Bought after grandfather date', _round_trip('G5', '2018-02-01', '2026-06-01'),
          {'grandfathered_values': [None], 'gains': [D('100000')]}, gf={BEACON: D('180')}),
    _case('G6', 'Hybrid has no grandfathering', _round_trip('G6', '2017-01-01', '2026-06-01'),
          {'grandfathered_values': [None]}, cls=C.HYBRID, gf={BEACON: D('180')}),
    _case('D1', 'Specified bought from April 2023', _round_trip('D1', '2023-04-01', '2026-09-01'),
          {'slab_based': [True]}, cls=C.SPECIFIED),
    _case('D2', 'Specified bought before April 2023', _round_trip('D2', '2023-03-31', '2026-09-01'),
          {'terms': ['long'], 'slab_based': [False], 'ltcg_rates': [D('.125')]}, cls=C.SPECIFIED),
    _case('D3', 'No supplied rule for earlier sale', _round_trip('D3', '2023-03-31', '2024-10-01'),
          {'error': 'NoTaxRule'}, cls=C.SPECIFIED),
    _boundary('H1', '2024-09-01', '2026-09-01', '2026-09-02', C.HYBRID),
    _case('AU1', 'Gold ETF long term', _round_trip('AU1', '2025-08-01', '2026-08-02'),
          {'terms': ['long']}, cls=C.GOLD),
    _case('M1', 'Merger carries cost and purchase date', [
        _row('M1b', '2022-04-01', T.PURCHASE, '100', '10000', '100'),
        _row('M1o', '2026-06-01', T.SWITCH_OUT, '100', description='merger'),
        _row('M1i', '2026-06-01', T.SWITCH_IN, '80', scheme=BEACON, description='merger')],
        {'sales': 0, 'open_units': D('80'), 'open_cost': D('10000'),
         'purchase_dates': [date(2022, 4, 1)], 'schemes': [BEACON]}),
    _case('M2', 'Ordinary switch realises gains', [
        _row('M2b', '2022-04-01', T.PURCHASE, '100', '10000', '100'),
        _row('M2o', '2026-06-01', T.SWITCH_OUT, '100', '15000', '150'),
        _row('M2i', '2026-06-01', T.SWITCH_IN, '100', '15000', '150', scheme=BEACON)],
        {'gains': [D('5000')], 'terms': ['long'], 'purchase_dates': [date(2026, 6, 1)]}),
    _case('R1', 'IDCW reinvestment buys units', [
        _row('R1', '2026-06-01', T.DIVIDEND_REINVEST, '5', '550', '110')], {'open_cost': D('550')}),
    _case('R2', 'IDCW cash and TDS do not create lots', [
        _row('R2p', '2026-06-01', T.DIVIDEND_PAYOUT, '0', '800'),
        _row('R2t', '2026-06-01', T.TDS, '0', '80')],
        {'open_units': D('0'), 'sales': 0, 'income': D('800'), 'tds': D('80')}),
    _case('R3', 'SIP reversal cancels units', [
        _row('R3b', '2026-06-01', T.PURCHASE_SIP, '10', '1000', '100'),
        _row('R3r', '2026-06-02', T.REVERSAL, '10', '1000', '100')], {'open_units': D('0'), 'sales': 0}),
    _case('B1', 'Bonus units have zero cost', [
        _row('B1', '2026-06-01', T.BONUS, '20')], {'open_units': D('20'), 'open_cost': D('0')}),
    _case('O1', 'Opening balance is not a known purchase', [
        _row('O1b', '2026-04-01', T.OPENING_BALANCE, '100', '9000', '90'),
        _row('O1s', '2026-06-01', T.REDEMPTION, '40', '5200', '130')],
        {'purchase_dates': [None], 'terms': ['unknown'], 'gains': [None],
         'part_cost_known': [False], 'open_cost': D('5400')}),
    _case('S1', 'Segregated units retain zero cost convention', [
        _row('S1', '2026-06-01', T.SEGREGATION, '50')], {'open_units': D('50'), 'open_cost': D('0')}),
    _case('T1', 'Turning long term', [_row('T1', '2026-02-01', T.PURCHASE, '1', '100', '100')],
          {'long_term_on': date(2027, 2, 2), 'days': 32}, on=date(2027, 1, 1)),
    _case('X1', 'Tax report mockup', [], {'tax': D('16780')}),
    _case('X2', 'What-if example', [], {'tax': D('27420')}),
    # Equity-only estimate; slab-rate gains are outside this figure. The tax
    # including cess is 20940.40, rounded to whole rupees in the report.
    _case('X3', 'Approved equity tax example', [
        *_round_trip('X3lt', '2024-04-01', '2026-06-12', cost='100000', proceeds='318400', scheme=ALPHA),
        *_round_trip('X3st', '2026-02-03', '2026-09-18', cost='210000', proceeds='252300')],
        {'ltcg_exemption': D('125000'), 'ltcg_rate': D('.125'),
         'stcg_rate': D('.20'), 'cess_rate': D('.04'), 'tax': D('20940')}),
)


def run_case_suite(rules: RuleLookup) -> list[CaseResult]:
    results = []
    for case in CASES:
        if case.id.startswith('X'):
            results.append(CaseResult(case.id, case.title, None, {'pending': 'downstream report or what-if engine'}))
            continue
        try:
            # Boundary cases exercise the supplied snapshot's term helper,
            # including L4's dates before any sale-date tax version exists.
            if case.id in ('L3', 'L4', 'H1'):
                bought = case.rows[0].date
                rule = rules(case.tax_class, case.as_of, bought)
                got = {'terms': [term_on(bought, r.date, rule) for r in case.rows[1:]]}
                results.append(CaseResult(case.id, case.title, got == case.expect, got))
                continue
            lots, sales, warnings = replay(case.rows, tax_class=case.tax_class, rules=rules, gf_nav=case.gf_nav)
            parts = [p for sale in sales for p in sale.parts]
            got = dict(open_units=sum((l.units for l in lots), D('0')),
                       open_cost=sum((l.cost for l in lots), D('0')), sales=len(sales),
                       purchase_dates=[l.purchase_date for l in lots], schemes=[l.scheme_id for l in lots],
                       gains=[p.gain for p in parts], terms=[p.term for p in parts],
                       tax_costs=[p.cost_for_tax for p in parts],
                       grandfathered_values=[p.grandfathered_value for p in parts],
                       part_cost_known=[p.cost_known for p in parts], slab_based=[p.slab_based for p in parts],
                       income=sum((r.amount for r in case.rows if r.type == T.DIVIDEND_PAYOUT), D('0')),
                       tds=sum((r.amount for r in case.rows if r.type == T.TDS), D('0')), warnings=warnings)
            if 'ltcg_rates' in case.expect:
                got['ltcg_rates'] = [rules(case.tax_class, s.sale_date, p.purchase_date).ltcg_rate
                                     for s in sales for p in s.parts]
            if 'long_term_on' in case.expect:
                first_long = long_term_on(lots[0].purchase_date, rules(case.tax_class, case.as_of, lots[0].purchase_date))
                got.update(long_term_on=first_long, days=(first_long - case.as_of).days if first_long else None)
        except NoTaxRule:
            got = {'error': 'NoTaxRule'}
        results.append(CaseResult(case.id, case.title,
                                  all(got.get(key) == value for key, value in case.expect.items()), got))
    return results
