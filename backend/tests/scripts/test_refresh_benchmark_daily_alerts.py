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


TODAY = date(2026, 12, 10)  # a Thursday; fixed so the expected-day check does not depend on the real date
EVERYTHING = object()


def _run(db_session, monkeypatch, failing, today=TODAY):
    job = _load_job("refresh_benchmark_daily")
    seen = {}

    def failed(key):
        if failing is EVERYTHING:
            return True
        return failing(key) if callable(failing) else key in failing

    async def fake_ensure(db, index, start_date, end_date, *, return_type, fresh_within, retry_delays=(), alert=True):
        key = getattr(index, "value", index)
        seen[(key, return_type)] = {"alert": alert, "retry_delays": retry_delays}
        return not failed(key)

    monkeypatch.setattr(job, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(job, "_PACE_SECONDS", 0)
    monkeypatch.setattr(job, "_today", lambda: today)
    monkeypatch.setattr(job, "ensure_index_history_fresh", fake_ensure)
    job.main()
    return job, seen


# --- Independent review, 10 Dec 2026 (B1): an outage that hits all or most indices must e-mail. ---------------
import logging  # noqa: E402

from tests.scripts.test_run_job_attention_pattern import matches_attention  # noqa: E402


def _emailing_lines(caplog):
    return [r.getMessage() for r in caplog.records if matches_attention(r.getMessage())]


def _seed_current(db):
    for key in ("nifty_50", "nifty50_equal_weight", "nifty100_equal_weight"):
        _store(db, key, date(2026, 12, 8))
    db.commit()


def test_a_failure_of_every_index_emails_at_job_level(db_session, monkeypatch, caplog):
    _seed_current(db_session)
    with caplog.at_level(logging.INFO):
        _run(db_session, monkeypatch, failing=EVERYTHING)
    assert any("most_fetches_failed" in line for line in _emailing_lines(caplog))


def test_a_failure_of_most_indices_emails_at_job_level(db_session, monkeypatch, caplog):
    _seed_current(db_session)
    survivors = {"nifty_50", "nifty_100", "nifty_200"}
    with caplog.at_level(logging.INFO):
        _run(db_session, monkeypatch, failing=lambda key: key not in survivors)
    assert any("most_fetches_failed" in line for line in _emailing_lines(caplog))


def test_one_one_off_failure_still_does_not_email(db_session, monkeypatch, caplog):
    _seed_current(db_session)
    with caplog.at_level(logging.INFO):
        _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"})
    assert seen[("nifty50_equal_weight", TRI)]["alert"] is False
    # The fake fetch logs nothing per index, so any e-mailing line here would be a job-level one.
    assert _emailing_lines(caplog) == []


def test_indices_all_stuck_on_an_old_day_alert_on_their_next_failure(db_session, monkeypatch):
    # Every index stopped a week ago: the most common day is that old day, so the old rule saw them all as current.
    for key in ("nifty_50", "nifty50_equal_weight", "nifty100_equal_weight"):
        _store(db_session, key, date(2026, 12, 2))
    db_session.commit()
    _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"})
    assert seen[("nifty50_equal_weight", TRI)]["alert"] is True


def test_one_holiday_is_tolerated_against_the_expected_day(db_session, monkeypatch):
    # Thursday's run: Tuesday's close came with Wednesday's run; Monday is allowed for one holiday.
    for key in ("nifty_50", "nifty50_equal_weight", "nifty100_equal_weight"):
        _store(db_session, key, date(2026, 12, 7))
    db_session.commit()
    _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"})
    assert seen[("nifty50_equal_weight", TRI)]["alert"] is False


def test_a_monday_run_skips_the_weekend_when_working_out_the_expected_day(db_session, monkeypatch):
    # Monday 14 Dec: Thursday's close came with Friday's run; Wednesday is allowed for one holiday.
    for key in ("nifty_50", "nifty50_equal_weight", "nifty100_equal_weight"):
        _store(db_session, key, date(2026, 12, 9))
    db_session.commit()
    _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"}, today=date(2026, 12, 14))
    assert seen[("nifty50_equal_weight", TRI)]["alert"] is False
    for key in ("nifty_50", "nifty50_equal_weight", "nifty100_equal_weight"):
        _store(db_session, key, date(2026, 12, 8))   # Tuesday: one day more than the holiday allowance
    db_session.query(BenchmarkIndexHistory).filter_by(date=date(2026, 12, 9)).delete()
    db_session.commit()
    _, seen = _run(db_session, monkeypatch, failing={"nifty50_equal_weight"}, today=date(2026, 12, 14))
    assert seen[("nifty50_equal_weight", TRI)]["alert"] is True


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
