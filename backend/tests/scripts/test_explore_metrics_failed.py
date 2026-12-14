from datetime import datetime, timezone

from sqlalchemy.orm import sessionmaker

from app.models.news import JobRun

NOW = datetime(2026, 12, 8, 3, tzinfo=timezone.utc)


def test_fatal_error_writes_failed_row(db_session, monkeypatch):
    from scripts.jobs import explore_metrics as job
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW
    def fail(*args, **kwargs):
        raise ValueError("invented fatal metrics failure")
    monkeypatch.setattr(job, "datetime", Clock)
    monkeypatch.setattr(job, "SessionLocal", sessionmaker(bind=db_session.get_bind()))
    monkeypatch.setattr(job, "run_explore_metrics", fail)
    assert job.main([]) == 1
    row = db_session.get(JobRun, "explore-metrics-failed")
    assert row is not None
    assert row.last_success_at.replace(tzinfo=timezone.utc) == NOW
