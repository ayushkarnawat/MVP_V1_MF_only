from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from app.models.metals import GoldEtfBacking, MetalRateAnchor, MetalRateCalibration
from app.models.reference import DisclosureBatch, NavHistory, Scheme
from app.services.metals.anchors import NoticeFormatError, parse_notice, store_anchors
from app.services.metals.calibration import (
    calibrate_anchor, copy_disclosure_backing, disclosure_price, fit_drift, fit_ratio,
    reestimate_drift, window_navs,
)
from app.services.metals.quality import EtfQuote, MetalsConfig, clean_etfs
from app.services.metals.rate_engine import daily_rate, eligible_etf_scheme_ids

ON = date(2026, 12, 9)
FIXTURES = Path(__file__).resolve().parents[2] / 'fixtures/gre/rbi_notices'


def add_scheme(db, category='Gold ETF'):
    row = Scheme(id=uuid4(), name='Example Gold ETF', amc_name='Example AMC', sebi_category=category)
    db.add(row)
    db.flush()
    return row.id


def seed(db, count=5, age=3, prices=None):
    ids = [add_scheme(db) for _ in range(count)]
    anchor_day = ON - timedelta(days=age)
    db.add(MetalRateAnchor(anchor_date=anchor_day, window_start=anchor_day,
        window_end=anchor_day, window_partial=False, metal='gold', price_per_g_999=D('10000'),
        kind='sgb_premature_redemption', source_url='https://example.invalid/notice'))
    db.add(MetalRateCalibration(as_of=anchor_day, drift=D('0'), fit_inputs={}))
    for n, sid in enumerate(ids):
        db.add(GoldEtfBacking(scheme_id=sid, as_of_date=anchor_day, ratio=D('100'),
            nav_on_date=D('100'), kind='rbi_anchor'))
        db.add(NavHistory(scheme_id=sid, date=anchor_day-timedelta(days=1), nav=D('100')))
        if anchor_day != ON-timedelta(days=1):
            db.add(NavHistory(scheme_id=sid, date=ON-timedelta(days=1), nav=D('100')))
        db.add(NavHistory(scheme_id=sid, date=ON, nav=prices[n] if prices else D('100')))
    db.flush()
    return ids


def test_eligible_etf_scheme_ids(db_session):
    yes = add_scheme(db_session, 'Other Scheme - Gold ETF')
    for category in ['Gold Fund', 'Silver ETF', 'Fund of Funds investing in Gold ETFs', 'Equity']:
        add_scheme(db_session, category)
    assert eligible_etf_scheme_ids(db_session) == [yes]


def test_median_not_mean(db_session):
    seed(db_session, 14, prices=[D('100')]*10+[D('1000'),D('10000'),D('10'),D('1')])
    quote = daily_rate(db_session, ON)
    assert abs(quote.price_per_g / D('10000') - 1) < D('0.005')
    assert quote.inputs_count == 10


@pytest.mark.parametrize('nav', [D('300'),D('100')/3,D('1000'),D('1')])
def test_nav_break_in_either_direction_drops_etf(nav):
    sid = uuid4()
    assert clean_etfs([EtfQuote(sid,nav,D('100'))], {sid:D('100')}, cfg=MetalsConfig()) == []


def test_missing_nav_day_drops_that_etf_not_reuse_yesterday(db_session):
    ids=seed(db_session)
    db_session.execute(delete(NavHistory).where(NavHistory.scheme_id==ids[0],NavHistory.date==ON))
    assert daily_rate(db_session, ON).inputs_count == 4


def test_split_stays_excluded_until_recalibrated(db_session):
    ids=seed(db_session)
    sid=ids[0]
    db_session.get(NavHistory,(sid,ON-timedelta(days=1))).nav=D('10')
    db_session.get(NavHistory,(sid,ON)).nav=D('10')
    db_session.flush()
    assert daily_rate(db_session, ON).inputs_count == 4
    db_session.add(GoldEtfBacking(scheme_id=sid,as_of_date=ON,ratio=D('1000'),nav_on_date=D('10'),kind='rbi_anchor'))
    db_session.flush()
    assert daily_rate(db_session, ON).inputs_count == 5


def test_fewer_than_three_clean_etfs_is_low_confidence(db_session):
    seed(db_session,2)
    assert daily_rate(db_session,ON).low_confidence


def test_spread_above_0_30_percent_is_low_confidence(db_session):
    seed(db_session,3,prices=[D('100'),D('100.2'),D('100.4')])
    assert daily_rate(db_session,ON).low_confidence


@pytest.mark.parametrize('age,warn,low,blocked',[(46,True,False,False),(61,True,True,False),(121,True,True,True)])
def test_freshness_flags(db_session,age,warn,low,blocked):
    seed(db_session,age=age)
    quote=daily_rate(db_session,ON)
    assert (quote.anchor_warning,quote.low_confidence,quote.label_blocked)==(warn,low,blocked)
    if blocked:
        assert 'typical' not in quote.label.lower() and 'Usually within' not in quote.label


def test_calibration_window_never_straddles_a_break(db_session):
    sid=add_scheme(db_session)
    for day,nav in [(1,'100'),(2,'10'),(3,'10')]:
        db_session.add(NavHistory(scheme_id=sid,date=date(2026,12,day),nav=D(nav)))
    db_session.flush()
    anchor=parse_notice((FIXTURES/'three_day.html').read_text())[0]
    assert calibrate_anchor(db_session,anchor)==[]


def test_window_with_no_nav_day_uses_preceding_trading_day_and_flags_partial(db_session):
    sid=add_scheme(db_session)
    db_session.add(NavHistory(scheme_id=sid,date=date(2026,12,4),nav=D('100')))
    db_session.flush()
    values,partial=window_navs(db_session,sid,[date(2026,12,4),date(2026,12,5)])
    assert values==[D('100'),D('100')] and partial


def test_two_prices_on_one_due_date_both_stored(db_session):
    anchors=parse_notice((FIXTURES/'two_prices.html').read_text())
    assert {a.price_per_g_999 for a in anchors}=={D('6154'),D('6115')}
    store_anchors(db_session,anchors,'https://example.invalid/two')
    store_anchors(db_session,anchors,'https://example.invalid/two')
    assert len(db_session.scalars(select(MetalRateAnchor)).all())==2


def test_parse_notice_reads_window_and_fails_loudly_on_new_wording():
    a=parse_notice((FIXTURES/'three_day.html').read_text())[0]
    assert a.window_dates==(date(2026,12,1),date(2026,12,2),date(2026,12,3))
    with pytest.raises(NoticeFormatError):
        parse_notice((FIXTURES/'changed_wording.html').read_text())


def test_five_day_window_converted_to_three_day_basis(db_session):
    sid=add_scheme(db_session)
    a=parse_notice((FIXTURES/'five_day.html').read_text())[0]
    for day,nav in zip(a.window_dates,['96','98','100','102','104']):
        db_session.add(NavHistory(scheme_id=sid,date=day,nav=D(nav)))
    db_session.flush()
    rows=calibrate_anchor(db_session,a)
    assert rows[0].ratio==D('7196')/D('100')
    assert rows[0].nav_on_date==D('100')


def test_issue_price_treated_as_nominal():
    html=(FIXTURES/'three_day.html').read_text().replace('redemption price','issue price')
    html += '<p>A discount of Rs 50 per gram is offered to online investors.</p>'
    a=parse_notice(html)[0]
    assert a.kind=='sgb_issue' and a.price_per_g_999==D('10000')


def test_drift_corrected_ratio(db_session):
    seed(db_session,age=365)
    row=db_session.scalars(select(MetalRateCalibration)).one()
    row.drift=D('0.0108')
    db_session.flush()
    assert abs(daily_rate(db_session,ON).price_per_g-D('10000')*D('0.0108').exp())<=D('0.00005')


def test_fit_ratio_and_drift():
    assert fit_ratio(D('10000'),[D('99'),D('101')])==D('100')
    sid=uuid4()
    rows=[GoldEtfBacking(scheme_id=sid,as_of_date=ON-timedelta(days=365),ratio=D('100')),
          GoldEtfBacking(scheme_id=sid,as_of_date=ON,ratio=D('100')*D('0.0108').exp())]
    assert fit_drift(rows)==0
    assert abs(fit_drift(noisy_drift_rows(sid, D('0.0108')))-D('0.0108'))<D('0.0025')


def test_drift_reestimate_alerts_when_it_moves_more_than_0_3_points(db_session,caplog):
    sid=add_scheme(db_session)
    rows=noisy_drift_rows(sid, D('0.015'))
    db_session.add_all(rows)
    db_session.add(MetalRateCalibration(as_of=ON-timedelta(days=1),drift=D('0.0108'),fit_inputs={}))
    db_session.flush()
    result=reestimate_drift(db_session,ON)
    assert abs(result.drift-D('0.015'))<D('0.0025')
    assert 'METAL_DRIFT_MOVED' in caplog.text


def test_disclosure_scaling():
    assert abs(disclosure_price(D('67817.55')*100000,D('485000'),D('995'))-D('14039'))<=1


@pytest.mark.parametrize('purity,factor',[('22k','0.916'),('18k','0.750'),('14k','0.585')])
def test_purity_rates(db_session,purity,factor):
    seed(db_session)
    assert daily_rate(db_session,ON,purity).price_per_g==daily_rate(db_session,ON).price_per_g*D(factor)


def test_settings_override_thresholds_and_purity():
    cfg=MetalsConfig.from_settings(lambda key,default: {'gold.min_clean_etfs':4,
        'gold.purity_factor.22k':D('0.917'), 'gold.stale_business_days':2}.get(key,default))
    assert cfg.min_clean_etfs==4 and cfg.purity_factor('22k')==D('0.917')
    assert cfg.stale_business_days == 2


def test_error_over_1_5_percent_blocks_unifolio_label(db_session):
    seed(db_session)
    row=db_session.scalars(select(MetalRateCalibration)).one()
    row.fit_inputs={'tracking_error_pct':'1.51'}
    db_session.flush()
    quote=daily_rate(db_session,ON)
    assert quote.label_blocked and 'Unifolio gold rate' not in quote.label


def test_backing_row_copies_grams_fineness_value(db_session):
    sid=add_scheme(db_session)
    batch=DisclosureBatch(scheme_id=sid,as_of_date=ON,amc_name='Example AMC')
    db_session.add(batch)
    db_session.flush()
    row=copy_disclosure_backing(db_session,scheme_id=sid,as_of=ON,grams=D('485000'),
        fineness=D('995'),gold_value=D('6781755000'),nav=D('100'),batch_id=batch.id)
    assert (row.grams_held,row.fineness,row.gold_value)==(D('485000'),D('995'),D('6781755000'))
    assert row.disclosure_batch_id==batch.id


def test_disclosure_batch_fk_set_null(db_session):
    test_backing_row_copies_grams_fineness_value(db_session)
    db_session.execute(delete(DisclosureBatch))
    db_session.expire_all()
    row=db_session.scalars(select(GoldEtfBacking)).one()
    assert row.disclosure_batch_id is None and row.grams_held==D('485000')


def test_split_on_first_nav_after_calibration_stays_excluded(db_session):
    ids=seed(db_session)
    sid=ids[0]
    db_session.execute(delete(NavHistory).where(NavHistory.scheme_id==sid))
    for day,nav in [(ON-timedelta(days=4),'100'),(ON-timedelta(days=2),'10'),(ON-timedelta(days=1),'10'),(ON,'10')]:
        db_session.add(NavHistory(scheme_id=sid,date=day,nav=D(nav)))
    db_session.flush()
    assert daily_rate(db_session,ON).inputs_count==4


def test_smaller_split_dropped_by_median_until_recalibration(db_session):
    seed(db_session,prices=[D('50')]+[D('100')]*4)
    assert daily_rate(db_session,ON).inputs_count==4


def test_no_clean_nav_returns_last_stored_rate(db_session):
    seed(db_session)
    stored = daily_rate(db_session,ON)
    db_session.execute(delete(NavHistory).where(NavHistory.date==ON))
    quote = daily_rate(db_session,ON)
    assert quote.price_per_g == stored.price_per_g
    assert quote.low_confidence and quote.label == 'Indicative gold price'


def test_tracking_error_is_computed_and_persisted(db_session):
    from app.services.metals.calibration import check_anchor_error
    from app.services.metals.anchors import Anchor
    seed(db_session,age=10)
    for sid in eligible_etf_scheme_ids(db_session):
        for offset in (2,3):
            db_session.add(NavHistory(scheme_id=sid,date=ON-timedelta(days=offset),nav=D('100')))
    db_session.flush()
    anchor=Anchor(ON,(ON-timedelta(days=3),ON-timedelta(days=2),ON-timedelta(days=1)),D('10200'),'sgb_premature_redemption')
    assert abs(check_anchor_error(db_session,anchor))>D('1.5')
    assert daily_rate(db_session,ON).label_blocked


def test_same_due_date_calibration_uses_latest_window_regardless_of_order(db_session):
    from app.services.metals.anchors import Anchor
    sid=add_scheme(db_session)
    for day,nav in [(1,'100'),(2,'100'),(3,'100'),(4,'101'),(5,'101')]:
        db_session.add(NavHistory(scheme_id=sid,date=date(2026,12,day),nav=D(nav)))
    db_session.flush()
    older=Anchor(ON,tuple(date(2026,12,d) for d in (1,2,3)),D('10000'),'sgb_premature_redemption')
    newer=Anchor(ON,tuple(date(2026,12,d) for d in (3,4,5)),D('11000'),'sgb_premature_redemption')
    calibrate_anchor(db_session,newer)
    calibrate_anchor(db_session,older)
    row=db_session.scalars(select(GoldEtfBacking)).one()
    assert abs(row.ratio-fit_ratio(D('11000'),[D('100'),D('101'),D('101')]))<D('0.000001')


def test_migration_round_trip_matches_models():
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect
    from app.models.metals import MetalRate
    path=Path(__file__).resolve().parents[3]/'alembic/versions/0086_gre_metals.py'
    spec=importlib.util.spec_from_file_location('gre_metals_migration',path)
    migration=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine=create_engine('sqlite:///:memory:')
    tables=[MetalRate.__table__,MetalRateAnchor.__table__,GoldEtfBacking.__table__,MetalRateCalibration.__table__]
    with engine.begin() as conn:
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            inspector=inspect(conn)
            for table in tables:
                assert {c['name'] for c in inspector.get_columns(table.name)}==set(table.columns.keys())
            fk=inspect(conn).get_foreign_keys('gold_etf_backing')
            assert next(f for f in fk if f['referred_table']=='disclosure_batches')['options']['ondelete']=='SET NULL'
            migration.downgrade()
            assert not inspect(conn).get_table_names()


def test_recalibration_automatically_checks_tracking_error(db_session):
    from app.services.metals.anchors import Anchor
    seed(db_session,age=10)
    for sid in eligible_etf_scheme_ids(db_session):
        for offset in (2,3):
            db_session.add(NavHistory(scheme_id=sid,date=ON-timedelta(days=offset),nav=D('100')))
    db_session.flush()
    anchor=Anchor(ON,tuple(ON-timedelta(days=d) for d in (3,2,1)),D('10200'),'sgb_premature_redemption')
    calibrate_anchor(db_session,anchor)
    assert daily_rate(db_session,ON).label_blocked


def test_repeated_tracking_checks_keep_one_calibration_per_day_and_retain_block(db_session):
    from app.services.metals.anchors import Anchor
    from app.services.metals.calibration import check_anchor_error
    seed(db_session,age=10)
    days=tuple(ON-timedelta(days=d) for d in (3,2,1))
    for sid in eligible_etf_scheme_ids(db_session):
        for day in days[:2]:
            db_session.add(NavHistory(scheme_id=sid,date=day,nav=D('100')))
    db_session.flush()
    check_anchor_error(db_session,Anchor(ON,days,D('10200'),'sgb_premature_redemption'))
    check_anchor_error(db_session,Anchor(ON,days,D('10000'),'sgb_premature_redemption'))
    assert len(db_session.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of==ON)).all())==1
    assert daily_rate(db_session,ON).label_blocked


def test_sunday_returns_last_rate_with_stale_count(db_session):
    seed(db_session)
    previous = daily_rate(db_session, ON)
    quote = daily_rate(db_session, date(2026, 12, 13))
    assert quote.price_per_g == previous.price_per_g and quote.as_of == ON
    assert quote.stale_business_days == 2
    assert quote.low_confidence and quote.label == 'Indicative gold price'


def test_stale_count_exceeds_three_over_a_long_holiday(db_session):
    seed(db_session)
    daily_rate(db_session, ON)
    quote = daily_rate(db_session, date(2026, 12, 21))
    assert quote.stale_business_days == 8 and quote.low_confidence


def test_no_stored_rate_raises(db_session):
    from app.services.metals.rate_engine import RateUnavailable
    with pytest.raises(RateUnavailable):
        daily_rate(db_session, ON)


def test_etf_derived_provider_matches_daily_rate(db_session):
    from app.services.metals.provider import EtfDerivedProvider
    seed(db_session)
    provider = EtfDerivedProvider(db_session)
    assert provider.rate('gold', '24k', ON) == daily_rate(db_session, ON)
    assert provider.rate('silver', '24k', ON) is None


def noisy_drift_rows(sid, drift=D('-0.0108'), count=200):
    return [GoldEtfBacking(scheme_id=sid, as_of_date=ON-timedelta(days=(count-1-i)*6),
        ratio=D('100')*(drift*D(i*6)/365).exp()*
            (1 + (D('0.002') if i % 2 else D('-0.002'))), kind='rbi_anchor')
        for i in range(count)]


def test_noisy_drift_recovers_long_span_slope():
    rows = noisy_drift_rows(uuid4())
    assert abs(fit_drift(rows)-D('-0.0108')) <= D('0.0025')


@pytest.mark.parametrize('count,spacing', [(11, 30), (12, 6)])
def test_drift_requires_twelve_anchors_and_180_days(db_session, count, spacing):
    sid = add_scheme(db_session)
    db_session.add_all([GoldEtfBacking(scheme_id=sid, as_of_date=ON-timedelta(days=i*spacing),
        ratio=D('100')*(D('0.01')*D(-i*spacing)/365).exp(), kind='rbi_anchor')
        for i in range(count)])
    db_session.flush()
    result = reestimate_drift(db_session, ON)
    assert result.drift == 0 and result.fit_inputs['drift_basis'] == 'insufficient'


def test_drift_uses_longest_span_between_unit_breaks():
    rows = noisy_drift_rows(uuid4())
    for row in rows[:20]:
        row.ratio *= 10
    assert abs(fit_drift(rows)-D('-0.0108')) <= D('0.0025')


@pytest.mark.parametrize('previous,alert', [('0', True), ('-0.009', False)])
def test_noisy_drift_alert_only_above_030_points(db_session, caplog, previous, alert):
    sid = add_scheme(db_session)
    db_session.add_all(noisy_drift_rows(sid))
    db_session.add(MetalRateCalibration(as_of=ON-timedelta(days=1), drift=D(previous), fit_inputs={}))
    db_session.flush()
    result = reestimate_drift(db_session, ON)
    assert abs(result.drift-D('-0.0108')) <= D('0.0025')
    assert ('METAL_DRIFT_MOVED' in caplog.text) == alert


def tracking_anchor(db, day, price):
    from app.services.metals.anchors import Anchor
    days = tuple(day-timedelta(days=d) for d in (3, 2, 1))
    for sid in eligible_etf_scheme_ids(db):
        for nav_day in days + (day,):
            if db.get(NavHistory, (sid, nav_day)) is None:
                db.add(NavHistory(scheme_id=sid, date=nav_day, nav=D('100')))
    db.flush()
    return Anchor(day, days, D(price), 'sgb_premature_redemption')


def test_block_clears_after_two_good_anchors(db_session):
    from app.services.metals.calibration import check_anchor_error
    seed(db_session, age=10)
    check_anchor_error(db_session, tracking_anchor(db_session, ON, '10200'))
    assert daily_rate(db_session, ON).label_blocked
    check_anchor_error(db_session, tracking_anchor(db_session, ON+timedelta(days=1), '10000'))
    assert daily_rate(db_session, ON+timedelta(days=1)).label_blocked
    check_anchor_error(db_session, tracking_anchor(db_session, ON+timedelta(days=2), '10000'))
    assert not daily_rate(db_session, ON+timedelta(days=2)).label_blocked


def test_block_survives_recalibration_alone(db_session):
    seed(db_session, age=10)
    calibrate_anchor(db_session, tracking_anchor(db_session, ON, '10200'))
    assert daily_rate(db_session, ON).label_blocked
    reestimate_drift(db_session, ON)
    assert daily_rate(db_session, ON).label_blocked


def test_admin_clear_is_recorded(db_session):
    from app.services.metals.calibration import check_anchor_error, clear_tracking_block
    seed(db_session, age=10)
    check_anchor_error(db_session, tracking_anchor(db_session, ON, '10200'))
    actor = uuid4()
    for sid in eligible_etf_scheme_ids(db_session):
        clear_tracking_block(db_session, sid, actor)
    latest = db_session.scalars(select(MetalRateCalibration)
        .order_by(MetalRateCalibration.as_of.desc())).first()
    audit = str(latest.fit_inputs)
    assert str(actor) in audit and 'cleared_at' in audit
    assert not daily_rate(db_session, ON).label_blocked


def test_tracking_block_low_confidence_alert_does_not_repeat(db_session, caplog):
    from app.services.metals.calibration import check_anchor_error
    seed(db_session, age=10)
    check_anchor_error(db_session, tracking_anchor(db_session, ON, '10200'))
    caplog.clear()
    daily_rate(db_session, ON)
    tracking_anchor(db_session, ON+timedelta(days=1), '10000')
    daily_rate(db_session, ON+timedelta(days=1))
    assert caplog.text.count('METAL_RATE_LOW_CONFIDENCE') <= 1


@pytest.mark.parametrize('navs', [('100','50','50'), ('300','100','100'), ('100','100','33.5')])
def test_calibration_rejects_small_splits_in_window(db_session, navs):
    from app.services.metals.anchors import Anchor
    sid = add_scheme(db_session)
    days = tuple(date(2026, 12, d) for d in (1, 2, 3))
    db_session.add_all([NavHistory(scheme_id=sid, date=day, nav=D(nav))
        for day, nav in zip(days, navs)])
    db_session.flush()
    assert calibrate_anchor(db_session, Anchor(ON, days, D('10000'), 'sgb_premature_redemption')) == []


@pytest.fixture(params=[
    ('Rs. 6,000 per gram', '08-10 May 2023'),
    ('₹6,000 per unit', 'May 08-10, 2023'),
    ('6000 (Rupees six thousand only) per unit of SGB', 'December 27, 28 and 29, 2022'),
    ('Rs. 6000 per unit of SGB', '27th, 28th and 29th December 2022'),
    ('₹6000 (Rupees six thousand only) per gram', 'May 08, May 09 and May 10, 2023'),
    ('6000 per unit', 'May 08, May 09 and May 10, 2023'),
])
def accepted_notice_variant(request):
    price, dates = request.param
    return f'<p>Redemption due on May 15, 2023. The redemption price is {price}, based on closing prices on {dates}.</p>'


def test_parser_accepts_notice_variants(accepted_notice_variant):
    anchor = parse_notice(accepted_notice_variant)[0]
    assert anchor.price_per_g_999 == D('6000') and len(anchor.window_dates) == 3
    expected = ((date(2022, 12, 27), date(2022, 12, 28), date(2022, 12, 29))
        if 'December' in accepted_notice_variant else
        (date(2023, 5, 8), date(2023, 5, 9), date(2023, 5, 10)))
    assert anchor.window_dates == expected


@pytest.mark.parametrize('count', [4, 5])
@pytest.mark.parametrize('suffix,accepted', [('', False), (' average', True), (' simple average', True)])
def test_explicit_long_date_lists_require_average(count, suffix, accepted):
    dates = ', '.join(f'December {d:02}, 2026' for d in range(1, count+1))
    html = f'<p>Redemption due on December 09, 2026. Redemption price Rs. 10000 per gram based on closing prices on {dates}{suffix}; payable December 09, 2026.</p>'
    if accepted:
        assert parse_notice(html)[0].window_dates == tuple(date(2026, 12, d) for d in range(1, count+1))
    else:
        with pytest.raises(NoticeFormatError):
            parse_notice(html)


@pytest.mark.parametrize('phrase', ['payable', 'redeemed on'])
def test_due_date_is_never_an_averaging_date(phrase):
    html = f'<p>Redemption due on December 09, 2026. Redemption price Rs. 10000 per gram based on closing prices on December 01, December 02, December 03, 2026; {phrase} December 09, 2026.</p>'
    assert parse_notice(html)[0].window_dates == tuple(date(2026, 12, d) for d in (1, 2, 3))


@pytest.mark.parametrize('age,warn,low,blocked', [(45,True,False,False), (60,True,True,False), (120,True,True,True)])
def test_freshness_exact_boundaries(db_session, age, warn, low, blocked):
    seed(db_session, age=age)
    quote = daily_rate(db_session, ON)
    assert (quote.anchor_warning, quote.low_confidence, quote.label_blocked) == (warn, low, blocked)


def test_quote_rounds_half_up_to_stored_four_places(db_session):
    from app.models.metals import MetalRate
    seed(db_session)
    for backing in db_session.scalars(select(GoldEtfBacking)):
        backing.ratio = D('100.0000005')
    db_session.flush()
    quote = daily_rate(db_session, ON)
    assert quote.price_per_g == D('10000.0001')
    db_session.expire_all()
    stored = db_session.get(MetalRate, (ON, 'gold', '24k', 'etf_nav_derived'))
    assert quote.price_per_g == stored.price_per_g


def test_duplicate_isin_has_one_vote_in_median(db_session):
    ids = seed(db_session, prices=[D('100'), D('100'), D('100'), D('100.2'), D('100.2')])
    for i, sid in enumerate(ids):
        db_session.get(Scheme, sid).isin = 'SYNTHETIC-A' if i < 3 else f'SYNTHETIC-{i}'
    db_session.flush()
    quote = daily_rate(db_session, ON)
    assert quote.inputs_count == 3 and quote.price_per_g == D('10020.0000')


def test_check_anchor_error_never_writes_metal_rates(db_session):
    from app.models.metals import MetalRate
    from app.services.metals.calibration import check_anchor_error
    seed(db_session, age=10)
    anchor = tracking_anchor(db_session, ON, '10200')
    assert check_anchor_error(db_session, anchor) is not None
    assert db_session.scalars(select(MetalRate)).all() == []


def test_ratio_audit_uses_actual_window_mean(db_session):
    sid = add_scheme(db_session)
    anchor = parse_notice((FIXTURES/'five_day.html').read_text())[0]
    for day, nav in zip(anchor.window_dates, ['96', '98', '100', '102', '104']):
        db_session.add(NavHistory(scheme_id=sid, date=day, nav=D(nav)))
    db_session.flush()
    row = calibrate_anchor(db_session, anchor)[0]
    assert row.nav_on_date == D('100')
    assert abs(row.ratio*row.nav_on_date-anchor.price_per_g_999) < D('0.0001')


# Robust outlier trim (gold-spread fix, 15 Dec). 23 healthy ETFs within +/-0.04% of each other and
# two whose NAV lags the day's gold move reproduce the staging 2026-12-14 log (inputs=25, spread 0.44%).
_HEALTHY = [D('100') + D(n % 9 - 4) / 100 for n in range(23)]  # 99.96 .. 100.04
_LAGGING = [D('99.62'), D('99.70')]


def test_two_lagging_etfs_no_longer_trip_the_spread_alert(db_session, caplog):
    ids = seed(db_session, 25, prices=_HEALTHY + _LAGGING)
    raw = [q * 100 for q in _HEALTHY + _LAGGING]
    from statistics import median as _median
    assert (max(raw) - min(raw)) / _median(raw) * 100 > D('0.40')
    quote = daily_rate(db_session, ON)
    assert quote.inputs_count == 23
    assert quote.spread_pct <= D('0.10')
    assert not quote.low_confidence and not quote.label_blocked
    assert 'METAL_RATE_LOW_CONFIDENCE' not in caplog.text
    for sid in ids[23:]:
        assert f'METAL_ETF_OUTLIER scheme={sid}' in caplog.text
    assert caplog.text.count('METAL_ETF_OUTLIER scheme=') == 2


def test_widespread_disagreement_is_not_trimmed_and_stays_low(db_session, caplog):
    # Eight of 25 ETFs off by 0.5%: more than the 20% trim cap, so nothing is hidden.
    seed(db_session, 25, prices=_HEALTHY[:17] + [D('99.5')] * 8)
    quote = daily_rate(db_session, ON)
    assert quote.inputs_count == 25 and quote.spread_pct > D('0.30')
    assert quote.low_confidence
    assert 'METAL_ETF_OUTLIER_TRIM_SKIPPED' in caplog.text
    assert 'METAL_RATE_LOW_CONFIDENCE' in caplog.text


def test_evenly_dispersed_day_keeps_inputs_and_stays_low(db_session):
    # No single outlier: prices spread evenly over +/-0.25%. MAD is large, nothing is trimmed.
    seed(db_session, 25, prices=[D('99.75') + D(n) * D('0.02') for n in range(26) if n != 13])
    quote = daily_rate(db_session, ON)
    assert quote.inputs_count == 25 and quote.low_confidence


def test_trim_never_goes_below_min_clean_etfs():
    sids = [uuid4() for _ in range(4)]
    navs = [D('100'), D('100'), D('100'), D('99.5')]
    quotes = [EtfQuote(s, n, D('100')) for s, n in zip(sids, navs)]
    # 20% of 4 inputs allows 0 drops, so the 0.5% ETF stays and the spread alert can fire.
    assert len(clean_etfs(quotes, {s: D('100') for s in sids}, cfg=MetalsConfig())) == 4
    cfg = MetalsConfig(outlier_max_trim_pct=D('50'), min_clean_etfs=4)
    assert len(clean_etfs(quotes, {s: D('100') for s in sids}, cfg=cfg)) == 4
    cfg = MetalsConfig(outlier_max_trim_pct=D('50'))
    assert len(clean_etfs(quotes, {s: D('100') for s in sids}, cfg=cfg)) == 3


def test_floor_keeps_tight_agreement_untouched():
    # All within the 0.10% floor: a near-zero MAD must not turn normal noise into outliers.
    sids = [uuid4() for _ in range(10)]
    navs = [D('100')] * 8 + [D('100.08'), D('99.93')]
    quotes = [EtfQuote(s, n, D('100')) for s, n in zip(sids, navs)]
    assert len(clean_etfs(quotes, {s: D('100') for s in sids}, cfg=MetalsConfig())) == 10


def test_outlier_and_spread_settings_are_configurable():
    cfg = MetalsConfig.from_settings(lambda key, default: {'gold.outlier_mad_k': D('5'),
        'gold.outlier_floor_pct': D('0.2'), 'gold.outlier_max_trim_pct': D('10'),
        'gold.spread_alert_pct': D('0.5')}.get(key, default))
    assert (cfg.outlier_mad_k, cfg.outlier_floor_pct, cfg.outlier_max_trim_pct, cfg.spread_alert_pct) == (
        D('5'), D('0.2'), D('10'), D('0.5'))
