"""Thirty-minute grants, stored as immutable audit events."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog, AdminUser
from app.models.user import User
from app.services.admin.admins import _notify, _owner_emails
from app.services.admin.audit import _lock_writer, audit
from app.services.admin.job_recording import _utc
from app.services.admin.roles import has_permission


class ApprovalExpired(PermissionError):
    def __init__(self):
        super().__init__("This approval has expired. Ask for access again.")


class Grant(BaseModel):
    account_id: uuid.UUID
    request_id: uuid.UUID
    expires_at: datetime


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _actor(db: Session, actor: AdminUser) -> AdminUser:
    current = db.get(AdminUser, actor.id, populate_existing=True)
    if current is None or current.status != "active" or not has_permission(current.role, "users.support"):
        raise PermissionError("Permission denied")
    return current


def _events(db: Session, action: str, target: str) -> list[AdminAuditLog]:
    return list(db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == action,
        AdminAuditLog.target == target).order_by(AdminAuditLog.id.desc())))


def request(db: Session, actor: AdminUser, account_id: uuid.UUID, *, ticket: str, reason: str,
            minutes: Literal[30]) -> uuid.UUID:
    try:
        if type(minutes) is not int or minutes != 30 or not ticket.strip() or not reason.strip():
            raise ValueError("Ticket, reason and exactly 30 minutes are required")
        _lock_writer(db)
        actor = _actor(db, actor)
        if db.get(User, account_id) is None:
            raise LookupError("Account not found")
        request_id = uuid.uuid4()
        audit(db, actor, "breakglass.request", str(request_id), after={"account_id":str(account_id),
            "ticket":ticket.strip(), "minutes":30}, reason=reason)
        db.commit()
        return request_id
    except Exception:
        db.rollback()
        raise


def approve(db: Session, owner: AdminUser, request_id: uuid.UUID, *, reason: str) -> None:
    try:
        if not reason.strip():
            raise ValueError("A reason is required")
        _lock_writer(db)
        owner = _actor(db, owner)
        if not has_permission(owner.role, "breakglass.grant"):
            raise PermissionError("An Owner must approve")
        rows = _events(db, "breakglass.request", str(request_id))
        if not rows:
            raise LookupError("Request not found")
        pending = rows[0]
        requester = db.get(AdminUser, pending.actor_id, populate_existing=True)
        if requester is None or requester.status != "active" or not has_permission(requester.role, "users.support"):
            raise PermissionError("Requester is no longer active")
        if _events(db, "breakglass.approve", str(request_id)) or _events(db, "breakglass.open", str(request_id)):
            raise ValueError("Request already used or approved")
        audit(db, owner, "breakglass.approve", str(request_id), after={"approved":True}, reason=reason)
        db.commit()
    except Exception:
        db.rollback()
        raise


def _approved(db: Session, pending: AdminAuditLog, requester: AdminUser) -> bool:
    if has_permission(requester.role, "breakglass.grant"):
        return True
    approvals = _events(db, "breakglass.approve", pending.target)
    if not approvals:
        return False
    owner = db.get(AdminUser, approvals[0].actor_id, populate_existing=True)
    return owner is not None and owner.status == "active" and has_permission(owner.role, "breakglass.grant")


def _pending(db: Session, actor: AdminUser, account_id: uuid.UUID) -> AdminAuditLog | None:
    return next((r for r in db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "breakglass.request",
        AdminAuditLog.actor_id == actor.id).order_by(AdminAuditLog.id.desc()))
        if r.after.get("account_id") == str(account_id)), None)


def active_grant(db: Session, actor: AdminUser, account_id: uuid.UUID, now: datetime) -> Grant | None:
    try:
        actor = _actor(db, actor)
    except PermissionError:
        return None
    if db.get(User, account_id) is None:
        return None
    pending = _pending(db, actor, account_id)
    if pending is None or not _approved(db, pending, actor):
        return None
    opened = _events(db, "breakglass.open", pending.target)
    if not opened or opened[0].actor_id != actor.id:
        return None
    expiry = _utc(datetime.fromisoformat(opened[0].after["expires_at"]))
    if not _utc(opened[0].at) <= _utc(now) < expiry:
        return None
    return Grant(account_id=account_id, request_id=uuid.UUID(pending.target), expires_at=expiry)


def open(db: Session, actor: AdminUser, account_id: uuid.UUID) -> Grant:
    try:
        _lock_writer(db)
        actor = _actor(db, actor)
        pending = _pending(db, actor, account_id)
        if pending is None or not _approved(db, pending, actor) or db.get(User, account_id) is None:
            raise PermissionError("An approved request is required")
        if _events(db, "breakglass.open", pending.target):
            grant = active_grant(db, actor, account_id, _now())
            if grant is None:
                raise PermissionError("Grant has expired")
            db.commit()
            return grant
        now = _utc(_now())
        approvals = _events(db, "breakglass.approve", pending.target)
        approved_at = approvals[0].at if approvals else pending.at
        if now >= _utc(approved_at) + timedelta(hours=24):
            raise ApprovalExpired()
        expires_at = now + timedelta(minutes=30)
        audit(db, actor, "breakglass.open", pending.target,
            after={"account_id":str(account_id), "expires_at":expires_at.isoformat()}, reason=pending.reason)
        addresses = _owner_emails(db)
        db.commit()
    except Exception:
        db.rollback()
        raise
    _notify(addresses, "Break-glass access opened", f"{actor.name} opened read-only access to Family {str(account_id)[:8]} for ticket {pending.after['ticket']}. Expires at {expires_at.isoformat()}.")
    return Grant(account_id=account_id, request_id=uuid.UUID(pending.target), expires_at=expires_at)
