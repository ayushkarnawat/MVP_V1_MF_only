from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.api.mira.status import consented_user, signed_in_user
from app.db.session import get_db
from app.main import app
from app.models.mira import MiraTurn
from app.models.user import User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.dates import IST
from app.services.mira.status import set_preferences
from app.services.mira.threads import create_thread
from app.services.reminders_personal import create as create_reminder


@pytest.fixture
def client_user(db_session):
    user = User(phone_number='+919000000130', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[signed_in_user] = lambda: user
    app.dependency_overrides[consented_user] = lambda: user
    yield user, TestClient(app)
    app.dependency_overrides.clear()


def test_threads_routes(client_user, db_session):
    user, client = client_user
    set_preferences(db_session, user, saved_chats_days=30)
    thread = create_thread(db_session, user)
    db_session.add(MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted=encrypt_bytes(b'What is my total value?'),
        language='en',
        route_step='pattern',
    ))
    db_session.flush()

    listed = client.get('/mira/threads')
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]['title'] == 'What is my total value?'

    assert client.delete(f'/mira/threads/{thread.id}').status_code == 204
    assert client.get('/mira/threads').json() == []
    assert client.delete('/mira/threads').status_code == 204


def test_memories_routes(client_user):
    _, client = client_user
    created = client.post('/mira/memories', json={'kind': 'alias', 'text': 'Papa is Suresh'})
    assert created.status_code == 200
    body = created.json()
    assert body['kind'] == 'alias'
    assert body['text'] == 'Papa is Suresh'

    patched = client.patch(f"/mira/memories/{body['id']}", json={'text': 'Papa is Suresh Ji'})
    assert patched.status_code == 200
    assert patched.json()['text'] == 'Papa is Suresh Ji'

    assert len(client.get('/mira/memories').json()) == 1
    assert client.delete(f"/mira/memories/{body['id']}").status_code == 204
    assert client.get('/mira/memories').json() == []


def test_watches_and_reminders_routes(client_user, db_session):
    user, client = client_user
    create_reminder(
        db_session,
        user_id=user.id,
        member_id=None,
        title='Review SIP',
        next_on=date(2027, 1, 15),
        repeat='monthly',
        now=datetime(2026, 12, 30, 10, 0, tzinfo=IST),
    )
    created = client.post(
        '/mira/watches',
        json={
            'kind': 'family_value',
            'inputs': {},
            'value': '1,00,000',
            'op': 'gt',
        },
    )
    assert created.status_code == 200
    watch_id = created.json()['id']
    assert watch_id.startswith('w-')
    assert '₹1,00,000' in created.json()['condition']

    listed = client.get('/mira/watches')
    assert listed.status_code == 200
    ids = [item['id'] for item in listed.json()]
    assert any(i.startswith('w-') for i in ids)
    assert any(i.startswith('r-') for i in ids)

    toggled = client.patch(f'/mira/watches/{watch_id}', json={'active': False})
    assert toggled.status_code == 200
    assert toggled.json()['active'] is False

    assert client.delete(f'/mira/watches/{watch_id}').status_code == 204


def test_watches_list_and_delete_work_without_consent(db_session):
    from app.services.auth.session import get_data_user
    from app.services.mira.watches import create as create_watch

    user = User(phone_number='+919000000131', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    watch = create_watch(
        db_session,
        user_id=user.id,
        member_id=None,
        kind='family_value',
        inputs={},
        value='100000',
        op='gt',
        now=datetime(2026, 12, 30, 10, 0, tzinfo=IST),
    )
    watch_id = f'w-{watch.id}'

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    try:
        client = TestClient(app)
        assert client.get('/mira/watches').status_code == 200
        assert len(client.get('/mira/watches').json()) == 1
        assert client.post('/mira/watches', json={'kind': 'family_value', 'inputs': {}, 'value': '100000'}).status_code == 404
        assert client.patch(f'/mira/watches/{watch_id}', json={'active': False}).status_code == 404
        assert client.delete(f'/mira/watches/{watch_id}').status_code == 204
        assert client.get('/mira/watches').json() == []
    finally:
        app.dependency_overrides.clear()
