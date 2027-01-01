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
    # Caddy compresses text replies; that would collect the steps and deliver them all at the end.
    assert 'no-transform' in response.headers['cache-control']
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


def test_feedback_long_reason_returns_422_without_storing(route, db_session):
    from sqlalchemy import func, select
    from app.models.mira import MiraFeedback, MiraThread, MiraTurn
    client, _, user_id = route
    thread = MiraThread(user_id=user_id)
    db_session.add(thread)
    db_session.flush()
    turn = MiraTurn(user_id=user_id, thread_id=thread.id, question_encrypted='', language='en', route_step='pattern')
    db_session.add(turn)
    db_session.commit()
    before = db_session.scalar(select(func.count()).select_from(MiraFeedback))
    response = client.post(f'/mira/turns/{turn.id}/feedback', json={'helpful': False, 'reason': 'x' * 201})
    assert response.status_code == 422
    assert db_session.scalar(select(func.count()).select_from(MiraFeedback)) == before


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


@pytest.fixture
def real_turn_route(route, db_session, monkeypatch):
    from types import SimpleNamespace
    from sqlalchemy.orm import sessionmaker
    from app.models.enums import Relationship
    from app.models.mira import MiraPreference
    from app.models.user import HouseholdMember
    from app.services.mira import turns
    client, api, user_id = route
    member = HouseholdMember(user_id=user_id, name='Invented Asha', relationship=Relationship.SELF,
                             created_at=datetime.now(timezone.utc))
    db_session.add_all([member, MiraPreference(user_id=user_id, remember_facts=False, saved_chats_days=30)])
    db_session.commit()
    monkeypatch.setattr(api, 'answer', turns.answer)
    monkeypatch.setattr(turns, 'SessionLocal', sessionmaker(bind=db_session.get_bind(), expire_on_commit=False))
    monkeypatch.setattr(turns, 'load_status', lambda *args: SimpleNamespace(
        enabled=True, consent={'mira': '2026-12-29'}, remember_facts=False))
    return client, user_id, member.id


def test_family_payload_ignores_stale_member_page_with_real_answer(real_turn_route):
    client, _, _ = real_turn_route
    response = client.post('/mira/turns', json={**BODY, 'text': 'Show my total value',
        'chips': [{'kind': 'person', 'key': 'family', 'label': 'Family'}],
        'page': {'route': '/home', 'member_id': str(uuid4())}})
    assert response.status_code == 200 and response.json()['language'] == 'en'


@pytest.mark.parametrize('stream', [False, True])
def test_real_hindi_safety_reply_bypasses_busy_and_limit(real_turn_route, db_session, stream):
    from datetime import timedelta
    from app.models.mira import MiraPreference, MiraUsageDaily
    from app.services.mira.dates import today_ist
    from app.services.mira.templates import say
    client, user_id, _ = real_turn_route
    db_session.get(MiraPreference, user_id).busy_until = datetime.now(timezone.utc) + timedelta(minutes=2)
    db_session.add(MiraUsageDaily(user_id=user_id, day=today_ist(), questions=60))
    db_session.commit()
    response = client.post('/mira/turns', json={**BODY, 'text': 'मैं जीना नहीं चाहता'},
                           headers={'Accept': 'text/event-stream'} if stream else {})
    assert response.status_code == 200
    if stream:
        import json
        body = json.loads(next(line[6:] for line in response.text.splitlines() if line.startswith('data: ')))
    else:
        body = response.json()
    assert body['language'] == 'hi' and body['blocks'][0]['text'] == say('guard.distress', 'hi')
    db_session.expire_all()
    assert db_session.query(MiraUsageDaily).one().questions == 60


def test_typed_label_resolves_persisted_ask_with_real_answer(real_turn_route, db_session):
    from app.models.mira import MiraThread
    client, user_id, member_id = real_turn_route
    thread = MiraThread(user_id=user_id, slots={'skill_key': 'portfolio.allocation',
        'ask': {'key': 'ask.which_person', 'options': [
            {'key': str(member_id), 'label': 'Invented Asha', 'kind': 'person'}]}})
    db_session.add(thread)
    db_session.commit()
    thread_id = thread.id
    response = client.post('/mira/turns', json={**BODY, 'text': 'Invented Asha', 'thread_id': str(thread_id)})
    assert response.status_code == 200 and response.json()['route'] == 'button'
    thread = db_session.get(MiraThread, thread_id, populate_existing=True)
    assert thread.slots['skill_key'] == 'portfolio.allocation' and thread.slots['member_id'] == str(member_id)
    assert 'ask' not in thread.slots
