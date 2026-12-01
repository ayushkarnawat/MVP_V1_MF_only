from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import run_now


router = APIRouter(prefix="/admin/api/jobs", tags=["admin-jobs"])


class RunRequest(BaseModel):
    params: dict[str, Any] = Field(default_factory=dict)
    dry_run: bool = Field(default=False, strict=True)
    reason: str = Field(max_length=2000)


class QueuedRun(BaseModel):
    execution_id: int


@router.post("/{name}/run", status_code=202, response_model=QueuedRun)
def run(name: str, body: RunRequest, actor: AdminUser = Depends(require_admin("jobs.run")),
        db: Session = Depends(get_db)) -> QueuedRun:
    try:
        execution_id = run_now.queue(db, actor, name, body.params, dry_run=body.dry_run, reason=body.reason)
    except run_now.RunConflict:
        raise HTTPException(409, "job_already_running") from None
    except run_now.RunDenied:
        raise HTTPException(403, "permission_denied") from None
    except run_now.DispatchError:
        raise HTTPException(503, "worker_unavailable") from None
    except ValueError:
        raise HTTPException(422, "invalid_job_request") from None
    return QueuedRun(execution_id=execution_id)
