from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.csv import csv_response
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import run_now, sources_admin

router = APIRouter(prefix="/admin/api/sources", tags=["admin-sources"])


class Reason(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class CheckQueued(BaseModel):
    execution_id: int


def _rows(db: Session, view: str):
    try:
        return sources_admin.rows(db, view=view)
    except ValueError:
        raise HTTPException(422, "invalid_source_view") from None


@router.get("", response_model=list[sources_admin.SourceRow])
def page(view: str = "all", actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)):
    return _rows(db, view)


@router.get("/export.csv")
def export(view: str = "all", actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)):
    return csv_response([r.model_dump(mode="json") for r in _rows(db, view)],
        [("name", "Source"), ("expected_host", "Expected host"), ("state", "State"), ("reason", "Reason"),
         ("last_host", "Last host"), ("first_seen_at", "First seen"), ("last_checked_at", "Last checked"),
         ("last_emailed_at", "Last emailed")], "sources.csv")


@router.post("/check-now", status_code=202, response_model=CheckQueued)
def check_now(body: Reason, actor: AdminUser = Depends(require_admin("dataquality.run")), db: Session = Depends(get_db)):
    try:
        return CheckQueued(execution_id=run_now.queue(db, actor, "check-sources-daily", {}, dry_run=False, reason=body.reason))
    except run_now.RunConflict:
        raise HTTPException(409, "job_already_running") from None
    except run_now.RunDenied:
        raise HTTPException(403, "permission_denied") from None
    except run_now.DispatchError:
        raise HTTPException(503, "worker_unavailable") from None
    except ValueError:
        raise HTTPException(422, "invalid_job_request") from None


@router.post("/{name}/acknowledge", status_code=204)
def acknowledge(name: str, body: Reason, actor: AdminUser = Depends(require_admin("dataquality.run")),
                db: Session = Depends(get_db)):
    try:
        sources_admin.acknowledge(db, actor, name, reason=body.reason)
    except PermissionError:
        raise HTTPException(403, "permission_denied") from None
    except LookupError:
        raise HTTPException(404, "source_not_found") from None
    except ValueError:
        raise HTTPException(422, "invalid_acknowledgement") from None
