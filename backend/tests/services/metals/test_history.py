from datetime import date
from decimal import Decimal as D

from sqlalchemy import select

from app.models.metals import GoldEtfBacking, MetalRate, MetalRateAnchor
from app.models.reference import NavHistory
from app.services.metals.history import backfill, load_annual_statistics
from tests.services.metals.test_engine import add_scheme


def test_history_backfill_from_2007_interpolates_ratio_between_anchors(db_session, tmp_path):
    sid = add_scheme(db_session)
    for day, ratio in [(1, '10'), (11, '20')]:
        db_session.add(MetalRateAnchor(anchor_date=date(2016,1,day), window_start=date(2016,1,day),
            window_end=date(2016,1,day), metal='gold', price_per_g_999=D('1000'),
            kind='sgb_issue', source_url='https://example.invalid/notice'))
        db_session.add(GoldEtfBacking(scheme_id=sid, as_of_date=date(2016,1,day), kind='rbi_anchor', ratio=D(ratio)))
    db_session.add(NavHistory(scheme_id=sid, date=date(2016,1,6), nav=D('100')))
    db_session.flush()
    report = backfill(db_session, start=date(2007,1,1), end=date(2016,1,11))
    row = db_session.scalars(select(MetalRate).where(MetalRate.purity_code=='24k')).one()
    assert row.price_per_g == D('1500')
    assert report['coverage'] == ['2016-01-06', '2016-01-06']
    assert report['anchor_counts'] == {2016: 2}


def test_pre_2015_uses_rbi_annual_statistics_table(db_session, tmp_path):
    path = tmp_path/'annual.csv'
    path.write_text('financial_year,price_per_10g,source_url\n2007-08,10000,https://example.invalid/rbi-table\n')
    sid = add_scheme(db_session)
    for day, nav in [(date(2007,4,2), '100'), (date(2008,3,31), '100')]:
        db_session.add(NavHistory(scheme_id=sid, date=day, nav=D(nav)))
    db_session.flush()
    assert load_annual_statistics(db_session, path) == 1
    report = backfill(db_session, start=date(2007,1,1), end=date(2008,3,31))
    rows = db_session.scalars(select(MetalRate).where(MetalRate.purity_code=='24k')).all()
    assert len(rows) == 2 and all(r.price_per_g == D('1000') for r in rows)
    assert report['coverage'] == ['2007-04-02', '2008-03-31']
