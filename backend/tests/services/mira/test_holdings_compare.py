from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from app.models.enums import ImportStatus, PlanNameVariant, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio, normalise_folio_key
from app.models.journal import JournalNote
from app.models.imports import Import
from app.models.mira import MiraJob
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import decrypt_bytes
from app.services.mira.compare_app import Line, explain_gap
from app.services.mira.errors import MiraError
from app.services.mira.jobs import engine
from app.services.mira.jobs.recipe import Source
from app.services.mira.picture_rows import rows_to_table
from app.services.mira.skills.base import SkillContext


@pytest.fixture
def portfolio_world(db_session):
    db = db_session
    user = User(phone_number='9000000401', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    me = HouseholdMember(user_id=user.id, name='Invented Investor', relationship=Relationship.SELF,
                         created_at=datetime.now(timezone.utc))
    db.add(me)
    db.flush()

    direct = Scheme(
        amfi_code='900001', isin='INF900001', name='Alpha Flexi Cap Fund - Direct Plan - Growth',
        base_name='Alpha Flexi Cap Fund', family_key='alpha-flexi', plan_type=SchemePlanType.DIRECT,
        plan_name_variant=PlanNameVariant.DIRECT, amc_name='Alpha AMC', sebi_category='Equity Scheme - Flexi Cap Fund',
    )
    regular = Scheme(
        amfi_code='900002', isin='INF900002', name='Alpha Flexi Cap Fund - Regular Plan - Growth',
        base_name='Alpha Flexi Cap Fund', family_key='alpha-flexi', plan_type=SchemePlanType.REGULAR,
        plan_name_variant=PlanNameVariant.REGULAR, amc_name='Alpha AMC', sebi_category='Equity Scheme - Flexi Cap Fund',
    )
    second = Scheme(
        amfi_code='900003', isin='INF900003', name='Beta Liquid Fund - Direct Plan - Growth',
        base_name='Beta Liquid Fund', family_key='beta-liquid', plan_type=SchemePlanType.DIRECT,
        plan_name_variant=PlanNameVariant.DIRECT, amc_name='Beta AMC', sebi_category='Debt Scheme - Liquid Fund',
    )
    db.add_all([direct, regular, second])
    db.flush()

    today = date(2026, 12, 20)
    older = date(2026, 12, 10)
    db.add_all([
        NavHistory(scheme_id=direct.id, date=today, nav=Decimal('100.00')),
        NavHistory(scheme_id=direct.id, date=older, nav=Decimal('98.00')),
        NavHistory(scheme_id=regular.id, date=today, nav=Decimal('95.00')),
        NavHistory(scheme_id=regular.id, date=older, nav=Decimal('93.00')),
        NavHistory(scheme_id=second.id, date=today, nav=Decimal('50.00')),
    ])

    f1 = Folio(household_member_id=me.id, scheme_id=direct.id, folio_number='1111/22',
               folio_key=normalise_folio_key('1111/22'), plan_type=PlanType.DIRECT)
    f2 = Folio(household_member_id=me.id, scheme_id=second.id, folio_number='3333/44',
               folio_key=normalise_folio_key('3333/44'), plan_type=PlanType.DIRECT)
    db.add_all([f1, f2])
    db.flush()

    imp = Import(household_member_id=me.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    db.add(imp)
    db.flush()
    db.add_all([
        Transaction(folio_id=f1.id, import_id=imp.id, date=date(2025, 1, 1), type=TransactionType.PURCHASE,
                    amount=Decimal('10000.00'), units=Decimal('100.000'), nav=Decimal('100.00')),
        Transaction(folio_id=f2.id, import_id=imp.id, date=date(2025, 1, 1), type=TransactionType.PURCHASE,
                    amount=Decimal('2500.00'), units=Decimal('50.000'), nav=Decimal('50.00')),
    ])
    db.commit()
    ctx = SkillContext(db=db, user=user, member_ids=[me.id], member_label='you', today=today, language='en')
    return db, user, me, ctx


def test_causes_add_up_to_the_paisa(portfolio_world):
    _, _, _, ctx = portfolio_world
    # Unifolio total: Alpha 100 * 100 = 10000.00, Beta 50 * 50 = 2500.00 -> 12500.00
    # Other app: Alpha Regular on older date (100 * 93 = 9300.00, minus 2 units = 9114.00) and Beta is missing
    other = [
        Line(
            fund='Alpha Flexi Cap Fund - Regular Plan - Growth',
            value=Decimal('9114.37'),
            units=Decimal('98.000'),
            nav=Decimal('93.00'),
            as_of=date(2026, 12, 10),
            plan_type='regular',
        ),
    ]
    causes = explain_gap(ctx, other)
    expected_gap = Decimal('12500.00') - Decimal('9114.37')
    assert sum((c.amount for c in causes), Decimal('0.00')) == expected_gap
    whys = [c.why for c in causes]
    assert any('not in the other app' in w for w in whys)
    assert any('regular plan' in w for w in whys)
    assert any('prices of' in w for w in whys)
    assert any('units' in w.lower() for w in whys)


def test_unexplained_part_is_shown(portfolio_world):
    _, _, _, ctx = portfolio_world
    other = [
        Line(fund='Alpha Flexi Cap Fund - Direct Plan - Growth', value=Decimal('9950.00'), units=Decimal('100.000')),
        Line(fund='Beta Liquid Fund - Direct Plan - Growth', value=Decimal('2500.00'), units=Decimal('50.000')),
    ]
    causes = explain_gap(ctx, other)
    assert len(causes) == 1
    assert causes[0].amount == Decimal('50.00')
    assert "can't explain" in causes[0].why.lower()


def test_unclear_digit_is_marked_and_blocks_yes(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'Alpha Flexi Cap', 'box': [[10, 10], [150, 10], [150, 30], [10, 30]], 'confidence': 0.96},
        {'text': '₹10,000', 'box': [[200, 10], [280, 10], [280, 30], [200, 30]], 'confidence': 0.62},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    assert job.status == 'needs'
    assert job.needs is not None and job.needs.kind == 'field'
    assert job.fields[0].unsure is True
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)
    fixed = engine.change(db, user, job.id, {'fields': {job.fields[0].key: '10000'}})
    assert fixed.status == 'ready'
    assert fixed.fields[0].unsure is False


def test_pan_and_account_numbers_are_masked_on_arrival(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'PAN ABCDE1234K Account 123456789012', 'box': [10, 10, 200, 20], 'confidence': 0.95},
        {'text': 'Alpha Flexi Cap', 'box': [10, 40, 150, 20], 'confidence': 0.95},
        {'text': '₹10,000', 'box': [200, 40, 80, 20], 'confidence': 0.95},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    dumped = job.model_dump_json()
    assert 'ABCDE1234K' not in dumped
    assert '123456789012' not in dumped
    payload = decrypt_bytes(db.get(MiraJob, UUID(job.id)).preview_encrypted)
    assert b'ABCDE1234K' not in payload
    assert b'123456789012' not in payload


def test_two_columns_that_wrap():
    lines = [
        {'text': 'Alpha Flexi Cap Fund', 'box': [[10, 10], [180, 10], [180, 30], [10, 30]], 'confidence': 0.95},
        {'text': '100.000', 'box': [[200, 10], [260, 10], [260, 30], [200, 30]], 'confidence': 0.95},
        {'text': '₹10,000', 'box': [[280, 10], [350, 10], [350, 30], [280, 30]], 'confidence': 0.95},
        {'text': 'Direct Plan Growth', 'box': [[10, 36], [160, 36], [160, 56], [10, 56]], 'confidence': 0.95},
    ]
    table = rows_to_table(lines)
    assert len(table.rows) == 1
    assert table.rows[0]['fund'] == 'Alpha Flexi Cap Fund Direct Plan Growth'
    assert table.rows[0]['units'] == '100.000'
    assert table.rows[0]['value'] == '10000.00'


def test_hindi_digits():
    lines = [
        {'text': 'Alpha Flexi Cap', 'x': 10, 'y': 10, 'w': 120, 'h': 20, 'sure': True},
        {'text': '₹१,००,०००', 'x': 200, 'y': 10, 'w': 90, 'h': 20, 'sure': True},
    ]
    table = rows_to_table(lines)
    assert len(table.rows) == 1
    assert table.rows[0]['value'] == '100000.00'


def test_nothing_about_the_picture_is_stored(portfolio_world):
    db, user, _, _ = portfolio_world
    rows = [
        {'text': 'Alpha Flexi Cap', 'box': [[10, 10], [150, 10], [150, 30], [10, 30]], 'confidence': 0.95},
        {'text': '100.000', 'box': [[180, 10], [240, 10], [240, 30], [180, 30]], 'confidence': 0.95},
        {'text': '₹10,000', 'box': [[260, 10], [340, 10], [340, 30], [260, 30]], 'confidence': 0.95},
    ]
    job = engine.start(db, user, Source('holdings', rows=rows))
    done = engine.confirm(db, user, job.id)
    assert done.status == 'done'
    assert db.query(Transaction).count() == 2  # unchanged; holdings recipe creates no transactions
    assert db.query(JournalNote).count() == 1
    stored = db.get(MiraJob, UUID(job.id))
    assert stored.source is None
    decrypted = decrypt_bytes(stored.preview_encrypted)
    assert b'confidence' not in decrypted
    assert b'box' not in decrypted
