from __future__ import annotations

import hashlib
import hmac
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models.notifications import EmailSuppression, Notification, NotificationDelivery, NotificationKind, NotificationPreference
from app.models.user import User
from app.services.import_.crypto import decode_key
from app.services.notifications.rules import _utc
from app.services.notifications.service import relevance_ok
from app.services.notifications.templates import render_email

if TYPE_CHECKING:
    from app.services.auth.email_provider import EmailProvider

BACKOFF_MINUTES: tuple[int, ...] = (5, 30, 120)


@dataclass(frozen=True)
class OutboxResult:
    sent: int
    retried: int
    failed: int
    skipped: int
    suppressed: int
    deferred: int


def address_hash(address: str) -> str:
    return hmac.new(decode_key(settings.pan_lookup_pepper, "PAN_LOOKUP_PEPPER"), address.strip().lower().encode("utf-8"), hashlib.sha256).hexdigest()


def unsubscribe_url(account_id: uuid.UUID, kind: str) -> str:
    # Task 12 owns the signed-token implementation; do not send an unsigned link.
    from app.services.notifications.tokens import unsubscribe_url as build_url
    return build_url(account_id, kind)


def _optional_email_skip_reason(db: Session, notification: Notification, kind: NotificationKind, now: datetime) -> str | None:
    preferences = db.scalars(select(NotificationPreference).where(
        NotificationPreference.account_id == notification.account_id,
        NotificationPreference.kind.in_((kind.key, "*")),
    ).execution_options(populate_existing=True)).all()
    if any(row.kind == "*" and row.channel == "*" and row.snooze_until is not None
           and _utc(row.snooze_until) > now for row in preferences):
        return "snoozed"
    value = notification.facts.get("member_id")
    member_id = uuid.UUID(str(value)) if value is not None else None
    choices = {row.member_id: row.on for row in preferences if row.kind == kind.key and row.channel == "email"}
    enabled = choices.get(member_id, choices.get(None, kind.default_on.get("email", False)))
    return None if "email" in kind.channels and enabled else "preference_off"


def run_outbox(db: Session, *, now: datetime | None = None, provider: EmailProvider | None = None, batch: int = 100) -> OutboxResult:
    now = _utc(now or datetime.now(timezone.utc))
    due = and_(or_(NotificationDelivery.send_after.is_(None), NotificationDelivery.send_after <= now),
               or_(NotificationDelivery.next_attempt_at.is_(None), NotificationDelivery.next_attempt_at <= now))
    db.execute(update(NotificationDelivery).where(
        NotificationDelivery.status == "sending",
        or_(NotificationDelivery.next_attempt_at <= now,
            and_(NotificationDelivery.next_attempt_at.is_(None), NotificationDelivery.created_at <= now - timedelta(minutes=15))),
    ).values(status="pending", next_attempt_at=None))
    db.commit()
    counts = dict(sent=0, retried=0, failed=0, skipped=0, suppressed=0, deferred=0)
    counts["deferred"] = db.scalar(select(func.count()).select_from(NotificationDelivery).where(NotificationDelivery.status == "pending", ~due)) or 0
    ids = db.scalars(select(NotificationDelivery.id).where(NotificationDelivery.status == "pending", due)
                     .order_by(NotificationDelivery.created_at, NotificationDelivery.id).limit(max(batch, 0))).all()
    for delivery_id in ids:
        # next_attempt_at is a lease while sending, and retry time while pending.
        claimed = db.execute(update(NotificationDelivery).where(NotificationDelivery.id == delivery_id, NotificationDelivery.status == "pending", due)
                             .values(status="sending", next_attempt_at=now + timedelta(minutes=15)))
        db.commit()
        if claimed.rowcount != 1:
            counts["skipped"] += 1
            continue
        delivery = db.get(NotificationDelivery, delivery_id, populate_existing=True)
        try:
            notification = db.get(Notification, delivery.notification_id) if delivery.notification_id else None
            kind = db.get(NotificationKind, delivery.kind)
            reason = None
            if notification is None:
                reason = "no_notification"
            elif delivery.account_id != notification.account_id:
                reason = "account_mismatch"
            elif not relevance_ok(db, notification):
                reason = "no_longer_relevant"
            user = db.get(User, notification.account_id) if notification is not None else None
            if reason is None and (user is None or not user.email or not user.email.strip()):
                reason = "no_address"
            if reason is None and kind.can_turn_off:
                reason = _optional_email_skip_reason(db, notification, kind, now)
            if reason is not None:
                delivery.status, delivery.error, delivery.next_attempt_at = "skipped", reason, None
                counts["skipped"] += 1
                db.commit()
                continue
            required = not kind.can_turn_off
            # A bounce or complaint stops every kind except security mail, which must always try to
            # reach the account (sign-in, contact change). Required operational kinds such as
            # import_needs_you also respect it: they carry no secret and no account-safety duty.
            if kind.key != "security_account" and db.scalar(select(EmailSuppression.id).where(EmailSuppression.address_hash == address_hash(user.email))) is not None:
                delivery.status, delivery.error, delivery.next_attempt_at = "suppressed", None, None
                counts["suppressed"] += 1
                db.commit()
                continue
            unsubscribe = None if required else unsubscribe_url(notification.account_id, notification.kind)
            email = render_email(notification.kind, notification.facts, db=db, unsubscribe_url=unsubscribe,
                                 manage_url=settings.frontend_base_url.rstrip("/") + "/profile/settings/notifications")
            headers = {} if required else {"List-Unsubscribe": f"<{unsubscribe}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
            if provider is None:
                from app.services.auth.email_provider import get_email_provider
                provider = get_email_provider()
            provider_id = provider.send_with_headers(user.email, email.subject, email.text, email.html, headers=headers)
            delivery.status, delivery.provider_id, delivery.sent_at = "sent", provider_id, now
            delivery.attempts += 1
            delivery.error, delivery.next_attempt_at = None, None
            counts["sent"] += 1
        except Exception as exc:
            # A database error leaves the session needing a rollback; committing without one raises
            # PendingRollbackError, which would crash the job and leave this row 'sending' forever.
            # Roll back (the claim above is already committed) and re-read the row before recording.
            db.rollback()
            delivery = db.get(NotificationDelivery, delivery_id, populate_existing=True)
            if delivery is None or delivery.status != "sending":
                continue
            delivery.attempts += 1
            delivery.error = type(exc).__name__
            if delivery.attempts >= 3:
                delivery.status, delivery.next_attempt_at = "failed", None
                counts["failed"] += 1
            else:
                delivery.status = "pending"
                delivery.next_attempt_at = now + timedelta(minutes=BACKOFF_MINUTES[delivery.attempts - 1])
                counts["retried"] += 1
        db.commit()
    return OutboxResult(**counts)
