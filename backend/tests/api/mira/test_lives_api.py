from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User


def _seed_user_with_history(db_session, *, months_count: int) -> User:
    user = User(
        phone_number=f'+919000000{months_count:03d}',
        primary_goals=['buy_home'],
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(
        user_id=user.id,
        name='Self',
        relationship=Relationship.SELF,
        created_at=datetime.now(timezone.utc),
    )
    scheme = Scheme(name='Steady Equity Fund', amc_name='AMC', sebi_category='Flexi Cap')
    db_session.add_all([member, scheme])
    db_session.flush()

    imp = Import(
        household_member_id=member.id,
        status=ImportStatus.IMPORT_SUCCESSFUL,
        uploaded_at=datetime.now(timezone.utc),
    )
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='F-1')
    db_session.add_all([imp, folio])
    db_session.flush()

    db_session.add(Transaction(
        folio_id=folio.id,
        import_id=imp.id,
        type=TransactionType.PURCHASE,
        date=date(2020, 1, 1),
        amount=Decimal('500000'),
        units=Decimal('5000'),
        nav=Decimal('100'),
    ))

    # Build `months_count` monthly returns (months_count + 1 NAVs before 2026-12-01).
    start_year, start_month = 2022, 1
    for i in range(months_count + 1):
        total = (start_year * 12 + start_month - 1) + i
        yr, mo = total // 12, (total % 12) + 1
        db_session.add(NavHistory(
            scheme_id=scheme.id,
            date=date(yr, mo, 28),
            nav=Decimal('100') + Decimal(i),
        ))
    db_session.flush()
    return user


@pytest.fixture
def lives_client(db_session):
    user = _seed_user_with_history(db_session, months_count=40)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        yield user, TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_lives_and_one_accept_unsaved_new_kind_ids(lives_client):
    _, client = lives_client
    payload = {
        'mode': 'save',
        'goal_ids': ['new-home'],
        'pot': '500000',
        'monthly': '15000',
        'amount': '1500000',
        'years': 4,
        'member_id': None,
    }
    res = client.post('/mira/lives', json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body['total'] == 1000
    assert body['missing'] is None
    assert 'House' in body['sentence']

    one = client.post('/mira/lives/one', json={**payload, 'life': 0})
    assert one.status_code == 200
    assert one.json()['life'] == 0


def test_lives_rejects_bad_inputs_with_422(lives_client):
    _, client = lives_client
    for bad in [
        {'mode': 'save', 'goal_ids': ['new-home'], 'pot': 'abc', 'monthly': '0', 'amount': '500000', 'years': 3, 'member_id': None},
        {'mode': 'save', 'goal_ids': ['new-home'], 'pot': '0', 'monthly': '-10', 'amount': '500000', 'years': 3, 'member_id': None},
        {'mode': 'save', 'goal_ids': ['new-home'], 'pot': '0', 'monthly': '0', 'amount': '500000', 'years': 60, 'member_id': None},
    ]:
        res = client.post('/mira/lives', json=bad)
        assert res.status_code == 422
        assert res.json()['code'] == 'failed'


def test_lives_one_returns_404_when_history_under_36_months(db_session):
    user = _seed_user_with_history(db_session, months_count=20)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        client = TestClient(app)
        res = client.post('/mira/lives/one', json={
            'mode': 'save',
            'goal_ids': ['new-home'],
            'pot': '500000',
            'monthly': '15000',
            'amount': '1500000',
            'years': 4,
            'member_id': None,
            'life': 0,
        })
        assert res.status_code == 404
        assert res.json()['code'] == 'not_found'
    finally:
        app.dependency_overrides.clear()
