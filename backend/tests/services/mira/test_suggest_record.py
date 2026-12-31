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


def test_holds_shares_categories_and_holdings(db_session):
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, SchemeHolding
    from app.services.mira.suggest_record import holds_shares

    should_be_true = [
        ('Aggressive Hybrid', 'Hybrid Scheme - Aggressive Hybrid Fund'),
        ('Balanced Advantage', 'Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage'),
        ('Multi Asset', 'Hybrid Scheme - Multi Asset Allocation'),
        ('Equity Savings', 'Hybrid Scheme - Equity Savings'),
        ('Retirement', 'Solution Oriented Scheme - Retirement Fund'),
        ('Childrens', "Solution Oriented Scheme - Children's Fund"),
    ]
    for idx, (label, cat) in enumerate(should_be_true):
        s = Scheme(
            amfi_code=f'4100{idx:02d}', name=f'{label} Fund - Direct - Growth',
            amc_name='Test AMC', sebi_category=cat, plan_type=SchemePlanType.DIRECT,
            option_kind='growth', is_active=True,
        )
        db_session.add(s)
        db_session.flush()
        assert holds_shares(db_session, s, None) is True, label

    for idx, (label, cat) in enumerate([
        ('Liquid', 'Debt Scheme - Liquid Fund'),
        ('Short Duration', 'Debt Scheme - Short Duration Fund'),
    ]):
        s = Scheme(
            amfi_code=f'4200{idx:02d}', name=f'{label} Fund - Direct - Growth',
            amc_name='Test AMC', sebi_category=cat, plan_type=SchemePlanType.DIRECT,
            option_kind='growth', is_active=True,
        )
        db_session.add(s)
        db_session.flush()
        assert holds_shares(db_session, s, None) is False, label

    cons = Scheme(
        amfi_code='430001', name='Conservative Hybrid - Direct - Growth',
        amc_name='Test AMC', sebi_category='Hybrid Scheme - Conservative Hybrid Fund',
        plan_type=SchemePlanType.DIRECT, option_kind='growth', is_active=True,
    )
    db_session.add(cons)
    db_session.flush()
    assert holds_shares(db_session, cons, None) is False

    batch = DisclosureBatch(
        scheme_id=cons.id, as_of_date=date(2026, 11, 30), amc_name='Test AMC', status=DisclosureBatchStatus.WRITTEN,
    )
    db_session.add(batch)
    db_session.flush()
    db_session.add(SchemeHolding(
        batch_id=batch.id, isin='INE009A01021', instrument_name='Infosys',
        asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('36'), market_value=Decimal('1'),
    ))
    db_session.flush()
    assert holds_shares(db_session, cons, None) is True

    unknown = Scheme(
        amfi_code='430002', name='Mystery Plan', amc_name='Test AMC',
        sebi_category='N/A', plan_type=SchemePlanType.DIRECT, option_kind='growth', is_active=True,
    )
    db_session.add(unknown)
    db_session.flush()
    assert holds_shares(db_session, unknown, None) is True


def test_withdrawing_mira_deletes_suggestions_but_journal_does_not(db_session):
    from app.models.admin import AdminUser
    from app.models.admin_modules import ContentVersion
    from app.services.legal.consent import ConsentEvidence
    from app.services.mira.status import set_consent

    now = datetime.now(timezone.utc)
    user = User(phone_number='+919000000403', created_at=now)
    db_session.add(user)
    admin = db_session.scalar(select(AdminUser))
    if admin is None:
        admin = AdminUser(name='Pub', email='pub_rec@example.test', role='owner', status='active')
        db_session.add(admin)
        db_session.flush()
    for key in ('mira', 'mira_journal', 'mira_vault'):
        db_session.add(ContentVersion(
            kind='consent', key=key, version=1, body={'text': f'Consent {key}'},
            status='published', effective_from=date(2020, 1, 1), created_by=admin.id, approved_by=admin.id,
        ))
    db_session.flush()

    ev = ConsentEvidence(None, None, None, None)
    set_consent(db_session, user, 'mira', True, ev)
    set_consent(db_session, user, 'mira_journal', True, ev)
    set_consent(db_session, user, 'mira_vault', True, ev)

    scheme = Scheme(
        amfi_code='400004', name='Consent Test - Direct - Growth', amc_name='Test AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    db_session.add(scheme)
    db_session.flush()

    saved = record_suggestion(
        db_session, user.id, kind='buy', scheme_id=scheme.id,
        amount=Decimal('10000'), reasons=[], risks=[],
    )
    saved_id = saved.id

    set_consent(db_session, user, 'mira_journal', False, ev)
    set_consent(db_session, user, 'mira_vault', False, ev)
    assert db_session.get(MiraSuggestion, saved_id) is not None

    set_consent(db_session, user, 'mira', False, ev)
    assert db_session.get(MiraSuggestion, saved_id) is None


def test_record_suggestion_updates_same_day_match(db_session):
    now = datetime(2026, 12, 31, 9, 0, tzinfo=timezone.utc)
    user = User(phone_number='+919000000404', created_at=now)
    db_session.add(user)
    scheme = Scheme(
        amfi_code='400005', name='Same Day Fund - Direct - Growth', amc_name='Test AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    db_session.add(scheme)
    db_session.flush()

    r1 = record_suggestion(
        db_session, user.id, kind='buy', scheme_id=scheme.id, amount=Decimal('10000'),
        reasons=[Reason('suggest.reason.score', {'score': '80'})], risks=[], created_at=now,
    )
    r2 = record_suggestion(
        db_session, user.id, kind='buy', scheme_id=scheme.id, amount=Decimal('10000'),
        reasons=[Reason('suggest.reason.score', {'score': '85'})], risks=[],
        created_at=now + timedelta(hours=3),
    )
    assert r1.id == r2.id
    rows = db_session.scalars(select(MiraSuggestion).where(MiraSuggestion.user_id == user.id)).all()
    assert len(rows) == 1
    assert rows[0].reasons_json == [{'key': 'suggest.reason.score', 'slots': {'score': '85'}}]


def test_check_later_skips_stale_price_over_10_days(db_session):
    now = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)
    user = User(phone_number='+919000000405', created_at=now)
    db_session.add(user)
    scheme = Scheme(
        amfi_code='400006', name='Stale Price Fund - Direct - Growth', amc_name='Test AMC',
        sebi_category='Equity Scheme - Large Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    db_session.add(scheme)
    db_session.flush()
    db_session.add_all([
        NavHistory(scheme_id=scheme.id, date=date(2026, 11, 15), nav=Decimal('100')),
        # 15 days older than 2026-12-31 (> 10 days) -> must not be used.
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 16), nav=Decimal('115')),
    ])
    row = record_suggestion(
        db_session, user.id, kind='buy', scheme_id=scheme.id, amount=Decimal('10000'),
        reasons=[], risks=[], created_at=datetime(2026, 11, 15, 10, 0, tzinfo=timezone.utc),
    )
    assert check_later(db_session, now) == 0
    # No result, but looked at: without the date it would stand first in the queue every month.
    assert row.later_result_json == {'checked_on': '2026-12-31'}


def test_check_later_caps_at_200_oldest_first_and_batches_category_prices(db_session):
    from sqlalchemy import event

    now = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)
    user = User(phone_number='+919000000406', created_at=now)
    db_session.add(user)
    scheme = Scheme(
        amfi_code='400007', name='Batch Fund - Direct - Growth', amc_name='Test AMC',
        sebi_category='Equity Scheme - Large Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    peer = Scheme(
        amfi_code='400008', name='Batch Peer - Direct - Growth', amc_name='Peer AMC',
        sebi_category='Equity Scheme - Large Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    db_session.add_all([scheme, peer])
    db_session.flush()
    old_d = date(2026, 11, 15)
    db_session.add_all([
        NavHistory(scheme_id=scheme.id, date=old_d, nav=Decimal('100')),
        NavHistory(scheme_id=scheme.id, date=now.date(), nav=Decimal('110')),
        NavHistory(scheme_id=peer.id, date=old_d, nav=Decimal('100')),
        NavHistory(scheme_id=peer.id, date=now.date(), nav=Decimal('104')),
    ])
    rows = []
    for i in range(205):
        r = MiraSuggestion(
            user_id=user.id, kind='buy', scheme_id=scheme.id, amount=Decimal(10000 + i),
            reasons_json=[], risks_json=[], rule_version=RULE_VERSION,
            created_at=datetime(2026, 11, 15, 10, 0, tzinfo=timezone.utc) + timedelta(minutes=i),
        )
        db_session.add(r)
        rows.append(r)
    db_session.flush()

    nav_queries: list[str] = []
    engine = db_session.get_bind()

    def count_nav(conn, cursor, statement, parameters, context, executemany):
        if 'nav_history' in statement.lower():
            nav_queries.append(statement)

    event.listen(engine, 'before_cursor_execute', count_nav)
    try:
        updated = check_later(db_session, now)
    finally:
        event.remove(engine, 'before_cursor_execute', count_nav)

    assert updated == 200
    assert rows[0].later_result_json is not None
    assert rows[204].later_result_json is None
    # Category + target NAVs read once per category/day, not once per row.
    assert len(nav_queries) <= 4


def test_category_middle_since_excludes_self_closed_and_other_plan(db_session):
    from app.services.mira.suggest_record import _category_middle_since

    start = date(2026, 11, 15)
    end = date(2026, 12, 31)
    target = Scheme(
        amfi_code='490001', name='Target - Direct - Growth', amc_name='A',
        sebi_category='Equity Scheme - Mid Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    peer_ok = Scheme(
        amfi_code='490002', name='Peer OK - Direct - Growth', amc_name='B',
        sebi_category='Equity Scheme - Mid Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    peer_reg = Scheme(
        amfi_code='490003', name='Peer Reg - Regular - Growth', amc_name='C',
        sebi_category='Equity Scheme - Mid Cap Fund', plan_type=SchemePlanType.REGULAR,
        option_kind='growth', is_active=True,
    )
    peer_closed = Scheme(
        amfi_code='490004', name='Peer Closed - Direct - Growth', amc_name='D',
        sebi_category='Equity Scheme - Mid Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=False,
    )
    db_session.add_all([target, peer_ok, peer_reg, peer_closed])
    db_session.flush()
    db_session.add_all([
        NavHistory(scheme_id=target.id, date=start, nav=Decimal('100')),
        NavHistory(scheme_id=target.id, date=end, nav=Decimal('150')),
        NavHistory(scheme_id=peer_ok.id, date=start, nav=Decimal('100')),
        NavHistory(scheme_id=peer_ok.id, date=end, nav=Decimal('106')),
        NavHistory(scheme_id=peer_reg.id, date=start, nav=Decimal('100')),
        NavHistory(scheme_id=peer_reg.id, date=end, nav=Decimal('130')),
        NavHistory(scheme_id=peer_closed.id, date=start, nav=Decimal('100')),
        NavHistory(scheme_id=peer_closed.id, date=end, nav=Decimal('140')),
    ])
    db_session.flush()
    assert _category_middle_since(db_session, target, start, end) == Decimal('6')


def test_two_loans_with_the_same_amount_keep_a_row_each(db_session):
    user = User(phone_number='+919000000477', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    rows = [record_suggestion(db_session, user.id, kind='buy', scheme_id=None, amount=Decimal('10000'), reasons=[],
                              risks=[{'key': 'loan', 'slots': {'liability_id': loan}}]) for loan in ('A', 'B', 'A')]
    assert rows[0].id == rows[2].id and rows[0].id != rows[1].id
