import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser, JobExecution
from app.services.admin import results, run_now
from app.services.admin.today import run_row

router = APIRouter(prefix="/admin/api/results", tags=["admin-results"])


class Reason(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000)


class RebuildRequest(Reason):
    scope: Literal["all", "family"]
    account_id: uuid.UUID | None = None


@router.get("")
def page(actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(JobExecution).where(JobExecution.job.in_(["analytics-recompute-all", "analytics-recompute-family"]))
                      .order_by(JobExecution.id.desc()).limit(50))
    return {"runs": [run_row(r, include_log=False) for r in rows],
            "stuck": results.stuck_claims(db, datetime.now(timezone.utc))}


@router.post("/rebuild", status_code=202, response_model=results.RebuildStarted)
def rebuild(body: RebuildRequest, actor: AdminUser = Depends(require_admin("results.rebuild")),
            db: Session = Depends(get_db)):
    try:
        return results.rebuild(db, actor, **body.model_dump())
    except (results.RebuildRefused, run_now.RunConflict):
        raise HTTPException(409, "rebuild_already_running") from None
    except (PermissionError, run_now.RunDenied):
        raise HTTPException(403, "permission_denied") from None
    except run_now.DispatchError:
        raise HTTPException(503, "worker_unavailable") from None
    except ValueError:
        raise HTTPException(422, "invalid_rebuild_request") from None


@router.post("/stuck/{account_id}/release", status_code=204)
def release(account_id: uuid.UUID, body: Reason, actor: AdminUser = Depends(require_admin("results.rebuild")),
            db: Session = Depends(get_db)):
    try:
        results.release(db, actor, account_id, reason=body.reason)
    except results.RebuildRefused:
        raise HTTPException(409, "claim_not_stuck") from None
    except PermissionError:
        raise HTTPException(403, "permission_denied") from None
    except ValueError:
        raise HTTPException(422, "reason_required") from None
