"""Masked support projections and reasoned, audited account actions."""
import re
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import AdminUser
from app.models.admin_modules import AdminNote
from app.models.auth import AuthIdentity, AuthRequestGuard, Session as UserSession
from app.models.consent import ConsentRecord
from app.models.enums import AuthIdentityProvider
from app.models.imports import Import
from app.models.notifications import NotificationDelivery
from app.models.user import HouseholdMember, User
from app.services.admin.audit import _lock_writer, audit
from app.services.admin.crypto import redact
from app.services.admin.job_recording import _utc
from app.services.admin.roles import has_permission
from app.services.auth import head_change, request_guard
from app.services.auth.account_deletion import reactivate_account, schedule_account_deletion
from app.services.auth.head_change import undo_window_open_until
from app.services.auth.otp import create_otp_request
from app.services.import_.coverage import source_of

Channel = Literal["email", "phone"]


class UserHit(BaseModel):
    account_id: uuid.UUID
    email_masked: str | None
    phone_last4: str
    id_short: str


class MemberView(BaseModel):
    id: uuid.UUID
    name: str
    route: Literal["CAS", "MF Central", "CAS and MF Central", "None yet"]


class ImportView(BaseModel):
    id: uuid.UUID
    member_id: uuid.UUID
    route: str | None
    status: str
    uploaded_at: datetime
    statement_to_date: str | None
    error_code: str | None


class ConsentView(BaseModel):
    action: str
    purpose: str
    document_type: str
    document_version: str
    at: datetime


class EmailView(BaseModel):
    kind: str
    status: str
    sent_at: datetime | None


class SigninView(BaseModel):
    method: str
    created_at: datetime
    last_active_at: datetime
    expires_at: datetime


class GuardView(BaseModel):
    channel: Channel
    attempts: int
    last_at: datetime | None


class NoteView(BaseModel):
    id: uuid.UUID
    note: str
    by_admin_id: uuid.UUID
    at: datetime


class AccountView(UserHit):
    account_label: str
    phone_masked: str
    created_at: datetime
    pending_deletion: bool
    deletion_scheduled_at: datetime | None
    members: list[MemberView]
    imports: list[ImportView]
    consents: list[ConsentView]
    emails: list[EmailView]
    signins: list[SigninView]
    guard_locks: list[GuardView]
    notes: list[NoteView]


def _email(value: str | None) -> str | None:
    if not value or "@" not in value:
        return None
    local, domain = value.rsplit("@", 1)
    return ".".join(p[:1] + "•" * max(len(p)-1, 1) for p in local.split(".")) + "@" + domain


def _hit(user: User) -> UserHit:
    return UserHit(account_id=user.id, email_masked=_email(user.email), phone_last4=user.phone_number[-4:],
                   id_short=f"{str(user.id)[:4]}…{str(user.id)[-4:]}")


def search(db: Session, q: str, *, limit: int | None = 100) -> list[UserHit]:
    q = q.strip()
    if len(q) < 2 or len(q) > 200 or re.search(r"[A-Z]{5}[0-9]{4}[A-Z]", q, re.I):
        return []
    if not re.fullmatch(r"[A-Za-z0-9@.+ -]+", q):
        return []
    email_match = User.email.icontains(q, autoescape=True)
    digits = re.sub(r"\D", "", q)
    phone_match = User.phone_number.endswith(digits, autoescape=True) if len(digits) >= 4 and not re.search(r"[A-Za-z@]", q) else False
    # fix/admin-rc7: also a family member's name and a full account ID (the page's hint names both).
    name_match = User.id.in_(select(HouseholdMember.user_id).where(HouseholdMember.name.icontains(q, autoescape=True)))
    try:
        id_match = User.id == uuid.UUID(q)
    except ValueError:
        id_match = False
    rows = db.scalars(select(User).where(or_(email_match, phone_match, name_match, id_match))
                      .order_by(User.created_at, User.id).limit(limit))
    return [_hit(row) for row in rows]


def _account(db: Session, account_id: uuid.UUID) -> User:
    user = db.scalar(select(User).where(User.id == account_id).with_for_update()
                     .execution_options(populate_existing=True))
    if user is None:
        raise LookupError("Account not found")
    return user


def _identifier(db: Session, user: User, channel: Channel, *, verified: bool = False) -> str:
    if channel not in ("phone", "email"):
        raise ValueError("Unknown channel")
    value = user.phone_number if channel == "phone" else user.email
    if not value:
        raise ValueError("Account has no destination for this channel")
    if verified:
        providers = [AuthIdentityProvider.PHONE_OTP] if channel == "phone" else [AuthIdentityProvider.EMAIL_OTP, AuthIdentityProvider.GOOGLE]
        identity = db.scalar(select(AuthIdentity).where(AuthIdentity.user_id == user.id,
            AuthIdentity.provider.in_(providers), AuthIdentity.identifier_verified_at.is_not(None),
            or_(AuthIdentity.provider_subject == value, AuthIdentity.email == value)))
        if identity is None:
            raise ValueError("Verified sign-in destination required")
    return value


def account(db: Session, account_id: uuid.UUID) -> AccountView:
    user = db.get(User, account_id)
    if user is None:
        raise LookupError("Account not found")
    members = db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == account_id).order_by(HouseholdMember.created_at, HouseholdMember.id)).all()
    imports = db.scalars(select(Import).where(Import.household_member_id.in_([m.id for m in members])).order_by(Import.uploaded_at.desc(), Import.id)).all()
    routes = {m.id: {source_of(i) for i in imports if i.household_member_id == m.id and i.confirmed_at is not None} - {None} for m in members}
    route_names = {frozenset():"None yet", frozenset({"cas"}):"CAS", frozenset({"mfcentral"}):"MF Central", frozenset({"cas", "mfcentral"}):"CAS and MF Central"}
    guards = []
    if settings.auth_guard_secret:
        for channel in ("email", "phone"):
            value = user.email if channel == "email" else user.phone_number
            if value:
                digest = request_guard._digest(settings.auth_guard_secret, channel, request_guard._canonical_identifier(value, channel))
                rows = db.scalars(select(AuthRequestGuard).where(AuthRequestGuard.identifier_hash == digest)).all()
                guards.append(GuardView(channel=channel, attempts=len(rows), last_at=max((_utc(r.created_at) for r in rows), default=None)))
    return AccountView(**_hit(user).model_dump(), account_label=f"Family {str(user.id)[:8]}",
        phone_masked=f"+91 ••••• ••{user.phone_number[-4:]}", created_at=user.created_at,
        pending_deletion=user.pending_deletion, deletion_scheduled_at=user.deletion_scheduled_at,
        members=[MemberView(id=m.id, name=redact(m.name), route=route_names[frozenset(routes[m.id])]) for m in members],
        imports=[ImportView(id=i.id, member_id=i.household_member_id, route=route_names.get(frozenset({source_of(i)})),
            status=i.status.value, uploaded_at=i.uploaded_at, statement_to_date=i.statement_to_date.isoformat() if i.statement_to_date else None,
            error_code=redact(i.error_code) if i.error_code else None) for i in imports],
        consents=[ConsentView(action=r.action.value, purpose=r.purpose_code.value, document_type=r.document_type.value,
            document_version=r.document_version, at=r.recorded_at) for r in db.scalars(select(ConsentRecord).where(ConsentRecord.user_id == user.id).order_by(ConsentRecord.recorded_at, ConsentRecord.id))],
        emails=[EmailView(kind=r.kind, status=r.status, sent_at=r.sent_at) for r in db.scalars(select(NotificationDelivery).where(NotificationDelivery.account_id == user.id).order_by(NotificationDelivery.created_at.desc(), NotificationDelivery.id))],
        signins=[SigninView(method=r.auth_method.value, created_at=r.created_at, last_active_at=r.last_active_at, expires_at=r.expires_at)
            for r in db.scalars(select(UserSession).where(UserSession.user_id == user.id).order_by(UserSession.created_at.desc(), UserSession.id))],
        guard_locks=guards, notes=[NoteView(id=r.id, note=redact(r.note), by_admin_id=r.by_admin_id, at=r.at)
            for r in db.scalars(select(AdminNote).where(AdminNote.account_id == user.id).order_by(AdminNote.at.desc(), AdminNote.id))])


@contextmanager
def _change(db: Session, actor: AdminUser, account_id: uuid.UUID, reason: str):
    try:
        if not reason.strip():
            raise ValueError("A reason is required")
        _lock_writer(db)
        current = db.scalar(select(AdminUser).where(AdminUser.id == actor.id).with_for_update().execution_options(populate_existing=True))
        if current is None or current.status != "active" or not has_permission(current.role, "users.support"):
            raise PermissionError("Permission denied")
        yield current, _account(db, account_id)
        db.commit()
    except Exception:
        db.rollback()
        raise


def resend_code(db: Session, actor: AdminUser, account_id: uuid.UUID, *, channel: Channel, reason: str) -> None:
    with _change(db, actor, account_id, reason) as (actor, user):
        destination = _identifier(db, user, channel, verified=True)
        if user.pending_deletion:
            raise ValueError("Account is pending deletion")
        audit(db, actor, "users.resend_code", str(user.id), after={"channel":channel}, reason=reason)
        create_otp_request(db, destination, channel="sms" if channel == "phone" else "email", purpose="login", commit=False)


def unlock(db: Session, actor: AdminUser, account_id: uuid.UUID, *, channel: Channel, reason: str) -> None:
    with _change(db, actor, account_id, reason) as (actor, user):
        count = request_guard.unlock_identifier(db, _identifier(db, user, channel), channel)
        audit(db, actor, "users.unlock", str(user.id), after={"channel":channel, "removed":count}, reason=reason)


def request_deletion(db: Session, actor: AdminUser, account_id: uuid.UUID, *, reason: str) -> None:
    with _change(db, actor, account_id, reason) as (actor, user):
        if user.pending_deletion or undo_window_open_until(db, user) is not None:
            raise ValueError("Deletion is already pending or the head-change undo window is open")
        audit(db, actor, "users.request_deletion", str(user.id), after={"pending_deletion":True}, reason=reason)
        schedule_account_deletion(db, user, reason="other", feedback=None)


def restore_in_grace(db: Session, actor: AdminUser, account_id: uuid.UUID, *, reason: str) -> None:
    with _change(db, actor, account_id, reason) as (actor, user):
        if not user.pending_deletion or user.deletion_scheduled_at is None or _utc(user.deletion_scheduled_at) <= datetime.now(timezone.utc):
            raise ValueError("Account is not inside its deletion grace period")
        audit(db, actor, "users.restore_in_grace", str(user.id), after={"pending_deletion":False}, reason=reason)
        reactivate_account(db, user)


def reissue_undo_link(db: Session, actor: AdminUser, account_id: uuid.UUID, *, reason: str) -> bool:
    with _change(db, actor, account_id, reason) as (actor, user):
        sent = head_change.reissue_undo_link(db, user, now=datetime.now(timezone.utc))
        audit(db, actor, "users.reissue_undo_link", str(user.id), after={"sent":sent}, reason=reason)
        return sent


def add_note(db: Session, actor: AdminUser, account_id: uuid.UUID, *, note: str, reason: str) -> None:
    with _change(db, actor, account_id, reason) as (actor, user):
        if not note.strip() or len(note) > 2000:
            raise ValueError("A note of 1 to 2000 characters is required")
        db.add(AdminNote(account_id=user.id, note=note.strip(), by_admin_id=actor.id))
        audit(db, actor, "users.add_note", str(user.id), after={"added":True}, reason=reason)
