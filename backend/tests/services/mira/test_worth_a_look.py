from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import event

from app.config import settings
from app.models.app_settings import FeatureFlag
from app.models.enums import ImportStatus, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraMemory
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.skills.base import SkillContext
from app.services.mira.own_limits import Limit, limit_names_fund, own_limits
from app.services.mira.worth_a_look import (
    category_middle_return,
    sort_list,
    worth_a_look,
)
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


def test_own_limits_parses_24_english_hindi_and_hinglish_texts():
    # 8 English (4 limits, 4 non-limits)
    en_limits = [
        ('limit', 'No fund above 20%'),
        ('limit', 'not more than 20% in one sector'),
        ('limit', 'no more than 25% in Invented Flexi Cap Fund'),
        ('limit', 'max 10% in one fund and 30% in IT'),
    ]
    en_non_limits = [
        ('limit', 'it should not cross 20%'),
        ('limit', 'the market fell 10%, I will not sell'),
        ('limit', 'at least 20% in debt'),
        ('limit', 'minimum 15% in one fund'),
    ]
    # 8 Hindi in Hindi script (4 limits, 4 non-limits)
    hi_limits = [
        ('limit', 'किसी एक फंड में 20% से ज़्यादा नहीं'),
        ('limit', 'एक सेक्टर में 25% से ऊपर नहीं'),
        ('limit', 'IT सेक्टर में 15% से ज़्यादा नहीं'),
        ('limit', 'एक फंड में 10% से अधिक नहीं और IT में 30% से ज़्यादा नहीं'),
    ]
    hi_non_limits = [
        ('limit', 'कम से कम 20% एक फंड में'),
        ('limit', 'बाज़ार 10% गिरा, मैं नहीं बेचूँगा'),
        ('limit', 'पिछले साल 14% रिटर्न मिला'),
        ('limit', 'दाम 20% कम हुए'),
    ]
    # 8 Hindi in English letters (4 limits, 4 non-limits)
    hinglish_limits = [
        ('limit', 'IT 15% se zyada nahi'),
        ('limit', 'kisi ek fund me 20% se zyada nahi'),
        ('limit', 'ek sector me 25% se upar nahi'),
        ('limit', 'Invented Flexi Cap fund me 30% se zyada nahi'),
    ]
    hinglish_non_limits = [
        ('limit', 'kam se kam 20% ek fund me'),
        ('limit', 'market 10% gira, main nahi bechunga'),
        ('limit', 'pichle saal 15% munafa hua'),
        ('limit', 'it 20% se upar nahi jaana chahiye'),
    ]

    all_texts = en_limits + en_non_limits + hi_limits + hi_non_limits + hinglish_limits + hinglish_non_limits
    assert len(all_texts) == 24
    parsed = own_limits(all_texts)
    assert parsed == [
        Limit(kind='fund', name=None, pct=Decimal('20')),
        Limit(kind='sector', name=None, pct=Decimal('20')),
        Limit(kind='fund', name='Invented Flexi Cap', pct=Decimal('25')),
        Limit(kind='fund', name=None, pct=Decimal('10')),
        Limit(kind='sector', name='it_tech', pct=Decimal('30')),
        Limit(kind='fund', name=None, pct=Decimal('20')),
        Limit(kind='sector', name=None, pct=Decimal('25')),
        Limit(kind='sector', name='it_tech', pct=Decimal('15')),
        Limit(kind='fund', name=None, pct=Decimal('10')),
        Limit(kind='sector', name='it_tech', pct=Decimal('30')),
        Limit(kind='sector', name='it_tech', pct=Decimal('15')),
        Limit(kind='fund', name=None, pct=Decimal('20')),
        Limit(kind='sector', name=None, pct=Decimal('25')),
        Limit(kind='fund', name='Invented Flexi Cap', pct=Decimal('30')),
    ]


@pytest.mark.parametrize(('text', 'kind', 'name', 'pct'), [
    ('Not more than 20% of my money in any mid cap fund', 'fund', 'mid cap', '20'),
    ('not more than 20% in Invented Banking and PSU Fund', 'fund', 'Invented Banking and PSU', '20'),
    ('I do not want more than 20% in a mid cap fund', 'fund', 'mid cap', '20'),
    ('Keep each fund under 20%', 'fund', None, '20'),
    ('kisi bhi ek fund me 20% se zyada nahi', 'fund', None, '20'),
    ('किसी एक फंड में 20% से ज़्यादा पैसा नहीं रखना', 'fund', None, '20'),
    ('ek fund me 20% se zyada paisa nahi rakhna', 'fund', None, '20'),
    ('20% se zyada kisi bhi ek fund me nahi', 'fund', None, '20'),
    ('no more than 15% in pharma', 'sector', 'pharma_health', '15'),
    ('I may not put more than 10% in one fund', 'fund', None, '10'),
    ('Maximum 10% in HDFC Flexi Cap', 'fund', 'HDFC Flexi Cap', '10'),
    ('बैंकिंग सेक्टर में 25% से ज़्यादा नहीं', 'sector', 'banks_financials', '25'),
])
def test_own_limit_says_what_it_is_about(text, kind, name, pct):
    assert own_limits([('limit', text)]) == [Limit(kind, name, Decimal(pct))]


@pytest.mark.parametrize('text', ['it should not cross 20%', 'no more than 20% risk', 'my SIP should not be more than 20% of salary',
                                  'I bought at 20% below', 'max 5% in gold'])
def test_a_limit_we_cannot_place_is_left_out(text):
    assert own_limits([('limit', text)]) == []


def test_limit_names_fund_matches_whole_words_case_insensitive():
    named = Limit(kind='fund', name='Invented Flexi Cap', pct=Decimal('25'))
    assert limit_names_fund(named, 'Invented Flexi Cap Fund - Direct - Growth') is True
    assert limit_names_fund(named, 'invented flexi cap') is True
    assert limit_names_fund(named, 'Invented Small Cap Fund') is False
    assert limit_names_fund(Limit(kind='fund', name='Alpha', pct=Decimal('20')), 'Alphabet Fund') is False
    assert limit_names_fund(Limit(kind='fund', name=None, pct=Decimal('20')), 'Anything') is True


def test_named_fund_limit_applies_only_to_that_fund(db_session):
    _enable_suggestions(db_session)
    user, self_m = _make_family(db_session, '+919000000105')
    now = datetime.now(timezone.utc)
    imp = Import(household_member_id=self_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add(imp)
    db_session.flush()

    s_a = Scheme(
        amfi_code='100101',
        name='Invented Flexi Cap Fund - Direct - Growth',
        amc_name='Invented AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    s_b = Scheme(
        amfi_code='100102',
        name='Other Large Cap Fund - Direct - Growth',
        amc_name='Other AMC',
        sebi_category='Equity Scheme - Large Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add_all([s_a, s_b])
    db_session.flush()
    for sid in (s_a.id, s_b.id):
        db_session.add(NavHistory(scheme_id=sid, date=TODAY, nav=Decimal('100')))

    fa = Folio(household_member_id=self_m.id, scheme_id=s_a.id, folio_number='FA101', plan_type=PlanType.DIRECT)
    fb = Folio(household_member_id=self_m.id, scheme_id=s_b.id, folio_number='FB102', plan_type=PlanType.DIRECT)
    db_session.add_all([fa, fb])
    db_session.flush()

    db_session.add_all([
        Transaction(
            folio_id=fa.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2026, 6, 1), amount=Decimal('20000'), units=Decimal('200'), nav=Decimal('100'),
        ),
        Transaction(
            folio_id=fb.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2026, 6, 1), amount=Decimal('80000'), units=Decimal('800'), nav=Decimal('100'),
        ),
        MiraMemory(
            user_id=user.id,
            kind='limit',
            text_encrypted=encrypt_bytes(b'no more than 25% in Invented Flexi Cap Fund'),
            confirmed_at=now,
        ),
    ])
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Aarav', today=TODAY, language='en')
    looks = worth_a_look(ctx)
    assert [item.key for item in looks] == ['look.none']


def test_worth_a_look_excludes_child_from_scope_money(db_session):
    _enable_suggestions(db_session)
    user, self_m = _make_family(db_session, '+919000000106')
    now = datetime.now(timezone.utc)
    child_m = HouseholdMember(
        user_id=user.id,
        name='Child',
        relationship=Relationship.CHILD,
        created_at=now,
    )
    db_session.add(child_m)
    db_session.flush()

    imp_adult = Import(household_member_id=self_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    imp_child = Import(household_member_id=child_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add_all([imp_adult, imp_child])
    db_session.flush()

    s_a = Scheme(
        amfi_code='100201', name='Alpha Fund - Direct - Growth', amc_name='Alpha AMC',
        sebi_category='Equity Scheme - Large Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    s_b = Scheme(
        amfi_code='100202', name='Beta Fund - Direct - Growth', amc_name='Beta AMC',
        sebi_category='Equity Scheme - Large Cap Fund', plan_type=SchemePlanType.DIRECT,
        option_kind='growth', is_active=True,
    )
    db_session.add_all([s_a, s_b])
    db_session.flush()
    for sid in (s_a.id, s_b.id):
        db_session.add(NavHistory(scheme_id=sid, date=TODAY, nav=Decimal('100')))

    fa = Folio(household_member_id=self_m.id, scheme_id=s_a.id, folio_number='FA201', plan_type=PlanType.DIRECT)
    fb = Folio(household_member_id=self_m.id, scheme_id=s_b.id, folio_number='FB202', plan_type=PlanType.DIRECT)
    fc = Folio(household_member_id=child_m.id, scheme_id=s_a.id, folio_number='FC203', plan_type=PlanType.DIRECT)
    db_session.add_all([fa, fb, fc])
    db_session.flush()

    # The adult holds 15% in Alpha, below the limit of 20%. With the child's money it would be far above it.
    db_session.add_all([
        Transaction(
            folio_id=fa.id, import_id=imp_adult.id, type=TransactionType.PURCHASE,
            date=date(2026, 6, 1), amount=Decimal('15000'), units=Decimal('150'), nav=Decimal('100'),
        ),
        Transaction(
            folio_id=fb.id, import_id=imp_adult.id, type=TransactionType.PURCHASE,
            date=date(2026, 6, 1), amount=Decimal('85000'), units=Decimal('850'), nav=Decimal('100'),
        ),
        Transaction(
            folio_id=fc.id, import_id=imp_child.id, type=TransactionType.PURCHASE,
            date=date(2026, 6, 1), amount=Decimal('900000'), units=Decimal('9000'), nav=Decimal('100'),
        ),
        MiraMemory(
            user_id=user.id,
            kind='limit',
            text_encrypted=encrypt_bytes(b'No Alpha Fund above 20%'),
            confirmed_at=now,
        ),
    ])
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Aarav', today=TODAY, language='en')
    looks = worth_a_look(ctx)
    assert [item.key for item in looks] == ['look.none']


def test_switch_off_gives_facts_and_the_standard_line(db_session):
    clear_settings_cache()
    user, self_m = _make_family(db_session, '+919000000102')
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Aarav', today=TODAY, language='en')
    looks = worth_a_look(ctx)
    assert len(looks) == 1
    assert looks[0].key == 'guard.no_advice'


def test_worth_a_look_orders_by_rupees_and_caps_at_three_using_nav_since_open_lot(db_session):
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
    scheme_c = Scheme(
        amfi_code='100003',
        name='Gamma Flexi Cap Fund - Direct - Growth',
        amc_name='Gamma AMC',
        sebi_category='Equity Scheme - Flexi Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add_all([scheme_a, scheme_b, scheme_c])
    db_session.flush()

    for sid, nav_2022, nav_2025, nav_new in (
        (scheme_a.id, Decimal('100'), Decimal('100'), Decimal('102')),
        (scheme_b.id, Decimal('100'), Decimal('100'), Decimal('125')),
        (scheme_c.id, Decimal('100'), Decimal('100'), Decimal('125')),
    ):
        db_session.add_all([
            NavHistory(scheme_id=sid, date=date(2022, 1, 1), nav=nav_2022),
            NavHistory(scheme_id=sid, date=date(2025, 1, 1), nav=nav_2025),
            NavHistory(scheme_id=sid, date=TODAY, nav=nav_new),
        ])

    folio_a = Folio(household_member_id=self_m.id, scheme_id=scheme_a.id, folio_number='FA1', plan_type=PlanType.DIRECT)
    folio_b = Folio(household_member_id=self_m.id, scheme_id=scheme_b.id, folio_number='FB1', plan_type=PlanType.DIRECT)
    db_session.add_all([folio_a, folio_b])
    db_session.flush()

    # Earlier purchase in 2022 was fully redeemed; current held lot starts 2025-01-01.
    db_session.add_all([
        Transaction(
            folio_id=folio_a.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2022, 1, 1), amount=Decimal('10000'), units=Decimal('100'), nav=Decimal('100'),
        ),
        Transaction(
            folio_id=folio_a.id, import_id=imp.id, type=TransactionType.REDEMPTION,
            date=date(2023, 1, 1), amount=Decimal('10000'), units=Decimal('100'), nav=Decimal('100'),
        ),
        Transaction(
            folio_id=folio_a.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2025, 1, 1), amount=Decimal('60000'), units=Decimal('600'), nav=Decimal('100'),
        ),
        Transaction(
            folio_id=folio_b.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2025, 1, 1), amount=Decimal('20000'), units=Decimal('200'), nav=Decimal('100'),
        ),
        MiraMemory(
            user_id=user.id,
            kind='limit',
            text_encrypted=encrypt_bytes(b'No fund above 20%'),
            confirmed_at=now,
        ),
    ])
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Aarav', today=TODAY, language='en')
    looks = worth_a_look(ctx)
    assert 1 <= len(looks) <= 3
    assert looks[0].rupees >= looks[-1].rupees
    assert any(item.key == 'look.own_limit' for item in looks)
    assert any(item.key == 'look.behind' for item in looks)


def test_category_middle_return_uses_constant_queries_and_no_today_fallback(db_session):
    def _seed_and_count(n_peers: int) -> tuple[Decimal | None, int]:
        target = Scheme(
            amfi_code=f'2000{n_peers}0',
            name=f'Target Mid Cap {n_peers} - Direct - Growth',
            amc_name='Test AMC',
            sebi_category='Equity Scheme - Mid Cap Fund',
            plan_type=SchemePlanType.DIRECT,
            option_kind='growth',
            is_active=True,
        )
        db_session.add(target)
        db_session.flush()
        peers = []
        for idx in range(n_peers):
            s = Scheme(
                amfi_code=f'2{n_peers:02d}{idx:03d}',
                name=f'Peer Mid Cap {n_peers}-{idx} - Direct - Growth',
                amc_name='Peer AMC',
                sebi_category='Equity Scheme - Mid Cap Fund',
                plan_type=SchemePlanType.DIRECT,
                option_kind='growth',
                is_active=True,
            )
            peers.append(s)
        db_session.add_all(peers)
        db_session.flush()
        for idx, s in enumerate(peers):
            db_session.add_all([
                NavHistory(scheme_id=s.id, date=date(2024, 1, 1), nav=Decimal('100')),
                NavHistory(scheme_id=s.id, date=date(2025, 1, 1), nav=Decimal('110')),
                NavHistory(scheme_id=s.id, date=TODAY, nav=Decimal(str(120 + idx))),
            ])
        db_session.flush()

        queries = []
        engine = db_session.get_bind()

        def _count_query(conn, cursor, statement, parameters, context, executemany):
            queries.append(statement)

        event.listen(engine, 'before_cursor_execute', _count_query)
        try:
            ret = category_middle_return(
                db_session, target, date(2024, 1, 1), TODAY, years_held=Decimal('3')
            )
        finally:
            event.remove(engine, 'before_cursor_execute', _count_query)
        return ret, len(queries)

    ret_5, q_5 = _seed_and_count(5)
    ret_50, q_50 = _seed_and_count(50)
    assert ret_5 is not None and ret_50 is not None
    assert q_5 == q_50 <= 3

    # Peers with stale end (>10 days before end) or starting after start are ignored; no ret_1y/ret_3y fallback.
    small_target = Scheme(
        amfi_code='299999',
        name='Lonely Small Cap - Direct - Growth',
        amc_name='Lonely AMC',
        sebi_category='Equity Scheme - Small Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    stale_peer = Scheme(
        amfi_code='299998',
        name='Stale Small Cap - Direct - Growth',
        amc_name='Stale AMC',
        sebi_category='Equity Scheme - Small Cap Fund',
        plan_type=SchemePlanType.DIRECT,
        option_kind='growth',
        is_active=True,
    )
    db_session.add_all([small_target, stale_peer])
    db_session.flush()
    db_session.add_all([
        NavHistory(scheme_id=stale_peer.id, date=date(2024, 1, 1), nav=Decimal('100')),
        NavHistory(scheme_id=stale_peer.id, date=date(2026, 12, 1), nav=Decimal('140')),
        ExploreFundMetrics(
            scheme_id=stale_peer.id, name=stale_peer.name, amc_name=stale_peer.amc_name,
            category_key='small_cap', category_raw='Small Cap Fund',
            plan_type='direct', option_kind='growth', is_live=True, eligibility='ok',
            ret_1y=Decimal('25.0'), ret_3y=Decimal('22.0'),
            source_nav_date=TODAY, computed_at=datetime.now(timezone.utc), formula_version='v1',
        ),
    ])
    db_session.flush()
    assert category_middle_return(db_session, small_target, date(2024, 1, 1), TODAY, years_held=Decimal('3')) is None


def test_sort_list_note_keys_and_excludes_overlap_when_child_in_family(db_session):
    clear_settings_cache()
    user, self_m = _make_family(db_session, '+919000000104')
    now = datetime.now(timezone.utc)
    child_m = HouseholdMember(
        user_id=user.id,
        name='Child',
        relationship=Relationship.OTHER,
        relationship_other_label='Child',
        created_at=now,
    )
    db_session.add(child_m)
    db_session.flush()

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
    assert by_ret.note_key == 'look.order.return_5y'
    assert all(f.overlap_pct is None for f in by_ret.funds)

    by_cost = sort_list(ctx, 'large_cap', 'cost')
    assert [f.scheme_id for f in by_cost.funds] == [s2.id, s1.id]
    assert by_cost.note_key == 'look.order.cost'

    by_vol = sort_list(ctx, 'large_cap', 'smaller_falls')
    assert [f.scheme_id for f in by_vol.funds] == [s2.id, s1.id]
    assert by_vol.note_key == 'look.order.smaller_falls'
