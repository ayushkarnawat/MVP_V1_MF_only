from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.api import reports
from app.services.export import jobs
from app.services.export.pass_token import issue_export_pass
from app.services.reports.document import PrintDocument
from app.services.reports.library import again_params, rename_report
from app.services.reports.registry import register_report_kind
from app.services.vault.documents import list_documents
from tests.api.test_export_routes import access
from tests.services.vault.test_vault_documents import family
from tests.services.reports.test_runner import report_rig, run_now, start_report


@pytest.fixture
def report_access(access, monkeypatch):
    access.client.app.include_router(reports.router)
    monkeypatch.setattr(reports, 'FlockSlotBackend', lambda: access.backend)
    async def run(*args):
        pass
    monkeypatch.setattr(reports, 'run_document', run)
    def validate(db, user, params):
        if params.get('invalid'):
            from fastapi import HTTPException
            raise HTTPException(422, 'invalid_report_params')
        return params
    register_report_kind('tax', validate=validate, build=lambda *args: PrintDocument(
        kind='tax', title='Tax report', file_name='Tax.pdf', subtitle='2026-27', parts=[]), member_ids=lambda params: [])
    return access


def create(access, **body):
    return access.client.post('/reports', headers=access.headers, json={'kind': 'tax', 'params': body})


def test_create_validation_locks_and_poll(report_access):
    a = report_access
    assert create(a, invalid=True).status_code == 422
    a.backend.mark_done(jobs.user_hash(a.user.id))
    assert create(a).status_code == 429
    a.backend.clock.now += 16
    response = create(a)
    assert response.status_code == 200 and response.json()['status'] == 'preparing'
    job = response.json()['job_id']
    assert create(a).json() == {'code': 'export_in_progress', 'job_id': job}
    status = a.client.get(f'/reports/jobs/{job}', headers=a.headers)
    assert status.json()['polled_at'] is not None and 'user_hash' not in status.json()
    assert a.client.delete(f'/reports/jobs/{job}', headers=a.headers).json() == {'status': 'cancelled'}


def test_document_route_pass_only(report_access):
    a = report_access
    job = create(a).json()['job_id']
    document = PrintDocument(kind='tax', title='Tax report', file_name='Tax.pdf', subtitle='', parts=[])
    jobs.store_document(job, document.model_dump(mode='json'))
    url = f'/reports/jobs/{job}/document'
    assert a.client.get(url, headers=a.headers).status_code == 401
    issued = issue_export_pass(a.user.id, 'family', job, datetime.now(timezone.utc))
    headers = {'Authorization': 'Bearer '+issued.token, 'X-Export-Proof': issued.proof}
    response = a.client.get(url, headers=headers)
    assert response.status_code == 200 and response.headers['cache-control'] == 'no-store'
    assert response.json()['title'] == 'Tax report'
    other_job = jobs.create_job(a.user.id, 'family', 0)
    assert a.client.get(f'/reports/jobs/{other_job}/document', headers=headers).status_code == 403


def test_report_create_conflict_codes(report_access):
    a = report_access
    a.backend.mark_done(jobs.user_hash(a.user.id))
    cooldown = create(a)
    assert cooldown.status_code == 429
    assert cooldown.json() == {'code': 'export_cooldown'}
    a.backend.clock.now += 16
    job = create(a).json()['job_id']
    conflict = create(a)
    assert conflict.status_code == 409
    assert conflict.json() == {'code': 'export_in_progress', 'job_id': job}
    assert conflict.json()['code'] != cooldown.json()['code']


def test_foreign_jobs_and_download_no_store(report_access):
    a = report_access
    foreign = jobs.create_job(a.other.id, 'family', 0)
    jobs.update_job(foreign, kind='tax')
    for suffix in ('', '/file'):
        assert a.client.get(f'/reports/jobs/{foreign}{suffix}', headers=a.headers).status_code == 404
    job = create(a).json()['job_id']
    jobs.store_document(job, {'file_name': 'Tax.pdf'})
    jobs.store_pdf(job, b'%PDF invented')
    jobs.update_job(job, status='ready')
    response = a.client.get(f'/reports/jobs/{job}/file', headers=a.headers)
    assert response.content == b'%PDF invented' and response.headers['cache-control'] == 'no-store'


def test_rename_and_foreign_404(db_session, report_rig):
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    user, foreign = report_rig[0]
    doc = list_documents(db_session, user_id=user.id, member_id=None, kind='report')[0]
    assert rename_report(db_session, user_id=user.id, document_id=doc.id, title='Renamed').title == 'Renamed'
    from app.services.stored_objects.store import ObjectNotFound
    with pytest.raises(ObjectNotFound):
        rename_report(db_session, user_id=foreign.id, document_id=doc.id, title='Stolen')
    with pytest.raises(ObjectNotFound):
        again_params(db_session, user_id=foreign.id, document_id=doc.id)


def test_again_keeps_old(db_session, report_rig):
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    user = report_rig[0][0]
    old = list_documents(db_session, user_id=user.id, member_id=None, kind='report')[0]
    rename_report(db_session, user_id=user.id, document_id=old.id, title='Original title')
    kind, stored = again_params(db_session, user_id=user.id, document_id=old.id)
    assert kind == 'tax' and stored == params
    next_job, _ = start_report(report_rig)
    run_now(report_rig, next_job, stored)
    assert len(list_documents(db_session, user_id=user.id, member_id=None, kind='report')) == 2
    assert old.title == 'Original title'


def test_old_export_route_unchanged(report_access):
    response = report_access.client.post('/export/report', headers=report_access.headers,
        json={'scope': 'family', 'section_ids': ['overview-sips']})
    assert response.status_code == 200 and response.json()['status'] == 'preparing'
