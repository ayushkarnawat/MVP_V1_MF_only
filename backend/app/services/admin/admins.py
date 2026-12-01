import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import AdminSession, AdminUser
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
        target = AdminUser(email=email, name=name.strip(), role=role, status="invited", invited_by=actor.id)
        db.add(target)
        db.flush()
        audit(db, actor, "admins.invite", str(target.id), after=_snapshot(target), reason=reason)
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
