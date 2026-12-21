from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry
from app.models.news import JobRun
from app.services.admin.job_catalog import sync_registry
from app.services.admin.job_recording import end_execution, last_success_at, start_execution


NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__, JobRun.__table__])
    with Session(engine) as db:
        sync_registry(db)
        yield db
    engine.dispose()


@pytest.mark.parametrize("exit_code,output,status", [(1, "failed", "failed"), (0, "PORTFOLIO_ALERT invented late", "attention"), (0, "NAV_PROBLEM missing", "attention"), (0, "done", "ok")])
def test_status_failed_attention_ok(db, exit_code, output, status):
    execution_id = start_execution(db, "nav-daily", triggered_by="cron", now=NOW)
    row = end_execution(db, execution_id, exit_code=exit_code, output=output, now=NOW + timedelta(minutes=1))
    assert row.status == status and row.exit_code == exit_code and row.ended_at is not None


def test_counts_last_summary_redacted_and_decimal_is_string(db):
    execution_id = start_execution(db, "nav-daily", triggered_by="cron", params={"token": "invented"}, now=NOW)
    row = end_execution(db, execution_id, exit_code=0, output='JOB_SUMMARY {"navs":1}\nJOB_SUMMARY {"navs":12,"amount":1.25,"token":"invented"}', now=NOW)
    assert row.counts == {"navs": 12, "amount": "1.25", "token": "[removed]"}
    assert row.params == {"token": "[removed]"}


def test_warnings_and_log_excerpt_are_bounded_and_redacted(db):
    execution_id = start_execution(db, "nav-daily", triggered_by="cron", now=NOW)
    output = "\n".join(["NAV_PROBLEM abcde1234f access_token=invented" for _ in range(60)])
    output += "\n" + "!" * 8000 + "\nBearer invented-token mail invented@example.test"
    row = end_execution(db, execution_id, exit_code=0, output=output, now=NOW)
    assert len(row.warnings) == 50 and all("[pan]" in warning and "[token]" in warning for warning in row.warnings)
    assert "invented-token" not in row.log_excerpt and "invented@example.test" not in row.log_excerpt
    assert len(row.log_excerpt) <= 8000


def test_finished_execution_cannot_be_rewritten(db):
    execution_id = start_execution(db, "nav-daily", triggered_by="cron", now=NOW)
    end_execution(db, execution_id, exit_code=1, output="failed", now=NOW)
    row = end_execution(db, execution_id, exit_code=0, output="ok", now=NOW)
    assert row.status == "failed"


def test_last_success_takes_later_source_and_includes_attention(db):
    assert last_success_at(db, "refresh_news") is None
    db.add(JobRun(job_name="refresh_news", last_success_at=NOW - timedelta(days=1)))
    db.flush()
    assert last_success_at(db, "refresh_news") == NOW - timedelta(days=1)
    execution_id = start_execution(db, "news-refresh", triggered_by="cron", now=NOW)
    end_execution(db, execution_id, exit_code=0, output="NEWS_ALERT invented", now=NOW + timedelta(minutes=1))
    assert last_success_at(db, "refresh_news") == NOW + timedelta(minutes=1)
    failed_id = start_execution(db, "news-refresh-catchup", triggered_by="cron", now=NOW + timedelta(hours=1))
    end_execution(db, failed_id, exit_code=1, output="failed", now=NOW + timedelta(hours=2))
    assert last_success_at(db, "refresh_news") == NOW + timedelta(minutes=1)
