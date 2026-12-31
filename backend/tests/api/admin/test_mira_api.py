"""API tests for /admin/api/mira routes."""
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings
from app.db.session import get_db
from app.models.admin import AdminUser
from app.models.user import User
from app.services.admin import session
from app.services.settings import clear_settings_cache


@pytest.fixture
def mira_admin_api(db_session, monkeypatch):
    from app.api.admin.mira import router

    monkeypatch.setattr(settings, 'admin_ip_allowlist', '')
    monkeypatch.setattr(settings, 'environment', 'staging')
    clear_settings_cache()
    actor = AdminUser(name='Mira Owner', email='owner@example.test', role='owner', status='active')
    user = User(phone_number='+919000000088', created_at=datetime.now(timezone.utc))
    db_session.add_all([actor, user])
    now = datetime.now(timezone.utc)
    pending, _ = session.start_pending(db_session, actor, ip=None, user_agent=None, now=now)
    token = session.promote(db_session, pending, 'active', now=now)
    db_session.commit()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client, db_session, actor, user
    clear_settings_cache()


@pytest.mark.parametrize('role,read,write', [('owner', 200, 200), ('ops', 200, 403), ('support', 200, 403), ('reviewer', 403, 403)])
def test_permissions_of_each_route(mira_admin_api, role, read, write):
    client, db, actor, user = mira_admin_api
    actor.role = role
    db.commit()
    assert client.get('/admin/api/mira').status_code == read
    assert client.get('/admin/api/mira/suggestions').status_code == read
    assert client.put('/admin/api/mira/switch', json={'key': 'mira', 'on': True}).status_code == write
    assert client.put('/admin/api/mira/limits', json={'questions_a_day': 50, 'characters': 450}).status_code == write
    assert client.put('/admin/api/mira/testers', json={'account_ids': [str(user.id)]}).status_code == write


def test_only_owner_role_can_name_testers(mira_admin_api):
    client, db, actor, user = mira_admin_api
    actor.role = 'ops'
    db.commit()
    assert client.put('/admin/api/mira/testers', json={'account_ids': [str(user.id)]}).status_code == 403

    actor.role = 'owner'
    db.commit()
    res = client.put('/admin/api/mira/testers', json={'account_ids': [str(user.id)]})
    assert res.status_code == 200
    assert any(t['id'] == str(user.id) and t['on'] is True for t in res.json()['testers'])


def test_overview_search_by_phone_last_digits(mira_admin_api):
    client, db, _, _ = mira_admin_api
    older = User(phone_number='+919988774321', created_at=datetime(2020, 1, 1, tzinfo=timezone.utc))
    db.add(older)
    db.commit()

    res = client.get('/admin/api/mira?q=4321')
    assert res.status_code == 200
    assert any(t['id'] == str(older.id) and t['label'] == 'User ••21' for t in res.json()['testers'])
