"""Tax D4: one fund that cannot be taxed no longer blanks every total.

Totals cover what can be worked out; the rest is listed as not included and the
totals are marked partial (Docs/orchestration/2026-12-14-tax-engine-review.md, D4).
"""
from datetime import date
from decimal import Decimal as D

from app.models.enums import TransactionType as T
from app.models.reference import NavHistory
from app.services.tax.availability import NOT_INCLUDED_TEXT, TAX_UNAVAILABLE
from app.services.tax.report import tax_report

TODAY = date(2026, 11, 25)


def report(b, members=None):
    return tax_report(b.db, member_ids=members or [b.rahul.id], tax_year='2026-27', today=TODAY)


def test_complete_report_is_not_partial(tax_book, rahul_x1):
    r = report(tax_book)
    assert (r.partial, r.realised_partial, r.unrealised_partial) == (False, False, False)
    assert r.not_included == [] and r.parts[0].estimate.partial is False
    assert r.estimated_tax == D('16780.40')


def test_incomplete_history_in_one_fund_keeps_the_other_totals(tax_book):
    b = tax_book
    # Known fund: bought 2024, sold 2026: long-term gain 100000, inside the exemption.
    b.position(b.rahul, 'Known Equity', date(2024, 1, 1), date(2026, 7, 1),
               units='1000', cost='100000', value='200000')  # the fixture's purchase NAV is 100
    broken = b.position(b.rahul, 'Broken History', date(2024, 1, 1), units='100', cost='10000')
    # Sells 150 units when only 100 are on record: 50 units have no purchase history.
    broken.txn(T.REDEMPTION, date(2026, 8, 1), '30000', '150')
    r = report(b)
    assert r.warnings, 'the approved history-incomplete warning still shows'
    part = r.parts[0]
    assert part.estimate.total is not None and part.estimate.partial is True
    # Both known parts count: 100000 from Known Equity and 20000-10000 from the 100 known units.
    assert r.realised_lt == D('110000') and r.realised_st == D('0')
    assert r.lt_exempt == D('110000') and r.estimated_tax == D('0')
    assert (r.partial, r.realised_partial) == (True, True)
    assert [(n.fund, n.kind, n.reason, n.units, n.value) for n in r.not_included] == [
        ('Broken History', 'sold', 'unknown_date', D('50'), D('10000'))]
    assert r.not_included[0].text == NOT_INCLUDED_TEXT['unknown_date']
    assert r.not_included[0].member_name == 'Rahul'
    assert r.by_amc, 'fund-house gains still show for what is known'


def test_missing_rule_fund_is_left_out_not_everything(tax_book):
    b = tax_book
    b.position(b.rahul, 'Supported Equity', date(2026, 1, 1), date(2026, 6, 1),
               units='100', cost='10000', value='13000')
    b.position(b.rahul, 'Pending Index', date(2024, 1, 1), date(2026, 9, 1),
               category='Other Scheme - Index Funds')
    r = report(b)
    assert r.unavailable_funds and r.unavailable_funds[0].text == TAX_UNAVAILABLE
    assert r.realised_st == D('3000') and r.estimated_tax == D('624.00')
    assert r.parts[0].estimate.partial is True
    assert [(n.fund, n.kind, n.reason) for n in r.not_included] == [('Pending Index', 'sold', 'tax_rule_missing')]


def test_member_with_nothing_computable_shows_no_figure_but_family_does(tax_book):
    b = tax_book
    old = b.position(b.rahul, 'Old Equity', date(2017, 1, 1), date(2026, 6, 1))
    b.db.query(NavHistory).filter_by(scheme_id=old.scheme.id, date=date(2018, 1, 31)).delete()
    priya = b.member('Priya')
    b.position(priya, 'Known Equity', date(2024, 1, 1), date(2026, 7, 1), value='200000')
    r = report(b, [b.rahul.id, priya.id])
    assert r.parts[0].estimate.total is None and r.parts[0].estimate.partial is True
    assert r.parts[1].estimate.total is not None and r.parts[1].estimate.partial is False
    assert r.realised_lt == D('190000') and r.estimated_tax == r.parts[1].estimate.total
    assert r.lt_exempt == D('125000')
    assert [(n.member_name, n.reason) for n in r.not_included] == [('Rahul', 'nav_2018_missing')]


def test_unpriced_holding_left_out_of_unrealised_total(tax_book):
    b = tax_book
    b.position(b.rahul, 'Priced', date(2024, 1, 1))
    b.position(b.rahul, 'Unpriced', date(2024, 1, 1), nav=None)
    r = report(b)
    assert r.unrealised == D('5000') and r.unrealised_lt == D('5000') and r.unrealised_st == D('0')
    assert (r.partial, r.realised_partial, r.unrealised_partial) == (True, False, True)
    assert [(n.fund, n.kind, n.reason, n.value) for n in r.not_included] == [('Unpriced', 'held', 'price_missing', None)]
    assert r.not_included[0].text == NOT_INCLUDED_TEXT['price_missing']


def test_only_unpriced_holding_still_has_no_unrealised_figure(tax_book):
    b = tax_book
    b.position(b.rahul, 'Unpriced', date(2024, 1, 1), nav=None)
    r = report(b)
    assert r.unrealised is None and r.unrealised_partial is True


def test_opening_balance_sale_is_listed_and_marks_partial(tax_book):
    b = tax_book
    b.position(b.rahul, 'Known', date(2026, 1, 1), date(2026, 6, 1))
    b.position(b.rahul, 'Delta Short Duration', date(2025, 1, 1), date(2026, 10, 2),
               units='310.220', opening=True, category='Debt Scheme - Short Duration')
    r = report(b)
    assert r.realised_st == D('3000') and r.realised_partial is True
    assert [(n.fund, n.kind, n.reason, n.units) for n in r.not_included] == [
        ('Delta Short Duration', 'sold', 'unknown_date', D('310.220'))]


def test_not_included_groups_lots_of_one_fund(tax_book):
    b = tax_book
    p = b.position(b.rahul, 'Two Openings', date(2025, 1, 1), opening=True, units='10', cost='1000', value='1300')
    p.txn(T.OPENING_BALANCE, date(2025, 2, 1), '1000', '10')
    p.txn(T.REDEMPTION, date(2026, 7, 1), '2600', '20')
    r = report(b)
    assert [(n.fund, n.units, n.value, n.lots) for n in r.not_included] == [('Two Openings', D('20'), D('2600'), 2)]
