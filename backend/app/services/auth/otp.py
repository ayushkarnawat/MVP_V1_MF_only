"""OTP generation, hashing, and verification -- shared by phone+OTP login
and email+OTP signup/login (remove-password-auth handoff spec). One table,
one hash/expiry/attempt-count/
throttle code path; only the identifier column and the delivery call (SMS
stub vs. required-email audit) branch on channel.

sha256, not bcrypt/argon2: OTPs are short-lived (5 min), low-entropy
6-digit codes, not long-lived credentials — there's nothing to gain from an
expensive hash here, and it would be a needless dependency.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from math import ceil
from datetime import datetime, timedelta, timezone
from typing import Literal

from sqlalchemy import or_
from sqlalchemy.orm import Session as DbSession

from app.config import settings
from app.models.auth import OtpRequest
from app.services.auth.device_info import RequestMetadata
from app.services.auth.email_provider import get_email_provider
from app.services.notifications.service import send_required_now
from app.services.auth.email_templates import SUPPORT_EMAIL, otp_email_html

OTP_LENGTH = 6
OTP_TTL_MINUTES = 5
MAX_ATTEMPTS = 5
RESEND_THROTTLE_SECONDS = 60
STALE_UNVERIFIED_RETENTION_DAYS = 30

Channel = Literal["sms", "email"]

__all__ = [
    "EmailContent",
    "OtpVerificationError",
    "OtpRequestThrottledError",
    "create_otp_request",
    "delete_otp_requests_for_identifiers",
    "verify_otp",
]


@dataclass(frozen=True)
class EmailContent:
    subject: str
    text: str
    headline: str
    note: str


def _hash_otp(otp: str) -> str:
    return hashlib.sha256(otp.encode()).hexdigest()


def generate_otp() -> str:
    return "".join(secrets.choice("0123456789") for _ in range(OTP_LENGTH))


def _identifier_filter(channel: Channel, identifier: str) -> dict[str, str]:
    return {"phone_number": identifier} if channel == "sms" else {"email": identifier}


def _purpose_filter(purpose: str):
    # Migration 0050 leaves historical rows NULL. They are sign-in rows,
    # while every new write records its purpose explicitly.
    if purpose == "login":
        return or_(OtpRequest.purpose == "login", OtpRequest.purpose.is_(None))
    return OtpRequest.purpose == purpose


def _delivery_mode(channel: Channel) -> str:
    """Phone/SMS and email each have their own independent delivery-mode
    setting (OTP_DELIVERY_MODE / EMAIL_DELIVERY_MODE) so one channel can be
    switched to a real provider without affecting the other -- e.g. email
    live via SES while phone/SMS stays in dev-stub mode until a real
    SMS provider is chosen and wired in later (same pattern as SES:
    a new provider class behind this same setting, nothing here needs to
    change when that happens)."""
    return settings.email_delivery_mode if channel == "email" else settings.otp_delivery_mode


def create_otp_request(
    db: DbSession,
    identifier: str,
    channel: Channel = "sms",
    metadata: RequestMetadata | None = None,
    consent_snapshot: dict | None = None,
    *,
    purpose: str = "login",
    ttl_minutes: int = OTP_TTL_MINUTES,
    commit: bool = True,
    email_content: EmailContent | None = None,
) -> tuple[OtpRequest, str | None]:
    """Creates or reuses an OtpRequest for either channel. Returns
    (request, raw_otp) — raw_otp is only non-None in dev-stub delivery
    mode.

    FR-9 (auth-flow-redesign, 2026-09-28), all application logic, no
    scheduled job and no new table:
    1. Resend/retry updates the existing unverified row instead of
       inserting a new one (concurrency note: two near-simultaneous
       resends can each read "no existing row" before either commits and
       still produce two rows — an accepted limitation of this pass; a
       real fix needs `SELECT ... FOR UPDATE`, out of scope here).
    2. A 30-day sweep of unverified rows runs as a side effect of every
       call, riding on ordinary traffic instead of a schedule.
    3. See `delete_otp_requests_for_identifiers` below for the third part
       (delete on signup completion), called from identity.py, not here.
    """
    delivery_mode = _delivery_mode(channel)
    if delivery_mode == "stub" and settings.environment == "production":
        raise RuntimeError(
            "Delivery mode 'stub' is not allowed in production for this "
            "channel — this would leak real OTPs in the API response. Set "
            "OTP_DELIVERY_MODE (phone) / EMAIL_DELIVERY_MODE (email) to a "
            "real delivery mode before deploying to production."
        )

    now = datetime.now(timezone.utc)

    # FR-9 part 3: opportunistic sweep, before the throttle lookup below so
    # a just-swept stale row never masks a legitimate resend for the same
    # identifier.
    db.query(OtpRequest).filter(
        OtpRequest.verified_at.is_(None),
        OtpRequest.expires_at < now - timedelta(days=STALE_UNVERIFIED_RETENTION_DAYS),
    ).delete(synchronize_session=False)

    existing = (
        db.query(OtpRequest)
        .filter_by(verified_at=None, **_identifier_filter(channel, identifier))
        .filter(_purpose_filter(purpose))
        .order_by(OtpRequest.created_at.desc())
        .first()
    )
    if existing is not None:
        created_at = existing.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        seconds_since = (now - created_at).total_seconds()
        if seconds_since < RESEND_THROTTLE_SECONDS:
            raise OtpRequestThrottledError(
                f"Please wait {int(RESEND_THROTTLE_SECONDS - seconds_since)}s before requesting another code.",
                # The sentence's own int() can print 0s at the very end of the window; the number never does, and it rounds
                # UP so a countdown built on it never unlocks the button before the server will accept the request
                # (Codex whole-batch review of B, finding 8: 41.75 s left is 42, not 41).
                retry_after_seconds=max(1, ceil(RESEND_THROTTLE_SECONDS - seconds_since)),
            )

    otp = generate_otp()
    request_id = existing.id if existing is not None else uuid.uuid4()
    # created_at is the existing per-generation sent timestamp (reset on resend).
    last_code_sent_at = now

    if channel == "email" and delivery_mode != "stub":
        # Attempt the real send BEFORE persisting the OTP: if this raises
        # (EmailSendError), no OTP row is written, so a failed send never
        # engages the resend throttle. Only non-secret delivery metadata is
        # flushed into the caller's transaction by send_required_now.
        if email_content is None:
            subject = "Your Unifolio verification code"
            body = (
                f"Your Unifolio verification code is {otp}. It expires in {ttl_minutes} minutes. "
                f"If you didn't request it, contact us at {SUPPORT_EMAIL}."
            )
            html_body = otp_email_html(otp, ttl_minutes)
        else:
            subject = email_content.subject
            body = email_content.text.replace("{otp}", otp, 1)
            html_body = otp_email_html(
                otp,
                ttl_minutes,
                headline=email_content.headline,
                note=email_content.note,
            )
        send_required_now(
            db, kind="security_account", to=identifier, subject=subject, text=body, html=html_body,
            dedupe_key=f"otp:{request_id}:{last_code_sent_at.isoformat()}",
            account_id=None, provider=get_email_provider(),
        )

    meta = metadata or RequestMetadata()

    if existing is not None:
        # FR-9 part 1: upsert on resend — same row, same id, not a new
        # insert. Resets attempt_count to 0, matching today's de facto
        # behavior (a resend already reset it, as a side effect of the old
        # insert-always design).
        request = existing
        request.otp_hash = _hash_otp(otp)
        request.expires_at = now + timedelta(minutes=ttl_minutes)
        request.attempt_count = 0
        request.purpose = purpose
        # Final-review fix (2026-09-28): the throttle above is measured from
        # created_at. Without this reset, created_at stays pinned to the
        # first-ever send, so once 60s have passed once, EVERY later resend
        # for this identifier goes through immediately -- disabling both the
        # resend throttle and the de-facto guess-rate limit it provides.
        request.created_at = now
    else:
        request = OtpRequest(
            id=request_id,
            phone_number=identifier if channel == "sms" else None,
            email=identifier if channel == "email" else None,
            otp_hash=_hash_otp(otp),
            expires_at=now + timedelta(minutes=ttl_minutes),
            created_at=now,
            purpose=purpose,
        )
        db.add(request)

    request.ip_address = meta.ip_address
    request.user_agent = meta.user_agent
    request.device_type = meta.device_type
    request.os_family = meta.os_family
    request.os_version = meta.os_version
    request.browser_family = meta.browser_family
    request.browser_version = meta.browser_version
    request.device_id = meta.device_id
    # Phone sign-up's "Get OTP" consent (0030). A resend that carries no
    # consent keeps the one already captured instead of erasing it.
    if consent_snapshot is not None:
        request.consent_snapshot = consent_snapshot

    if commit:
        db.commit()

    raw_otp = otp if delivery_mode == "stub" else None
    return request, raw_otp


def delete_otp_requests_for_identifiers(
    db: DbSession, *, phone_number: str | None, email: str | None, commit: bool = True
) -> None:
    """FR-9 part 2: on signup completion, deletes every otp_requests row
    matching the now-verified phone/email — by value, not a foreign key.
    otp_requests has never had a user_id column (most rows never
    correspond to an account at all); this is the same value-match
    reasoning applied at cleanup time. Called from
    identity.complete_gated_signup, in the same transaction as the
    pending_identity_verifications delete."""
    if phone_number is not None:
        db.query(OtpRequest).filter_by(phone_number=phone_number).delete()
    if email is not None:
        db.query(OtpRequest).filter_by(email=email).delete()
    if commit:
        db.commit()


class OtpRequestThrottledError(Exception):
    """Raised when a new OTP is requested for an identifier that already
    has an unexpired, unverified request under 60 seconds old.

    `str(exc)` is the plain sentence old clients read; `retry_after_seconds`
    (at least 1) is the same wait as a number, for the login screen's countdown
    (Batch B item 4)."""

    def __init__(self, message: str, retry_after_seconds: int) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class OtpVerificationError(Exception):
    """Any OTP verification failure — no pending request, expired, wrong code, or too many attempts."""


def verify_otp(
    db: DbSession,
    identifier: str,
    otp: str,
    channel: Channel = "sms",
    *,
    purpose: str = "login",
    commit: bool = True,
) -> OtpRequest:
    """Verifies otp against the latest unverified OtpRequest for identifier
    on the given channel. Raises OtpVerificationError on any failure. On
    success, marks the request verified and returns it."""
    request = (
        db.query(OtpRequest)
        .filter_by(verified_at=None, **_identifier_filter(channel, identifier))
        .filter(_purpose_filter(purpose))
        .order_by(OtpRequest.created_at.desc())
        .first()
    )
    if not request:
        raise OtpVerificationError("No pending OTP request for this identifier.")
    expires_at = request.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise OtpVerificationError("OTP has expired. Request a new one.")
    if request.attempt_count >= MAX_ATTEMPTS:
        raise OtpVerificationError("Too many incorrect attempts. Request a new OTP.")

    if request.otp_hash != _hash_otp(otp):
        request.attempt_count += 1
        if commit:
            db.commit()
        raise OtpVerificationError("Incorrect OTP.")

    request.verified_at = datetime.now(timezone.utc)
    if commit:
        db.commit()
    return request
