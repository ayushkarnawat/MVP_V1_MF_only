from datetime import date
from decimal import Decimal as D

import pytest

from app.models.enums import TransactionType as T
from app.services.tax.report import tax_report, tax_year_bounds, available_tax_years
from app.services.tax.rules import NoTaxRule

TODAY = date(2026, 11, 25)


def report(b, members=None):
    return tax_report(b.db, member_ids=members or [b.rahul.id], tax_year='2026-27', today=TODAY)


def test_x1_mockup_16780(tax_book, rahul_x1):
    r = report(tax_book)
    assert (r.realised_st, r.realised_lt, r.lt_exempt, r.lt_taxable) == tuple(map(D, ('42300','186400','125000','61400')))
    assert [line.amount for line in r.parts[0].estimate.lines] == list(map(D, ('7675','8460','0','0','645.40')))
    assert (r.estimated_tax, r.rule_version, r.by_amc[0].lt_pct) == (D('16780.40'), 'v2026.1', D('97.3077'))
    assert r.nav_date is None  # no open position needs a price
    assert r.parts[0].realised[0].grandfathered


def test_family_is_sum_of_members(tax_book, rahul_x1):
    b = tax_book
    priya = b.member('Priya')
    b.position(priya, 'Beacon Second', date(2023, 1, 1), date(2026, 9, 1), value='160000')
    r = report(b, [b.rahul.id, priya.id])
    assert r.lt_exempt == D('250000')
    assert r.estimated_tax == sum(p.estimate.total for p in r.parts)


def test_unknown_date_lots_apart(tax_book):
    b = tax_book
    b.position(b.rahul, 'Delta Short Duration', date(2025, 1, 1), date(2026, 10, 2),
               units='310.220', opening=True, category='Debt Scheme - Short Duration')
    p = report(b).parts[0]
    assert [(l.fund,l.bought,l.cost,l.gain) for l in p.unknown] == [('Delta Short Duration',None,None,None)]
    # Tax D4: nothing in this member's sales can be worked out, so no figure (not a false 0).
    assert p.realised == [] and p.estimate.total is None and p.estimate.partial


def test_slab_missing_no_figure(tax_book):
    b = tax_book
    b.position(b.rahul, 'Delta Debt', date(2024, 1, 1), date(2026, 10, 2),
               value='28000', category='Debt Scheme - Gilt Fund')
    r = report(b)
    assert r.slab_missing_names == ['Rahul']
    assert r.parts[0].estimate.lines[2].amount is None
    assert r.parts[0].estimate.slab_gain_untaxed == D('18000')


def test_no_sales_zero_tiles(tax_book):
    b = tax_book
    b.position(b.rahul, 'Beacon Held', date(2024, 1, 1))
    r = report(b)
    assert (r.realised_st,r.realised_lt,r.estimated_tax) == (0,0,0)
    assert r.unrealised == D('5000') and r.nav_date == date(2026, 11, 24)


@pytest.mark.parametrize('links', [(0,), (1,), (0,1)], ids=['cas_member','mfc_member','mixed_member'])
def test_same_report_both_ways_in(book, links):
    db, member, _, _, _, add = book
    add(T.PURCHASE, '2024-04-01','100','100',links=links)
    add(T.PURCHASE, '2025-04-01','100','120',links=links)
    add(T.REDEMPTION,'2026-06-02','150','130',links=links)
    r = tax_report(db,member_ids=[member.id],tax_year='2026-27',today=TODAY)
    assert r.realised_lt == D('3500') and len(r.parts[0].realised) == 2


def test_since_inception_pull_clears_unknown(tax_book):
    b = tax_book
    p = b.position(b.rahul,'Alpha History',date(2025,1,1),date(2026,9,1),opening=True)
    assert len(report(b).parts[0].unknown) == 1
    b.db.delete(p.purchase); b.db.flush()
    p.txn(T.PURCHASE,date(2020,1,1),'10000','100')
    assert report(b).parts[0].unknown == []


def test_years_only_with_rules(tax_book):
    assert available_tax_years(tax_book.db,today=TODAY) == ['2026-27']
    assert tax_year_bounds('2026-27') == (date(2026,4,1),date(2027,3,31))
    for year in ('2026-28','bad','26-27'):
        with pytest.raises(ValueError): tax_year_bounds(year)
    with pytest.raises(NoTaxRule):
        tax_report(tax_book.db,member_ids=[tax_book.rahul.id],tax_year='2025-26',today=TODAY)


def test_idcw_and_tds_listed(tax_book):
    b = tax_book
    p = b.position(b.rahul,'Alpha Income',date(2024,1,1))
    p.txn(T.DIVIDEND_PAYOUT,date(2026,7,1),'800','0')
    p.txn(T.TDS,date(2026,7,1),'80','0')
    r = report(b)
    assert [(l.kind,l.amount) for l in r.parts[0].income] == [('idcw_payout',D('800')),('tds',D('80'))]
    assert r.parts[0].tds_total == D('80') and r.estimated_tax == 0


def test_sale_date_selects_rate_version(tax_book):
    from sqlalchemy import select
    from app.models.tax import TaxRuleRow
    b = tax_book
    original = b.db.scalar(select(TaxRuleRow).where(TaxRuleRow.tax_class == 'equity_oriented'))
    original.effective_to = date(2026,8,31)
    values = {c.name:getattr(original,c.name) for c in original.__table__.columns
              if c.name not in {'id','effective_from','effective_to','version_no','version_label','stcg_rate'}}
    b.db.add(TaxRuleRow(**values,effective_from=date(2026,9,1),version_no=2,version_label='v2026.2',stcg_rate=D('.25')))
    b.position(b.rahul,'Alpha Early',date(2026,2,1),date(2026,6,1),value='20000')
    b.position(b.rahul,'Beacon Later',date(2026,3,1),date(2026,10,1),value='20000')
    r = report(b)
    assert r.estimated_tax == D('4680')
    assert [l.rule_version for l in r.parts[0].realised] == ['v2026.1','v2026.2']


def test_stored_nav_only_and_no_report_writes(tax_book,monkeypatch):
    from sqlalchemy import event
    from app.services.tax import report as service
    b = tax_book
    b.position(b.rahul,'Beacon Held',date(2024,1,1))
    original = service.get_navs_on_or_before
    calls, writes = [], []
    async def prices(db,pairs,**kwargs):
        calls.append(kwargs)
        return await original(db,pairs,**kwargs)
    monkeypatch.setattr(service,'get_navs_on_or_before',prices)
    def record(connection,cursor,statement,parameters,context,many):
        if statement.split()[0].upper() in {'INSERT','UPDATE','DELETE'}: writes.append(statement)
    engine = b.db.get_bind()
    event.listen(engine,'before_cursor_execute',record)
    try:
        report(b)
    finally:
        event.remove(engine,'before_cursor_execute',record)
    assert calls == [{'stored_only':True}] and not writes


def test_missing_nav_does_not_display_zero_gain(tax_book):
    b = tax_book
    b.position(b.rahul,'Beacon Unpriced',date(2024,1,1),nav=None)
    r = report(b)
    assert r.unrealised is None and r.parts[0].unrealised[0].value is None


def test_member_ids_cannot_duplicate_exemption(tax_book,rahul_x1):
    r = report(tax_book,[rahul_x1.id,rahul_x1.id])
    assert len(r.parts) == 1 and r.lt_exempt == D('125000')


@pytest.mark.parametrize('sold', [True, False])
def test_missing_2018_nav_withholds_affected_totals(tax_book, sold):
    from app.models.reference import NavHistory
    b = tax_book
    position = b.position(b.rahul, 'Old Equity', date(2017, 1, 1), date(2026, 6, 1) if sold else None)
    b.db.query(NavHistory).filter_by(scheme_id=position.scheme.id, date=date(2018, 1, 31)).delete()
    other = b.member('Priya')
    b.position(other, 'Known Equity', date(2024, 1, 1), date(2026, 7, 1), value='200000')
    r = report(b, [b.rahul.id, other.id])
    # Tax D4: only the affected fund is left out; the other member's figures still total.
    if sold:
        assert r.parts[0].estimate.total is None
        assert (r.realised_lt, r.realised_st, r.estimated_tax) == (D('190000'), 0, r.parts[1].estimate.total)
        assert r.realised_partial and [a.amc for a in r.by_amc] == ['Known']
    else:
        assert (r.unrealised, r.unrealised_lt, r.unrealised_st) == (None,)*3
        assert r.unrealised_partial and r.not_included[0].reason == 'nav_2018_missing'
    assert r.parts[1].estimate.total is not None


def test_set_off_and_exemption_are_per_person(tax_book):
    b = tax_book
    b.position(b.rahul, 'Loss', date(2026, 1, 1), date(2026, 6, 1), units='600', cost='60000', value='10000')
    b.position(b.rahul, 'Gain', date(2024, 1, 1), date(2026, 7, 1), value='210000')
    priya = b.member('Priya')
    b.position(priya, 'Other Gain', date(2024, 1, 1), date(2026, 7, 1), value='210000')
    r = report(b, [b.rahul.id, priya.id, b.rahul.id])
    assert [p.estimate.lt_taxable for p in r.parts] == [D('25000'), D('75000')]
    assert r.lt_exempt == D('250000') and r.estimated_tax == D('13000')


def test_whatif_exemption_used_matches_report_after_short_loss(tax_book):
    from app.services.tax.lots import exemption_used_this_year
    b = tax_book
    b.position(b.rahul, 'Loss', date(2026, 1, 1), date(2026, 6, 1), units='600', cost='60000', value='10000')
    b.position(b.rahul, 'Gain', date(2024, 1, 1), date(2026, 7, 1), value='160000')
    r = report(b)
    assert exemption_used_this_year(b.db, b.rahul.id, TODAY) == r.parts[0].estimate.exempt_used == D('100000')


@pytest.mark.parametrize('reason', ['tax_rule_missing', 'nav_2018_missing'])
@pytest.mark.parametrize('sold', [True, False])
def test_known_dates_are_not_reported_as_unknown_purchase_dates(tax_book, reason, sold):
    from app.models.reference import NavHistory
    b = tax_book
    p = b.position(b.rahul, 'Unavailable Fund', date(2017, 1, 1), date(2026, 6, 1) if sold else None,
        category='Other Scheme - Index Funds' if reason == 'tax_rule_missing' else 'Equity Scheme - Flexi Cap')
    if reason == 'nav_2018_missing':
        b.db.query(NavHistory).filter_by(scheme_id=p.scheme.id, date=date(2018, 1, 31)).delete()
    part = report(b).parts[0]
    assert part.unknown == []
    assert len(part.unavailable_lots) == 1 and part.unavailable_lots[0].reason == reason
