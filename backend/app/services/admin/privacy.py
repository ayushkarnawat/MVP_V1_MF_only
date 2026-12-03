"""Audited privacy requests and completion after committed account erasure."""
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog, AdminUser
from app.models.admin_modules import PrivacyRequest
from app.models.user import User
from app.services.admin import user_data
from app.services.admin.audit import _lock_writer, audit, audit_system
from app.services.admin.crypto import redact
from app.services.admin.job_recording import _utc
from app.services.admin.roles import has_permission
from app.services.auth.account_deletion import schedule_account_deletion
from app.services.auth.head_change import undo_window_open_until
from app.services.settings import get_setting

Kind = Literal["access", "correction", "erasure", "consent_withdrawal", "grievance"]
KINDS = {"access", "correction", "erasure", "consent_withdrawal", "grievance"}


class SelfApprovalRefused(PermissionError):
    def __init__(self):
        super().__init__("You logged this request, so another Owner must approve it.")


class RequestView(BaseModel):
    id: uuid.UUID
    account_id: uuid.UUID
    account_label: str
    kind: str
    detail: str
    received_at: datetime
    due_at: datetime
    status: str
    closed_at: datetime | None
    download_approved: bool = False
    download_status: str | None = None
    logged_by: uuid.UUID | None = None
    approved_by: uuid.UUID | None = None


def rows(db: Session, *, status: str | None = None) -> list[RequestView]:
    if status is not None and status not in {"open", "export_ready", "in_grace", "done", "rejected"}:
        raise ValueError("Invalid status")
    query = select(PrivacyRequest).order_by(PrivacyRequest.due_at, PrivacyRequest.id)
    if status:
        query = query.where(PrivacyRequest.status == status)
    return [view(row, db=db) for row in db.scalars(query)]


def view(row: PrivacyRequest, *, db: Session | None = None) -> RequestView:
    approval = _download_approval(db, row) if db is not None and row.kind == "access" else None
    logged = _event(db, "privacy.log_request", row.id) if db is not None else None
    fields = {k:getattr(row, k) for k in ("id", "account_id", "account_label", "kind", "received_at", "due_at", "status", "closed_at")}
    return RequestView(**fields, detail=redact(row.detail), download_approved=approval is not None,
        download_status="Waiting for an Owner's approval" if row.kind == "access" and row.status in {"open", "export_ready"} and approval is None else None,
        logged_by=logged.actor_id if logged is not None else None,
        approved_by=approval.actor_id if approval is not None else None)


@contextmanager
def _change(db: Session, actor: AdminUser, reason: str):
    try:
        if not reason.strip():
            raise ValueError("A reason is required")
        _lock_writer(db)
        actor = db.scalar(select(AdminUser).where(AdminUser.id == actor.id).with_for_update().execution_options(populate_existing=True))
        if actor is None or actor.status != "active" or not has_permission(actor.role, "privacy.manage"):
            raise PermissionError("Permission denied")
        yield actor
        db.commit()
    except Exception:
        db.rollback()
        raise


def _request(db: Session, request_id: uuid.UUID) -> PrivacyRequest:
    row = db.scalar(select(PrivacyRequest).where(PrivacyRequest.id == request_id).with_for_update().execution_options(populate_existing=True))
    if row is None:
        raise LookupError("Request not found")
    return row


def log_request(db: Session, actor: AdminUser, *, account_id: uuid.UUID, kind: Kind,
                detail: str, received_at: datetime, reason: str) -> PrivacyRequest:
    with _change(db, actor, reason) as actor:
        if kind not in KINDS or not detail.strip() or len(detail) > 4000:
            raise ValueError("Invalid request")
        if db.get(User, account_id) is None:
            raise LookupError("Account not found")
        days = get_setting(db, "privacy.due_days", 30)
        if type(days) is not int or not 1 <= days <= 90:
            raise ValueError("Invalid due period")
        row = PrivacyRequest(account_id=account_id, account_label=f"Family {str(account_id)[:8]}",
            kind=kind, detail=detail.strip(), received_at=_utc(received_at), due_at=_utc(received_at)+timedelta(days=days), status="open", record={})
        db.add(row)
        db.flush()
        audit(db, actor, "privacy.log_request", str(row.id), after={"kind":kind, "due_at":row.due_at.isoformat()}, reason=reason)
    return row


def start_erasure(db: Session, actor: AdminUser, request_id: uuid.UUID, *, confirm: str, reason: str) -> None:
    with _change(db, actor, reason) as actor:
        # Same account-first lock order as the customer deletion and head-change paths.
        located = db.get(PrivacyRequest, request_id)
        if located is None:
            raise LookupError("Request not found")
        user = db.scalar(select(User).where(User.id == located.account_id).with_for_update().execution_options(populate_existing=True))
        row = _request(db, request_id)
        if row.kind != "erasure" or row.status != "open" or confirm != row.account_label:
            raise ValueError("Erasure confirmation required")
        if user is None:
            raise LookupError("Account not found")
        if undo_window_open_until(db, user) is not None:
            raise ValueError("Head-change undo window is open")
        row.status = "in_grace"
        row.record = {**row.record, "erasure_started_at":datetime.now(timezone.utc).isoformat()}
        audit(db, actor, "privacy.start_erasure", str(row.id), after={"status":"in_grace"}, reason=reason)
        if not user.pending_deletion:
            schedule_account_deletion(db, user, reason="other")


def _event(db: Session, action: str, request_id: uuid.UUID) -> AdminAuditLog | None:
    return db.scalar(select(AdminAuditLog).where(AdminAuditLog.action == action,
        AdminAuditLog.target == str(request_id)).order_by(AdminAuditLog.id.desc()).limit(1))


def _download_approval(db: Session, row: PrivacyRequest) -> AdminAuditLog | None:
    logged = _event(db, "privacy.log_request", row.id)
    approval = _event(db, "privacy.approve_download", row.id)
    if logged is None or approval is None or approval.actor_id == logged.actor_id:
        return None
    owner = db.get(AdminUser, approval.actor_id, populate_existing=True)
    if owner is None or owner.status != "active" or owner.role != "owner":
        return None
    return approval


def approve_download(db: Session, actor: AdminUser, request_id: uuid.UUID, *, reason: str) -> None:
    with _change(db, actor, reason) as actor:
        row = _request(db, request_id)
        if actor.role != "owner":
            raise PermissionError("An Owner must approve")
        if row.kind != "access" or row.status not in {"open", "export_ready"}:
            raise ValueError("Access request must be open")
        logged = _event(db, "privacy.log_request", row.id)
        if logged is None:
            raise PermissionError("Permission denied")
        if logged.actor_id == actor.id:
            raise SelfApprovalRefused()
        if _download_approval(db, row) is not None:
            raise ValueError("Request already used or approved")
        audit(db, actor, "privacy.approve_download", str(row.id), after={"approved":True}, reason=reason)


def export(db: Session, actor: AdminUser, request_id: uuid.UUID, *, reason: str) -> bytes:
    with _change(db, actor, reason) as actor:
        row = _request(db, request_id)
        if row.kind != "access" or row.status not in {"open", "export_ready"}:
            raise ValueError("Access request must be open")
        approval = _download_approval(db, row)
        if approval is None:
            raise PermissionError("An approved request is required")
        content = user_data.export_bytes(db, row.account_id)
        row.status = "export_ready"
        row.record = {**row.record, "exported_at":datetime.now(timezone.utc).isoformat()}
        audit(db, actor, "privacy.export", str(row.id), after={"bytes":len(content), "status":"export_ready", "approval_id":approval.id}, reason=reason)
    return content


def close_request(db: Session, actor: AdminUser, request_id: uuid.UUID, *, reason: str) -> None:
    with _change(db, actor, reason) as actor:
        row = _request(db, request_id)
        if row.kind == "erasure" or row.status in {"done", "rejected", "in_grace"} or (row.kind == "access" and row.status != "export_ready"):
            raise ValueError("Request is not ready to close")
        row.status, row.closed_at = "done", datetime.now(timezone.utc)
        audit(db, actor, "privacy.close", str(row.id), after={"status":"done"}, reason=reason)


def close_completed_erasures(db: Session, now: datetime) -> int:
    try:
        _lock_writer(db)
        count = 0
        for row in db.scalars(select(PrivacyRequest).where(PrivacyRequest.kind == "erasure", PrivacyRequest.status == "in_grace").with_for_update()):
            if not user_data.remaining_account_rows(db, row.account_id):
                row.status, row.closed_at = "done", _utc(now)
                row.record = {**row.record, "erasure_completed_at":_utc(now).isoformat()}
                audit_system(db, "privacy.erasure_completed", str(row.id), after={"status":"done"}, reason="Account cascade completed")
                count += 1
        db.commit()
        return count
    except Exception:
        db.rollback()
        raise
