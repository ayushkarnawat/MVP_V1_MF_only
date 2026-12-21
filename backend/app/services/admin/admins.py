import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import AdminSession, AdminUser, AdminAuditLog
from app.services.admin import session
from app.services.admin.audit import audit
from app.services.admin.roles import PERMISSIONS, has_permission
from app.services.admin.signin import _lock, normalize_email
from app.services.auth.email_provider import EmailSendError, NoEmailProviderConfiguredError, get_email_provider


logger = logging.getLogger(__name__)


class AdminError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


@contextmanager
def _change(db: Session, actor: AdminUser, reason: str) -> Iterator[AdminUser]:
    try:
        if not reason.strip():
            raise AdminError(400, "reason_required")
        _lock(db)
        current = db.scalar(select(AdminUser).where(AdminUser.id == actor.id).with_for_update()
                            .execution_options(populate_existing=True))
        if current is None or current.status != "active" or not has_permission(current.role, "admins.manage"):
            raise AdminError(403, "permission_denied")
        yield current
        db.commit()
    except Exception:
        db.rollback()
        raise


def _target(db: Session, admin_id: uuid.UUID) -> AdminUser:
    row = db.scalar(select(AdminUser).where(AdminUser.id == admin_id).with_for_update()
                    .execution_options(populate_existing=True))
    if row is None:
        raise AdminError(404, "admin_not_found")
    return row


def _role(role: str) -> None:
    if role not in PERMISSIONS:
        raise AdminError(400, "invalid_role")


def _protect_owner(db: Session, actor: AdminUser, target: AdminUser) -> None:
    if actor.id == target.id:
        raise AdminError(403, "cannot_change_self")
    if target.role == "owner" and target.status == "active":
        owners = db.scalar(select(func.count()).select_from(AdminUser)
                           .where(AdminUser.role == "owner", AdminUser.status == "active"))
        if owners <= 1:
            raise AdminError(403, "last_owner")


def _snapshot(admin: AdminUser) -> dict[str, str]:
    return {"role": admin.role, "status": admin.status}


def _owner_emails(db: Session) -> list[str]:
    return list(db.scalars(select(AdminUser.email).where(AdminUser.role == "owner", AdminUser.status == "active")))


def _notify(addresses: list[str], subject: str, body: str) -> None:
    try:
        provider = get_email_provider()
    except NoEmailProviderConfiguredError:
        logger.error("Admin notification provider is unavailable")
        return
    for address in addresses:
        try:
            provider.send_email(to=address, subject=subject, body=body)
        except EmailSendError:
            logger.error("Admin notification delivery failed")


def _needs_owner_approval(db: Session) -> bool:
    return db.scalar(select(func.count()).select_from(AdminUser).where(
        AdminUser.role == "owner", AdminUser.status == "active")) >= 2


def _propose_owner(db: Session, actor: AdminUser, target: AdminUser, reason: str, *, invited: bool = False) -> None:
    audit(db, actor, "admins.owner_propose", str(target.id), before=_snapshot(target),
          after={"role": "owner", "status": "invited" if invited else target.status}, reason=reason)


def approve_owner(db: Session, actor: AdminUser, row_id: int, *, reason: str) -> AdminUser:
    with _change(db, actor, reason) as actor:
        proposal = db.get(AdminAuditLog, row_id)
        if proposal is None or proposal.action != "admins.owner_propose":
            raise AdminError(404, "owner_proposal_not_found")
        if proposal.actor_id == actor.id:
            raise AdminError(403, "second_owner_required")
        proposer = db.get(AdminUser, proposal.actor_id, populate_existing=True) if proposal.actor_id else None
        if proposer is None or proposer.role != "owner" or proposer.status != "active":
            raise AdminError(403, "active_owner_proposer_required")
        target = _target(db, uuid.UUID(proposal.target))
        if target.id == actor.id:
            raise AdminError(403, "cannot_change_self")
        later = db.scalar(select(AdminAuditLog.id).where(AdminAuditLog.target == proposal.target,
                          AdminAuditLog.action.like("admins.%"), AdminAuditLog.id > proposal.id).limit(1))
        if later is not None or _snapshot(target) != proposal.before:
            raise AdminError(409, "owner_proposal_stale")
        before = _snapshot(target)
        target.role = "owner"
        target.status = proposal.after["status"]
        target.deactivated_at = None
        if target.status == "invited":
            target.invited_at = datetime.now(timezone.utc)
        audit(db, actor, "admins.owner_approve", proposal.target, before=before,
              after={**_snapshot(target), "proposal_id": proposal.id}, reason=reason)
        owners = _owner_emails(db)
    _notify(owners, "Unifolio Owner grant approved", "An independent Owner approved an Owner grant.")
    return target


def invite_admin(db: Session, actor: AdminUser, *, email: str, name: str, role: str, reason: str) -> AdminUser:
    with _change(db, actor, reason) as actor:
        _role(role)
        try:
            email = normalize_email(email)
        except ValueError:
            raise AdminError(400, "invalid_email") from None
        if not name.strip():
            raise AdminError(400, "name_required")
        if db.scalar(select(AdminUser.id).where(AdminUser.email == email)) is not None:
            raise AdminError(409, "admin_exists")
        pending_owner = role == "owner" and _needs_owner_approval(db)
        # An unapproved Owner invitation must have no working sign-in or permissions.
        target = AdminUser(email=email, name=name.strip(), role="reviewer" if pending_owner else role,
                           status="deactivated" if pending_owner else "invited", invited_by=actor.id)
        db.add(target)
        db.flush()
        audit(db, actor, "admins.invite", str(target.id), after=_snapshot(target), reason=reason)
        if pending_owner:
            _propose_owner(db, actor, target, reason, invited=True)
        owners = _owner_emails(db)
    _notify(owners, f"Unifolio admin added: {role}", f"An admin was invited with the {role} role.")
    return target


def change_role(db: Session, actor: AdminUser, admin_id: uuid.UUID, role: str, *, reason: str) -> AdminUser:
    with _change(db, actor, reason) as actor:
        _role(role)
        target = _target(db, admin_id)
        if actor.id == target.id:
            raise AdminError(403, "cannot_change_self")
        if role != "owner":
            _protect_owner(db, actor, target)
        before = _snapshot(target)
        if role == "owner" and target.role != "owner" and _needs_owner_approval(db):
            _propose_owner(db, actor, target, reason)
        else:
            target.role = role
            audit(db, actor, "admins.role", str(target.id), before=before, after=_snapshot(target), reason=reason)
        owners = _owner_emails(db)
    _notify(owners, f"Unifolio admin role changed: {role}", f"An admin's role was changed to {role}.")
    return target


def deactivate_admin(db: Session, actor: AdminUser, admin_id: uuid.UUID, *, reason: str) -> AdminUser:
    with _change(db, actor, reason) as actor:
        target = _target(db, admin_id)
        _protect_owner(db, actor, target)
        before = _snapshot(target)
        target.status = "deactivated"
        target.deactivated_at = datetime.now(timezone.utc)
        session.revoke_all_for(db, target.id, reason)
        audit(db, actor, "admins.deactivate", str(target.id), before=before, after=_snapshot(target), reason=reason)
    return target


def reset_second_factor(db: Session, actor: AdminUser, admin_id: uuid.UUID, *, reason: str) -> AdminUser:
    with _change(db, actor, reason) as actor:
        target = _target(db, admin_id)
        _protect_owner(db, actor, target)
        if target.status == "deactivated":
            raise AdminError(409, "admin_deactivated")
        before = _snapshot(target)
        target.status = "invited"
        target.invited_at = datetime.now(timezone.utc)
        target.failed_attempts = 0
        target.locked_until = None
        session.revoke_all_for(db, target.id, reason)
        audit(db, actor, "admins.reset_signin", str(target.id), before=before, after=_snapshot(target), reason=reason)
        email = target.email
    _notify([email], "Your Unifolio admin sign-in was reset", "Sign in with a new email code. Your previous sessions have ended.")
    return target


def revoke_admin_session(db: Session, actor: AdminUser, session_id: uuid.UUID, *, reason: str) -> None:
    with _change(db, actor, reason) as actor:
        row = db.get(AdminSession, session_id, populate_existing=True)
        if row is None:
            raise AdminError(404, "session_not_found")
        before = {"ended": row.ended_at is not None}
        session.revoke(db, row.id, reason)
        audit(db, actor, "admins.revoke_session", str(row.id), before=before, after={"ended": True}, reason=reason)
