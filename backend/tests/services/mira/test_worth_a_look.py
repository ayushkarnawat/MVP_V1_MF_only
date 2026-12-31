from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.config import settings
from app.models.app_settings import FeatureFlag
from app.models.enums import ImportStatus, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraMemory
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme, SchemeTer
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.skills.base import SkillContext
from app.services.mira.worth_a_look import Limit, own_limits, sort_list, worth_a_look
from app.services.settings import clear_settings_cache

TODAY = date(2026, 12, 31)


def _enable_suggestions(db, user_id=None):
    db.add(FeatureFlag(
        key='mira_suggestions',
        environment=settings.environment,
        on=(user_id is None),
        allow_list=[str(user_id)] if user_id else [],
        approved_by='tester',
    ))
    db.flush()
    clear_settings_cache()


def _make_family(db, phone='+919000000101'):
    now = datetime.now(timezone.utc)
    user = User(phone_number=phone, created_at=now)
    db.add(user)
    db.flush()
    self_m = HouseholdMember(
        user_id=user.id,
        name='Aarav',
        relationship=Relationship.SELF,
        created_at=now,
    )
    db.add(self_m)
    db.flush()
    return user, self_m


def test_own_limits_parses_english_hinglish_and_hindi():
    parsed = own_limits([
        ('limit', 'No fund above 20%'),
        ('limit', 'not more than 20% in one sector'),
        ('limit', 'IT 15% se zyada nahi'),
        ('limit', 'किसी एक फंड में 20% से ज़्यादा नहीं'),
        ('limit', 'unreadable text without numbers'),
        ('fact', 'I am retired'),
    ])
    assert parsed == [
        Limit(kind='fund', name=None, pct=Decimal('20')),
        Limit(kind='sector', name=None, pct=Decimal('20')),
        Limit(kind='sector', name='it_tech', pct=Decimal('15')),
        Limit(kind='fund', name=None, pct=Decimal('20')),
    ]


def test_switch_off_gives_facts_and_the_standard_line(db_session):
    clear_settings_cache()
    user, self_m = _make_family(db_session, '+919000000102')
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Aarav', today=TODAY, language='en')
    looks = worth_a_look(ctx)
    assert len(looks) == 1
    assert looks[0].key == 'guard.no_advice'


def test_worth_a_look_orders_by_rupees_and_caps_at_three(db_session):
    _enable_suggestions(db_session)
    user, self_m = _make_family(db_session, '+919000000103')
    now = datetime.now(timezone.utc)
    imp = Import(household_member_id=self_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add(imp)
    db_session.flush()

    scheme_a = Scheme(
        amfi_code='100001',
        name='Alpha Flexi Cap Fund - Direct - Growth',
        amc_name='Alpha AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    scheme_b = Scheme(
        amfi_code='100002',
        name='Beta Flexi Cap Fund - Direct - Growth',
        amc_name='Beta AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add_all([scheme_a, scheme_b])
    db_session.flush()

    for sid, nav_old, nav_new in (
        (scheme_a.id, Decimal('100'), Decimal('102')),
        (scheme_b.id, Decimal('100'), Decimal('125')),
    ):
        db_session.add_all([
            NavHistory(scheme_id=sid, date=date(2025, 1, 1), nav=nav_old),
            NavHistory(scheme_id=sid, date=TODAY, nav=nav_new),
        ])

    folio_a = Folio(household_member_id=self_m.id, scheme_id=scheme_a.id, folio_number='FA1', plan_type=PlanType.DIRECT)
    folio_b = Folio(household_member_id=self_m.id, scheme_id=scheme_b.id, folio_number='FB1', plan_type=PlanType.DIRECT)
    db_session.add_all([folio_a, folio_b])
    db_session.flush()

    db_session.add_all([
        Transaction(
            folio_id=folio_a.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2025, 1, 1), amount=Decimal('60000'), units=Decimal('600'), nav=Decimal('100'),
        ),
        Transaction(
            folio_id=folio_b.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2025, 1, 1), amount=Decimal('20000'), units=Decimal('200'), nav=Decimal('100'),
        ),
    ])
    db_session.add(MiraMemory(
        user_id=user.id,
        kind='limit',
        text_encrypted=encrypt_bytes(b'No fund above 20%'),
        confirmed_at=now,
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Aarav', today=TODAY, language='en')
    looks = worth_a_look(ctx)
    assert 1 <= len(looks) <= 3
    assert looks[0].rupees >= looks[-1].rupees
    assert any(item.key == 'look.own_limit' for item in looks)
    assert any(item.key == 'look.behind' for item in looks)


def test_sort_list_works_even_with_flag_off_and_shows_overlap(db_session):
    clear_settings_cache()
    user, self_m = _make_family(db_session, '+919000000104')
    now = datetime.now(timezone.utc)

    s1 = Scheme(
        amfi_code='100011',
        name='Cedar Large Cap - Direct - Growth',
        amc_name='Cedar AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    s2 = Scheme(
        amfi_code='100012',
        name='Orbit Large Cap - Direct - Growth',
        amc_name='Orbit AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add_all([s1, s2])
    db_session.flush()

    db_session.add_all([
        ExploreFundMetrics(
            scheme_id=s1.id, name=s1.name, amc_name=s1.amc_name,
            category_key='large_cap', category_raw='Large Cap Fund',
            plan_type='direct', option_kind='growth', is_live=True, eligibility='ok',
            ret_5y=Decimal('16.9'), ter=Decimal('0.80'), volatility_3y=Decimal('14.0'),
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
        ExploreFundMetrics(
            scheme_id=s2.id, name=s2.name, amc_name=s2.amc_name,
            category_key='large_cap', category_raw='Large Cap Fund',
            plan_type='direct', option_kind='growth', is_live=True, eligibility='ok',
            ret_5y=Decimal('15.8'), ter=Decimal('0.45'), volatility_3y=Decimal('11.5'),
            source_nav_date=TODAY, computed_at=now, formula_version='v1',
        ),
    ])
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Aarav', today=TODAY, language='en')
    by_ret = sort_list(ctx, 'large_cap', 'return_5y')
    assert [f.scheme_id for f in by_ret.funds] == [s1.id, s2.id]
    assert by_ret.as_of == TODAY

    by_cost = sort_list(ctx, 'large_cap', 'cost')
    assert [f.scheme_id for f in by_cost.funds] == [s2.id, s1.id]

    by_vol = sort_list(ctx, 'large_cap', 'smaller_falls')
    assert [f.scheme_id for f in by_vol.funds] == [s2.id, s1.id]
