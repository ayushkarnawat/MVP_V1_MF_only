"""Masked email operations and idempotent SES event ingestion."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.models.admin_modules import EmailEvent
from app.models.notifications import NotificationDelivery, NotificationKind
from app.models.user import User

@dataclass(frozen=True)
class EmailTiles:
    sent: int
    delivered: int
    bounced: int
    bounced_pct: str

@dataclass(frozen=True)
class EmailLogRow:
    at: object
    to_masked: str
    email_label: str
    came_back: bool

def record_events(db, events):
    inserted = 0
    insert = pg_insert if db.bind.dialect.name == "postgresql" else sqlite_insert
    for event in events:
        delivery_id = db.scalar(select(NotificationDelivery.id).where(NotificationDelivery.provider_id == event.provider_id,
            NotificationDelivery.channel == "email").order_by(NotificationDelivery.id).limit(1))
        result = db.execute(insert(EmailEvent).values(provider_id=event.provider_id, delivery_id=delivery_id,
            kind=event.kind, at=event.at, permanent=event.permanent).on_conflict_do_nothing(
                index_elements=["provider_id", "kind", "at"]))
        inserted += result.rowcount
    return inserted

def tiles(db, now):
    since = now-timedelta(days=30)
    sent = len(db.scalars(select(NotificationDelivery.id).where(NotificationDelivery.channel == "email",
        NotificationDelivery.sent_at >= since, NotificationDelivery.sent_at <= now)).all())
    rows = db.scalars(select(EmailEvent).where(EmailEvent.at >= since, EmailEvent.at <= now)).all()
    bounced = len({r.provider_id for r in rows if r.kind == "bounce"})
    delivered = len({r.provider_id for r in rows if r.kind == "delivered"})
    return EmailTiles(sent, delivered, bounced, str((Decimal(bounced)*100/Decimal(sent)).quantize(Decimal("0.1"))) if sent else "0.0")

def log(db, *, cursor, status=None):
    query = select(NotificationDelivery, NotificationKind.label, User.email).join(NotificationKind, NotificationKind.key == NotificationDelivery.kind).outerjoin(User, User.id == NotificationDelivery.account_id).where(
        NotificationDelivery.channel == "email")
    if status == "sent":
        now = datetime.now(timezone.utc)
        query = query.where(NotificationDelivery.sent_at >= now-timedelta(days=30),
                            NotificationDelivery.sent_at <= now)
    if cursor is not None:
        query = query.where(NotificationDelivery.created_at < cursor)
    return [EmailLogRow(row.created_at, (email[:1]+"•••@"+email.split("@", 1)[1]) if email and "@" in email else (row.to_masked or "•••"), label, row.status in {"bounced", "complaint"})
        for row, label, email in db.execute(query.order_by(NotificationDelivery.created_at.desc(), NotificationDelivery.id.desc()).limit(100))]

