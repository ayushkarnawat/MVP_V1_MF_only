import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from typing import Any, Literal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.notifications import NotificationDelivery, NotificationKind, NotificationPreference
from app.models.user import User
from app.services.notifications.kinds import KindDef
from app.services.settings import get_setting

_IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class Plan:
    show_in_app: bool
    email: Literal["off", "immediate", "digest", "held", "later"]
    send_after: datetime | None


def _utc(now: datetime) -> datetime:
    return now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now.astimezone(timezone.utc)


def is_quiet(now: datetime, *, quiet_from: str, quiet_until: str) -> bool:
    current = _utc(now).astimezone(_IST).time()
    start, end = time.fromisoformat(quiet_from), time.fromisoformat(quiet_until)
    if start <= end:
        return start <= current < end
    return current >= start or current < end


def next_quiet_end(now: datetime, *, quiet_until: str) -> datetime:
    local = _utc(now).astimezone(_IST)
    end = datetime.combine(local.date(), time.fromisoformat(quiet_until), tzinfo=_IST)
    if end <= local:
        end += timedelta(days=1)
    return end.astimezone(timezone.utc)


def plan_delivery(db: Session, *, account_id: uuid.UUID, kind: KindDef,
                  facts: Mapping[str, Any], now: datetime) -> Plan | None:
    now = _utc(now)
    required = not kind.can_turn_off
    preferences = db.scalars(select(NotificationPreference).where(
        NotificationPreference.account_id == account_id,
        NotificationPreference.kind.in_((kind.key, "*")),
    )).all()
    if not required and any(row.kind == "*" and row.channel == "*" and row.snooze_until is not None and _utc(row.snooze_until) > now for row in preferences):
        return None
    value = facts.get("member_id")
    member_id = uuid.UUID(str(value)) if value is not None else None

    def enabled(channel: str) -> bool:
        if channel not in kind.channels:
            return False
        if required:
            return True
        choices = [row for row in preferences if row.kind == kind.key and row.channel == channel]
        if member_id is not None:
            for row in choices:
                if row.member_id == member_id:
                    return row.on
        for row in choices:
            if row.member_id is None:
                return row.on
        return kind.default_on.get(channel, False)

    show_in_app, email = enabled("in_app"), enabled("email")
    if kind.key in ("statement_imported", "report_ready") and facts.get("user_left") is not True:
        email = False
    if kind.email_mode == "none":
        email = False
    if not show_in_app and not email:
        return None
    if not email:
        return Plan(show_in_app, "off", None)
    if kind.email_mode == "digest":
        return Plan(show_in_app, "digest", None)
    on = now.astimezone(_IST).date()
    if kind.email_mode == "weekly_capped" and not required and kind.key != "monthly_reminder":
        # A no-op UPDATE takes a per-account row lock in Postgres and a write
        # reservation in SQLite, held through notify's insert and caller commit.
        # The next contender counts after that commit, so both cannot claim 0.
        db.execute(update(User).where(User.id == account_id).values(id=User.id))
        counted_at = func.coalesce(NotificationDelivery.sent_at, NotificationDelivery.created_at)
        count = db.scalar(select(func.count()).select_from(NotificationDelivery).join(
            NotificationKind, NotificationKind.key == NotificationDelivery.kind,
        ).where(
            NotificationDelivery.account_id == account_id,
            NotificationDelivery.channel == "email",
            NotificationDelivery.status.in_(("pending", "sending", "sent", "delivered")),
            NotificationKind.can_turn_off.is_(True),
            counted_at >= now - timedelta(days=7), counted_at <= now,
        ))
        if count >= get_setting(db, "reminders.weekly_cap", 1, on=on):
            return Plan(show_in_app, "held", None)
    if not required:
        quiet_from = get_setting(db, "notify.quiet_from", "21:00", on=on)
        quiet_until = get_setting(db, "notify.quiet_until", "08:00", on=on)
        if is_quiet(now, quiet_from=quiet_from, quiet_until=quiet_until):
            return Plan(show_in_app, "later", next_quiet_end(now, quiet_until=quiet_until))
    return Plan(show_in_app, "immediate", None)
