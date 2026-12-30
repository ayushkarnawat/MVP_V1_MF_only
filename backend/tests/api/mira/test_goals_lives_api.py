from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.user import User


@pytest.fixture
def client_with_user(db_session):
    user = User(phone_number='+919000000071', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    yield user, TestClient(app)
    app.dependency_overrides.clear()


def test_goals_and_lives_routes_roundtrip(client_with_user):
    _, client = client_with_user

    read_res = client.post('/mira/goals/read', json={'text': 'Take my parents to Europe in 2029, around 8 lakh'})
    assert read_res.status_code == 200
    draft = read_res.json()
    assert draft['name'] == 'Take my parents to Europe'
    assert draft['amount_today'] == '800000'

    put_res = client.put('/mira/goals', json=[{
        'id': 'new-1',
        'kind': draft['kind'],
        'name': draft['name'],
        'amount_today': draft['amount_today'],
        'target_date': draft['target_date'],
        'movable': True,
        'on': True,
    }])
    assert put_res.status_code == 200
    saved = put_res.json()
    assert len(saved) == 1
    assert not saved[0]['id'].startswith('new-')

    get_res = client.get('/mira/goals')
    assert get_res.status_code == 200
    assert len(get_res.json()) == 1

    setup_res = client.get('/mira/lives/setup')
    assert setup_res.status_code == 200
    setup = setup_res.json()
    assert len(setup['goals']) == 1
    assert setup['all'] is None
    assert setup['missing'] is not None
