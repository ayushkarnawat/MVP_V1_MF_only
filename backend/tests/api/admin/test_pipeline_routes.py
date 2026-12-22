import asyncio
import json
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings
from app.db.session import get_db
from app.models.admin import AdminUser
from app.schemas.pipelines import CollectorDevice, DueList, Intake, UploadResult
from app.services.admin.session import ADMIN_COOKIE, promote, start_pending
from app.services.intake.devices import create_device

BASE = '/admin/api/pipelines'
COLLECTOR = '/admin/api/collector'
DATA = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
BODY = {'kind': 'holdings', 'amc_name': 'HDFC Mutual Fund', 'period': '2026-11-30', 'source': 'admin_drop'}
ADDRESSES = [('GET', '/due'), ('POST', '/intakes'), ('GET', '/intakes'),
             ('GET', '/intakes/1'), ('POST', '/intakes/1/files'),
             ('DELETE', '/intakes/1/files/' + 'a' * 64), ('POST', '/intakes/1/cancel'),
             ('POST', '/intakes/1/check'), ('POST', '/intakes/1/save'), ('POST', '/intakes/1/remove'),
             ('GET', '/collectors'), ('POST', '/collectors'), ('DELETE', '/collectors/00000000-0000-0000-0000-000000000000')]


@pytest.fixture
def api(db_session, tmp_path, monkeypatch):
    from app.api.admin import pipelines, collector
    from app.services.intake import intakes
    monkeypatch.setattr(settings, 'admin_ip_allowlist', '')
    monkeypatch.setattr(settings, 'intake_file_dir', str(tmp_path))
    monkeypatch.delenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', raising=False)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 22, 12, tzinfo=timezone.utc).astimezone(tz)
    monkeypatch.setattr(intakes, 'datetime', Clock)
    app = FastAPI()
    app.include_router(pipelines.router)
    app.include_router(collector.router)
    def database():
        yield db_session
    app.dependency_overrides[get_db] = database
    admin = AdminUser(email='invented.routes@example.test', name='Invented Operator', role='owner', status='active')
    db_session.add(admin)
    db_session.commit()
    device, key = create_device(db_session, admin, 'Invented computer')
    now = datetime.now(timezone.utc)
    row, _ = start_pending(db_session, admin, ip='192.0.2.7', user_agent='Test', now=now)
    cookie = promote(db_session, row, 'active', now=now)
    db_session.commit()
    with TestClient(app) as client:
        client.cookies.set(ADMIN_COOKIE, cookie)
        yield SimpleNamespace(client=client, app=app, db=db_session, admin=admin, device=device, key=key)


def test_start_two_files_poll_remove_cancel_and_history(api):
    client = api.client
    response = client.post(BASE + '/intakes', json=BODY)
    assert response.status_code == 201
    intake = Intake.model_validate(response.json())
    assert client.post(BASE + '/intakes', json=BODY).status_code == 200
    assert client.post(BASE + '/intakes', json=BODY).json()['id'] == intake.id
    path = BASE + f'/intakes/{intake.id}'
    for number in (1, 2):
        response = client.post(path + '/files', files={'file': (f'invented{number}.xls', DATA + bytes([number]))},
                               data={'page_url': 'https://example.test/disclosures'})
        assert response.status_code == 200
        upload = UploadResult.model_validate(response.json())
        assert upload.file.page_url == 'https://example.test/disclosures' and not upload.duplicate
        assert len(upload.intake.files) == number
    polled = Intake.model_validate(client.get(path).json())
    assert len(polled.files) == 2
    removed = client.delete(path + '/files/' + polled.files[0].sha256)
    assert len(Intake.model_validate(removed.json()).files) == 1
    assert Intake.model_validate(client.post(path + '/cancel').json()).status == 'cancelled'
    assert client.get(BASE + '/intakes?period=2026-11-30').json() == []


def test_due_and_saved_history_have_contract_types(api):
    from app.models.pipelines import PipelineIntake
    due = api.client.get(BASE + '/due?period=2026-11-30')
    assert due.status_code == 200 and DueList.model_validate(due.json()).period == date(2026, 11, 30)
    started = api.client.post(BASE + '/intakes', json=BODY).json()
    row = api.db.get(PipelineIntake, started['id'])
    row.status, row.saved_at = 'saved', datetime.now(timezone.utc)
    api.db.commit()
    rows = api.client.get(BASE + '/intakes?period=2026-11-30').json()
    assert len(rows) == 1 and Intake.model_validate(rows[0]).status == 'saved'


def test_due_defaults_to_the_india_date(api, monkeypatch):
    from app.api.admin import pipelines
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 30, 20, tzinfo=timezone.utc).astimezone(tz)
    monkeypatch.setattr(pipelines, 'datetime', Clock)
    assert api.client.get(BASE + '/due').json()['period'] == '2026-11-30'


def test_connect_list_and_revoke_device_contract(api):
    result = api.client.post(BASE + '/collectors', json={'name': 'Invented laptop'})
    assert result.status_code == 201
    device = CollectorDevice.model_validate(result.json()['device'])
    assert len(result.json()['key']) == 43
    listed = api.client.get(BASE + '/collectors')
    assert listed.status_code == 200 and len(listed.json()) == 2
    assert all('key' not in row for row in listed.json())
    assert api.client.delete(BASE + '/collectors/' + str(device.id)).status_code == 204


@pytest.mark.parametrize('method,path', ADDRESSES)
def test_every_address_refuses_an_admin_without_pipelines_run(api, method, path):
    api.admin.role = 'reviewer'
    api.db.commit()
    response = api.client.request(method, BASE + path, json=BODY)
    assert response.status_code == 403 and response.json() == {'detail': 'permission_denied'}


@pytest.mark.parametrize('method,path', ADDRESSES)
def test_a_collector_key_opens_no_pipeline_address(api, method, path):
    api.client.cookies.clear()
    response = api.client.request(method, BASE + path, headers={'Authorization': f'Collector {api.key}'}, json=BODY)
    assert response.status_code == 401


@pytest.mark.parametrize('code,status', [('file_too_large', 413), ('file_type_not_allowed', 415),
    ('intake_closed', 409), ('check_out_of_date', 409), ('storage_unavailable', 503),
    ('worker_unavailable', 503), ('intake_not_found', 404)])
def test_intake_errors_have_the_shared_status_and_shape(api, monkeypatch, code, status):
    from app.services.intake import files
    intake = api.client.post(BASE + '/intakes', json=BODY).json()
    def fail(*args, **kwargs):
        raise files.IntakeError(code)
    monkeypatch.setattr(files, 'add_file', fail)
    response = api.client.post(BASE + f'/intakes/{intake["id"]}/files', files={'file': ('invented.xls', DATA)})
    assert (response.status_code, response.json()) == (status, {'detail': code})


@pytest.mark.parametrize('prefix', [BASE, COLLECTOR])
def test_oversized_body_is_refused_before_read(api, prefix):
    async def run():
        messages = []
        async def receive():
            pytest.fail('Oversized request body was read')
        async def send(message):
            messages.append(message)
        await api.app({'type': 'http', 'method': 'POST', 'path': prefix + '/intakes/1/files',
                       'query_string': b'', 'headers': [(b'content-length', str(61 * 1024 * 1024 + 1).encode()),
                                                        (b'content-type', b'multipart/form-data; boundary=x')]}, receive, send)
        assert messages[0]['status'] == 413
        assert json.loads(messages[1]['body']) == {'detail': 'file_too_large'}
    asyncio.run(run())


@pytest.mark.parametrize('prefix', [BASE, COLLECTOR])
def test_upload_without_a_sign_in_is_refused_before_read(api, prefix):
    async def run():
        messages = []
        async def receive():
            pytest.fail('Request body was read')
        async def send(message):
            messages.append(message)
        await api.app({'type': 'http', 'method': 'POST', 'path': prefix + '/intakes/1/files',
                       'query_string': b'', 'headers': [(b'content-length', b'1000'),
                                                        (b'content-type', b'multipart/form-data; boundary=x')]}, receive, send)
        assert messages[0]['status'] == 401
        assert json.loads(messages[1]['body']) == {'detail': 'unauthorized'}
    asyncio.run(run())


def test_admin_source_and_missing_intake_errors(api):
    assert api.client.post(BASE + '/intakes', json={**BODY, 'source': 'extension'}).status_code == 422
    response = api.client.get(BASE + '/intakes/999')
    assert (response.status_code, response.json()) == (404, {'detail': 'intake_not_found'})


@pytest.mark.parametrize('body', [{}, {'reason': ''}, {'reason': '  '}, {'reason': 'x' * 501},
                                {'reason': None}, {'reason': 123}, {'reason': []}])
def test_remove_validates_reason_before_service(api, monkeypatch, body):
    from app.services.intake import run
    def unexpected(*a, **kw):
        pytest.fail('Invalid reason reached remove service')
    monkeypatch.setattr(run, 'remove', unexpected)
    assert api.client.post(BASE + '/intakes/1/remove', json=body).status_code == 422


@pytest.mark.parametrize('prefix', [BASE, COLLECTOR])
def test_check_save_full_path_and_admin_remove(api, monkeypatch, prefix):
    from sqlalchemy.orm import sessionmaker
    from app.services.intake import run
    from app.services.analytics import portfolio_disclosure_manual as manual
    from tests.services.analytics.test_portfolio_disclosure_manual import seed, _dated_workbook
    from tests.services.intake.test_actions import direct_worker
    seed(api.db, amc='HDFC Mutual Fund')
    monkeypatch.setattr(settings, 'intake_auto_save', False)
    monkeypatch.setattr(run, 'SessionLocal', sessionmaker(bind=api.db.get_bind()))
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    monkeypatch.setattr(run.run_now, 'dispatch', direct_worker)
    if prefix == COLLECTOR:
        api.client.cookies.clear()
        api.client.headers['Authorization'] = f'Collector {api.key}'
    body = BODY
    started = api.client.post(prefix + '/intakes', json=body)
    assert started.status_code == 201
    id = Intake.model_validate(started.json()).id
    path = prefix + f'/intakes/{id}'
    for number in (1, 2):
        data = _dated_workbook('30 November 2026') + bytes([number])
        response = api.client.post(path + '/files', files={'file': (f'portfolio{number}.xlsx', data)})
        assert response.status_code == 200
        assert len(UploadResult.model_validate(response.json()).intake.files) == number
    checked = api.client.post(path + '/check')
    assert checked.status_code == 202 and Intake.model_validate(checked.json()).status == 'ready'
    assert Intake.model_validate(api.client.get(path).json()).result.matched == 2
    saved = api.client.post(path + '/save')
    assert saved.status_code == 202
    assert Intake.model_validate(saved.json()).saved_by_name == api.admin.name
    closed = api.client.post(path + '/save')
    assert (closed.status_code, closed.json()) == (409, {'detail': 'intake_closed'})
    api.client.headers.pop('Authorization', None)
    if prefix == COLLECTOR:
        now = datetime.now(timezone.utc)
        session, _ = start_pending(api.db, api.admin, ip='192.0.2.7', user_agent='Test', now=now)
        api.client.cookies.set(ADMIN_COOKIE, promote(api.db, session, 'active', now=now))
        api.db.commit()
    assert [i['status'] for i in api.client.get(BASE + '/intakes?period=2026-11-30').json()] == ['saved']
    removed = api.client.post(BASE + f'/intakes/{id}/remove', json={'reason': '  Wrong upload  '})
    assert removed.status_code == 200
    shape = Intake.model_validate(removed.json())
    assert (shape.status, shape.removed_reason) == ('removed', 'Wrong upload')
    assert [i['status'] for i in api.client.get(BASE + '/intakes?period=2026-11-30').json()] == ['removed']


@pytest.mark.parametrize('prefix', [BASE, COLLECTOR])
def test_action_conflict_and_unavailable_http_errors(api, monkeypatch, prefix):
    from app.services.intake import run
    from app.models.pipelines import PipelineIntake
    if prefix == COLLECTOR:
        api.client.cookies.clear()
        api.client.headers['Authorization'] = f'Collector {api.key}'
    started = api.client.post(prefix + '/intakes', json=BODY).json()
    path = prefix + f'/intakes/{started["id"]}'
    def unavailable(*a):
        raise run.run_now.DispatchError('unavailable')
    monkeypatch.setattr(run.run_now, 'dispatch', unavailable)
    response = api.client.post(path + '/check')
    assert (response.status_code, response.json()) == (503, {'detail': 'worker_unavailable'})
    assert api.db.get(PipelineIntake, started['id']).status == 'open'
    monkeypatch.setattr(run.run_now, 'dispatch', lambda *a: None)
    assert api.client.post(path + '/check').status_code == 202
    response = api.client.post(path + '/save')
    assert (response.status_code, response.json()) == (409, {'detail': 'check_out_of_date'})
