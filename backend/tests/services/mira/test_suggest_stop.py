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
from app.services.mira.suggest_stop import should_stop
from app.services.settings import clear_settings_cache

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
            option_kind='growth', is_live=True, eligibility='ok', ter=ter, ret_3y=ret_3y,
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=peer.id, name=peer.name, amc_name=peer.amc_name,
            category_key='flexi_cap', category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct',
            option_kind='growth', is_live=True, eligibility='ok', ter=Decimal('0.50'), ret_3y=Decimal('16.0'),
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=second.id, name=second.name, amc_name=second.amc_name,
            category_key='flexi_cap', category_raw='Equity Scheme - Flexi Cap Fund', plan_type='direct',
            option_kind='growth', is_live=True, eligibility='ok', ter=Decimal('0.60'), ret_3y=Decimal('16.0'),
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
        SchemeTer(scheme_id=scheme.id, reference_period=date(2026, 12, 1), ter_value=ter),
        NavHistory(scheme_id=scheme.id, date=buy_date, nav=Decimal('100')),
        NavHistory(scheme_id=scheme.id, date=TODAY, nav=Decimal('120')),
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
