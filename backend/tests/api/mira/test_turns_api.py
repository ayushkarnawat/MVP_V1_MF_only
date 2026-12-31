from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user
from app.api.mira.status import consented_user
from app.services.mira.schemas import Turn


@pytest.fixture
def route(db_session, monkeypatch):
    import app.api.mira.turns as mod
    user = User(phone_number='+919000000078', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.commit()
    user_id = user.id
    async def answer(owner, body, on_step):
        assert owner == user_id
        on_step('Reading your SIPs')
        return Turn(id=str(uuid4()), thread_id=str(uuid4()), language=body.language, question=body.text,
                    route='pattern', chips=[], blocks=[], highlight=None, test_version=False)
    monkeypatch.setattr(mod, 'answer', answer)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    app.dependency_overrides[consented_user] = lambda: user
    yield TestClient(app), mod, user_id
    app.dependency_overrides.clear()


BODY = {'text': 'Show my SIPs', 'page': {'route': '/home', 'member_id': None}, 'source': 'typed', 'language': 'en'}


def test_steps_then_turn(route):
    client, _, _ = route
    response = client.post('/mira/turns', json=BODY, headers={'Accept': 'text/event-stream'})
    assert response.status_code == 200
    assert response.headers['content-type'].startswith('text/event-stream')
    assert 'event: step\ndata: {"text": "Reading your SIPs"}' in response.text
    assert response.text.index('event: step') < response.text.index('event: turn')


def test_plain_json_without_event_stream(route):
    client, _, _ = route
    response = client.post('/mira/turns', json=BODY)
    assert response.status_code == 200 and response.json()['question'] == BODY['text']


def test_failed_event_has_fixed_shape(route, monkeypatch):
    from app.services.mira.errors import MiraError
    client, mod, _ = route
    async def refuse(*args):
        raise MiraError('busy')
    monkeypatch.setattr(mod, 'answer', refuse)
    response = client.post('/mira/turns', json=BODY, headers={'Accept': 'text/event-stream'})
    assert 'event: failed' in response.text and '"code": "busy"' in response.text


def test_feedback_only_own_turn(route, db_session):
    from app.models.mira import MiraThread, MiraTurn
    client, _, user_id = route
    thread = MiraThread(user_id=user_id)
    db_session.add(thread)
    db_session.flush()
    turn = MiraTurn(user_id=user_id, thread_id=thread.id, question_encrypted='', language='en', route_step='pattern')
    db_session.add(turn)
    db_session.commit()
    assert client.post(f'/mira/turns/{turn.id}/feedback', json={'helpful': True}).status_code == 204
    assert client.post(f'/mira/turns/{uuid4()}/feedback', json={'helpful': False}).status_code == 404


def test_disabled_stream_is_refused_before_headers(route):
    client, _, _ = route
    app.dependency_overrides.pop(consented_user)
    response = client.post('/mira/turns', json=BODY, headers={'Accept': 'text/event-stream'})
    assert response.status_code == 404 and response.json()['code'] == 'not_enabled'


def test_stream_sends_ten_second_comment(route, monkeypatch):
    import asyncio
    _, mod, owner = route
    original = asyncio.wait_for
    first = True
    async def timeout_once(awaitable, timeout):
        nonlocal first
        assert timeout == 10
        if first:
            first = False
            awaitable.close()
            raise TimeoutError()
        return await original(awaitable, timeout)
    monkeypatch.setattr(mod.asyncio, 'wait_for', timeout_once)
    async def read():
        from app.services.mira.schemas import TurnIn
        stream = mod.events(owner, TurnIn.model_validate(BODY))
        assert await anext(stream) == ': keepalive\n\n'
        await stream.aclose()
    asyncio.run(read())
