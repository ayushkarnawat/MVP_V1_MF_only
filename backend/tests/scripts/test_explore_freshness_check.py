from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from app.models.reference import ExploreFundMetrics, NavHistory, Scheme

NOW = datetime(2026, 12, 7, 3, tzinfo=timezone.utc)


def seed(db, *, age=timedelta(hours=1), price_days=1):
    scheme = Scheme(id=UUID(int=700), name="Example Growth", amc_name="Example AMC", sebi_category="Flexi Cap")
    db.add(scheme)
    db.flush()
    db.add(ExploreFundMetrics(
        scheme_id=scheme.id, name=scheme.name, amc_name=scheme.amc_name,
        eligibility="ok", computed_at=NOW - age, formula_version="explore-v1",
    ))
    db.add(NavHistory(scheme_id=scheme.id, date=NOW.date() - timedelta(days=price_days), nav=Decimal("10")))
    db.flush()


def test_fresh_returns_empty(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session)
    assert check_freshness(db_session, NOW) == []


def test_old_metrics_flagged(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session, age=timedelta(hours=36, seconds=1))
    assert check_freshness(db_session, NOW) == ["stale_metrics"]


def test_old_price_flagged(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session, price_days=5)
    assert check_freshness(db_session, NOW) == ["stale_prices"]


def test_thresholds_are_inclusive(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session, age=timedelta(hours=36), price_days=4)
    assert check_freshness(db_session, NOW) == []


def test_no_metrics_is_one_reason(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    assert check_freshness(db_session, NOW) == ["no_metrics"]


def test_missing_prices_flagged(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session)
    db_session.query(NavHistory).delete()
    assert check_freshness(db_session, NOW) == ["no_prices"]


def test_newest_write_and_price_used(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session)
    old = Scheme(id=UUID(int=701), name="Old Example", amc_name="Example AMC", sebi_category="Flexi Cap")
    db_session.add(old)
    db_session.flush()
    db_session.add(ExploreFundMetrics(scheme_id=old.id, name=old.name, amc_name=old.amc_name,
                                    eligibility="ok", computed_at=NOW - timedelta(days=5),
                                    formula_version="explore-v1"))
    db_session.add(NavHistory(scheme_id=old.id, date=NOW.date() - timedelta(days=10), nav=Decimal("9")))
    db_session.flush()
    assert check_freshness(db_session, NOW) == []


def test_job_scheduled_after_j2():
    from app.services.admin.job_catalog import CATALOG
    jobs = {job.name: job for job in CATALOG}
    job = jobs["explore-freshness"]
    assert job.schedule == "30 8 * * *"
    assert job.expected_minutes == 60
    # The J2 lane adds its catalogue row separately; its agreed time is 06:45.
    j2_time = ":".join(reversed(jobs["explore-metrics"].schedule.split()[:2])) if "explore-metrics" in jobs else "06:45"
    assert tuple(map(int, j2_time.split(":"))) < (8, 30)
    root = Path(__file__).resolve().parents[3]
    lines = (root / "deploy/leapswitch/crontab.leapswitch").read_text().splitlines()
    line = next(line for line in lines if "$RUN explore-freshness " in line)
    assert line.split()[:5] == ["30", "8", "*", "*", "*"]
    assert job.argv == ("scripts/jobs/explore_freshness_check.py",)
    assert line.endswith(job.argv[0])


@pytest.mark.parametrize("reasons,exit_code", [([], 0), (["stale_metrics", "stale_prices"], 1)])
def test_main_alerts_and_exits(db_session, monkeypatch, reasons, exit_code):
    from scripts.jobs import explore_freshness_check as job
    monkeypatch.setattr(job, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(job, "check_freshness", lambda db, now: reasons)
    alerts = []
    monkeypatch.setattr(job, "_alert", lambda *args: alerts.append(args))
    with pytest.raises(SystemExit) as exc:
        job.main([])
    assert exc.value.code == exit_code
    assert [args[1] for args in alerts] == reasons


def test_oldest_live_row_flagged(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session)
    old = Scheme(id=UUID(int=702), name="Lagging Example", amc_name="Example AMC", sebi_category="Flexi Cap")
    db_session.add(old)
    db_session.flush()
    db_session.add(ExploreFundMetrics(scheme_id=old.id, name=old.name, amc_name=old.amc_name, eligibility="ok",
                                    is_live=True, computed_at=NOW - timedelta(hours=40), formula_version="explore-v1"))
    db_session.flush()
    assert check_freshness(db_session, NOW) == ["stale_live_metrics"]


def test_future_dated_price_does_not_hide_staleness(db_session):
    from scripts.jobs.explore_freshness_check import check_freshness
    seed(db_session, price_days=6)
    db_session.add(NavHistory(scheme_id=UUID(int=700), date=NOW.date() + timedelta(days=3), nav=Decimal("11")))
    db_session.flush()
    assert check_freshness(db_session, NOW) == ["stale_prices"]


def test_run_job_pattern_covers_explore_and_news_alerts():
    root = Path(__file__).resolve().parents[3]
    text = (root / "deploy/leapswitch/scripts/run-job.sh").read_text(encoding="utf-8")
    assert "EXPLORE_METRICS_ALERT" in text and "FUND_NEWS_ALERT" in text
