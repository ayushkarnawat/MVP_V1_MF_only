"""API checks for Claude to run; service tests run in the Codex lane."""
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.mira import router
from app.api.mira.status import consented_user, enabled_user
from app.db.session import get_db
from app.models.user import User


@pytest.fixture
def api(db_session, monkeypatch):
    import socket
    original=socket.socket.connect
    def local_only(sock,address):
        if isinstance(address,tuple) and address[0] in {'127.0.0.1','::1'}:
            return original(sock,address)
        pytest.fail('Network forbidden')
    monkeypatch.setattr(socket.socket, 'connect', local_only)
    db = db_session
    user = User(phone_number='+919000000061', created_at=datetime.now(timezone.utc))
    db.add(user); db.flush()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[enabled_user] = lambda: user
    app.dependency_overrides[consented_user] = lambda: user
    monkeypatch.setattr('app.services.mira.briefing.load_status', lambda *a: NS(enabled=True, consent={'mira': None}, popup=True, language='en'))
    with TestClient(app) as client:
        yield client


def test_without_consent_briefing_is_204(api):
    assert api.get('/mira/briefing').status_code == 204


def test_reaction_other_household_or_missing_is_404(api):
    response = api.post('/mira/reactions', json=dict(target='briefing', id=str(uuid4()), value='useful'))
    assert response.status_code == 404


def test_unknown_reaction_is_422(api):
    assert api.post('/mira/reactions', json=dict(target='briefing', id=str(uuid4()), value='invented')).status_code == 422


@pytest.mark.parametrize('value',['change','forget','no'])
def test_memory_screen_actions_are_204(api,db_session,value):
    from app.models.mira import MiraMemory
    from sqlalchemy import select
    user=db_session.scalar(select(User))
    row=MiraMemory(user_id=user.id,kind='style',text_encrypted='invented')
    db_session.add(row);db_session.flush()
    assert api.post('/mira/reactions',json=dict(target='memory',id=str(row.id),value=value)).status_code==204
    assert (db_session.get(MiraMemory,row.id) is not None)==(value=='change')


@pytest.mark.parametrize('target,value',[('memory','right'),('memory','yes'),('suggestion','makes_sense'),
    ('suggestion','does_not'),('briefing','not_useful'),('turn','both_right')])
def test_screen_reactions_are_validated_before_missing_target(api,target,value):
    assert api.post('/mira/reactions',json=dict(target=target,id=str(uuid4()),value=value)).status_code==404
