import hashlib
import hmac
import logging
import re
import secrets
from datetime import datetime, timedelta
from ipaddress import ip_address, ip_network

from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import AdminSession, AdminUser, AdminSigninSource
from app.models.auth import AuthRequestGuard
from app.services.admin import session
from app.services.admin.audit import audit, audit_system
from app.services.settings import get_setting
from app.services.admin.crypto import hash_code, mask_email, mask_ip
from app.services.auth.email_provider import EmailSendError, NoEmailProviderConfiguredError, get_email_provider


logger = logging.getLogger(__name__)


class SigninError(Exception):
    def __init__(self, status_code: int, detail: str, retry_after: int | None = None):
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after
        super().__init__(detail)


def _locked_error(admin: AdminUser, now: datetime) -> SigninError:
    # 423 + Retry-After so the page can say "locked, try again in N minutes" instead of
    # "wrong code" (orchestrator decision, 4 Dec 2026). Trade-off: five wrong codes on an
    # address that is a real admin now answer differently from an unknown address, so a
    # caller willing to lock an account can learn that it exists.
    seconds = max(1, int((session._utc(admin.locked_until) - now).total_seconds()))
    return SigninError(423, "locked", retry_after=seconds)


def normalize_email(email: str) -> str:
    email = email.strip().lower()
    if len(email) > 320 or not re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+", email):
        raise ValueError("Invalid email address")
    return email


def _lock(db: Session) -> None:
    # Serialise sign-in state before taking row locks; audit takes its separate lock last.
    connection = db.connection()
    if connection.dialect.name == "postgresql":
        connection.execute(text("SELECT pg_advisory_xact_lock(7002)"))
    elif connection.dialect.name == "sqlite":
        if connection.connection.driver_connection.in_transaction:
            connection.exec_driver_sql("UPDATE admin_audit_log SET id=id WHERE 0")
        else:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
    else:
        raise RuntimeError("Unsupported admin sign-in database dialect")


def _allowed(ip: str | None) -> bool:
    if not settings.admin_ip_allowlist:
        return True
    try:
        address = ip_address(ip)
        return any(address in ip_network(value.strip()) for value in settings.admin_ip_allowlist.split(","))
    except (ValueError, TypeError):
        return False


def _reason(ip: str | None) -> str:
    try:
        return "IP " + mask_ip(ip) if ip else "IP unavailable"
    except ValueError:
        return "IP unavailable"


def _ip_hash(ip: str | None) -> str:
    try:
        address = ip_address(ip).compressed
    except (ValueError, TypeError):
        address = "unavailable"
    return hash_code("ip:" + address)


def _source(db: Session, admin: AdminUser, ip: str | None, now: datetime) -> AdminSigninSource:
    key = (admin.id, _ip_hash(ip))
    row = db.get(AdminSigninSource, key, populate_existing=True)
    if row is None:
        row = AdminSigninSource(admin_id=admin.id, ip_hash=key[1], failed_attempts=0)
        db.add(row)
        db.flush()
    if row.locked_until is not None and session._utc(row.locked_until) <= now:
        row.locked_until = None
        row.failed_attempts = 0
    return row


def _account_locked(admin: AdminUser, now: datetime) -> bool:
    if admin.locked_until is not None and session._utc(admin.locked_until) <= now:
        admin.locked_until = None
        admin.failed_attempts = 0
    return admin.locked_until is not None


def _reserve_code_email(db: Session, admin: AdminUser, now: datetime) -> bool:
    identifier = hash_code("admin-code-email:" + str(admin.id))
    count = db.scalar(select(func.count()).select_from(AuthRequestGuard).where(
        AuthRequestGuard.identifier_hash == identifier,
        AuthRequestGuard.route == "admin_code_email",
        AuthRequestGuard.created_at > now - timedelta(minutes=10)))
    if count >= 5:
        return False
    # Reserve before delivery, so failures and concurrent workers cannot bypass the cap.
    db.add(AuthRequestGuard(ip_hash=hash_code(secrets.token_urlsafe(32)), identifier_hash=identifier,
                           route="admin_code_email", outcome="requested", created_at=now))
    db.flush()
    return True


def _limit_address(db: Session, ip: str | None, now: datetime, route: str = "admin_email") -> None:
    try:
        address = ip_address(ip).compressed
    except (ValueError, TypeError):
        address = "unavailable"
    address_hash = hash_code("admin-signin-ip:" + address)
    count = db.scalar(select(func.count()).select_from(AuthRequestGuard).where(
        AuthRequestGuard.ip_hash == address_hash, AuthRequestGuard.route == route,
        AuthRequestGuard.created_at > now - timedelta(minutes=10)))
    if count >= 10:
        db.rollback()
        raise SigninError(429, "rate_limited")
    db.add(AuthRequestGuard(ip_hash=address_hash, identifier_hash=hash_code(secrets.token_urlsafe(32)),
                            route=route, outcome="requested", created_at=now))
    db.flush()


def _eligible(db: Session, admin: AdminUser | None, now: datetime) -> bool:
    if admin is None or admin.status not in {"invited", "active"}:
        return False
    if admin.status == "invited":
        days = get_setting(db, "admin.invite_expiry_days", 7, on=now.date())
        invited_at = admin.invited_at or admin.created_at
        return now <= session._utc(invited_at) + timedelta(days=days)
    return True


def request_email(db: Session, email: str, *, ip: str | None, user_agent: str | None, now: datetime) -> str:
    email = normalize_email(email)
    now = session._utc(now)
    _lock(db)
    _limit_address(db, ip, now)
    admin = db.scalar(select(AdminUser).where(AdminUser.email == email).execution_options(populate_existing=True))
    if not _eligible(db, admin, now) or not _allowed(ip):
        _, token = session.start_pending(db, None, ip=ip, user_agent=user_agent, now=now)
        db.commit()
        return token
    if _account_locked(admin, now):
        error = _locked_error(admin, now)
        db.commit()
        raise error
    previous = db.scalar(select(AdminSession).where(AdminSession.admin_id == admin.id, AdminSession.stage == "email",
                                                    AdminSession.last_code_sent_at.is_not(None))
                         .order_by(AdminSession.last_code_sent_at.desc(), AdminSession.ended_at.is_(None).desc(),
                                   AdminSession.created_at.desc()).limit(1))
    throttled = previous is not None and now < session._utc(previous.last_code_sent_at) + timedelta(seconds=60)
    if throttled and previous.ended_at is not None:
        _, token = session.start_pending(db, None, ip=ip, user_agent=user_agent, now=now)
        db.commit()
        return token
    if not throttled and not _reserve_code_email(db, admin, now):
        db.commit()
        return secrets.token_urlsafe(32)
    code = None if throttled else f"{secrets.randbelow(1_000_000):06d}"
    code_hash = previous.code_hash if throttled else hash_code(code)
    code_expires_at = previous.code_expires_at if throttled else now + timedelta(minutes=5)
    last_sent = previous.last_code_sent_at if throttled else now
    db.execute(update(AdminSession).where(AdminSession.admin_id == admin.id, AdminSession.stage == "email",
                                          AdminSession.ip_hash == _ip_hash(ip), AdminSession.ended_at.is_(None))
               .values(ended_at=now, end_reason="replaced").execution_options(synchronize_session=False))
    row, token = session.start_pending(db, admin, ip=ip, user_agent=user_agent, now=now)
    row.ip_hash = _ip_hash(ip)
    row.code_hash = code_hash
    row.code_expires_at = code_expires_at
    row.last_code_sent_at = last_sent
    row_id = row.id
    db.commit()
    if code is not None:
        try:
            get_email_provider().send_email(to=email, subject="Your Unifolio admin sign-in code",
                                            body=f"Your admin sign-in code is {code}. It expires in 5 minutes.")
        except (EmailSendError, NoEmailProviderConfiguredError) as exc:
            # Still 202 to the caller (account existence stays hidden), but leave a trace:
            # exception type only, never the address or the provider's message.
            logger.warning("admin sign-in code email not delivered: %s", type(exc).__name__)
            _lock(db)
            failed = db.get(AdminSession, row_id, populate_existing=True)
            failed.ended_at = now
            failed.end_reason = "delivery_failed"
            failed.last_code_sent_at = None
            audit_system(db, "signin.delivery_failed", str(admin.id),
                         reason=f"Code email not delivered ({type(exc).__name__})")
            db.commit()
    return token


def verify_email(db: Session, token: str, code: str, *, ip: str | None, now: datetime) -> str:
    now = session._utc(now)
    _lock(db)
    if not _allowed(ip):
        db.rollback()
        raise SigninError(403, "ip_not_allowed")
    _limit_address(db, ip, now, "admin_verify")
    pair = db.execute(select(AdminSession, AdminUser).join(AdminUser, AdminUser.id == AdminSession.admin_id)
                      .where(AdminSession.token_hash == hashlib.sha256(token.encode()).hexdigest(),
                             AdminSession.stage == "email", AdminSession.ended_at.is_(None))
                      .execution_options(populate_existing=True)).first()
    if pair is None or not _eligible(db, pair[1], now) or pair[0].ip_hash != _ip_hash(ip):
        db.commit()
        raise SigninError(401, "invalid_code")
    row, admin = pair
    source = _source(db, admin, ip, now)
    if _account_locked(admin, now):
        error = _locked_error(admin, now)
        db.commit()
        raise error
    valid_time = (row.code_expires_at is not None and now < session._utc(row.code_expires_at)
                  and session._within_limits(db, row, now))
    if not valid_time:
        row.ended_at = now
        row.end_reason = "code_expired"
        db.commit()
        raise SigninError(401, "invalid_code")
    correct = row.code_hash is not None and hmac.compare_digest(row.code_hash, hash_code(code))
    if not correct:
        row.code_attempts += 1
        source.failed_attempts += 1
        admin.failed_attempts += 1
        audit(db, admin, "signin.failed", mask_email(admin.email), reason=_reason(ip))
        locked = admin.failed_attempts >= 5
        if locked:
            admin.locked_until = now + timedelta(minutes=15)
            source.locked_until = admin.locked_until
            audit_system(db, "signin.locked", mask_email(admin.email), reason=_reason(ip))
        error = _locked_error(admin, now) if locked else SigninError(401, "invalid_code")
        db.commit()
        raise error
    source.failed_attempts = 0
    source.locked_until = None
    admin.status = "active"
    admin.failed_attempts = 0
    admin.locked_until = None
    admin.last_sign_in_at = now
    db.flush()
    active_token = session.promote(db, row, "active", now=now)
    db.execute(update(AdminSession).where(AdminSession.admin_id == admin.id, AdminSession.stage == "email",
                                          AdminSession.ip_hash == _ip_hash(ip), AdminSession.ended_at.is_(None))
               .values(ended_at=now, end_reason="signed_in").execution_options(synchronize_session=False))
    audit(db, admin, "signin.ok", mask_email(admin.email), reason=_reason(ip))
    db.commit()
    return active_token


def sign_out(db: Session, token: str, *, ip: str | None, now: datetime) -> None:
    _lock(db)
    row = session.resolve(db, token, now=now, touch=False)
    if row is None or row.stage != "active":
        db.rollback()
        raise SigninError(401, "unauthorized")
    admin = db.get(AdminUser, row.admin_id)
    session.revoke(db, row.id, "signed_out")
    audit(db, admin, "signin.sign_out", mask_email(admin.email), reason=_reason(ip))
    db.commit()
