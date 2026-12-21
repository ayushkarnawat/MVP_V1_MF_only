import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.models.admin import AdminSession, AdminUser
from app.services.admin.crypto import hash_code
from app.services.settings import get_setting


ADMIN_COOKIE = "__Host-admin_session"
IDLE_MINUTES_KEY = "admin.session_idle_minutes"
MAX_HOURS_KEY = "admin.session_max_hours"


def set_cookie(response: Response, token: str) -> None:
    response.set_cookie(ADMIN_COOKIE, token, httponly=True, secure=True, samesite="strict", path="/")


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _max_age(db: Session, now: datetime) -> timedelta:
    return timedelta(hours=get_setting(db, MAX_HOURS_KEY, 8, on=now.astimezone(ZoneInfo("Asia/Kolkata")).date()))


def _within_limits(db: Session, row: AdminSession, now: datetime) -> bool:
    on = now.astimezone(ZoneInfo("Asia/Kolkata")).date()
    idle = timedelta(minutes=get_setting(db, IDLE_MINUTES_KEY, 30, on=on))
    return (row.ended_at is None and now < _utc(row.expires_at)
            and now < _utc(row.created_at) + _max_age(db, now)
            and now < _utc(row.last_seen_at) + idle)


def start_pending(db: Session, admin: AdminUser | None, *, ip: str | None,
                  user_agent: str | None, now: datetime) -> tuple[AdminSession | None, str]:
    token = secrets.token_urlsafe(32)
    if admin is None:
        return None, token
    now = _utc(now)
    db.flush()
    row = AdminSession(admin_id=admin.id, token_hash=_hash_token(token), stage="email",
                       created_at=now, last_seen_at=now, expires_at=now + _max_age(db, now),
                       ip_hash=hash_code("ip:" + ip) if ip is not None else None, user_agent=user_agent)
    db.add(row)
    db.flush()
    return row, token


def resolve(db: Session, token: str, *, now: datetime, touch: bool) -> AdminSession | None:
    now = _utc(now)
    row = db.scalar(select(AdminSession).join(AdminUser, AdminUser.id == AdminSession.admin_id)
                    .where(AdminSession.token_hash == _hash_token(token), AdminUser.status == "active",
                           AdminSession.ended_at.is_(None)).execution_options(populate_existing=True))
    if row is None or not _within_limits(db, row, now):
        return None
    if touch:
        row.last_seen_at = now
        db.flush()
    return row


def promote(db: Session, session: AdminSession, stage: str, *, now: datetime) -> str:
    if stage != "active":
        raise ValueError("Admin sessions can only advance from email to active")
    now = _utc(now)
    db.flush()
    old = db.scalar(select(AdminSession).join(AdminUser, AdminUser.id == AdminSession.admin_id)
                    .where(AdminSession.id == session.id, AdminUser.status == "active")
                    .with_for_update().execution_options(populate_existing=True))
    if old is None or old.stage != "email" or not _within_limits(db, old, now):
        raise ValueError("Admin session cannot be promoted")
    ended = db.execute(update(AdminSession).where(AdminSession.id == old.id, AdminSession.ended_at.is_(None))
                       .values(ended_at=now, end_reason="promoted").execution_options(synchronize_session=False))
    if ended.rowcount != 1:
        raise ValueError("Admin session cannot be promoted")
    db.refresh(old, attribute_names=["ended_at", "end_reason"])
    token = secrets.token_urlsafe(32)
    db.add(AdminSession(admin_id=old.admin_id, token_hash=_hash_token(token), stage="active",
                        created_at=old.created_at, last_seen_at=now, expires_at=old.expires_at,
                        ip_hash=old.ip_hash, user_agent=old.user_agent))
    db.flush()
    return token


def _end(db: Session, predicate: ColumnElement[bool], reason: str) -> int:
    ids = db.scalars(update(AdminSession).where(predicate, AdminSession.ended_at.is_(None))
                     .values(ended_at=datetime.now(timezone.utc), end_reason=reason)
                     .returning(AdminSession.id).execution_options(synchronize_session=False)).all()
    for session_id in ids:
        row = db.get(AdminSession, session_id)
        if row is not None:
            db.expire(row, attribute_names=["ended_at", "end_reason"])
    return len(ids)


def revoke(db: Session, session_id: uuid.UUID, reason: str) -> None:
    _end(db, AdminSession.id == session_id, reason)


def revoke_all_for(db: Session, admin_id: uuid.UUID, reason: str) -> int:
    return _end(db, AdminSession.admin_id == admin_id, reason)
