import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.admin import AdminUser, JobExecution
from app.models.analytics import AnalyticsRecomputeStatus
from app.models.user import User
from app.services.admin import run_now
from app.services.admin.audit import audit
from app.services.admin.job_catalog import sync_registry
from app.services.admin.job_recording import _utc, end_execution, start_execution
from app.services.admin.roles import has_permission
from app.services.analytics.dispatch import _build_dispatcher
from app.services.analytics.recompute import try_claim_recompute


class RebuildRefused(Exception):
    pass


class RebuildStarted(BaseModel):
    execution_id: int
    dispatched: bool


class StuckClaim(BaseModel):
    account_id: uuid.UUID
    account_label: str
    started_at: datetime


def _authorize(db: Session, actor: AdminUser, reason: str) -> None:
    if not reason.strip():
        raise ValueError("A reason is required")
    current = db.scalar(select(AdminUser).where(AdminUser.id == actor.id)
                        .execution_options(populate_existing=True))
    if current is None or current.status != "active" or not has_permission(current.role, "results.rebuild"):
        raise PermissionError("Permission denied")


def rebuild(db: Session, actor: AdminUser, *, scope: Literal["all", "family"],
            account_id: uuid.UUID | None, reason: str) -> RebuildStarted:
    _authorize(db, actor, reason)
    if scope == "all" and account_id is None:
        execution_id = run_now.queue(db, actor, "analytics-recompute-all", {}, dry_run=False, reason=reason)
        audit(db, actor, "results.rebuild", "all", after={"execution_id": execution_id}, reason=reason)
        db.commit()
        return RebuildStarted(execution_id=execution_id, dispatched=True)
    if scope != "family" or account_id is None or db.get(User, account_id) is None:
        raise ValueError("Choose an existing family or all families")
    if not try_claim_recompute(db, account_id):
        raise RebuildRefused("A rebuild is already running")
    claimed_at = db.scalar(select(AnalyticsRecomputeStatus.started_at).where(
        AnalyticsRecomputeStatus.user_id == account_id))
    sync_registry(db)
    execution_id = start_execution(db, "analytics-recompute-family", triggered_by=f"admin:{actor.id}",
                                   params={"account_id": str(account_id)})
    audit(db, actor, "results.rebuild", str(account_id), after={"execution_id": execution_id}, reason=reason)
    db.commit()
    try:
        dispatched = _build_dispatcher().dispatch(account_id)
    except Exception:
        dispatched = False
    if not dispatched:
        # Clear only our claim, never a newer replacement claim.
        db.execute(update(AnalyticsRecomputeStatus).where(AnalyticsRecomputeStatus.user_id == account_id,
                   AnalyticsRecomputeStatus.started_at == claimed_at).values(started_at=None))
        end_execution(db, execution_id, exit_code=1, output="Rebuild could not be dispatched")
        db.commit()
    return RebuildStarted(execution_id=execution_id, dispatched=dispatched)


def stuck_claims(db: Session, now: datetime, *, older_than_minutes: int = 30) -> list[StuckClaim]:
    if older_than_minutes < 1:
        raise ValueError("Claim age must be positive")
    return [StuckClaim(account_id=row.user_id, account_label=f"Family {str(row.user_id)[:8]}", started_at=row.started_at)
            for row in db.scalars(select(AnalyticsRecomputeStatus).where(
                AnalyticsRecomputeStatus.started_at < now - timedelta(minutes=older_than_minutes))
                .order_by(AnalyticsRecomputeStatus.started_at, AnalyticsRecomputeStatus.user_id))]


def release(db: Session, actor: AdminUser, account_id: uuid.UUID, *, reason: str) -> None:
    _authorize(db, actor, reason)
    run_now._lock(db)
    row = db.scalar(select(AnalyticsRecomputeStatus).where(AnalyticsRecomputeStatus.user_id == account_id)
                    .with_for_update().execution_options(populate_existing=True))
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=30)
    if row is None or row.started_at is None or _utc(row.started_at) >= cutoff:
        raise RebuildRefused("Only a stuck claim can be released")
    before = row.started_at
    for execution in db.scalars(select(JobExecution).where(
            JobExecution.job == "analytics-recompute-family", JobExecution.status == "running")):
        if execution.params.get("account_id") == str(account_id):
            end_execution(db, execution.id, exit_code=1, output="Stuck rebuild claim released by admin")
    row.started_at = None
    row.generation += 1
    audit(db, actor, "results.release", str(account_id), before={"started_at": before.isoformat()},
          after={"started_at": None}, reason=reason)
    db.commit()
