from datetime import date
from decimal import Decimal

from app.models.enums import SchemePlanType
from app.models.reference import FundScoreV2, NavHistory, Scheme
from app.scripts.mira_replay import UNAPPLIED_RULES, replay


def _scheme(amfi: str, name: str, cat: str = 'Equity Scheme - Large Cap Fund') -> Scheme:
    return Scheme(
        amfi_code=amfi,
        name=name,
        amc_name='Test AMC',
        sebi_category=cat,
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )


def test_replay_uses_only_what_was_known_that_day(db_session):
    s_top = _scheme('500001', 'Top Past Fund - Direct - Growth')
    s_p1 = _scheme('500002', 'Peer One Fund - Direct - Growth')
    s_p2 = _scheme('500003', 'Peer Two Fund - Direct - Growth')
    s_p3 = _scheme('500004', 'Peer Three Fund - Direct - Growth')
    s_future = _scheme('500005', 'Future Only Fund - Direct - Growth')
    db_session.add_all([s_top, s_p1, s_p2, s_p3, s_future])
    db_session.flush()

    day0 = date(2022, 1, 1)
    day1 = date(2023, 1, 1)
    day3 = date(2025, 1, 1)

    db_session.add_all([
        FundScoreV2(
            scheme_id=s_top.id, as_of=day0, amfi_code='500001', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('90'),
            status='PUBLISHED', methodology_version='v2',
        ),
        FundScoreV2(
            scheme_id=s_p1.id, as_of=day0, amfi_code='500002', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('75'),
            status='PUBLISHED', methodology_version='v2',
        ),
        FundScoreV2(
            scheme_id=s_p2.id, as_of=day0, amfi_code='500003', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('70'),
            status='PUBLISHED', methodology_version='v2',
        ),
        FundScoreV2(
            scheme_id=s_p3.id, as_of=day0, amfi_code='500004', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('65'),
            status='PUBLISHED', methodology_version='v2',
        ),
        # Future-only score on day3 should not affect day0's pick.
        FundScoreV2(
            scheme_id=s_future.id, as_of=day3, amfi_code='500005', plan_type='DIRECT',
            sebi_category='Equity Scheme - Large Cap Fund', tier='FULL', score=Decimal('99'),
            status='PUBLISHED', methodology_version='v2',
        ),
        NavHistory(scheme_id=s_top.id, date=day0, nav=Decimal('100')),
        NavHistory(scheme_id=s_top.id, date=day1, nav=Decimal('120')),
        NavHistory(scheme_id=s_top.id, date=day3, nav=Decimal('160')),
        NavHistory(scheme_id=s_p1.id, date=day0, nav=Decimal('100')),
        NavHistory(scheme_id=s_p1.id, date=day1, nav=Decimal('110')),
        NavHistory(scheme_id=s_p1.id, date=day3, nav=Decimal('130')),
        NavHistory(scheme_id=s_p2.id, date=day0, nav=Decimal('100')),
        NavHistory(scheme_id=s_p2.id, date=day1, nav=Decimal('108')),
        NavHistory(scheme_id=s_p2.id, date=day3, nav=Decimal('125')),
        NavHistory(scheme_id=s_p3.id, date=day0, nav=Decimal('100')),
        NavHistory(scheme_id=s_p3.id, date=day1, nav=Decimal('105')),
        NavHistory(scheme_id=s_p3.id, date=day3, nav=Decimal('120')),
        NavHistory(scheme_id=s_future.id, date=day3, nav=Decimal('200')),
    ])
    db_session.flush()

    report = replay(db_session, 2022, today=date(2025, 1, 5))
    assert report.dates_checked == 2
    assert report.picks_evaluated >= 3
    assert report.total_1y >= 1
    assert report.beat_middle_1y >= 1
    assert report.total_3y >= 1
    assert report.beat_middle_3y >= 1
    assert report.unapplied_rules == UNAPPLIED_RULES


def test_replay_skips_unfinished_period_and_stale_prices(db_session):
    s_recent = _scheme('500101', 'Recent Pick - Direct - Growth', 'Equity Scheme - Flexi Cap Fund')
    db_session.add(s_recent)
    db_session.flush()

    score_day = date(2024, 11, 1)
    db_session.add_all([
        FundScoreV2(
            scheme_id=s_recent.id, as_of=score_day, amfi_code='500101', plan_type='DIRECT',
            sebi_category='Equity Scheme - Flexi Cap Fund', tier='FULL', score=Decimal('88'),
            status='PUBLISHED', methodology_version='v2',
        ),
        NavHistory(scheme_id=s_recent.id, date=score_day, nav=Decimal('100')),
        NavHistory(scheme_id=s_recent.id, date=date(2025, 1, 1), nav=Decimal('112')),
    ])
    db_session.flush()

    # Only 2 months have passed since score_day, so 1y and 3y are not over.
    report = replay(db_session, 2024, today=date(2025, 1, 5))
    assert report.picks_evaluated == 1
    assert report.total_1y == 0
    assert report.total_3y == 0
    assert report.skipped_incomplete_1y == 1
    assert report.skipped_incomplete_3y == 1


def test_replay_excludes_pick_from_peers_and_skips_fewer_than_three_peers(db_session):
    # Only 3 funds total -> each pick has only 2 peers (excluding itself), so it must be skipped.
    funds = [
        _scheme('500201', 'Pick One - Direct - Growth', 'Equity Scheme - Mid Cap Fund'),
        _scheme('500202', 'Peer A - Direct - Growth', 'Equity Scheme - Mid Cap Fund'),
        _scheme('500203', 'Peer B - Direct - Growth', 'Equity Scheme - Mid Cap Fund'),
    ]
    db_session.add_all(funds)
    db_session.flush()

    day0 = date(2022, 1, 1)
    day1 = date(2023, 1, 1)
    for idx, s in enumerate(funds):
        db_session.add_all([
            FundScoreV2(
                scheme_id=s.id, as_of=day0, amfi_code=s.amfi_code, plan_type='DIRECT',
                sebi_category='Equity Scheme - Mid Cap Fund', tier='FULL', score=Decimal(str(80 - idx)),
                status='PUBLISHED', methodology_version='v2',
            ),
            NavHistory(scheme_id=s.id, date=day0, nav=Decimal('100')),
            NavHistory(scheme_id=s.id, date=day1, nav=Decimal(str(120 - idx * 5))),
        ])
    db_session.flush()

    report = replay(db_session, 2022, today=date(2023, 6, 1))
    assert report.picks_evaluated == 3
    assert report.total_1y == 0
    assert report.skipped_few_peers_1y == 3
