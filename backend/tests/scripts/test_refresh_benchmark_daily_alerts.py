"""Fix round 2 (9 Dec 2026): benchmark-daily raises BENCHMARK_ALERT (which marks the run 'attention' and e-mails)
only when an index fails on two consecutive runs that had new data. The first miss is retried and then logged
without the alert token. 'Failed last time' is read from the stored history: an index whose newest saved day is
older than the newest day most other indices have saved missed the previous run."""
from datetime import date, timedelta
from decimal import Decimal

from app.models.enums import BenchmarkIndex, BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from tests.scripts.test_background_jobs import _load_job

TRI = BenchmarkReturnType.TRI


def _store(db, key, day):
    db.add(BenchmarkIndexHistory(index_name=key, return_type=TRI, date=day, value=Decimal("100")))


def _run(db_session, monkeypatch, failing):
    job = _load_job("refresh_benchmark_daily")
    seen = {}

    async def fake_ensure(db, index, start_date, end_date, *, return_type, fresh_within, retry_delays=(), alert=True):
        key = getattr(index, "value", index)
        seen[(key, return_type)] = {"alert": alert, "retry_delays": retry_delays}
        return key not in failing

    monkeypatch.setattr(job, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(job, "_PACE_SECONDS", 0)
    monkeypatch.setattr(job, "ensure_index_history_fresh", fake_ensure)
    job.main()
    return job, seen


def test_every_fetch_gets_paced_retries(db_session, monkeypatch):
    job, seen = _run(db_session, monkeypatch, failing=set())

    assert job._RETRY_DELAYS and all(d > 0 for d in job._RETRY_DELAYS)
    assert all(v["retry_delays"] == job._RETRY_DELAYS for v in seen.values())


def test_an_index_that_was_current_after_the_last_run_does_not_alert_on_its_first_miss(db_session, monkeypatch):
    for key in ("nifty_50", "nifty50_equal_weight", "nifty100_equal_weight"):
        _store(db_session, key, date(2026, 12, 8))
    db_session.commit()

    _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"})

    assert seen[("nifty50_equal_weight", TRI)]["alert"] is False


def test_an_index_that_already_missed_the_last_run_alerts_on_the_second_miss(db_session, monkeypatch):
    for key in ("nifty_50", "nifty100_equal_weight", "nifty500_equal_weight"):
        _store(db_session, key, date(2026, 12, 8))
    _store(db_session, "nifty50_equal_weight", date(2026, 12, 5))   # missed Monday's data
    db_session.commit()

    _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"})

    assert seen[("nifty50_equal_weight", TRI)]["alert"] is True


def test_an_index_with_no_saved_history_alerts_at_once(db_session, monkeypatch):
    _store(db_session, "nifty_50", date(2026, 12, 8))
    db_session.commit()

    _, seen = _run(db_session, monkeypatch, failing=set())

    assert seen[("nifty_alpha_50", TRI)]["alert"] is True
    assert seen[(BenchmarkIndex.NIFTY_50.value, TRI)]["alert"] is False
    # PRICE has no saved rows at all in this database: alert.
    assert seen[(BenchmarkIndex.NIFTY_50.value, BenchmarkReturnType.PRICE)]["alert"] is True


def test_one_odd_index_ahead_of_the_rest_does_not_make_everyone_look_behind(db_session, monkeypatch):
    for key in ("nifty_50", "nifty_100", "nifty_200", "nifty50_equal_weight"):
        _store(db_session, key, date(2026, 12, 8))
    _store(db_session, "nifty_50_arbitrage", date(2026, 12, 9))
    db_session.commit()

    _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"})

    assert seen[("nifty50_equal_weight", TRI)]["alert"] is False
