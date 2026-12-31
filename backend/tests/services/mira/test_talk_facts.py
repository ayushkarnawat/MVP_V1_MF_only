from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select

from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote
from app.models.mira import MiraGoalProfile, MiraMemory, MiraWorldEvent
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.config import settings
from app.services.import_.crypto import encrypt_bytes
from app.services.legal.consent import ConsentEvidence
from app.services.mira.status import set_consent
from app.services.mira.status import set_preferences
from app.services.mira.talk.facts import MAX_FACTS, MAX_LINE_LENGTH, facts_at_login, fresh


def _seed_family(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid4(), phone_number='+919876543210', email='nalin@example.com', created_at=now)
    db_session.add(user)
    db_session.flush()

    self_member = HouseholdMember(
        id=uuid4(),
        user_id=user.id,
        name='Nalin Sharma',
        relationship=Relationship.SELF,
        phone_number='+919876543210',
        email='nalin@example.com',
        created_at=now,
    )
    child_member = HouseholdMember(
        id=uuid4(),
        user_id=user.id,
        name='Aarav Sharma',
        relationship=Relationship.CHILD,
        created_at=now,
    )
    db_session.add_all([self_member, child_member])
    db_session.flush()

    scheme = Scheme(
        id=uuid4(),
        name='HDFC Top 100 Fund',
        amc_name='HDFC Mutual Fund',
        sebi_category='Large Cap Fund',
        is_active=True,
    )
    child_scheme = Scheme(
        id=uuid4(),
        name='Child Secret Fund',
        amc_name='SBI Mutual Fund',
        sebi_category='Flexi Cap Fund',
        is_active=True,
    )
    db_session.add_all([scheme, child_scheme])
    db_session.flush()

    imp = Import(
        id=uuid4(),
        household_member_id=self_member.id,
        status=ImportStatus.CONFIRMED,
        uploaded_at=now,
        confirmed_at=now,
    )
    child_imp = Import(
        id=uuid4(),
        household_member_id=child_member.id,
        status=ImportStatus.CONFIRMED,
        uploaded_at=now,
        confirmed_at=now,
    )
    db_session.add_all([imp, child_imp])
    db_session.flush()

    folio = Folio(
        id=uuid4(),
        household_member_id=self_member.id,
        scheme_id=scheme.id,
        folio_number='998877/11',
    )
    child_folio = Folio(
        id=uuid4(),
        household_member_id=child_member.id,
        scheme_id=child_scheme.id,
        folio_number='554433/22',
    )
    db_session.add_all([folio, child_folio])
    db_session.flush()

    db_session.add_all([
        Transaction(
            id=uuid4(),
            folio_id=folio.id,
            import_id=imp.id,
            type=TransactionType.PURCHASE,
            date=date(2026, 1, 10),
            amount=Decimal('100000'),
            units=Decimal('1000'),
            nav=Decimal('100'),
        ),
        Transaction(
            id=uuid4(),
            folio_id=child_folio.id,
            import_id=child_imp.id,
            type=TransactionType.PURCHASE,
            date=date(2026, 1, 10),
            amount=Decimal('50000'),
            units=Decimal('500'),
            nav=Decimal('100'),
        ),
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 28), nav=Decimal('118')),
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 29), nav=Decimal('120')),
        NavHistory(scheme_id=child_scheme.id, date=date(2026, 12, 29), nav=Decimal('110')),
        MiraGoalProfile(
            id=uuid4(),
            user_id=user.id,
            goal='college',
            name='Aarav college',
            amount=Decimal('2500000'),
            target_date=date(2032, 6, 1),
            movable=False,
            included=True,
            updated_at=now,
        ),
        JournalNote(
            id=uuid4(),
            user_id=user.id,
            type='reflection',
            title='Market fall',
            body_json={},
            body_text='Secret journal note text that must never be in facts.',
            note_date=date(2025, 1, 15),
        ),
        MiraWorldEvent(
            id=uuid4(),
            kind='sector',
            title='IT stocks fell on US tariff news',
            starts_at=now - timedelta(hours=2),
            moves_json=[],
            source_urls=['https://example.com/news'],
            tags=[],
        ),
    ])
    db_session.commit()
    return user, self_member, scheme


def test_facts_sheet_bounds_privacy_and_scope(db_session):
    user, _, _ = _seed_family(db_session)
    sheet = facts_at_login(db_session, user)

    assert len(sheet.facts) <= MAX_FACTS
    assert len(sheet.facts) > 0
    for fact in sheet.facts:
        assert len(fact.text) <= MAX_LINE_LENGTH
        assert 'Sharma' not in fact.text
        assert '998877' not in fact.text
        assert '9876543210' not in fact.text
        assert 'nalin@example.com' not in fact.text
        assert 'Child Secret Fund' not in fact.text
        assert 'Secret journal note text' not in fact.text

    joined = '\n'.join(f.text for f in sheet.facts)
    assert 'Nalin' in joined
    assert 'IT stocks fell on US tariff news' in joined
    assert 'Aarav' not in joined
    assert 'a child college' in joined
    for fact in sheet.facts:
        assert fact.owner
        assert fact.as_of is not None


def test_same_first_name_twice_disambiguated(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid4(), phone_number='+919876543222', created_at=now)
    db_session.add(user)
    db_session.flush()
    m1 = HouseholdMember(id=uuid4(), user_id=user.id, name='Asha Verma', relationship=Relationship.SELF, created_at=now)
    m2 = HouseholdMember(id=uuid4(), user_id=user.id, name='Asha Kapoor', relationship=Relationship.PARENT, created_at=now + timedelta(seconds=1))
    m3 = HouseholdMember(id=uuid4(), user_id=user.id, name='Asha Gupta', relationship=Relationship.PARENT, created_at=now + timedelta(seconds=2))
    scheme = Scheme(id=uuid4(), name='Alpha Flexi Cap', amc_name='Alpha AMC', sebi_category='Flexi Cap', is_active=True)
    db_session.add_all([m1, m2, m3, scheme])
    db_session.flush()
    for m in (m1, m2, m3):
        imp = Import(id=uuid4(), household_member_id=m.id, status=ImportStatus.CONFIRMED, uploaded_at=now, confirmed_at=now)
        db_session.add(imp)
        db_session.flush()
        folio = Folio(id=uuid4(), household_member_id=m.id, scheme_id=scheme.id, folio_number=f'F-{m.id.hex[:6]}')
        db_session.add(folio)
        db_session.flush()
        db_session.add(Transaction(
            id=uuid4(), folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2026, 1, 10), amount=Decimal('10000'), units=Decimal('100'), nav=Decimal('100'),
        ))
    db_session.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 29), nav=Decimal('110')))
    db_session.commit()

    sheet = facts_at_login(db_session, user)
    assert 'Asha (self)' in sheet.members
    assert 'Asha (parent) 1' in sheet.members
    assert 'Asha (parent) 2' in sheet.members
    joined = '\n'.join(f.text for f in sheet.facts)
    assert 'Verma' not in joined and 'Kapoor' not in joined and 'Gupta' not in joined


def test_40_lines_shared_fairly_goals_limits_events_sips_not_crowded_out(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid4(), phone_number='+919876543223', created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid4(), user_id=user.id, name='Rohan Mehta', relationship=Relationship.SELF, created_at=now)
    db_session.add(member)
    db_session.flush()
    imp = Import(id=uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=now, confirmed_at=now)
    db_session.add(imp)
    db_session.flush()

    for i in range(45):
        s = Scheme(id=uuid4(), name=f'Demo Fund {i:02d}', amc_name='Demo AMC', sebi_category='Equity', is_active=True)
        db_session.add(s)
        db_session.flush()
        f = Folio(id=uuid4(), household_member_id=member.id, scheme_id=s.id, folio_number=f'DF-{i:02d}')
        db_session.add(f)
        db_session.flush()
        db_session.add_all([
            Transaction(id=uuid4(), folio_id=f.id, import_id=imp.id, type=TransactionType.PURCHASE,
                        date=date(2026, 1, 10), amount=Decimal('10000') + i, units=Decimal('100'), nav=Decimal('100')),
            NavHistory(scheme_id=s.id, date=date(2026, 12, 29), nav=Decimal('110')),
        ])
    db_session.add_all([
        MiraGoalProfile(id=uuid4(), user_id=user.id, goal='home', name='House', amount=Decimal('5000000'),
                        target_date=date(2030, 1, 1), movable=True, included=True, updated_at=now),
        MiraMemory(id=uuid4(), user_id=user.id, kind='limit', text_encrypted=encrypt_bytes(b'Max 20% in one sector'),
                   confirmed_at=now),
        MiraWorldEvent(id=uuid4(), kind='sector', title='Banking rallied on RBI news',
                       starts_at=now - timedelta(hours=1), moves_json=[], source_urls=[], tags=[]),
    ])
    db_session.commit()

    sheet = facts_at_login(db_session, user)
    assert len(sheet.facts) <= MAX_FACTS
    keys = {f.key for f in sheet.facts}
    assert 'goal' in keys
    assert 'limit' in keys
    assert 'world.event' in keys
    assert 'portfolio.total_value' in keys


def test_fresh_sees_per_fund_nav_txn_folio_limit_event_lang_pack_and_day(db_session, monkeypatch):
    import app.services.mira.talk.facts as facts_module

    user, member, scheme = _seed_family(db_session)
    now = datetime.now(timezone.utc)
    scheme2 = Scheme(id=uuid4(), name='Second Fund', amc_name='Second AMC', sebi_category='Equity', is_active=True)
    db_session.add(scheme2)
    db_session.flush()
    imp = db_session.scalar(select(Import).where(Import.household_member_id == member.id))
    folio2 = Folio(id=uuid4(), household_member_id=member.id, scheme_id=scheme2.id, folio_number='223344/55')
    db_session.add(folio2)
    db_session.flush()
    db_session.add_all([
        Transaction(id=uuid4(), folio_id=folio2.id, import_id=imp.id, type=TransactionType.PURCHASE,
                    date=date(2026, 2, 1), amount=Decimal('20000'), units=Decimal('200'), nav=Decimal('100')),
        NavHistory(scheme_id=scheme2.id, date=date(2026, 12, 27), nav=Decimal('105')),
    ])
    db_session.commit()

    sheet = facts_at_login(db_session, user)
    assert fresh(db_session, user, sheet) is True

    # New price on scheme2 (still <= scheme's 2026-12-29) MUST invalidate freshness
    db_session.add(NavHistory(scheme_id=scheme2.id, date=date(2026, 12, 28), nav=Decimal('106')))
    db_session.commit()
    assert fresh(db_session, user, sheet) is False
    sheet = facts_at_login(db_session, user)

    # New transaction invalidates
    db_session.add(Transaction(id=uuid4(), folio_id=folio2.id, import_id=imp.id, type=TransactionType.PURCHASE,
                               date=date(2026, 2, 2), amount=Decimal('5000'), units=Decimal('50'), nav=Decimal('100')))
    db_session.commit()
    assert fresh(db_session, user, sheet) is False
    sheet = facts_at_login(db_session, user)

    # New confirmed limit invalidates
    db_session.add(MiraMemory(id=uuid4(), user_id=user.id, kind='limit',
                              text_encrypted=encrypt_bytes(b'Max 15% in IT'), confirmed_at=now))
    db_session.commit()
    assert fresh(db_session, user, sheet) is False
    sheet = facts_at_login(db_session, user)

    # New event invalidates
    db_session.add(MiraWorldEvent(id=uuid4(), kind='market', title='Nifty moved', starts_at=now,
                                  moves_json=[], source_urls=[], tags=[]))
    db_session.commit()
    assert fresh(db_session, user, sheet) is False
    sheet = facts_at_login(db_session, user)

    # Language change invalidates
    set_preferences(db_session, user, language='hi')
    db_session.commit()
    assert fresh(db_session, user, sheet) is False
    sheet = facts_at_login(db_session, user)

    # Today's date change invalidates
    monkeypatch.setattr(facts_module, 'today_ist', lambda: date(2031, 1, 5))
    assert fresh(db_session, user, sheet) is False


def test_new_data_refreshes_the_sheet(db_session):
    user, member, scheme = _seed_family(db_session)
    sheet = facts_at_login(db_session, user)
    assert fresh(db_session, user, sheet) is True

    # New price date invalidates freshness
    db_session.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 30), nav=Decimal('121')))
    db_session.commit()
    assert fresh(db_session, user, sheet) is False

    sheet2 = facts_at_login(db_session, user)
    assert fresh(db_session, user, sheet2) is True

    # New import invalidates freshness
    now = datetime.now(timezone.utc)
    db_session.add(Import(
        id=uuid4(),
        household_member_id=member.id,
        status=ImportStatus.CONFIRMED,
        uploaded_at=now,
        confirmed_at=now,
    ))
    db_session.commit()
    assert fresh(db_session, user, sheet2) is False

    sheet3 = facts_at_login(db_session, user)
    assert fresh(db_session, user, sheet3) is True

    # Goal change invalidates freshness
    db_session.add(MiraGoalProfile(
        id=uuid4(),
        user_id=user.id,
        goal='car',
        name='Family car',
        amount=Decimal('1200000'),
        target_date=date(2028, 1, 1),
        movable=True,
        included=True,
        updated_at=now + timedelta(seconds=5),
    ))
    db_session.commit()
    assert fresh(db_session, user, sheet3) is False


def test_a_changed_person_or_amount_refreshes_the_sheet(db_session):
    user, member, _ = _seed_family(db_session)
    sheet = facts_at_login(db_session, user)
    member.name = 'Invented Renamed'
    db_session.commit()
    assert fresh(db_session, user, sheet) is False
    sheet = facts_at_login(db_session, user)
    paid = db_session.scalars(select(Transaction).join(Folio).where(Folio.household_member_id == member.id)).first()
    paid.amount += Decimal('5')
    db_session.commit()
    assert fresh(db_session, user, sheet) is False


def test_a_question_about_a_child_never_brings_the_adults_lines(db_session):
    from app.services.mira.talk.facts import answer_sheet
    user, member, _ = _seed_family(db_session)
    sheet = facts_at_login(db_session, user)
    child = db_session.scalars(select(HouseholdMember).where(HouseholdMember.relationship == Relationship.CHILD)).one()
    about_child, _ = answer_sheet(db_session, user, sheet, [], child.id, 'en')
    assert {f.key for f in about_child.facts} <= {'goal', 'limit', 'world.event'}
    for member_id in (member.id, str(member.id)):
        own, _ = answer_sheet(db_session, user, sheet, [], member_id, 'en')
        assert any(f.key not in ('goal', 'limit', 'world.event') for f in own.facts)
