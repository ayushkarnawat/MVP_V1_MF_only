from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.db.session import get_db
from app.models.admin import AdminAuditLog, AdminUser, JobExecution
from app.models.admin_reminders import AdminReminder
from app.models.reg_items import RegItem
from app.services.admin import run_now, session
from app.services.settings import clear_settings_cache


@pytest.fixture
def api(db_session, monkeypatch):
    from app.api.admin.radar import router
    from app.api.admin.me import router as me_router
    monkeypatch.setattr(settings, 'admin_ip_allowlist', '')
    monkeypatch.setattr(settings, 'worker_container_url', 'http://worker.example.test:8008')
    monkeypatch.setattr(settings, 'admin_worker_token', 'invented-test-token')
    monkeypatch.setattr(run_now, 'dispatch', lambda *args: None)
    clear_settings_cache()
    actor = AdminUser(name='Invented Owner', email='owner@example.test', role='owner', status='active')
    row = RegItem(source='sebi_circulars', address='https://www.sebi.gov.in/test', title='Fund categories', words=['fund'])
    db_session.add_all([actor, row])
    now = datetime.now(timezone.utc)
    pending, _ = session.start_pending(db_session, actor, ip=None, user_agent=None, now=now)
    token = session.promote(db_session, pending, 'active', now=now)
    db_session.commit()
    app = FastAPI()
    app.include_router(router)
    app.include_router(me_router)
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client, db_session, actor, row
    clear_settings_cache()


@pytest.mark.parametrize('role,read,write', [('owner', 200, 200), ('ops', 200, 403), ('support', 200, 403), ('reviewer', 403, 403)])
def test_permissions_of_each_route(api, role, read, write):
    client, db, actor, row = api
    actor.role = role
    db.commit()
    assert client.get('/admin/api/radar').status_code == read
    assert client.get(f'/admin/api/radar/{row.id}').status_code == read
    assert client.post(f'/admin/api/radar/{row.id}/decision', json={'status': 'noted', 'note': 'Reviewed', 'deadline': None}).status_code == write
    # Check now is triage-only, and queue itself also checks jobs.run.
    assert client.post('/admin/api/radar/check-now').status_code == (202 if role == 'owner' else 403)
    assert client.get('/admin/api/me').json()['counts'] == ({'radar': 0 if role == 'owner' else 1} if read == 200 else {})


NO_NOTE = {'status': 'noted'}
LONG_NOTE = {'status': 'noted', 'note': 'x'*2001}
ACTION_WITHOUT_DEADLINE = {'status': 'action', 'note': 'Review'}
PAST_DEADLINE = {'status': 'action', 'note': 'Review', 'deadline': '2000-01-01'}
DEADLINE_ON_NOTED = {'status': 'noted', 'note': 'Review', 'deadline': '2099-01-01'}


@pytest.mark.parametrize('body', [NO_NOTE, LONG_NOTE, ACTION_WITHOUT_DEADLINE, PAST_DEADLINE, DEADLINE_ON_NOTED])
def test_bad_decision_is_422(api, body):
    client, db, _, row = api
    assert client.post(f'/admin/api/radar/{row.id}/decision', json=body).status_code == 422
    assert db.get(RegItem, row.id).status == 'new'
    assert list(db.scalars(select(AdminReminder))) == []


def test_action_sets_deadline_reminders_and_audit(api):
    client, db, actor, row = api
    response = client.post(f'/admin/api/radar/{row.id}/decision', json={
        'status': 'action', 'deadline': (date.today()+timedelta(days=45)).isoformat(), 'note': 'Review the rule'})
    assert response.status_code == 200
    result = response.json()
    assert result['status'] == 'action' and result['decided_by'] == 'Invented Owner'
    assert len(list(db.scalars(select(AdminReminder)))) == 3
    assert db.scalar(select(AdminAuditLog)).action == 'radar.decision'


def test_check_now_twice_is_409(api):
    client, db, _, _ = api
    response = client.post('/admin/api/radar/check-now')
    assert response.status_code == 202
    assert db.get(JobExecution, response.json()['execution_id']).job == 'reg-watch-poll'
    assert client.post('/admin/api/radar/check-now').status_code == 409


@pytest.mark.parametrize('error,code,detail', [(run_now.RunDenied, 403, 'permission_denied'),
                                            (run_now.DispatchError, 503, 'worker_unavailable'),
                                            (ValueError, 422, 'invalid_job_request')])
def test_check_now_maps_queue_errors(api, monkeypatch, error, code, detail):
    client, _, _, _ = api

    def fail(*args, **kwargs):
        raise error()

    monkeypatch.setattr(run_now, 'queue', fail)
    response = client.post('/admin/api/radar/check-now')
    assert (response.status_code, response.json()['detail']) == (code, detail)


def test_missing_item_and_invalid_queries(api):
    client, _, _, row = api
    assert client.get('/admin/api/radar/999999').status_code == 404
    assert client.post('/admin/api/radar/999999/decision', json={'status': 'noted', 'note': 'Reviewed'}).status_code == 404
    assert client.get('/admin/api/radar?tab=unknown').status_code == 422
    assert client.get('/admin/api/radar?page=0').status_code == 422
    assert client.get(f'/admin/api/radar/{row.id}').status_code == 200


def test_unauthenticated_routes_are_401(api):
    client, _, _, row = api
    client.cookies.clear()
    assert client.get('/admin/api/radar').status_code == 401
    assert client.get(f'/admin/api/radar/{row.id}').status_code == 401
    assert client.post(f'/admin/api/radar/{row.id}/decision', json={'status': 'noted', 'note': 'Reviewed'}).status_code == 401
    assert client.post('/admin/api/radar/check-now').status_code == 401
