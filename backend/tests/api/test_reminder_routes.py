import asyncio
import uuid

import httpx
import pytest
from fastapi import FastAPI

from app.api.reminders import router
from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from tests.services.test_freshness_reminders import family, NOW


def request(app, method, path, body=None):
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            return await client.request(method, path, json=body)
    return asyncio.run(run())


@pytest.fixture
def runtime(db_session, family):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_now_ist] = lambda: NOW
    user = db_session.get(User, family[0].user_id)
    user.email = 'rahul@example.com'
    db_session.flush()
    app.dependency_overrides[get_data_user] = lambda: user
    return app


def test_settings_masks_email(runtime, family):
    result = request(runtime, 'GET', '/reminders/settings')
    assert result.status_code == 200
    body = result.json()
    assert body['head_name'] == 'Rahul Sharma'
    assert body['email_masked'] == 'r••••@example.com' and body['email_verified'] is False
    assert 'rahul@example.com' not in result.text
    assert len(body['members']) == 2


def test_switch_sets_and_clears_column(runtime, db_session, family):
    member = family[1]
    for on in (False, True):
        response = request(runtime, 'PUT', f'/reminders/members/{member.id}', {'on': on})
        assert response.status_code == 204
        db_session.refresh(member)
        assert (member.reminders_off_at is None) is on


def test_other_accounts_member_is_404(runtime, db_session):
    from tests.services.import_.source_layer.builders import make_member
    stranger = make_member(db_session)
    for member_id in (stranger.id, uuid.uuid4()):
        assert request(runtime, 'PUT', f'/reminders/members/{member_id}', {'on': False}).status_code == 404
    assert stranger.reminders_off_at is None


def test_settings_handler_masks_and_checks_verified_identity(db_session, family):
    from app.api.reminders import get_settings
    from app.models.auth import AuthIdentity

    user = db_session.get(User, family[0].user_id)
    user.email = 'rahul@example.com'
    db_session.flush()
    result = get_settings(user=user, db=db_session, now=NOW)
    assert result.head_name == 'Rahul Sharma'
    assert result.email_masked == 'r••••@example.com' and not result.email_verified
    assert {row.name: (row.last_source, row.on) for row in result.members} == {
        'Rahul Sharma': ('mfcentral', True), 'Priya Sharma': ('cas', True)}
    db_session.add(AuthIdentity(user_id=user.id, provider='email_otp', provider_subject=user.email,
        email=user.email, identifier_verified_at=NOW, created_at=NOW, last_used_at=NOW))
    db_session.flush()
    assert get_settings(user=user, db=db_session, now=NOW).email_verified


def test_switch_handler_persists_and_rejects_other_accounts(db_session, family):
    from app.api.reminders import ReminderSwitch, switch_member
    from fastapi import HTTPException
    from tests.services.import_.source_layer.builders import make_member

    user = db_session.get(User, family[0].user_id)
    member = family[1]
    for on in (False, True):
        response = switch_member(member.id, ReminderSwitch(on=on), user=user, db=db_session, now=NOW)
        assert response.status_code == 204
        db_session.refresh(member)
        assert (member.reminders_off_at is None) is on
    stranger = make_member(db_session)
    with pytest.raises(HTTPException) as error:
        switch_member(stranger.id, ReminderSwitch(on=False), user=user, db=db_session, now=NOW)
    assert error.value.status_code == 404 and stranger.reminders_off_at is None
