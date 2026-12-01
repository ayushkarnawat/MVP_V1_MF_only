import sqlite3
import uuid
from collections.abc import Callable, Mapping
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.notifications import Notification, NotificationDelivery, NotificationKind
from app.services.notifications.kinds import Channel, EmailMode, KindDef
from app.services.notifications.rules import _utc, plan_delivery

_relevance_checks: dict[str, Callable[[Session, Notification], bool]] = {}


class UnknownKind(LookupError):
    pass


def register_relevance_check(kind: str, fn: Callable[[Session, Notification], bool]) -> None:
    _relevance_checks[kind] = fn


def relevance_ok(db: Session, notification: Notification) -> bool:
    check = _relevance_checks.get(notification.kind)
    return True if check is None else check(db, notification)


def render_inapp(kind: KindDef, facts: Mapping[str, Any]) -> tuple[str, str]:
    parts = []
    for key, label in (("member_names", "Members"), ("dates", "Dates")):
        values = facts.get(key)
        if isinstance(values, (list, tuple)):
            text = ", ".join(str(value) for value in values if isinstance(value, (str, date)))
            if text:
                parts.append(f"{label}: {text}.")
    count = facts.get("count")
    if isinstance(count, int) and not isinstance(count, bool):
        parts.append(f"Count: {count}.")
    return kind.label, " ".join(parts) or kind.label


def _fact_value(value: object) -> object:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):
        return _utc(value).isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal) and value.is_finite():
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _fact_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_fact_value(item) for item in value]
    raise TypeError("Unsupported notification fact type")


def _link(value: object) -> str:
    if isinstance(value, str) and value.startswith("/") and not value.startswith("//") and "\\" not in value and not any(ord(char) < 32 or ord(char) == 127 for char in value):
        return value
    return "/"


def _existing(db: Session, account_id: uuid.UUID, dedupe_key: str) -> uuid.UUID | None:
    return db.scalar(select(Notification.id).where(Notification.account_id == account_id, Notification.dedupe_key == dedupe_key))


def notify(db: Session, *, account_id: uuid.UUID, kind: str, facts: Mapping[str, Any], dedupe_key: str,
           now: datetime | None = None) -> Notification | None:
    row = db.get(NotificationKind, kind)
    if row is None:
        raise UnknownKind(kind)
    if _existing(db, account_id, dedupe_key) is not None:
        return None
    definition = KindDef(row.key, row.label, cast(list[Channel], row.channels), cast(dict[Channel, bool], row.default_on),
                         row.can_turn_off, cast(EmailMode, row.email_mode), row.template_key, row.sort_order)
    now = _utc(now or datetime.now(timezone.utc))
    plan = plan_delivery(db, account_id=account_id, kind=definition, facts=facts, now=now)
    if plan is None:
        return None
    title, body = render_inapp(definition, facts)
    notification = Notification(account_id=account_id, kind=kind, title=title, body=body, link=_link(facts.get("link")),
                                facts={key: _fact_value(value) for key, value in facts.items()}, dedupe_key=dedupe_key,
                                show_in_app=plan.show_in_app, created_at=now)
    # sqlite3 legacy transaction mode does not BEGIN for SELECTs. A first
    # SAVEPOINT would otherwise commit on release and escape caller rollback.
    connection = db.connection()
    if connection.dialect.name == "sqlite":
        driver = connection.connection.driver_connection
        if isinstance(driver, sqlite3.Connection) and not driver.in_transaction:
            connection.exec_driver_sql("BEGIN")
    nested = db.begin_nested()
    try:
        with nested:
            db.add(notification)
            db.flush()
            if plan.email != "off":
                db.add(NotificationDelivery(notification_id=notification.id, account_id=account_id, kind=kind, channel="email",
                                            status="held_for_digest" if plan.email in ("digest", "held") else "pending",
                                            attempts=0, send_after=plan.send_after, dedupe_key=dedupe_key, created_at=now))
                db.flush()
    except IntegrityError:
        if _existing(db, account_id, dedupe_key) is not None:
            return None
        raise
    return notification
