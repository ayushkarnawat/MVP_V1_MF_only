"""Regressions from the 3 Dec tax recheck, using its stated examples."""
from datetime import date
from decimal import Decimal as D
from uuid import uuid4

import pytest

from app.models.enums import TransactionType as T
from app.models.user import User
from app.services.reports import tax_doc
from app.services.tax.classes import TaxClass as C
from app.services.tax.estimate import estimate_member
from app.services.tax.lots import exemption_used_this_year
from app.services.tax.report import tax_report
from app.services.tax.whatif import run_whatif
from app.services.tax.whatif_math import LotSale, TaxRates, tax_on_sale
from tests.services.tax.conftest import tax_book  # noqa: F401
from tests.services.tax.test_estimate import part, rules
from tests.services.tax.test_whatif import request
from tests.services.tax.test_whatif_lots import whatif_book  # noqa: F401

TODAY = date(2026, 11, 25)


def report(b, members=None):
    return tax_report(b.db, member_ids=members or [b.rahul.id], tax_year='2026-27', today=TODAY)


@pytest.mark.parametrize('sale_date', [date(2024, 6, 1), date(2026, 3, 31), date(2026, 4, 1)])
def test_old_over_redemption_does_not_withhold_current_report_or_pdf(tax_book, monkeypatch, sale_date):
    b = tax_book
    old = b.position(b.rahul, 'Old Other Fund', date(2024, 1, 1))
    old.txn(T.REDEMPTION, sale_date, '30000', '200')
    b.position(b.rahul, 'Current Fund', date(2026, 1, 1), date(2026, 6, 1))
    r = report(b)
    if sale_date >= date(2026, 4, 1):
        # Tax D4: the unknown units are left out; the known sales still total (partial).
        assert r.warnings and r.estimated_tax == D('624') and r.realised_partial
        return
    assert r.warnings == [] and r.parts[0].warnings == []
    assert r.estimated_tax == D('624')
    monkeypatch.setattr(tax_doc, 'today_ist', lambda: TODAY)
    doc = tax_doc.build_tax_document(b.db, b.db.get(User, b.rahul.user_id),
        {'tax_year': '2026-27', 'for': 'family'}, lambda *args: None)
    summary = next(block for block in doc.parts[0].blocks if block.type == 'kv')
    assert dict(summary.items)['Estimated tax'] == '624.00'
    assert 'Some purchase history for Old Other Fund' not in doc.model_dump_json()


@pytest.mark.parametrize('sale_date', ['2024-06-01', '2026-04-01'])
def test_old_over_redemption_does_not_withhold_whatif(whatif_book, sale_date):
    b = whatif_book
    _, folio = b.fund('Old Other Fund')
    b.add(folio, '2024-01-01', '100', '10000')
    b.add(folio, sale_date, '200', '30000', T.REDEMPTION)
    result = run_whatif(b.db, request(b))
    if sale_date >= '2026-04-01':
        assert result.costs is None and result.warnings
    else:
        assert result.warnings == [] and result.withheld is None
        assert result.costs.tax_total == '27420'


def test_hybrid_long_loss_nets_with_equity_gain_before_exemption():
    result = estimate_member(uuid4(), [part('-100000', C.HYBRID), part('200000')], rules(), None)
    reference = tax_on_sale([
        LotSale(D('200000'), D('100000'), True, None, 'equity'),
        LotSale(D('100000'), D('300000'), True, None, 'equity'),
    ], TaxRates(D('.20'), D('.125'), D('125000'), None, D('0'), D('.04'), D('0'), D('0')))
    assert result.total == reference.total == 0
    assert result.buckets['equity_lt'] == D('100000') and result.buckets['other_lt'] == 0
    assert result.exempt_used == D('100000') and result.lt_taxable == 0


def test_report_and_whatif_exemption_default_share_signed_long_gains(tax_book):
    b = tax_book
    b.position(b.rahul, 'Hybrid Loss', date(2023, 1, 1), date(2026, 6, 1), units='2000',
        cost='200000', value='100000', category='Hybrid Scheme - Balanced Hybrid Fund')
    b.position(b.rahul, 'Equity Gain', date(2023, 1, 1), date(2026, 6, 1), units='1000',
        cost='100000', value='300000')
    assert exemption_used_this_year(b.db, b.rahul.id, TODAY) == D('100000')
    r = report(b)
    assert r.estimated_tax == 0
    assert r.lt_exempt == exemption_used_this_year(b.db, b.rahul.id, TODAY) == D('100000')


def test_equity_long_loss_reduces_other_long_gain_without_equity_exemption():
    result = estimate_member(uuid4(), [part('-100000'), part('200000', C.HYBRID)], rules(), None)
    assert result.buckets['equity_lt'] == 0 and result.buckets['other_lt'] == D('100000')
    assert result.exempt_used == 0 and result.total == D('13000')


def test_family_warnings_are_unique_per_member_and_attributed(tax_book):
    b = tax_book
    priya = b.member('Priya')
    for member in (b.rahul, priya):
        p = b.position(member, 'History Fund', date(2024, 1, 1))
        p.txn(T.REDEMPTION, date(2026, 6, 1), '30000', '200')
        p.txn(T.REDEMPTION, date(2026, 6, 2), '15000', '100')
    text = ('Some purchase history for History Fund is missing, so the gain on those units is not included. '
            'Upload a full-history statement.')
    r = report(b, [b.rahul.id, priya.id])
    assert r.warnings == ['Rahul: ' + text, 'Priya: ' + text]
    assert [p.warnings for p in r.parts] == [[text], [text]]
    assert report(b).warnings == [text]  # Member-scoped approved wording stays exact.


def test_sale_warning_cutoff_keeps_earlier_merger_history_warning(tax_book):
    b = tax_book
    p = b.position(b.rahul, 'Earlier Merger', date(2024, 1, 1))
    row = p.txn(T.SWITCH_OUT, date(2024, 6, 1), '15000', '100')
    row.raw_description = 'merger'
    b.db.flush()
    b.position(b.rahul, 'Current Fund', date(2026, 1, 1), date(2026, 6, 1))
    r = report(b)
    assert r.warnings == ['A fund merger on 01 Jun 2024 could not be matched, so the tax that depends on it is not worked out.']
    # Tax D4: the unrelated current sale still totals; the warning marks the totals partial.
    assert r.estimated_tax == D('624') and r.realised_partial
