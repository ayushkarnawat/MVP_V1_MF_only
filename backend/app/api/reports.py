import asyncio
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.export import _PrivateValidationRoute
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.export import jobs
from app.services.export.browser_pool import FlockSlotBackend, USER_COOLDOWN_SECONDS
from app.services.export.pass_token import is_export_pass, verify_export_pass
from app.services.reports.document import ReportKind
from app.services.reports.library import again_params, rename_report
from app.services.reports.registry import report_kind
from app.services.reports.runner import run_document
from app.services.stored_objects.store import ObjectNotFound

router = APIRouter(tags=['reports'], route_class=_PrivateValidationRoute)
_tasks: set[asyncio.Task[None]] = set()


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: ReportKind
    params: dict[str, Any]


class RenameRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=1, max_length=120)


def _owned(job_id: str, user: User) -> jobs.Job:
    try:
        job = jobs.read_job(job_id)
    except ValueError:
        job = None
    if job is None or not job.get('kind') or not jobs.job_belongs_to(job, user.id):
        raise HTTPException(404, 'Not found.')
    return job


def _create(db, user, kind, params):
    registration = report_kind(kind)
    params = registration.validate(db, user, params)
    with jobs.user_creation_lock(user.id):
        jobs.sweep(datetime.now(timezone.utc))
        active = jobs.active_job_for_user(user.id)
        if active is not None:
            return JSONResponse(status_code=409, content={'code': 'export_in_progress', 'job_id': active})
        backend, key = FlockSlotBackend(), jobs.user_hash(user.id)
        handle = backend.try_lock_user(key)
        if handle is None:
            return JSONResponse(status_code=429, content={'code': 'export_cooldown'})
        try:
            age = backend.last_done_age(key)
            if age is not None and age < USER_COOLDOWN_SECONDS:
                return JSONResponse(status_code=429, content={'code': 'export_cooldown'})
            job = jobs.create_job(user.id, 'member' if len(registration.member_ids(params)) == 1 else 'family', 0)
            jobs.update_job(job, kind=kind)
        finally:
            backend.release_user(handle)
    return job, params


async def _start(db, user, kind, params):
    created = await asyncio.to_thread(_create, db, user, kind, params)
    if isinstance(created, JSONResponse):
        return created
    job, params = created
    task = asyncio.create_task(run_document(job, user.id, kind, params))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return {'job_id': job, 'status': 'preparing'}


@router.post('/reports')
async def create_report(body: ReportRequest, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return await _start(db, user, body.kind, body.params)


@router.get('/reports/jobs/{job_id}')
def report_status(job_id: str, user: User = Depends(get_data_user)):
    jobs.sweep(datetime.now(timezone.utc))
    _owned(job_id, user)
    jobs.update_job(job_id, polled_at=datetime.now(timezone.utc).isoformat())
    job = _owned(job_id, user)
    document = jobs.read_document(job_id) or {}
    return {**{k: v for k, v in job.items() if k not in ('user_hash', 'cancel')},
            'file_name': document.get('file_name'), 'chips': document.get('chips', [])}


@router.delete('/reports/jobs/{job_id}')
def cancel_report(job_id: str, user: User = Depends(get_data_user)):
    _owned(job_id, user)
    jobs.request_cancel(job_id)
    return {'status': 'cancelled'}


@router.get('/reports/jobs/{job_id}/file')
def report_file(job_id: str, user: User = Depends(get_data_user)):
    jobs.sweep(datetime.now(timezone.utc))
    job = _owned(job_id, user)
    data = jobs.open_pdf_once(job_id) if job['status'] == 'ready' else None
    if data is None:
        raise HTTPException(404, 'Not found.')
    document = jobs.read_document(job_id) or {}
    name = quote(document.get('file_name', 'report.pdf'), safe='')
    return Response(data, media_type='application/pdf', headers={
        'Cache-Control': 'no-store', 'Content-Disposition': f"attachment; filename*=UTF-8''{name}"})


@router.get('/reports/jobs/{job_id}/document')
def print_document(job_id: str, request: Request, user: User = Depends(get_data_user)):
    if not is_export_pass(request):
        raise HTTPException(401, 'Not allowed.')
    token = request.headers.get('authorization', '').removeprefix('Bearer ').strip()
    claim = verify_export_pass(token, datetime.now(timezone.utc))
    if claim.job != job_id:
        raise HTTPException(403, 'Not allowed.')
    _owned(job_id, user)
    document = jobs.read_document(job_id)
    if document is None:
        raise HTTPException(404, 'Not found.')
    return JSONResponse(document, headers={'Cache-Control': 'no-store'})


@router.patch('/reports/{document_id}')
def rename(document_id: UUID, body: RenameRequest, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    try:
        doc = rename_report(db, user_id=user.id, document_id=document_id, title=body.title)
    except ObjectNotFound:
        raise HTTPException(404, 'Not found.') from None
    except ValueError:
        raise HTTPException(422, 'invalid_title') from None
    db.commit()
    return {'id': str(doc.id), 'title': doc.title}


@router.post('/reports/{document_id}/again')
async def create_again(document_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    try:
        kind, params = again_params(db, user_id=user.id, document_id=document_id)
    except ObjectNotFound:
        raise HTTPException(404, 'Not found.') from None
    return await _start(db, user, kind, params)
