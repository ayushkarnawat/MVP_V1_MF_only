import asyncio
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
from pypdf import PdfWriter

from app.config import settings
from app.models.app_settings import AppSetting
from app.models.stored_objects import StoredObject
from app.models.notifications import NotificationKind
from app.services.export import jobs
from app.services.notifications.kinds import KIND_SEED
from app.services.reports import runner
from app.services.reports.document import PrintDocument, PrintPart, TextBlock
from app.services.reports.registry import register_report_kind
from app.services.vault.documents import list_documents
from tests.services.vault.test_vault_documents import family


@pytest.fixture
def report_rig(db_session, family, tmp_path, monkeypatch):
    users, members = family
    db_session.add(NotificationKind(**asdict(next(k for k in KIND_SEED if k.key == 'vault_storage_full'))))
    db_session.commit()
    monkeypatch.setattr(settings, 'export_job_dir', str(tmp_path / 'jobs'))
    monkeypatch.setattr(settings, 'export_lock_dir', str(tmp_path / 'locks'))
    writer, stream = PdfWriter(), BytesIO()
    for _ in range(3):
        writer.add_blank_page(100, 100)
    writer.add_metadata({'/Subject': 'Invented report ' * 2000})
    writer.write(stream)
    pdf = stream.getvalue()
    async def fake_print(*args, **kwargs):
        assert kwargs['path'] == '/print/document'
        return pdf
    @contextmanager
    def session():
        yield db_session
    monkeypatch.setattr(runner, 'SessionLocal', session)
    monkeypatch.setattr(runner, '_print_pdf', fake_print)
    captured = []
    monkeypatch.setattr(runner, 'notify', lambda db, **kw: captured.append(kw))
    def build(db, user, params, progress):
        progress('Invented member', 1, 1)
        return PrintDocument(kind='tax', title='Tax report', file_name='Tax.pdf', subtitle='2026-27',
                             parts=[PrintPart(heading='Invented member', blocks=[TextBlock(text='Invented report')])])
    register_report_kind('tax', validate=lambda db, user, params: params, build=build,
                         member_ids=lambda params: [members[0].id])
    return users, members, pdf, captured


def start_report(rig):
    users, members, _, _ = rig
    params = {'tax_year': '2026-27', 'for': str(members[0].id)}
    job = jobs.create_job(users[0].id, 'member', 0)
    jobs.update_job(job, kind='tax')
    return job, params


def run_now(rig, job, params):
    asyncio.run(runner.run_document(job, rig[0][0].id, 'tax', params))


def test_report_saved_with_params(db_session, report_rig):
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    docs = list_documents(db_session, user_id=report_rig[0][0].id, member_id=None, kind='report')
    assert len(docs) == 1
    assert (docs[0].report_kind, docs[0].report_params) == ('tax', params)
    state = jobs.read_job(job)
    assert (state['status'], state['pages'], state['parts_done'], state['parts_total']) == ('ready', 3, 1, 1)
    assert state['saved_document_id'] == str(docs[0].id) and docs[0].pages == 3
    assert jobs.open_pdf_once(job) == report_rig[2]


def test_vault_full_still_downloads(db_session, report_rig):
    user = report_rig[0][0]
    db_session.add(AppSetting(key='vault.storage_mb', value=1, approved_by='invented-owner',
                              effective_from=datetime(2026, 1, 1).date()))
    db_session.add(StoredObject(owner_user_id=user.id, name='near-limit.pdf', mime='application/pdf',
                               kind='vault_document', size_bytes=99*1024*1024//100, key_version=1))
    db_session.commit()
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    state = jobs.read_job(job)
    assert state['status'] == 'ready' and state['vault_full'] and state['saved_document_id'] is None
    assert jobs.open_pdf_once(job) == report_rig[2]
    assert list_documents(db_session, user_id=user.id, member_id=None, kind='report') == []


def test_no_report_is_kept_in_the_vault_after_the_storing_consent_is_withdrawn(db_session, report_rig):
    from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
    from app.services.legal.consent import ConsentEvidence, record_consent
    from app.services.legal.registry import LegalDocument
    user = report_rig[0][0]
    doc = LegalDocument(ConsentDocumentType.VAULT_STORING, "1", "", (ConsentPurpose.VAULT_STORING,), "", "0" * 64)
    evidence = ConsentEvidence(ip_truncated=None, ip_hmac=None, user_agent=None, device_id=None)
    for action, days in ((ConsentAction.GIVEN, 3), (ConsentAction.WITHDRAWN, 1)):
        record_consent(db_session, user_id=user.id, documents=[doc], action=action, surface="vault_withdraw",
                       evidence=evidence, recorded_at=datetime.now(timezone.utc) - timedelta(days=days))
    db_session.commit()
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    state = jobs.read_job(job)
    assert state['status'] == 'ready' and state['saved_document_id'] is None and not state['vault_full']
    assert jobs.open_pdf_once(job) == report_rig[2]
    assert list_documents(db_session, user_id=user.id, member_id=None, kind='report') == []


def test_user_left_and_facts(report_rig, monkeypatch):
    job, params = start_report(report_rig)
    now = datetime.now(timezone.utc)
    jobs.update_job(job, polled_at=(now-timedelta(seconds=20)).isoformat())
    monkeypatch.setattr(runner, 'now_utc', lambda: now)
    run_now(report_rig, job, params)
    call = report_rig[3][-1]
    assert call['kind'] == 'report_ready' and call['dedupe_key'] == f'report_ready:{job}'
    assert call['facts'] == {'user_left': True, 'report_kind': 'tax', 'tax_year': '2026-27',
                             'link': '/portfolio/mutual-funds/vault?view=created'}


def test_user_left_is_checked_after_saving(report_rig, monkeypatch):
    job, params = start_report(report_rig)
    clock = [datetime.now(timezone.utc)]
    jobs.update_job(job, polled_at=clock[0].isoformat())
    monkeypatch.setattr(runner, 'now_utc', lambda: clock[0])
    save = runner.save_report
    def slow_save(*args, **kwargs):
        result = save(*args, **kwargs)
        clock[0] += timedelta(seconds=20)
        return result
    monkeypatch.setattr(runner, 'save_report', slow_save)
    run_now(report_rig, job, params)
    assert report_rig[3][-1]['facts']['user_left'] is True


def test_wrong_owner_cannot_cancel_report_job(report_rig):
    job, params = start_report(report_rig)
    asyncio.run(runner.run_document(job, report_rig[0][1].id, 'tax', params))
    assert jobs.read_job(job)['status'] == 'preparing'
    assert not report_rig[3]


def test_cancelled_report_is_not_saved(db_session, report_rig):
    job, params = start_report(report_rig)
    jobs.request_cancel(job)
    run_now(report_rig, job, params)
    assert jobs.read_job(job)['status'] == 'cancelled'
    assert list_documents(db_session, user_id=report_rig[0][0].id, member_id=None, kind='report') == []
    assert not report_rig[3]


def test_print_failure_does_not_save(db_session, report_rig, monkeypatch):
    async def fail(*args, **kwargs):
        raise RuntimeError('private document contents')
    monkeypatch.setattr(runner, '_print_pdf', fail)
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    assert jobs.read_job(job)['error_code'] == 'internal'
    assert not list_documents(db_session, user_id=report_rig[0][0].id, member_id=None, kind='report')
    assert not report_rig[3]


def test_a_ready_document_records_its_time_and_a_failed_one_does_not(report_rig, monkeypatch):
    calls = []
    monkeypatch.setattr(settings, 'page_speed_enabled', True)
    monkeypatch.setattr(runner.page_speed, 'record_job', lambda part, ms: calls.append((part, ms)))
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    assert [part for part, _ in calls] == ['job:pdf_document'] and calls[0][1] >= 0
    async def fail(*args, **kwargs):
        raise runner._PrintError()
    monkeypatch.setattr(runner, '_print_pdf', fail)
    job, params = start_report(report_rig)
    run_now(report_rig, job, params)
    assert len(calls) == 1
