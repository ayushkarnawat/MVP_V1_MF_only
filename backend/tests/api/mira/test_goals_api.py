from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.mira import MiraGoalProfile
from app.models.user import User


@pytest.fixture
def client_with_user(db_session):
    user = User(
        phone_number='+919000000071',
        primary_goals=['retirement', 'buy_home'],
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        yield user, TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_get_goals_does_not_insert_and_empty_put_stays_empty(client_with_user, db_session):
    user, client = client_with_user
    res = client.get('/mira/goals')
    assert res.status_code == 200
    assert [g['id'] for g in res.json()] == ['new-retirement', 'new-home']
    assert db_session.scalars(select(MiraGoalProfile).where(MiraGoalProfile.user_id == user.id)).all() == []

    put_res = client.put('/mira/goals', json=[])
    assert put_res.status_code == 200
    assert put_res.json() == []
    assert client.get('/mira/goals').json() == []


def test_put_goals_rejects_bad_amounts_and_dates_with_422(client_with_user):
    _, client = client_with_user
    bad_amount = client.put('/mira/goals', json=[{
        'id': 'new-car', 'kind': 'car', 'name': 'Car',
        'amount_today': '-100', 'target_date': '2030-12-31', 'movable': True, 'on': True,
    }])
    assert bad_amount.status_code == 422
    assert bad_amount.json()['code'] == 'failed'

    bad_date = client.put('/mira/goals', json=[{
        'id': 'new-car', 'kind': 'car', 'name': 'Car',
        'amount_today': '500000', 'target_date': 'not-a-date', 'movable': True, 'on': True,
    }])
    assert bad_date.status_code == 422
    assert bad_date.json()['code'] == 'failed'


def test_post_read_goal_returns_draft(client_with_user):
    _, client = client_with_user
    res = client.post('/mira/goals/read', json={'text': 'A car for 800000 in 2029'})
    assert res.status_code == 200
    body = res.json()
    assert body['kind'] == 'car'
    assert body['amount_today'] == '800000'
    assert body['target_date'] == '2029-12-31'


def test_repeated_new_goal_put_keeps_one_goal_and_id(client_with_user, db_session):
    user, client = client_with_user
    body = [dict(id='new-car', kind='car', name='Invented Car', amount_today='100000',
                 target_date='2028-01-01', movable=True, on=True)]
    first = client.put('/mira/goals', json=body)
    second = client.put('/mira/goals', json=body)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    rows = list(db_session.scalars(select(MiraGoalProfile).where(
        MiraGoalProfile.user_id == user.id, MiraGoalProfile.goal == 'car')))
    assert len(rows) == 1
