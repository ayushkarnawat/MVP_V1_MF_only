from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote
from app.models.mira import MiraGoalProfile, MiraWorldEvent
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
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
    assert 'Aarav college' in joined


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
