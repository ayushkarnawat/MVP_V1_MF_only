import json
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile
from pydantic import Field, SecretStr
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.legal.consent import evidence_from_request
from app.services.mira.errors import MiraError
from app.services.mira.jobs import engine
from app.services.mira.jobs.recipe import Source, Upload
from app.services.mira.schemas import Job, Strict
from app.services.mira.sorter import choose_kind
from app.services.vault.reading import safety_check

router = APIRouter(route_class=MiraRoute)


class Patch(Strict):
    fields: dict[str, str | None] | None = None
    password: Annotated[SecretStr | None, Field(max_length=1024)] = None
    person: str | None = None
    paper_id: str | None = None


@router.post('/jobs', response_model=Job)
def start_job(kind: str | None = Form(None), text: Annotated[str, Form(max_length=500)] = '',
              rows: str = Form('[]'), files: list[UploadFile] = File(default=[], alias='files[]'),
              db: Session = Depends(get_db), user: User = Depends(consented_user)):
    try:
        lines = json.loads(rows)
        if not isinstance(lines, list) or len(lines) > 200 or not all(isinstance(row, dict) for row in lines):
            raise ValueError()
    except (ValueError, TypeError):
        raise MiraError('bad_file') from None
    if lines:
        picture_user(db, user)
    if len(files) > 20:
        raise MiraError('bad_file')
    uploads = []
    for file in files:
        data = file.file.read(20 * 1024 * 1024 + 1)
        mime, name = file.content_type or '', file.filename or ''
        if safety_check(data, name, mime, max_bytes=20 * 1024 * 1024):
            raise MiraError('bad_file')
        uploads.append(Upload(name, data, mime))
    if kind is None:   # the drop area does not know what was dropped
        if not uploads and not lines:
            raise MiraError('bad_file')
        kind = choose_kind(uploads, lines)
    return engine.start(db, user, Source(kind, uploads, text, lines))


def picture_user(db, user):
    from app.services.mira.status import load_status
    from app.services.settings import flag_enabled
    status = load_status(db, user)
    if not flag_enabled(db, 'mira_pictures', account_id=user.id):
        raise MiraError('not_enabled', status.language)
    if not status.consent.get('mira_pictures'):
        raise MiraError('consent_needed', status.language)


@router.get('/jobs', response_model=list[Job])
def jobs(db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return engine.list_jobs(db, user)


@router.get('/jobs/{job_id}', response_model=Job)
def job(job_id: str, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return engine.get(db, user, job_id)


@router.patch('/jobs/{job_id}', response_model=Job)
def change_job(job_id: str, patch: Patch, request: Request, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    changes = patch.model_dump(exclude_none=True, exclude={'password'})
    if patch.password is not None:
        changes['password'] = patch.password.get_secret_value()
    return engine.change(db, user, job_id, changes, evidence=evidence_from_request(request))


@router.post('/jobs/{job_id}/confirm', response_model=Job)
def confirm(job_id: str, tasks: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return engine.confirm(db, user, job_id, tasks=tasks)


@router.post('/jobs/{job_id}/undo', response_model=Job)
def undo(job_id: str, tasks: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return engine.undo_job(db, user, job_id, tasks=tasks)


@router.post('/jobs/{job_id}/cancel', response_model=Job)
def cancel(job_id: str, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return engine.cancel(db, user, job_id)
