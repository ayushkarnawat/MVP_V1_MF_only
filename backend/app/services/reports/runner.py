import asyncio
import time
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.config import settings
from app.db.session import SessionLocal
from app.models.stored_objects import StoredObject
from app.models.user import User
from app.services.admin import page_speed
from app.services.export import jobs
from app.services.export.browser_pool import ExportBusyError
from app.services.export.pdf_pages import extract_page_texts
from app.services.export.render import MAX_PDF_BYTES, _Cancelled, _PrintError, _print_pdf
from app.services.notifications.service import notify
from app.services.reports.document import ReportKind
from app.services.reports.registry import report_kind
from app.services.vault.documents import save_report
from app.services.vault.storage import VaultFull, check_room
from app.services.vault.withdrawal import ConsentWithdrawn, storing_withdrawn


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _active(job_id: str, user_id: UUID) -> jobs.Job:
    job = jobs.read_job(job_id)
    if job is None or not jobs.job_belongs_to(job, user_id) or job['cancel'] or job['status'] != 'preparing':
        raise _Cancelled()
    return job


def _build(job_id, user_id, kind, params):
    registration = report_kind(kind)
    def progress(part: str, done: int, total: int) -> None:
        _active(job_id, user_id)
        jobs.update_job(job_id, part_name=part, parts_done=done, parts_total=total)
    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user is None or user.pending_deletion:
            raise _Cancelled()
        params = registration.validate(db, user, params)
        document = registration.build(db, user, params, progress)
        if document.kind != kind:
            raise ValueError('Mismatched report kind')
        return document, params, registration.member_ids(params)


def _save(job_id, user_id, kind, params, member_ids, document, pdf, pages):
    job = _active(job_id, user_id)
    now = now_utc()
    with SessionLocal() as db:
        saved_id = None
        full = False
        try:
            if storing_withdrawn(db, user_id):
                # The user took back "keep my documents in your Vault": the report still downloads, nothing is kept.
                raise ConsentWithdrawn()
            check_room(db, user_id, len(pdf), now)
            saved = save_report(db, user_id=user_id, member_ids=member_ids, kind=kind,
                                params=params, pdf=pdf, title=document.title)
            saved.pages = pages
            db.get(StoredObject, saved.stored_object_id).name = document.file_name
            saved_id = str(saved.id)
        except VaultFull:
            full = True
        except ConsentWithdrawn:
            # Also raised by file_document if the withdrawal commits while this report is being saved.
            db.rollback()
        _active(job_id, user_id)
        db.commit()
    jobs.update_job(job_id, status='ready', pages=pages, pdf_bytes=len(pdf),
                    saved_document_id=saved_id, vault_full=full)
    # Read the most recent poll after the potentially slow Vault write.
    job = jobs.read_job(job_id)
    if job is None or job['cancel']:
        return
    now = now_utc()
    polled = datetime.fromisoformat(job.get('polled_at') or job['created_at'])
    user_left = now - polled > timedelta(seconds=15)
    with SessionLocal() as db:
        notify(db, account_id=user_id, kind='report_ready',
               facts={'user_left': user_left, 'report_kind': kind, 'tax_year': params.get('tax_year'),
                      'link': '/portfolio/mutual-funds/vault?view=created'},
               dedupe_key=f'report_ready:{job_id}', now=now)
        db.commit()


async def run_document(job_id: str, user_id: UUID, kind: ReportKind, params: dict) -> None:
    from playwright.async_api import TimeoutError as PlaywrightTimeoutError
    job = jobs.read_job(job_id)
    if job is None or not jobs.job_belongs_to(job, user_id):
        return
    started = time.perf_counter()
    try:
        _active(job_id, user_id)
        document, params, member_ids = await asyncio.to_thread(_build, job_id, user_id, kind, params)
        jobs.store_document(job_id, document.model_dump(mode='json'))
        pdf = await _print_pdf(job_id, user_id, path='/print/document', fragment={'jobId': job_id, 'scope': 'family'})
        _active(job_id, user_id)
        if len(pdf) > MAX_PDF_BYTES:
            jobs.update_job(job_id, status='failed', error_code='too_large')
            return
        pages = len(await asyncio.to_thread(extract_page_texts, pdf))
        document.chips.insert(min(1, len(document.chips)), f'{pages} pages')
        jobs.store_document(job_id, document.model_dump(mode='json'))
        jobs.store_pdf(job_id, pdf)
        await asyncio.to_thread(_save, job_id, user_id, kind, params, member_ids, document, pdf, pages)
        if settings.page_speed_enabled:
            await asyncio.to_thread(page_speed.record_job, 'job:pdf_document', int((time.perf_counter() - started) * 1000))
    except _Cancelled:
        jobs.request_cancel(job_id)
    except asyncio.CancelledError:
        jobs.request_cancel(job_id)
        raise
    except ExportBusyError:
        jobs.update_job(job_id, status='failed', error_code='busy')
    except (TimeoutError, PlaywrightTimeoutError):
        jobs.update_job(job_id, status='failed', error_code='timeout')
    except _PrintError:
        jobs.update_job(job_id, status='failed', error_code='print_error')
    except Exception:
        job = jobs.read_job(job_id)
        if job is not None and job['status'] == 'preparing':
            jobs.update_job(job_id, status='failed', error_code='internal')
