import asyncio
import os
from contextlib import nullcontext
from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
import pytest


@pytest.fixture
def job(monkeypatch):
    from scripts.jobs import reg_watch_poll as job
    from app.services.reg_watch.poll import PollResult
    state = SimpleNamespace(summary=[], package=0, weekly=0)
    monkeypatch.setattr(job, 'SessionLocal', lambda: nullcontext(SimpleNamespace(rollback=lambda: None)))
    async def poll(db, client, now):
        return PollResult(7, 7, 2, 0)
    async def package(db, client):
        state.package += 1
    monkeypatch.setattr(job, 'poll', poll)
    monkeypatch.setattr(job, 'check_package', package)
    monkeypatch.setattr(job, 'send_waiting', lambda db, now: 2)
    monkeypatch.setattr(job, 'send_friday', lambda db, now: setattr(state, 'weekly', state.weekly + 1) or 3)
    monkeypatch.setattr(job, 'emit_summary', lambda **kw: state.summary.append(kw))
    monkeypatch.setattr(job, '_first_run_today', lambda db, now: True)
    return job, state


def test_all_pages_unreadable_exits_1(job, monkeypatch):
    from app.services.reg_watch.poll import PollResult
    module, state = job
    async def unreadable(db, client, now):
        return PollResult(0, 7, 0, 0)
    monkeypatch.setattr(module, 'poll', unreadable)
    assert module.main([]) == 1
    assert state.summary[0]['pages_ok'] == 0


def test_job_mail_failure_exits_1_and_summarizes(job, monkeypatch):
    module, state = job
    def fail(db, now):
        raise RuntimeError('mail unavailable')
    monkeypatch.setattr(module, 'send_waiting', fail)
    assert module.main([]) == 1 and len(state.summary) == 1


def test_a_second_run_beside_the_first_does_nothing(job, monkeypatch):
    module, state = job
    monkeypatch.setattr(module, 'only_run', lambda: nullcontext(False))
    assert module.main([]) == 0
    assert state.summary == [] and state.package == 0


@pytest.mark.postgres
@pytest.mark.skipif(not os.environ.get('TEST_DATABASE_URL'), reason='needs a disposable Postgres')
def test_the_lock_lets_one_run_in_and_is_given_back(monkeypatch):
    from sqlalchemy import create_engine
    from scripts.jobs import reg_watch_poll as module
    engine = create_engine(os.environ['TEST_DATABASE_URL'])
    monkeypatch.setattr(module, 'engine', engine)
    with module.only_run() as first, module.only_run() as second:
        assert (first, second) == (True, False)
        assert engine.connect().exec_driver_sql(
            "SELECT count(*) FROM pg_stat_activity WHERE state = 'idle in transaction'").scalar() == 0
    with module.only_run() as again:
        assert again is True
    engine.dispose()


def test_job_weekly_only_sends_friday(job):
    module, state = job
    assert module.main(['--weekly']) == 0
    assert state.weekly == 1 and state.package == 0
    assert state.summary == [dict(pages_ok=0, pages_total=0, new=0, emailed=3)]


def test_job_package_only_first_run_of_day(job, monkeypatch):
    module, state = job
    assert module.main([]) == 0 and state.package == 1
    monkeypatch.setattr(module, '_first_run_today', lambda db, now: False)
    assert module.main([]) == 0 and state.package == 1
    assert state.summary[0] == dict(pages_ok=7, pages_total=7, new=2, emailed=2)


def test_a_run_that_ends_beside_the_first_does_not_cost_the_package_check(job, monkeypatch):
    from app.services.reg_watch.poll import PollResult
    module, state = job
    async def poll(db, client, now):
        monkeypatch.setattr(module, '_first_run_today', lambda db, now: False)
        return PollResult(7, 7, 0, 0)
    monkeypatch.setattr(module, 'poll', poll)
    assert module.main([]) == 0 and state.package == 1


def test_first_run_uses_persisted_ist_day_and_ignores_missed_runs(db_session):
    from app.models.admin import JobExecution
    from app.services.admin.job_catalog import sync_registry
    from scripts.jobs.reg_watch_poll import _first_run_today
    sync_registry(db_session)
    db_session.commit()
    now = datetime(2026, 12, 26, 2, tzinfo=timezone.utc)
    assert _first_run_today(db_session, now)
    row = JobExecution(job='reg-watch-poll', status='missed', triggered_by='watcher',
                       started_at=datetime(2026, 12, 25, 20, tzinfo=timezone.utc),
                       ended_at=datetime(2026, 12, 25, 20, tzinfo=timezone.utc))
    db_session.add(row)
    db_session.commit()
    assert _first_run_today(db_session, now)
    row.status = 'ok'
    db_session.commit()
    assert not _first_run_today(db_session, now)
    assert _first_run_today(db_session, datetime(2026, 12, 27, 2, tzinfo=timezone.utc))
