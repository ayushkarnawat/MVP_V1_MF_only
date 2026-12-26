from datetime import date, datetime, timedelta
from typing import NamedTuple

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.admin_reminders import AdminReminder
from app.models.reg_items import RegItem
from app.services.admin.cron import IST
from app.services.reg_watch.sources import LABELS

DATE_LABELS: dict[str, str] = {
    '2027-01-04': 'large, mid and small cap list',
    '2027-02-01': 'Budget day',
    '2027-02-15': 'questions for the lawyer',
    '2027-03-15': 'new tax year',
    '2027-04-05': 'property stamp duty',
    '2027-05-03': 'data protection',
    '2027-07-05': 'large, mid and small cap list',
    '2027-12-06': 'next year’s dates',
}
_DAYS = (30, 14, 3)


class Ahead(NamedTuple):
    date: date
    what: str
    comes_from: str
    emails: list[date]
    label: str


def clear_deadline(db: Session, item: RegItem) -> None:
    db.flush()
    db.execute(delete(AdminReminder).where(
        AdminReminder.key.startswith(f'radar-item-{item.id}-'), AdminReminder.sent_at.is_(None)))


def set_deadline(db: Session, item: RegItem) -> None:
    if item.status != 'action' or item.deadline is None:
        return
    db.flush()
    known = {row.key: row for row in db.scalars(select(AdminReminder).where(
        AdminReminder.key.startswith(f'radar-item-{item.id}-')))}
    for days in _DAYS:
        on = item.deadline - timedelta(days=days)
        key = f'radar-item-{item.id}-{item.deadline.isoformat()}-{days}'
        message = f'{days} days to go: {item.title}\n{item.note or ""}\n{item.deadline.isoformat()}\nAdmin, Rule radar.'
        if key in known:
            if known[key].sent_at is None:
                known[key].message = message  # the note may have changed
            continue
        if on <= datetime.now(IST).date():
            continue
        db.add(AdminReminder(key=key, earliest_date=on, condition_key='always', recipient='team', message=message))


def ahead(db: Session, today: date) -> list[Ahead]:
    rows = [Ahead(r.earliest_date, r.message.split('\n', 1)[0], 'Yearly list', [r.earliest_date],
                  DATE_LABELS.get(r.key.removeprefix('radar-date-'), r.message.split('\n', 1)[0]))
            for r in db.scalars(select(AdminReminder).where(
                AdminReminder.key.startswith('radar-date-'), AdminReminder.earliest_date >= today))]
    # What the page shows is what is really sent: a near deadline has fewer emails, or none.
    emails: dict[str, list[date]] = {}
    for reminder in db.scalars(select(AdminReminder).where(
            AdminReminder.key.startswith('radar-item-')).order_by(AdminReminder.earliest_date)):
        emails.setdefault(reminder.key.rsplit('-', 1)[0], []).append(reminder.earliest_date)
    for item in db.scalars(select(RegItem).where(RegItem.status == 'action', RegItem.deadline.is_not(None))):
        source = LABELS[item.source]
        if item.published:
            source += f', {item.published.day} {item.published.strftime("%b")}'
        rows.append(Ahead(item.deadline, item.title, source,
                          emails.get(f'radar-item-{item.id}-{item.deadline.isoformat()}', []), item.title))
    return sorted(rows, key=lambda r: (r.date, r.what))
