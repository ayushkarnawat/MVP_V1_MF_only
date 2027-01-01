"""The server side of the settings page while Mira is switched off, and a repeated tap on a reaction."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import get_db
from app.main import app
from app.models.mira import MiraBriefing, MiraMemory, MiraSuggestion, MiraThread
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.import_.crypto import encrypt_bytes

NOW = datetime.now(timezone.utc)


@pytest.fixture
def off(db_session):
    user = User(phone_number='+919000000771', created_at=NOW)
    other = User(phone_number='+919000000772', created_at=NOW)
    db_session.add_all([user, other])
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    try:
        yield db_session, user, other, TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_kept_answers_while_mira_is_off_and_counts_only_own_data(off):
    db, user, other, client = off
    db.add(MiraMemory(user_id=other.id, kind='style', text_encrypted=encrypt_bytes(b'invented'), confirmed_at=NOW))
    db.flush()
    assert client.get('/mira/status').status_code == 404
    assert client.get('/mira/kept').json() == {'consent': False, 'data': False}
    db.add(MiraMemory(user_id=user.id, kind='style', text_encrypted=encrypt_bytes(b'invented'), confirmed_at=NOW))
    db.flush()
    assert client.get('/mira/kept').json()['data'] is True


def test_delete_everything_works_while_mira_is_off(off):
    db, user, other, client = off
    for owner in (user, other):
        db.add(MiraMemory(user_id=owner.id, kind='style', text_encrypted=encrypt_bytes(b'invented'), confirmed_at=NOW))
        db.add(MiraThread(user_id=owner.id, saved=True, last_turn_at=NOW, expires_at=NOW + timedelta(days=30)))
    db.flush()
    assert client.delete('/mira/threads').status_code == 204
    for memory in client.get('/mira/memories').json():
        assert client.delete(f"/mira/memories/{memory['id']}").status_code == 204
    assert client.get('/mira/kept').json() == {'consent': False, 'data': False}
    assert [m.user_id for m in db.scalars(select(MiraMemory))] == [other.id]
    assert [t.user_id for t in db.scalars(select(MiraThread))] == [other.id]


def test_the_same_tap_twice_is_undone_once(off):
    from app.api.mira.reactions import ReactionIn, react
    db, user, _, _ = off
    row = MiraBriefing(user_id=user.id, since=NOW - timedelta(days=1), until=NOW, facts_json={})
    db.add(row)
    db.flush()
    for n, value in enumerate(('useful', 'useful', 'undo')):
        react(db, user, ReactionIn(target='briefing', id=row.id, value=value), NOW + timedelta(seconds=n + 1))
    assert row.reaction is None
