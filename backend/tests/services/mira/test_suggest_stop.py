import importlib.util
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.config import settings
from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.app_settings import FeatureFlag
from app.models.enums import ImportStatus, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote, JournalNoteLink
from app.models.mira import MiraGoalProfile
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme, SchemeFacts, SchemeTer
from app.models.tax import MemberTaxProfile
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.legal.consent import ConsentEvidence
from app.services.mira.skills.base import SkillContext
from app.services.mira.status import set_consent
from app.services.mira import suggest_stop as suggest_stop_module
from app.services.mira.suggest_stop import should_stop
from app.services.settings import clear_settings_cache
from app.services.tax.rules import NoTaxRule

TODAY = date(2026, 12, 31)
EVIDENCE = ConsentEvidence(None, None, None, None)


def _enable_suggestions(db):
    db.add(FeatureFlag(
        key='mira_suggestions',
        environment=settings.environment,
        on=True,
        allow_list=[],
        approved_by='tester',
    ))
    db.flush()
    clear_settings_cache()


def _publish_consents(db):
    admin = db.scalar(select(AdminUser))
    if admin is None:
        admin = AdminUser(name='Publisher', email='pub_stop@example.test', role='owner', status='active')
        db.add(admin)
        db.flush()
    for key in ('mira', 'mira_journal'):
        db.add(ContentVersion(
            kind='consent', key=key, version=1, body={'text': f'Consent {key}'},
            status='published', effective_from=date(2020, 1, 1), created_by=admin.id, approved_by=admin.id,
        ))
    db.flush()


def _seed_tax_rule(db):
    # The app's own rules: with a half-filled table the calculator refuses to work.
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('stop_tax_seed', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection()))
    seed.upgrade()


def _make_holding(db, phone, *, buy_date: date, ter: Decimal, ret_3y: Decimal):
    now = datetime.now(timezone.utc)
    user = User(phone_number=phone, created_at=now)
    db.add(user)
    db.flush()
    self_m = HouseholdMember(
        user_id=user.id, name='Rohan', relationship=Relationship.SELF, created_at=now,
    )
    db.add(self_m)
    db.flush()
    db.add(MemberTaxProfile(member_id=self_m.id, regime='new', slab_rate=Decimal('0.30'), income_band='up_to_50l', residency='resident'))
    imp = Import(household_member_id=self_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db.add(imp)
    db.flush()

    scheme = Scheme(
        amfi_code=f'300{phone[-3:]}',
        name='Nova Flexi Cap - Direct - Growth',
        amc_name='Nova AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    peer = Scheme(
        amfi_code=f'310{phone[-3:]}',
        name='Peer Flexi Cap - Direct - Growth',
        amc_name='Peer AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    # A third fund: with two, the middle would lie halfway to the fund itself.
    second = Scheme(
        amfi_code=f'320{phone[-3:]}',
        name='Second Peer Flexi Cap - Direct - Growth',
        amc_name='Peer AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db.add_all([scheme, peer, second])
    db.flush()

    db.add_all([
        ExploreFundMetrics(
            scheme_id=scheme.id, name=scheme.name, amc_name=scheme.amc_name,
            category_key='flexi_cap', category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct',
            option_kind='growth', is_live=True, eligibility='ok', ter=ter, ter_period=date(2026, 12, 1), ret_3y=ret_3y,
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=peer.id, name=peer.name, amc_name=peer.amc_name,
            category_key='flexi_cap', category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct',
            option_kind='growth', is_live=True, eligibility='ok', ter=Decimal('0.50'), ter_period=date(2026, 12, 1), ret_3y=Decimal('16.0'),
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=second.id, name=second.name, amc_name=second.amc_name,
            category_key='flexi_cap', category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct',
            option_kind='growth', is_live=True, eligibility='ok', ter=Decimal('0.60'), ter_period=date(2026, 12, 1), ret_3y=Decimal('16.0'),
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
        SchemeTer(scheme_id=scheme.id, reference_period=date(2026, 12, 1), ter_value=ter),
        NavHistory(scheme_id=scheme.id, date=buy_date, nav=Decimal('100')),
        NavHistory(scheme_id=scheme.id, date=TODAY, nav=Decimal('120')),
        # Similar funds: about 16% a year over three years.
        *(NavHistory(scheme_id=fund.id, date=on, nav=nav) for fund in (peer, second)
          for on, nav in ((date(2023, 12, 22), Decimal('100')), (TODAY, Decimal('156')))),
    ])
    folio = Folio(household_member_id=self_m.id, scheme_id=scheme.id, folio_number='FN1', plan_type=PlanType.DIRECT)
    db.add(folio)
    db.flush()
    db_session_tx = Transaction(
        folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
        date=buy_date, amount=Decimal('50000'), units=Decimal('500'), nav=Decimal('100'),
    )
    db.add(db_session_tx)
    db.flush()
    return user, self_m, scheme


def test_single_bad_day_is_never_stop(db_session):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000301', buy_date=date(2026, 6, 1), ter=Decimal('0.55'), ret_3y=Decimal('16.0'),
    )
    db_session.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 30), nav=Decimal('135')))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen is None
    assert res.picks == ()


def test_one_reason_is_not_enough(db_session):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000302', buy_date=date(2025, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('16.0'),
    )
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen is None
    assert res.picks == ()


def test_tax_and_exit_load_always_present(db_session):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000303', buy_date=date(2023, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('10.0'),
    )
    # Without exit load rule, exit_load must be None (unknown), never 0.
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res_unknown = should_stop(ctx, scheme.id)
    assert res_unknown.chosen == 0
    assert res_unknown.picks[0].exit_load is None
    assert any(r.key == 'suggest.risk.exit_load_unknown' for r in res_unknown.picks[0].risks)

    # With extracted exit load rule, both tax and exit_load are present as Decimals.
    db_session.add(SchemeFacts(
        scheme_id=scheme.id,
        exit_load=[{'pct': '1.0', 'days_max': 365}],
        extraction_status='extracted',
    ))
    db_session.flush()
    res_known = should_stop(ctx, scheme.id)
    assert res_known.picks[0].tax is not None
    assert res_known.picks[0].exit_load is not None


def test_own_note_is_quoted(db_session):
    _enable_suggestions(db_session)
    _publish_consents(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000304', buy_date=date(2023, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('10.0'),
    )
    set_consent(db_session, user, 'mira', True, EVIDENCE)
    set_consent(db_session, user, 'mira_journal', True, EVIDENCE)

    note = JournalNote(
        user_id=user.id, type='thesis', title='My thesis',
        body_json={'type': 'doc'}, body_text='Holding for daughter college',
        note_date=date(2025, 4, 10),
    )
    db_session.add(note)
    db_session.flush()
    db_session.add(JournalNoteLink(note_id=note.id, kind='scheme', target_id=str(scheme.id)))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.note is not None
    assert res.note.text == 'Holding for daughter college'


def test_two_reasons_gives_gentlest_first_steps(db_session):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000305', buy_date=date(2023, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('10.0'),
    )
    db_session.add(MiraGoalProfile(
        user_id=user.id, member_id=self_m.id, goal='home', name='Flat',
        amount=Decimal('500000'), target_date=date(2027, 12, 1), movable=True, included=True,
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen == 0
    assert len(res.picks[0].reasons) >= 2
    step_blocks = [b for b in res.blocks if b.type == 'rows' and b.style == 'steps']
    assert len(step_blocks) == 1
    assert len(step_blocks[0].rows) == 4


def test_account_goal_without_member_counts_for_single_adult(db_session):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000306', buy_date=date(2025, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('16.0'),
    )
    db_session.add(MiraGoalProfile(
        user_id=user.id, member_id=None, goal='home', name='House',
        amount=Decimal('500000'), target_date=date(2027, 12, 1), movable=True, included=True,
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen == 0
    assert any(r.key == 'suggest.reason.goal_soon' for r in res.picks[0].reasons)


def test_past_goal_ignored_and_nearest_future_goal_named(db_session):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000307', buy_date=date(2025, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('16.0'),
    )
    db_session.add_all([
        MiraGoalProfile(
            user_id=user.id, member_id=None, goal='trip', name='Past Trip',
            amount=Decimal('100000'), target_date=date(2025, 6, 1), movable=True, included=True,
        ),
        MiraGoalProfile(
            user_id=user.id, member_id=None, goal='car', name='Next Car',
            amount=Decimal('500000'), target_date=date(2027, 6, 1), movable=True, included=True,
        ),
        MiraGoalProfile(
            user_id=user.id, member_id=None, goal='home', name='Later House',
            amount=Decimal('1500000'), target_date=date(2028, 6, 1), movable=True, included=True,
        ),
    ])
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen == 0
    goal_reasons = [r for r in res.picks[0].reasons if r.key == 'suggest.reason.goal_soon']
    assert len(goal_reasons) == 1
    assert goal_reasons[0].slots['goal'] == 'Next Car'
    assert goal_reasons[0].slots['date'] == '2027-06-01'


def test_stop_sector_limit_requires_at_least_10_pct_in_sector(db_session):
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.mira import MiraMemory
    from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster
    from app.services.import_.crypto import encrypt_bytes

    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000308', buy_date=date(2025, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('16.0'),
    )
    now = datetime.now(timezone.utc)
    db_session.add(MiraMemory(
        user_id=user.id, kind='limit', text_encrypted=encrypt_bytes(b'IT 15% se zyada nahi'), confirmed_at=now,
    ))
    db_session.add(StockMaster(isin='INE009A01021', name='Infosys', sector='Information Technology', as_of_date=date(2026, 11, 30), source='test'))
    batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2026, 11, 30), amc_name='Nova AMC', status=DisclosureBatchStatus.WRITTEN)
    db_session.add(batch)
    db_session.flush()
    holding_row = SchemeHolding(
        batch_id=batch.id, isin='INE009A01021', instrument_name='Infosys',
        asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('5'), market_value=Decimal('1'),
    )
    db_session.add(holding_row)
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    # Only 5% in IT -> sector limit must NOT trigger (only 1 reason: high_cost -> no stop pick).
    res_low = should_stop(ctx, scheme.id)
    assert res_low.chosen is None

    # Raise fund's IT weight to 15% -> sector limit triggers -> 2 reasons -> stop pick!
    holding_row.pct_to_nav = Decimal('15')
    db_session.flush()
    res_high = should_stop(ctx, scheme.id)
    assert res_high.chosen == 0
    assert any(r.key == 'suggest.reason.own_limit' for r in res_high.picks[0].reasons)


def test_tax_and_exit_load_each_stand_alone_and_fresh_cost_required(db_session, monkeypatch):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000309', buy_date=date(2023, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('10.0'),
    )
    # The tax cannot be worked out here (no rule for the year), while the exit load is known (1%).
    def no_rule(*args, **kwargs):
        raise NoTaxRule('2026-27')
    monkeypatch.setattr(suggest_stop_module, 'run_whatif', no_rule)
    db_session.add(SchemeFacts(
        scheme_id=scheme.id,
        exit_load=[{'pct': '1.0', 'days_max': 9999}],
        extraction_status='extracted',
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen == 0
    assert res.picks[0].tax is None
    assert res.picks[0].exit_load is not None and res.picks[0].exit_load > Decimal('0')
    assert any(r.key == 'suggest.risk.tax_unknown' for r in res.picks[0].risks)
    assert not any(r.key == 'suggest.risk.exit_load_unknown' for r in res.picks[0].risks)
    assert any(getattr(b, 'plain', '') == 'Doing this would cost ₹600 in exit load.' for b in res.blocks)

    # Stale category TER (> 2 months old) must not trigger high_cost reason.
    for m in db_session.scalars(select(ExploreFundMetrics).where(ExploreFundMetrics.scheme_id != scheme.id)).all():
        m.ter_period = date(2026, 9, 1)
    db_session.flush()
    res_stale = should_stop(ctx, scheme.id)
    assert res_stale.chosen is None  # only behind_3y remains (< 2 reasons)


def test_nothing_sold_for_one_person_returns_unknown_not_zero(db_session):
    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000310', buy_date=date(2023, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('10.0'),
    )
    now = datetime.now(timezone.utc)
    spouse = HouseholdMember(user_id=user.id, name='Meera', relationship=Relationship.SPOUSE, created_at=now)
    db_session.add(spouse)
    db_session.flush()
    db_session.add(MemberTaxProfile(member_id=spouse.id, regime='new', slab_rate=Decimal('0.30'), income_band='up_to_50l', residency='resident'))
    db_session.add(SchemeFacts(
        scheme_id=scheme.id,
        exit_load=[{'pct': '1.0', 'days_max': 9999}],
        extraction_status='extracted',
    ))
    imp = Import(household_member_id=spouse.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add(imp)
    db_session.flush()
    # Spouse has a locked-in purchase (only 0 sellable lots if we mark folio/units or lock-in; use ELSS lock-in < 3y).
    elss = scheme
    for fund in db_session.scalars(select(Scheme)).all():
        fund.sebi_category = 'Equity Scheme - ELSS'
    for row in db_session.scalars(select(ExploreFundMetrics)).all():
        row.category_raw = 'Equity Scheme - ELSS'
    folio_sp = Folio(household_member_id=spouse.id, scheme_id=elss.id, folio_number='FN2', plan_type=PlanType.DIRECT)
    db_session.add(folio_sp)
    db_session.flush()
    db_session.add(Transaction(
        folio_id=folio_sp.id, import_id=imp.id, type=TransactionType.PURCHASE,
        date=date(2026, 6, 1), amount=Decimal('10000'), units=Decimal('100'), nav=Decimal('100'),
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id, spouse.id], member_label='Family', today=TODAY, language='en')
    res = should_stop(ctx, elss.id)
    assert res.chosen == 0
    assert res.picks[0].exit_load is None
    assert any(r.key == 'suggest.risk.exit_load_unknown' for r in res.picks[0].risks)


def test_goal_reason_saves_goal_id_not_name_in_db(db_session):
    from app.models.mira import MiraSuggestion

    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000311', buy_date=date(2025, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('16.0'),
    )
    goal = MiraGoalProfile(
        user_id=user.id, member_id=self_m.id, goal='car', name='Secret Car Name',
        amount=Decimal('500000'), target_date=date(2027, 6, 1), movable=True, included=True,
    )
    db_session.add(goal)
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen == 0
    goal_r = next(r for r in res.picks[0].reasons if r.key == 'suggest.reason.goal_soon')
    assert goal_r.slots['goal'] == 'Secret Car Name'

    saved = db_session.scalar(select(MiraSuggestion).where(MiraSuggestion.user_id == user.id))
    assert saved is not None
    db_goal_r = next(r for r in saved.reasons_json if r['key'] == 'suggest.reason.goal_soon')
    assert db_goal_r['slots'] == {'goal_id': str(goal.id), 'date': '2027-06-01'}
    assert 'goal' not in db_goal_r['slots']


def test_stop_records_cost_in_risks_json_with_null_when_unknown(db_session):
    from app.models.mira import MiraSuggestion

    _enable_suggestions(db_session)
    _seed_tax_rule(db_session)
    user, self_m, scheme = _make_holding(
        db_session, '+919000000312', buy_date=date(2023, 1, 1), ter=Decimal('1.30'), ret_3y=Decimal('10.0'),
    )
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Rohan', today=TODAY, language='en')
    res = should_stop(ctx, scheme.id)
    assert res.chosen == 0
    saved = db_session.scalar(select(MiraSuggestion).where(MiraSuggestion.user_id == user.id))
    assert saved is not None
    cost_entry = next(r for r in saved.risks_json if r['key'] == 'cost')
    assert cost_entry['slots']['tax'] is None
    assert cost_entry['slots']['exit_load'] is None


def test_category_middle_ter_excludes_self_closed_and_other_plan(db_session):
    from app.services.mira.suggest_stop import _category_middle_ter

    now = datetime.now(timezone.utc)
    target = Scheme(
        amfi_code='390001', name='Target - Direct - Growth', amc_name='A',
        sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    peer_ok = Scheme(
        amfi_code='390002', name='Peer OK - Direct - Growth', amc_name='B',
        sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    peer_reg = Scheme(
        amfi_code='390003', name='Peer Reg - Regular - Growth', amc_name='C',
        sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.REGULAR,
        option_kind='growth', is_active=True,
    )
    peer_closed = Scheme(
        amfi_code='390004', name='Peer Closed - Direct - Growth', amc_name='D',
        sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=False,
    )
    db_session.add_all([target, peer_ok, peer_reg, peer_closed])
    db_session.flush()
    db_session.add_all([
        ExploreFundMetrics(
            scheme_id=target.id, name=target.name, amc_name='A', category_key='flexi_cap',
            category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct', option_kind='growth',
            is_live=True, eligibility='ok', ter=Decimal('2.00'), ter_period=date(2026, 12, 1),
            computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=peer_ok.id, name=peer_ok.name, amc_name='B', category_key='flexi_cap',
            category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct', option_kind='growth',
            is_live=True, eligibility='ok', ter=Decimal('0.50'), ter_period=date(2026, 12, 1),
            computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=peer_reg.id, name=peer_reg.name, amc_name='C', category_key='flexi_cap',
            category_raw='Equity Scheme - Flexi Cap Fund', plan_type='regular', option_kind='growth',
            is_live=True, eligibility='ok', ter=Decimal('1.80'), ter_period=date(2026, 12, 1),
            computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=peer_closed.id, name=peer_closed.name, amc_name='D', category_key='flexi_cap',
            category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct', option_kind='growth',
            is_live=True, eligibility='ok', ter=Decimal('3.00'), ter_period=date(2026, 12, 1),
            computed_at=now, formula_version='v1',
        ),
    ])
    db_session.flush()
    assert _category_middle_ter(db_session, target, TODAY) == Decimal('0.50')
