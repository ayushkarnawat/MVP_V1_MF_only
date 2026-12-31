from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.models.enums import SchemePlanType
from app.models.mira import MiraSuggestion
from app.models.reference import NavHistory, Scheme
from app.models.user import User
from app.services.mira.suggest_record import RULE_VERSION, Reason, check_later, record_suggestion


def test_every_suggestion_is_saved_with_reasons_risks_and_rule_version(db_session):
    now = datetime.now(timezone.utc)
    user = User(phone_number='+919000000401', created_at=now)
    db_session.add(user)
    db_session.flush()

    scheme = Scheme(
        amfi_code='400001',
        name='Record Test Fund - Direct - Growth',
        amc_name='Test AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add(scheme)
    db_session.flush()

    saved = record_suggestion(
        db_session,
        user.id,
        kind='buy',
        scheme_id=scheme.id,
        amount=Decimal('10000'),
        reasons=[Reason('suggest.reason.score', {'score': '82'})],
        risks=[Reason('suggest.risk.overlap', {'share': '35.0%'})],
        rule_version=RULE_VERSION,
        score_as_of=date(2026, 12, 31),
    )

    row = db_session.scalar(select(MiraSuggestion).where(MiraSuggestion.id == saved.id))
    assert row is not None
    assert row.rule_version == 's1'
    assert row.reasons_json == [{'key': 'suggest.reason.score', 'slots': {'score': '82'}}]
    assert row.risks_json == [{'key': 'suggest.risk.overlap', 'slots': {'share': '35.0%'}}]


def test_check_later_updates_once_a_month_after_30_days(db_session):
    now = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)
    user = User(phone_number='+919000000402', created_at=now)
    db_session.add(user)
    db_session.flush()

    scheme = Scheme(
        amfi_code='400002',
        name='Check Later Fund - Direct - Growth',
        amc_name='Test AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    peer = Scheme(
        amfi_code='400003',
        name='Peer Large Cap - Direct - Growth',
        amc_name='Peer AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add_all([scheme, peer])
    db_session.flush()

    old_date = date(2026, 11, 15)
    db_session.add_all([
        NavHistory(scheme_id=scheme.id, date=old_date, nav=Decimal('100')),
        NavHistory(scheme_id=scheme.id, date=now.date(), nav=Decimal('112')),
        NavHistory(scheme_id=peer.id, date=old_date, nav=Decimal('100')),
        NavHistory(scheme_id=peer.id, date=now.date(), nav=Decimal('105')),
    ])

    row = record_suggestion(
        db_session,
        user.id,
        kind='buy',
        scheme_id=scheme.id,
        amount=Decimal('10000'),
        reasons=[],
        risks=[],
        created_at=datetime(2026, 11, 15, 10, 0, tzinfo=timezone.utc),
    )

    updated = check_later(db_session, now)
    assert updated == 1
    assert row.later_result_json is not None
    assert row.later_result_json['fund_return_pct'] == '12.00'

    # Calling again in the same month does not re-update.
    assert check_later(db_session, now + timedelta(days=1)) == 0
