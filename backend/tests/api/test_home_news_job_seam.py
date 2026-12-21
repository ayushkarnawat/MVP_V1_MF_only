import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import home_news
from app.config import settings
from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry
from app.models.news import JobRun
from app.services.admin.job_catalog import sync_registry
from app.services.admin.job_recording import end_execution, start_execution


def test_home_news_reads_feed_time_through_the_seam(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__, JobRun.__table__])
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    old = now - timedelta(days=10)
    newer = now - timedelta(days=4)
    user = SimpleNamespace(id=uuid.uuid4())
    context = SimpleNamespace(scope="aggregate", member_id=None, member_ids=[], members=[])

    async def holdings(*args, **kwargs):
        return []

    async def allocation(*args, **kwargs):
        return {}

    monkeypatch.setattr(settings, "news_enabled", True)
    monkeypatch.setattr(home_news, "resolve_scope", lambda *args: context)
    monkeypatch.setattr(home_news, "compute_holdings", holdings)
    monkeypatch.setattr(home_news, "load_allocation", allocation)
    monkeypatch.setattr(home_news, "load_fresh_sections", lambda *args, **kwargs: {})
    monkeypatch.setattr(home_news, "build_watchlist", lambda *args, **kwargs: None)
    with Session(engine) as db:
        sync_registry(db)
        db.add(JobRun(job_name="refresh_news", last_success_at=old))
        db.flush()
        original = asyncio.run(home_news._news(db, user, None, now))
        assert original.feed_as_of == old and original.hidden
        execution_id = start_execution(db, "news-refresh", triggered_by="cron", now=newer)
        end_execution(db, execution_id, exit_code=0, output="done", now=newer)
        refreshed = asyncio.run(home_news._news(db, user, None, now))
        assert refreshed.feed_as_of == newer and refreshed.hidden
    engine.dispose()
