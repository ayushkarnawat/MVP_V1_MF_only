from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import run_now
from app.services.reg_watch import admin

router = APIRouter(prefix='/admin/api/radar', tags=['admin-radar'])


class DecisionBody(BaseModel):
    status: Literal['not_relevant', 'noted', 'action', 'done']
    deadline: date | None = None
    note: str = Field(min_length=1, max_length=2000)


class QueuedRun(BaseModel):
    execution_id: int


@router.get('', response_model=admin.RadarList)
def list_radar(tab: admin.Tab = 'decision', page: int = Query(default=1, ge=1),
               actor: AdminUser = Depends(require_admin('radar.view')), db: Session = Depends(get_db)) -> admin.RadarList:
    return admin.list_items(db, tab=tab, page=page, now=datetime.now(timezone.utc))


@router.post('/check-now', status_code=202, response_model=QueuedRun)
def check_now(actor: AdminUser = Depends(require_admin('radar.triage')), db: Session = Depends(get_db)) -> QueuedRun:
    try:
        execution_id = run_now.queue(db, actor, 'reg-watch-poll', {}, dry_run=False, reason='Check Rule radar now')
    except run_now.RunConflict:
        raise HTTPException(409, 'job_already_running') from None
    except run_now.RunDenied:
        raise HTTPException(403, 'permission_denied') from None
    except run_now.DispatchError:
        raise HTTPException(503, 'worker_unavailable') from None
    except ValueError:
        raise HTTPException(422, 'invalid_job_request') from None
    return QueuedRun(execution_id=execution_id)


@router.get('/{item_id}', response_model=admin.RadarItem)
def get_radar(item_id: int, actor: AdminUser = Depends(require_admin('radar.view')),
              db: Session = Depends(get_db)) -> admin.RadarItem:
    try:
        return admin.get_item(db, item_id)
    except LookupError:
        raise HTTPException(404, 'radar_item_not_found') from None


@router.post('/{item_id}/decision', response_model=admin.RadarItem)
def decide_radar(item_id: int, body: DecisionBody, actor: AdminUser = Depends(require_admin('radar.triage')),
                 db: Session = Depends(get_db)) -> admin.RadarItem:
    try:
        return admin.decide(db, actor, item_id, **body.model_dump(), now=datetime.now(timezone.utc))
    except LookupError:
        raise HTTPException(404, 'radar_item_not_found') from None
    except ValueError:
        raise HTTPException(422, 'invalid_radar_decision') from None
