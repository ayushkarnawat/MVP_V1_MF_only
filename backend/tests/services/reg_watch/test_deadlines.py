from datetime import date, datetime, timezone
import importlib

import pytest
from sqlalchemy import select

from app.models.admin_reminders import AdminReminder
from app.models.reg_items import RegItem


@pytest.fixture
def service(monkeypatch):
    assert importlib.util.find_spec('app.services.reg_watch.deadlines'), 'deadline service is missing'
    module = importlib.import_module('app.services.reg_watch.deadlines')

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 3, 1, 9, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(module, 'datetime', Clock)
    return module


def item(db, deadline=date(2027, 4, 8)):
    row = RegItem(source='sebi_circulars', address='https://www.sebi.gov.in/test', title='New categories',
                  published=date(2026, 12, 18), status='action', deadline=deadline, note='Review the change')
    db.add(row)
    db.flush()
    return row


def reminders(db):
    db.flush()
    return list(db.scalars(select(AdminReminder).order_by(AdminReminder.earliest_date)))


def test_deadline_adds_three_reminders(db_session, service):
    row = item(db_session)
    service.set_deadline(db_session, row)
    rows = reminders(db_session)
    assert [r.earliest_date for r in rows] == [date(2027, 3, 9), date(2027, 3, 25), date(2027, 4, 5)]
    assert rows[0].key == f'radar-item-{row.id}-2027-04-08-30'
    assert rows[0].message == '30 days to go: New categories\nReview the change\n2027-04-08\nAdmin, Rule radar.'
    assert all((r.condition_key, r.recipient) == ('always', 'team') for r in rows)
    db_session.rollback()
    assert reminders(db_session) == []


def test_near_deadline_adds_only_dates_still_ahead(db_session, service):
    service.set_deadline(db_session, item(db_session, date(2027, 3, 15)))
    assert [r.earliest_date for r in reminders(db_session)] == [date(2027, 3, 12)]


def test_new_deadline_replaces_unsent_and_keeps_sent(db_session, service):
    row = item(db_session)
    service.set_deadline(db_session, row)
    rows = reminders(db_session)
    rows[0].sent_at = datetime(2027, 3, 9, tzinfo=timezone.utc)
    service.clear_deadline(db_session, row)
    row.deadline = date(2027, 5, 8)
    service.set_deadline(db_session, row)
    rows = reminders(db_session)
    assert len(rows) == 4 and rows[0].sent_at is not None
    assert [r.earliest_date for r in rows[1:]] == [date(2027, 4, 8), date(2027, 4, 24), date(2027, 5, 5)]


def test_same_deadline_again_does_not_clash(db_session, service):
    row = item(db_session)
    service.set_deadline(db_session, row)
    reminders(db_session)[0].sent_at = datetime(2027, 3, 9, tzinfo=timezone.utc)
    row.status = 'done'
    service.clear_deadline(db_session, row)
    row.status = 'action'
    service.set_deadline(db_session, row)
    service.set_deadline(db_session, row)
    assert len(reminders(db_session)) == 3


def test_done_removes_unsent(db_session, service):
    row = item(db_session)
    service.set_deadline(db_session, row)
    row.status = 'done'
    service.clear_deadline(db_session, row)
    assert reminders(db_session) == []


def test_ahead_joins_yearly_dates_and_open_deadlines_in_order(db_session, service):
    service.set_deadline(db_session, item(db_session))
    db_session.add(RegItem(source='sebi_circulars', address='https://www.sebi.gov.in/overdue', title='Overdue rule',
                           status='action', deadline=date(2027, 2, 28), published=date(2026, 12, 18)))
    db_session.add_all([
        AdminReminder(key='radar-date-2027-03-15', earliest_date=date(2027, 3, 15), message='Tax rules\nSteps',
                      condition_key='always', recipient='team', sent_at=datetime.now(timezone.utc)),
        AdminReminder(key='radar-date-2027-02-01', earliest_date=date(2027, 2, 1), message='Old',
                      condition_key='always', recipient='team'),
    ])
    db_session.flush()
    rows = service.ahead(db_session, date(2027, 3, 1))
    assert [(r.date, r.what, r.comes_from, r.emails, r.label) for r in rows] == [
        (date(2027, 2, 28), 'Overdue rule', 'SEBI circular, 18 Dec',
         [], 'Overdue rule'),
        (date(2027, 3, 15), 'Tax rules', 'Yearly list', [date(2027, 3, 15)], 'new tax year'),
        (date(2027, 4, 8), 'New categories', 'SEBI circular, 18 Dec',
         [date(2027, 3, 9), date(2027, 3, 25), date(2027, 4, 5)], 'New categories'),
    ]


def test_ahead_shows_only_the_emails_that_really_go(db_session, service):
    service.set_deadline(db_session, item(db_session, date(2027, 3, 11)))
    db_session.flush()
    row, = service.ahead(db_session, date(2027, 3, 1))
    assert row.emails == [date(2027, 3, 8)]


def test_deadline_uses_india_today(db_session, service, monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 3, 1, 20, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(service, 'datetime', Clock, raising=False)
    service.set_deadline(db_session, item(db_session, date(2027, 4, 1)))
    assert [r.earliest_date for r in reminders(db_session)] == [date(2027, 3, 18), date(2027, 3, 29)]
