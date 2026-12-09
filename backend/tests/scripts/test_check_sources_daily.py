import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import httpx

from app.models.source_checks import SourceCheck
from app.services.source_watch import check
from app.services.source_watch.check import run_source_check
from app.services.source_watch.registry import SourceEntry, SourceKind
from app.services.source_watch.state import ChangeLine, CheckOutcome
from scripts.jobs import check_sources_daily as job

DAY = datetime(2026, 12, 1, tzinfo=timezone.utc)
DAILY = SourceEntry("daily", "https://a.example/", "a.example", SourceKind.HTML, "Daily feed")
WEEKLY = SourceEntry("weekly", "https://b.example/", "b.example", SourceKind.HTML, "Weekly feed", cadence="weekly")


def _complete(coro):
    try:
        coro.send(None)
    except StopIteration as done:
        return done.value
    finally:
        coro.close()
    raise AssertionError("Unexpected async I/O in job unit test")


def test_job_prints_alert_lines_and_exits_zero_on_changes(monkeypatch, capsys):
    async def run(db, **kwargs):
        return CheckOutcome([ChangeLine("feed", "status_404", "Test feed", False, "a.example")], [], [], 0)
    monkeypatch.setattr(job, "run_source_check", run)
    assert _complete(job.main_async(None, now=DAY)) == 0
    assert "SOURCE_CHECK_ALERT source=feed reason=status_404" in capsys.readouterr().out


def test_disabled_job_does_nothing(monkeypatch):
    monkeypatch.setattr(job.settings, "source_check_enabled", False)
    monkeypatch.setattr(job, "run_source_check", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("must not run")))
    assert _complete(job.main_async(None, now=DAY)) == 0


def test_unexpected_job_exception_rolls_back_and_exits_one(monkeypatch, caplog):
    rolled_back = []
    async def run(db, **kwargs):
        raise ValueError("token=hidden")
    monkeypatch.setattr(job, "run_source_check", run)
    assert _complete(job.main_async(SimpleNamespace(rollback=lambda: rolled_back.append(True)), now=DAY)) == 1
    assert rolled_back == [True] and "hidden" not in caplog.text


class Sender:
    def __init__(self):
        self.sent = []

    def send_email(self, **message):
        self.sent.append(message)


def _run(db, now, entries, sender, handler):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await run_source_check(db, now=now, client=client, sender=sender, entries=entries)
    return asyncio.run(go())


def test_weekly_sources_are_probed_only_on_sunday(db_session, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_EMAIL", "ops@example.test")
    calls = []
    def handler(request):
        calls.append(request.url.host)
        return httpx.Response(200, text="<html>ok</html>")
    _run(db_session, DAY, (DAILY, WEEKLY), Sender(), handler)
    assert calls == ["a.example"]
    calls.clear()
    _run(db_session, datetime(2026, 12, 5, 20, tzinfo=timezone.utc), (DAILY, WEEKLY), Sender(), handler)
    assert calls == ["a.example", "b.example"]


def test_nothing_changed_sends_nothing(db_session):
    sender = Sender()
    _run(db_session, DAY, (DAILY,), sender, lambda request: httpx.Response(200, text="<html>ok</html>"))
    assert sender.sent == []


def test_changed_source_sends_once_and_resolution_sends_once(db_session, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_EMAIL", "ops@example.test")
    sender = Sender()
    for status in (404, 404, 200):
        _run(db_session, DAY, (DAILY,), sender, lambda request: httpx.Response(status, text="<html>page</html>"))
    assert len(sender.sent) == 2
    assert "Fixed:" in sender.sent[-1]["body"] and "All clear" in sender.sent[-1]["body"]
    assert db_session.query(SourceCheck).one().last_emailed_at is not None


def test_requests_are_sequential_and_paced_per_host(db_session, monkeypatch):
    clock = [0]
    starts = []
    async def sleep(seconds):
        clock[0] += seconds
    monkeypatch.setattr(check, "_clock", lambda: clock[0])
    monkeypatch.setattr(check, "_sleep", sleep)
    second = SourceEntry("second", "https://a.example/second", "a.example", SourceKind.HTML, "Other feed")
    _run(db_session, DAY, (DAILY, WEEKLY, second), Sender(), lambda request: starts.append(clock[0]) or httpx.Response(200, text="<html>ok</html>"))
    assert starts == [0, 1]


def test_failed_email_keeps_outcome_for_layer_two_alerts(db_session, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_EMAIL", "ops@example.test")
    class FailedSender:
        def send_email(self, **message):
            raise RuntimeError("private recipient")
    outcome = _run(db_session, DAY, (DAILY,), FailedSender(), lambda request: httpx.Response(404, text="<html>page</html>"))
    assert len(outcome.new_changes) == 1
    assert db_session.query(SourceCheck).one().last_emailed_at is None
