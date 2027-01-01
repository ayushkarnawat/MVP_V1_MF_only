"""Personal reminders set by the user."""
import calendar
import sqlite3
from datetime import date, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mira import UserReminder
from app.models.user import User
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.mira.dates import day_ist
from app.services.mira.errors import MiraError
from app.services.mira.status import load_status
from app.services.notifications.service import notify

_MAX_TITLE_LENGTH = 200
_ALLOWED_REPEATS = frozenset({'weekly', 'monthly', 'yearly'})


def _begin_nested(db: Session):
    connection = db.connection()
    if connection.dialect.name == 'sqlite':
        driver = connection.connection.driver_connection
        if isinstance(driver, sqlite3.Connection) and not driver.in_transaction:
            connection.exec_driver_sql('BEGIN')
    return db.begin_nested()


def _encode_repeat(repeat: str | None, next_on: date) -> str | None:
    if repeat is None or repeat == 'none':
        return None
    if repeat == 'monthly':
        return f'monthly:{next_on.day}'
    if repeat == 'yearly':
        return f'yearly:{next_on.month}:{next_on.day}'
    if repeat == 'weekly':
        return 'weekly'
    if repeat.startswith('monthly:'):
        day_str = repeat.split(':', 1)[1]
        if day_str.isdigit() and 1 <= int(day_str) <= 31:
            return repeat
    if repeat.startswith('yearly:'):
        parts = repeat.split(':')
        if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            month_num, day_num = int(parts[1]), int(parts[2])
            if 1 <= month_num <= 12 and 1 <= day_num <= 31:
                return repeat
    raise MiraError('failed')


def create(db: Session, *, user_id: UUID, member_id: UUID | None, title: str,
           next_on: date, repeat: str | None, link: str | None = None,
           now: datetime) -> UserReminder:
    """Create a personal reminder without committing."""
    if member_id is not None:
        try:
            require_member(db, user_id, member_id)
        except (HTTPException, ValueError):
            raise MiraError('not_found') from None
    cleaned = title.strip()
    if not cleaned:
        raise MiraError('failed')
    if len(cleaned) > _MAX_TITLE_LENGTH:
        raise MiraError('too_long')
    stored_repeat = _encode_repeat(repeat, next_on)
    row = UserReminder(
        user_id=user_id,
        member_id=member_id,
        title=cleaned,
        link=link,
        next_on=next_on,
        repeat=stored_repeat,
        channels=['in_app', 'email'],
        active=True,
    )
    db.add(row)
    db.flush()
    return row


def remove(db: Session, *, user_id: UUID, reminder_id: str | UUID) -> None:
    """Delete an owned personal reminder without committing."""
    try:
        key = UUID(str(reminder_id))
    except (ValueError, TypeError):
        raise MiraError('not_found') from None
    row = db.scalar(select(UserReminder).where(UserReminder.id == key, UserReminder.user_id == user_id))
    if row is None:
        raise MiraError('not_found')
    db.delete(row)
    db.flush()


def due(db: Session, today: date) -> list[UserReminder]:
    """Return active reminders due on or before `today`."""
    return list(
        db.scalars(
            select(UserReminder)
            .where(UserReminder.active.is_(True), UserReminder.next_on <= today)
            .order_by(UserReminder.next_on.asc(), UserReminder.id.asc())
        ).all()
    )


def _step_next(reminder: UserReminder) -> None:
    if reminder.repeat == 'weekly':
        reminder.next_on = reminder.next_on + timedelta(days=7)
        return
    if reminder.repeat == 'monthly' or reminder.repeat.startswith('monthly:'):
        wished_day = int(reminder.repeat.split(':', 1)[1]) if ':' in reminder.repeat else reminder.next_on.day
        year = reminder.next_on.year + (reminder.next_on.month // 12)
        month = (reminder.next_on.month % 12) + 1
        last_day = calendar.monthrange(year, month)[1]
        reminder.next_on = date(year, month, min(wished_day, last_day))
        return
    if reminder.repeat == 'yearly' or reminder.repeat.startswith('yearly:'):
        parts = reminder.repeat.split(':')
        month = int(parts[1]) if len(parts) == 3 else reminder.next_on.month
        wished_day = int(parts[-1]) if ':' in reminder.repeat else reminder.next_on.day
        year = reminder.next_on.year + 1
        last_day = calendar.monthrange(year, month)[1]
        reminder.next_on = date(year, month, min(wished_day, last_day))


def advance(reminder: UserReminder, today: date | None = None) -> None:
    """Advance a reminder's `next_on` past `today`, or deactivate a one-off reminder."""
    if reminder.repeat is None:
        reminder.active = False
        return
    _step_next(reminder)
    if today is not None:
        while reminder.next_on <= today:
            _step_next(reminder)


def run_due_reminders(db: Session, now: datetime, *, stop_check=None) -> int:
    """Send notifications for all due personal reminders and advance them."""
    today = day_ist(now)
    sent = 0
    ids = [row.id for row in due(db, today)]
    for key in ids:
        if stop_check is not None and stop_check():
            break
        try:
            row = db.scalar(select(UserReminder).where(UserReminder.id == key, UserReminder.active.is_(True),
                            UserReminder.next_on <= today).with_for_update(skip_locked=True)
                            .execution_options(populate_existing=True))
            if row is None:
                db.commit()
                continue
            notified = False
            with _begin_nested(db):
                user = db.get(User, row.user_id)
                status = load_status(db, user) if user is not None else None
                if status is not None and status.enabled and status.consent['mira'] is not None:
                    dedupe_key = f'personal_reminder:{row.id}:{row.next_on.isoformat()}'
                    created = notify(
                        db,
                        account_id=row.user_id,
                        kind='personal_reminder',
                        facts={'text': row.title, 'link': row.link or '/mira'},
                        dedupe_key=dedupe_key,
                        now=now,
                    )
                    notified = created is not None
                    advance(row, today)
            db.commit()
            sent += int(notified)
        except Exception as exc:  # noqa: BLE001 - one broken reminder must not stop the rest
            try:
                if db.is_active:
                    db.commit()
                else:
                    db.rollback()
            except Exception:
                db.rollback()
            record_degraded('mira', 'reminder_failed', 'personal_reminder', type(exc).__name__)
    db.flush()
    return sent
