"""Monthly family reminders, queued through the shared notification service."""

import calendar
import logging
import sqlite3
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any
from typing import TypedDict

from sqlalchemy.orm import Session

from app.models.notifications import Notification, NotificationKind
from app.models.user import HouseholdMember, User
from app.services.freshness import _ist_date, family_freshness
from app.services.notifications.service import notify, register_relevance_check
from app.services.settings import flag_enabled, get_setting

logger = logging.getLogger(__name__)


class DueMember(TypedDict):
    member_name: str
    status: str
    last_date: str | None
    days: int | None
    last_route: str | None
    offer_fetch: bool


class NoStatement(TypedDict):
    member_name: str
    added_on: str


class CurrentMember(TypedDict):
    member_name: str
    source: str | None
    date: str | None


@dataclass(frozen=True)
class ReminderFacts:
    head_first_name: str
    month: str
    due: list[DueMember]
    no_statement: list[NoStatement]
    up_to_date: list[CurrentMember]
    worth_noting: list[str]
    mfc_live: bool


@dataclass(frozen=True)
class ReminderRun:
    accounts_checked: int = 0
    monthly_created: int = 0
    no_statement_created: int = 0
    accounts_failed: int = 0


def _now() -> datetime:
    return datetime.now(timezone.utc)


def worth_noting_facts(db: Session, user_id: uuid.UUID, now: datetime) -> list[str]:
    return []


def build_reminder(db: Session, user_id: uuid.UUID, now: datetime) -> ReminderFacts | None:
    members = {row.id: row for row in db.query(HouseholdMember).filter_by(user_id=user_id)}
    head = next((row for row in members.values() if row.is_head), None)
    due, no_statement, current = [], [], []
    for row in family_freshness(db, user_id, now):
        if not row.reminders_on:
            continue
        fresh = row.freshness
        if fresh.status == 'no_statements':
            no_statement.append(NoStatement(member_name=row.name, added_on=_ist_date(members[row.member_id].created_at).isoformat()))
        elif fresh.status in ('due_soon', 'outdated'):
            due.append(DueMember(member_name=row.name, status=fresh.status,
                last_date=fresh.last_date.isoformat() if fresh.last_date else None, days=fresh.days,
                last_route=row.last_route, offer_fetch='fetch_mfcentral' in row.offer.routes))
        else:
            current.append(CurrentMember(member_name=row.name, source=fresh.source,
                date=fresh.last_date.isoformat() if fresh.last_date else None))
    if not due and not no_statement:
        return None
    return ReminderFacts(head.name.split()[0] if head and head.name.split() else '',
        _ist_date(now).strftime('%Y-%m'), due, no_statement, current,
        worth_noting_facts(db, user_id, now)[:3], flag_enabled(db, 'mfcentral', account_id=user_id))


def notify_no_statement(db: Session, user_id: uuid.UUID, member_id: uuid.UUID,
                        now: datetime) -> Notification | None:
    member = db.get(HouseholdMember, member_id)
    if member is None or member.user_id != user_id or member.reminders_off_at is not None:
        return None
    row = next((row for row in family_freshness(db, user_id, now) if row.member_id == member_id), None)
    if row is None or row.freshness.status != 'no_statements' or db.get(NotificationKind, 'no_statement_member') is None:
        return None
    return notify(db, account_id=user_id, kind='no_statement_member',
        facts={'member_id': str(member_id), 'member_names': [member.name],
               'dates': [_ist_date(member.created_at).isoformat()], 'link': '/profile/family'},
        dedupe_key=f'no_statement:{member_id}:{_ist_date(now):%Y-%m}', now=now)


def reminder_payload(facts: ReminderFacts) -> dict[str, Any]:
    """The stored facts: the dataclass plus the email template's required `member_names` and `dates`
    (templates.py: monthly_reminder). Names and ISO dates only, never amounts. `due` and
    `no_statement` stay as they are because still_due reads them."""
    payload = asdict(facts)
    rows = [*facts.due, *facts.no_statement]
    payload['member_names'] = [row['member_name'] for row in rows]
    # A due member can have no last date; it is named but adds no date.
    payload['dates'] = [d for row in rows if (d := row.get('last_date') or row.get('added_on'))]
    return payload


def _run_day(db: Session, today) -> int:
    # A configured day past the month's end (29 to 31) means the last day of a shorter month.
    day = get_setting(db, 'reminders.day_of_month', 10, on=today)
    return min(day, calendar.monthrange(today.year, today.month)[1])


def send_monthly_reminders(db: Session, now: datetime, *, force: bool = False) -> ReminderRun:
    today = _ist_date(now)
    # From the run day to the month's end, not only on it: a missed run (VM down, job failed) is caught
    # up the next day. Daily reruns are safe because notify() returns None for an existing
    # `monthly_reminder:{user}:{YYYY-MM}` dedupe key (and no_statement uses its own monthly key).
    if not force and today.day < _run_day(db, today):
        return ReminderRun()
    accounts = monthly = no_statement = failed = 0
    missing_kind_logged = False
    user_ids = [user_id for (user_id,) in db.query(User.id).filter(User.pending_deletion.is_(False)).order_by(User.id)]
    # Same reason as in notifications.service.notify: sqlite3's legacy mode has not sent BEGIN for the
    # SELECT above, so the first SAVEPOINT's release would commit on its own. Postgres is unaffected.
    connection = db.connection()
    if connection.dialect.name == 'sqlite':
        driver = connection.connection.driver_connection
        if isinstance(driver, sqlite3.Connection) and not driver.in_transaction:
            connection.exec_driver_sql('BEGIN')
    for user_id in user_ids:
        accounts += 1
        # One savepoint per account: a failure rolls back only this account's rows, the rest still go.
        savepoint = db.begin_nested()
        try:
            created, created_no_statement, missing_kind = _remind_account(db, user_id, now, today)
            savepoint.commit()
        except Exception as exc:
            savepoint.rollback()
            # Exception type only: messages can carry member names or ids.
            logger.error('Monthly reminder skipped for one account: %s', type(exc).__name__)
            failed += 1
            continue
        monthly += created
        no_statement += created_no_statement
        if missing_kind and not missing_kind_logged:
            logger.warning('Notification kind no_statement_member is not seeded; skipped')
            missing_kind_logged = True
    return ReminderRun(accounts, monthly, no_statement, failed)


def _remind_account(db: Session, user_id: uuid.UUID, now: datetime, today) -> tuple[int, int, bool]:
    facts = build_reminder(db, user_id, now)
    if facts is None:
        return 0, 0, False
    notification = notify(db, account_id=user_id, kind='monthly_reminder', facts=reminder_payload(facts),
        dedupe_key=f'monthly_reminder:{user_id}:{today:%Y-%m}', now=now)
    monthly = int(notification is not None)
    if not facts.no_statement:
        return monthly, 0, False
    if db.get(NotificationKind, 'no_statement_member') is None:
        return monthly, 0, True
    no_statement = 0
    for member in db.query(HouseholdMember).filter_by(user_id=user_id):
        no_statement += notify_no_statement(db, user_id, member.id, now) is not None
    return monthly, no_statement, False


def still_due(db: Session, notification: Notification) -> bool:
    now = _now()
    facts = build_reminder(db, notification.account_id, now)
    if facts is None:
        return False
    original = {row.get('member_name') for key in ('due', 'no_statement')
                for row in notification.facts.get(key, []) if isinstance(row, dict)}
    return any(row['member_name'] in original for row in [*facts.due, *facts.no_statement])


register_relevance_check('monthly_reminder', still_due)
