import importlib
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.admin import AdminAuditLog, AdminUser, JobExecution
from app.models.admin_reminders import AdminReminder
from app.models.reg_items import RegItem
from app.services.admin.job_catalog import sync_registry

NOW = datetime(2027, 3, 1, 9, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    from app.services.reg_watch import deadlines

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW.astimezone(tz)

    monkeypatch.setattr(deadlines, 'datetime', Clock)


def service():
    assert importlib.util.find_spec('app.services.reg_watch.admin'), 'radar admin service missing'
    return importlib.import_module('app.services.reg_watch.admin')


def add(db, **values):
    row = RegItem(**(dict(source='sebi_circulars', address=f'https://www.sebi.gov.in/{len(db.new)}',
                         title='Fund categories', published=date(2027, 3, 1), words=['fund'], areas=['categories', 'ter']) | values))
    db.add(row)
    return row


def test_waiting_is_matched_and_undecided(db_session):
    api = service()
    baseline = add(db_session, baseline=True)
    package = add(db_session, source='package')
    add(db_session, words=[])
    add(db_session, status='noted')
    db_session.commit()
    assert api.waiting_count(db_session) == 2
    page = api.list_items(db_session, tab='decision', page=1, now=NOW)
    assert {r.id for r in page.rows} == {baseline.id, package.id}
    assert page.tiles.waiting == 2
    assert page.rows[0].touches == 'Statement layout'
    assert api.get_item(db_session, package.id).page_url == 'https://pypi.org/project/casparser/'


def test_tiles_count_this_months_sebi_circulars_only(db_session):
    api = service()
    add(db_session)
    add(db_session, words=[])
    add(db_session, published=date(2027, 2, 28))
    add(db_session, source='sebi_press')
    add(db_session, source='sebi_master')
    add(db_session, source='package')
    db_session.commit()
    assert api.list_items(db_session, tab='all', page=1, now=NOW).tiles.published_this_month == 2


def test_last_read_comes_from_the_latest_finished_run(db_session):
    api = service()
    sync_registry(db_session)
    db_session.flush()
    for age, ended, counts, job in [
        (3, True, {'pages_ok': 6, 'pages_total': 7}, 'reg-watch-poll'),
        (2, True, {'pages_ok': 7, 'pages_total': 7}, 'reg-watch-poll'),
        (1, False, {}, 'reg-watch-poll'),
        (1, True, {}, 'reg-watch-poll'),  # it found the other run still reading
        (0, True, {'pages_ok': 0, 'pages_total': 0}, 'reg-watch-weekly'),
    ]:
        db_session.add(JobExecution(job=job, started_at=NOW-timedelta(hours=age),
                                   ended_at=NOW-timedelta(hours=age)+timedelta(minutes=1) if ended else None,
                                   status='ok' if ended else 'running', triggered_by='cron', counts=counts))
    db_session.commit()
    r = api.list_items(db_session, tab='decision', page=1, now=NOW)
    assert (r.pages_ok, r.pages_total) == (7, 7)
    assert r.checked_at == NOW-timedelta(hours=2)+timedelta(minutes=1)


def test_action_sets_deadline_reminders_and_audit(db_session):
    api = service()
    row = add(db_session)
    actor = AdminUser(name='Invented Owner', email='owner@example.test', role='owner', status='active')
    db_session.add(actor)
    db_session.commit()
    deadline = NOW.date() + timedelta(days=45)
    result = api.decide(db_session, actor, row.id, status='action', deadline=deadline, note='Review this rule', now=NOW)
    assert (result.status, result.decided_by, result.note) == ('action', 'Invented Owner', 'Review this rule')
    assert len(list(db_session.scalars(select(AdminReminder)))) == 3
    log = db_session.scalar(select(AdminAuditLog))
    assert (log.action, log.target, log.reason) == ('radar.decision', str(row.id), 'Review this rule')
    assert log.before == {'status': 'new', 'deadline': None, 'note': None}
    assert log.after == {'status': 'action', 'deadline': deadline.isoformat(), 'note': 'Review this rule'}
    api.decide(db_session, actor, row.id, status='done', deadline=None, note='Finished review', now=NOW)
    assert list(db_session.scalars(select(AdminReminder))) == []


@pytest.mark.parametrize('values', [
    {'note': ''}, {'note': ' '}, {'note': 'x'*2001},
    {'status': 'action'}, {'status': 'action', 'deadline': date(2027, 2, 28)},
    {'deadline': date(2027, 4, 1)}, {'status': 'new'},
])
def test_invalid_decisions_leave_the_item_unchanged(db_session, values):
    api = service()
    row = add(db_session)
    actor = AdminUser(name='Invented Owner', email='owner@example.test', role='owner', status='active')
    db_session.add(actor)
    db_session.commit()
    with pytest.raises(ValueError):
        api.decide(db_session, actor, row.id, now=NOW,
                   **(dict(status='noted', deadline=None, note='Reviewed this rule') | values))
    assert row.status == 'new'
    assert list(db_session.scalars(select(AdminAuditLog))) == []
    assert list(db_session.scalars(select(AdminReminder))) == []


def test_list_paginates_filters_and_preserves_plain_text(db_session):
    api = service()
    for n in range(51):
        add(db_session, address=f'https://www.sebi.gov.in/{n}#fragment',
            published=date(2027, 2, 1)+timedelta(days=n), title=f'<b>Title {n}</b>')
    add(db_session, source='package', address='pypi:casparser==1.6.0')
    db_session.commit()
    page = api.list_items(db_session, tab='all', page=1, now=NOW)
    assert (len(page.rows), page.total, page.page, page.page_size) == (50, 51, 1, 50)
    assert page.rows[0].title == '<b>Title 50</b>'
    last = api.list_items(db_session, tab='all', page=2, now=NOW)
    assert [r.title for r in last.rows] == ['<b>Title 0</b>']
    detail = api.get_item(db_session, last.rows[0].id)
    assert detail.page_url.endswith('#fragment')
    assert detail.areas[0].paths[0] == 'fund_classification.py'
    assert api.list_items(db_session, tab='ahead', page=1, now=NOW).rows == []
    with pytest.raises(LookupError):
        api.get_item(db_session, 9999)


def test_action_tab_orders_deadlines(db_session):
    api = service()
    add(db_session, status='action', deadline=date(2027, 4, 9))
    add(db_session, status='action', deadline=date(2027, 4, 8))
    add(db_session, status='done')
    db_session.commit()
    page = api.list_items(db_session, tab='action', page=1, now=NOW)
    assert [r.deadline for r in page.rows] == [date(2027, 4, 8), date(2027, 4, 9)]
    assert page.tiles.newest is None  # nothing waits, so there is no newest one waiting
    assert page.tiles.action == 2 and page.tiles.next.date == date(2027, 4, 8)


def test_an_overdue_action_is_not_the_next_date(db_session):
    api = service()
    add(db_session, status='action', deadline=date(2027, 2, 26))
    add(db_session, status='action', deadline=date(2027, 4, 8), title='Next rule')
    add(db_session, published=date(2027, 1, 5))
    add(db_session, published=date(2027, 2, 20), words=[])
    db_session.commit()
    page = api.list_items(db_session, tab='action', page=1, now=NOW)
    assert [r.date for r in page.ahead] == [date(2027, 2, 26), date(2027, 4, 8)]
    assert (page.tiles.next.date, page.tiles.newest) == (date(2027, 4, 8), date(2027, 1, 5))


def test_saving_the_same_deadline_again_keeps_todays_reminder(db_session):
    api = service()
    row = add(db_session)
    actor = AdminUser(name='Invented Owner', email='owner@example.test', role='owner', status='active')
    db_session.add(actor)
    db_session.commit()
    deadline = NOW.date() + timedelta(days=45)
    api.decide(db_session, actor, row.id, status='action', deadline=deadline, note='First note', now=NOW)
    today = db_session.scalar(select(AdminReminder).order_by(AdminReminder.earliest_date))
    today.earliest_date = NOW.date()
    db_session.commit()
    api.decide(db_session, actor, row.id, status='action', deadline=deadline, note='Second note', now=NOW)
    rows = list(db_session.scalars(select(AdminReminder).order_by(AdminReminder.earliest_date)))
    assert len(rows) == 3 and rows[0].earliest_date == NOW.date()
    assert all('Second note' in r.message for r in rows)


def test_audit_failure_rolls_back_decision_and_reminders(db_session, monkeypatch):
    api = service()
    row = add(db_session)
    actor = AdminUser(name='Invented Owner', email='owner@example.test', role='owner', status='active')
    db_session.add(actor)
    db_session.commit()

    def fail(*args, **kwargs):
        raise RuntimeError('Audit unavailable')

    monkeypatch.setattr(api, 'audit', fail)
    with pytest.raises(RuntimeError, match='Audit unavailable'):
        api.decide(db_session, actor, row.id, status='action', deadline=NOW.date()+timedelta(days=45),
                   note='Review this rule', now=NOW)
    assert row.status == 'new' and list(db_session.scalars(select(AdminReminder))) == []


@pytest.mark.parametrize('count', [0, 3])
def test_today_tile(db_session, count):
    service()
    from app.services.admin import today
    for n in range(count):
        add(db_session)
    db_session.commit()
    tile = today._PROVIDERS['radar'][1](db_session, NOW).tile
    assert (tile.label, tile.value, tile.note, tile.tone) == (
        'Rule radar', str(count), 'Need a decision' if count else 'Nothing waiting', 'warn' if count else 'neutral')
    assert today._PROVIDERS['radar'][0] == -1
