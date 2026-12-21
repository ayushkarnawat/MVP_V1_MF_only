from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from app.models.enums import TransactionType as T
from app.models.reference import NavHistory
from app.models.tax import MemberTaxProfile
from app.models.tax import TaxRuleRow
from app.services.tax.lots import build_lots, exemption_used_this_year, realised_sales
from app.services.tax.whatif import run_whatif, WhatIfInputError
from tests.services.tax.test_whatif import request, replacements
from tests.services.tax.test_whatif_lots import whatif_book, ON
from tests.services.tax.test_report import report

TAX_MISSING = "We can't work out tax for this fund yet."
SURCHARGE_MISSING = 'Surcharge is not included.'
PRICE_MISSING = "We don't have a recent price for this fund."


def test_unknown_equity_sale_does_not_assume_unused_exemption(book):
    db, member, _, _, _, add = book
    add(T.OPENING_BALANCE, '2025-01-01', '100', '100')
    add(T.REDEMPTION, '2026-06-01', '50', '150')
    assert exemption_used_this_year(db, member.id, ON) is None


def test_unpaired_merger_is_not_a_taxable_switch(book):
    db, member, scheme, _, _, add = book
    add(T.PURCHASE, '2024-01-01', '100', '100')
    add(T.SWITCH_OUT, '2026-06-01', '50', '150', description='merger')
    assert realised_sales(db, member_ids=[member.id], from_date=date(2026, 4, 1), to_date=ON) == []
    assert build_lots(db, member_id=member.id, as_of=ON)[0].warnings


@pytest.mark.parametrize('on', [date(1, 1, 1), date(9999, 12, 31)])
def test_sale_date_outside_supported_window_is_validation_error(whatif_book, on):
    with pytest.raises(WhatIfInputError) as exc:
        run_whatif(whatif_book.db, request(whatif_book, sale_date=on))
    assert exc.value.code == 'invalid_sale'


def test_unsupported_fund_withholds_dependent_whatif_totals(whatif_book):
    b = whatif_book
    fund, folio = b.fund('Unsupported Index', 'Other Scheme - Index Funds')
    b.add(folio, '2024-01-01', '100', '5000')
    req = request(b)
    req.sells.append(type(req.sells[0])(scheme_id=fund.id, by='units', value='50'))
    out = run_whatif(b.db, req)
    assert out.result is None and out.costs is None
    assert out.unavailable_funds[0].scheme_id == fund.id
    assert out.unavailable_funds[0].text == TAX_MISSING


def test_unsupported_replacement_withholds_comparison(whatif_book):
    b = whatif_book
    fund, _ = b.fund('Unsupported Buy', 'Other Scheme - Index Funds')
    out = run_whatif(b.db, replacements(b, buys=[dict(scheme_id=fund.id, pct='100')]))
    assert out.result is None and out.buy_amounts == []
    assert out.unavailable_funds[0].text == TAX_MISSING


@pytest.mark.parametrize('sold', [None, date(2026, 9, 1)])
def test_unsupported_fund_does_not_crash_tax_report(tax_book, sold):
    b = tax_book
    b.position(b.rahul, 'Supported', date(2024, 1, 1), date(2026, 8, 1))
    missing = b.position(b.rahul, 'Unsupported', date(2024, 1, 1), sold,
                         category='Other Scheme - Index Funds')
    out = report(b)
    assert out.unavailable_funds[0].scheme_id == missing.scheme.id
    assert out.unavailable_funds[0].text == TAX_MISSING
    # Tax D4: the unsupported fund is left out and listed; the supported sale still totals.
    assert out.estimated_tax is not None and out.partial
    assert [(n.fund, n.reason) for n in out.not_included] == [('Unsupported', 'tax_rule_missing')]
    assert len(out.parts[0].realised) == 1


@pytest.mark.parametrize('fields', [{}, {'regime': 'new'}, {'income_band': 'above_5cr'}])
def test_missing_surcharge_inputs_are_explicit_in_whatif(whatif_book, fields):
    b = whatif_book
    if fields:
        b.db.add(MemberTaxProfile(member_id=b.member.id, **fields)); b.db.flush()
    out = run_whatif(b.db, request(b))
    assert out.costs.tax_total == '27420'
    assert out.surcharge_notice == SURCHARGE_MISSING


def test_complete_zero_surcharge_has_no_notice(whatif_book):
    b = whatif_book
    b.db.add(MemberTaxProfile(member_id=b.member.id, regime='new', income_band='up_to_50l'))
    b.db.flush()
    assert run_whatif(b.db, request(b)).surcharge_notice is None


def test_tax_report_marks_missing_surcharge(tax_book):
    b = tax_book
    b.position(b.rahul, 'Supported', date(2026, 1, 1), date(2026, 9, 1))
    out = report(b)
    assert out.estimated_tax == D('624')
    assert out.parts[0].estimate.surcharge_notice == SURCHARGE_MISSING


@pytest.mark.parametrize('age', [7, 8])
def test_whatif_price_date_and_stale_cutoff(whatif_book, age):
    b = whatif_book
    price = b.db.get(NavHistory, (b.beacon.id, ON))
    price.date = ON - timedelta(days=age)
    b.db.flush()
    out = run_whatif(b.db, request(b))
    if age == 7:
        assert out.lots[0].nav_date == ON - timedelta(days=7)
        assert out.lots[0].nav == '100'
        assert out.costs is not None
    else:
        assert out.costs is None and out.result is None
        assert out.withheld.text == PRICE_MISSING


def test_missing_seeded_class_does_not_break_other_funds(tax_book):
    b = tax_book
    b.db.query(TaxRuleRow).filter_by(tax_class='hybrid').delete()
    b.position(b.rahul, 'Supported', date(2024, 1, 1), date(2026, 8, 1))
    assert report(b).estimated_tax == 0


@pytest.mark.parametrize('category', ['Other Scheme - Index Funds', 'Other Scheme - Gold ETF',
    'Other Scheme - Other ETFs', 'Hybrid Scheme - Aggressive Hybrid Fund', 'Hybrid Scheme - Arbitrage Fund'])
def test_decision_f_defers_uncertain_categories(whatif_book, category):
    b = whatif_book
    scheme, folio = b.fund('CA pending fund', category)
    b.add(folio, '2024-01-01', '100', '5000')
    expected = {
        'Other Scheme - Gold ETF': 'gold',
        'Hybrid Scheme - Aggressive Hybrid Fund': 'equity_oriented',
        'Hybrid Scheme - Arbitrage Fund': 'equity_oriented',
    }.get(category)
    if expected is not None:
        b.setting(scheme, {'none': True})
    out = run_whatif(b.db, request(b, sells=[dict(scheme_id=scheme.id, by='units', value='50')]))
    if expected is not None:
        assert out.unavailable_funds == []
        assert out.stage == 'costs' and out.costs is not None
        assert build_lots(b.db, member_id=b.member.id, scheme_id=scheme.id, as_of=ON)[0].tax_class == expected
        return
    assert out.unavailable_funds[0].text == TAX_MISSING
    assert out.costs is None and out.result is None


def test_decision_f_equity_savings_uses_equity_rules(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Equity Savings', 'Hybrid Scheme - Equity Savings')
    b.add(folio, '2024-01-01', '100', '5000')
    b.setting(scheme, {'none': True})
    out = run_whatif(b.db, request(b, sells=[dict(scheme_id=scheme.id, by='units', value='50')]))
    assert out.unavailable_funds == []
    assert out.costs.stt == '0'  # rounded from the equity STT, checked on lots below
    assert build_lots(b.db, member_id=b.member.id, scheme_id=scheme.id, as_of=ON)[0].tax_class == 'equity_oriented'


def test_unpaired_merger_warning_survives_no_remaining_lots(tax_book):
    b = tax_book
    fund = b.position(b.rahul, 'Unpaired', date(2024, 1, 1))
    merger = fund.txn(T.SWITCH_OUT, date(2026, 6, 1), '15000', '100')
    merger.raw_description = 'merger'
    b.db.flush()
    out = report(b)
    assert out.warnings == ['A fund merger on 01 Jun 2026 could not be matched, so the tax that depends on it is not worked out.']
    assert out.estimated_tax is None and out.realised_lt is None


def test_unsupported_past_sale_is_named_in_whatif(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Sold unsupported fund', 'Other Scheme - Index Funds')
    b.add(folio, '2024-01-01', '100', '5000')
    b.add(folio, '2026-06-01', '100', '10000', T.REDEMPTION)
    out = run_whatif(b.db, request(b))
    assert out.unavailable_funds[0].scheme_id == scheme.id
    assert out.withheld.text == TAX_MISSING


def test_unknown_exemption_withholds_whatif_until_edited(whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Unknown equity history')
    b.add(folio, '2025-01-01', '100', '5000', T.OPENING_BALANCE)
    b.add(folio, '2026-06-01', '50', '10000', T.REDEMPTION)
    out = run_whatif(b.db, request(b))
    assert out.settings_used.exemption_used is None and out.costs is None
    assert out.withheld.reason == 'exemption_unknown'
    req = request(b, overrides={'exemption_used': '125000'})
    assert run_whatif(b.db, req).settings_used.exemption_source == 'edited'


def test_saved_whatif_note_retains_surcharge_notice(whatif_book):
    from app.services.tax.whatif import whatif_note_doc
    from app.services.journal.doc import doc_text
    b = whatif_book
    req = replacements(b)
    out = run_whatif(b.db, req)
    assert SURCHARGE_MISSING in doc_text(whatif_note_doc(req, out, {}))


def test_missing_exemption_rule_withholds_instead_of_crashing(whatif_book):
    from tests.services.tax.test_whatif import debt_request
    b = whatif_book
    req = debt_request(b)
    b.db.query(TaxRuleRow).filter_by(tax_class='equity_oriented').delete()
    out = run_whatif(b.db, req)
    assert out.costs is None and out.result is None
    assert out.withheld.text == TAX_MISSING
