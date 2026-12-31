from datetime import date
from decimal import Decimal

from app.models.enums import SchemePlanType
from app.models.reference import FundScoreV2, NavHistory, Scheme
from app.scripts.mira_replay import UNAPPLIED_RULES, replay


def test_replay_uses_only_what_was_known_that_day(db_session):
    s_top = Scheme(
        amfi_code='500001',
        name='Top Past Fund - Direct - Growth',
        amc_name='Test AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    s_mid = Scheme(
        amfi_code='500002',
        name='Mid Past Fund - Direct - Growth',
        amc_name='Test AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    s_future = Scheme(
        amfi_code='500003',
        name='Future Only Fund - Direct - Growth',
        amc_name='Test AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add_all([s_top, s_mid, s_future])
    db_session.flush()

    day0 = date(2022, 1, 1)
    day1 = date(2023, 1, 1)
    day3 = date(2025, 1, 1)

    db_session.add_all([
        FundScoreV2(
            scheme_id=s_top.id, as_of=day0, amfi_code='500001', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('85'),
            status='PUBLISHED', methodology_version='v2',
        ),
        FundScoreV2(
            scheme_id=s_mid.id, as_of=day0, amfi_code='500002', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('70'),
            status='PUBLISHED', methodology_version='v2',
        ),
        # Future-only score on day3 should not affect day0's pick.
        FundScoreV2(
            scheme_id=s_future.id, as_of=day3, amfi_code='500003', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('99'),
            status='PUBLISHED', methodology_version='v2',
        ),
        NavHistory(scheme_id=s_top.id, date=day0, nav=Decimal('100')),
        NavHistory(scheme_id=s_top.id, date=day1, nav=Decimal('120')),
        NavHistory(scheme_id=s_top.id, date=day3, nav=Decimal('160')),
        NavHistory(scheme_id=s_mid.id, date=day0, nav=Decimal('100')),
        NavHistory(scheme_id=s_mid.id, date=day1, nav=Decimal('110')),
        NavHistory(scheme_id=s_mid.id, date=day3, nav=Decimal('130')),
        # s_future has no NAV on day0.
        NavHistory(scheme_id=s_future.id, date=day3, nav=Decimal('200')),
    ])
    db_session.flush()

    report = replay(db_session, 2022)
    assert report.dates_checked == 2
    assert report.picks_evaluated >= 2
    assert report.total_1y >= 1
    assert report.beat_middle_1y >= 1
    assert report.total_3y >= 1
    assert report.beat_middle_3y >= 1
    assert report.unapplied_rules == UNAPPLIED_RULES
