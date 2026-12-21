"""Notification retention, account erasure and portable data. Callers commit."""

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.models.notifications import Notification, NotificationDelivery, NotificationPreference
from app.services.notifications.rules import _utc


def purge_old(db: Session, *, now: datetime, days: int = 90) -> int:
    cutoff = _utc(now) - timedelta(days=days)
    expired = select(Notification.id).where(Notification.created_at < cutoff)
    db.execute(delete(NotificationDelivery).where(NotificationDelivery.notification_id.in_(expired)), execution_options={'synchronize_session': 'fetch'})
    # Security-email audit rows (send_required_now) have no notification, and OTP rows no account
    # either, so neither the line above nor account erasure reaches them: same 90-day window.
    db.execute(delete(NotificationDelivery).where(NotificationDelivery.notification_id.is_(None),
               NotificationDelivery.created_at < cutoff), execution_options={'synchronize_session': 'fetch'})
    result = db.execute(delete(Notification).where(Notification.created_at < cutoff), execution_options={'synchronize_session': 'fetch'})
    return result.rowcount


def delete_for_user(db: Session, user_id: uuid.UUID) -> None:
    ids = select(Notification.id).where(Notification.account_id == user_id)
    db.execute(delete(NotificationDelivery).where(or_(NotificationDelivery.account_id == user_id,
               NotificationDelivery.notification_id.in_(ids))), execution_options={'synchronize_session': 'fetch'})
    db.execute(delete(NotificationPreference).where(NotificationPreference.account_id == user_id), execution_options={'synchronize_session': 'fetch'})
    db.execute(delete(Notification).where(Notification.account_id == user_id), execution_options={'synchronize_session': 'fetch'})


def export_for_user(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    columns = (Notification.kind, Notification.title, Notification.body, Notification.link, Notification.created_at, Notification.read_at)
    return [dict(row) for row in db.execute(select(*columns).where(Notification.account_id == user_id)
            .order_by(Notification.created_at, Notification.id)).mappings()]
