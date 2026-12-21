from typing import Any
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.api.admin.reason import ReasonBody
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser, JobExecution, JobRegistry
from app.services.admin import run_now
from app.services.admin.roles import has_permission
from app.services.admin.today import JobsResponse, RunPage, RunRow, RunRowWithLog, jobs_snapshot, run_row, runs_page


router = APIRouter(prefix="/admin/api/jobs", tags=["admin-jobs"])
history_router = APIRouter(prefix="/admin/api", tags=["admin-jobs"])


class RunRequest(ReasonBody):
    params: dict[str, Any] = Field(default_factory=dict)
    dry_run: bool = Field(default=False, strict=True)
    reason: str = Field(max_length=2000)


class QueuedRun(BaseModel):
    execution_id: int


@router.get("", response_model=JobsResponse)
def list_jobs(actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)) -> JobsResponse:
    return jobs_snapshot(db, datetime.now(timezone.utc), can_run=has_permission(actor.role, "jobs.run"))


@router.get("/{name}/runs", response_model=RunPage)
def job_runs(name: str, limit: int = Query(default=50, ge=1, le=200), before: int | None = Query(default=None, ge=1),
             actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)) -> RunPage:
    registry = db.get(JobRegistry, name)
    if registry is None:
        raise HTTPException(404, "job_not_found")
    names = list(db.scalars(select(JobRegistry.name).where(JobRegistry.group == registry.group)))
    return runs_page(db, names, limit=limit, before=before, include_log=actor.role in {"owner", "ops"})


@history_router.get("/job-runs", response_model=list[RunRowWithLog | RunRow])
def recent_runs(hours: int = Query(default=24, ge=1, le=168), actor: AdminUser = Depends(require_admin("jobs.view")),
                db: Session = Depends(get_db)) -> list[RunRowWithLog | RunRow]:
    now = datetime.now(timezone.utc)
    rows = db.scalars(select(JobExecution).where(JobExecution.started_at >= now - timedelta(hours=hours), JobExecution.started_at <= now)
                      .order_by(JobExecution.started_at.desc(), JobExecution.id.desc()))
    return [run_row(row, include_log=actor.role in {"owner", "ops"}) for row in rows]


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
