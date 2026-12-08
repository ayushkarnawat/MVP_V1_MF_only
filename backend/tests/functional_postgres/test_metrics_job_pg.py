"""VM gate: TEST_DATABASE_URL must point at a disposable migrated database."""
import os
import time
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from app.db.base import Base
from app.models.reference import NavHistory
from app.services.explore import metrics_job as job
from tests.services.explore.test_metrics_job import TODAY, seed

pytestmark = pytest.mark.postgres


@pytest.fixture
def pg_db(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    schema = f"metrics_test_{uuid4().hex}"
    admin = create_engine(url)
    assert admin.dialect.name == "postgresql"
    with admin.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(url, connect_args={"options": f"-csearch_path={schema},public"},
                           execution_options={"schema_translate_map": {None: schema}})
    try:
        Base.metadata.create_all(engine)
        monkeypatch.setattr(job, "get_setting", lambda db, key, default, **kw: True if key == "explore.gap_repair_done" else default)
        monkeypatch.setattr("app.services.analytics.benchmark_windows.ist_today", lambda: TODAY)
        with Session(engine) as db:
            yield db
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


def test_postgres_advisory_lock_survives_commit(pg_db):
    seed(pg_db)
    with Session(pg_db.get_bind()) as other:
        with job.metrics_lock(pg_db) as acquired:
            assert acquired
            pg_db.commit()
            report = job.run_explore_metrics(other, TODAY)
            assert report.exit_code == report.rows_written == 0
        assert job.run_explore_metrics(other, TODAY).rows_written == 1


def test_postgres_advisory_lock_released_after_exception(pg_db):
    with pytest.raises(ValueError):
        with job.metrics_lock(pg_db) as acquired:
            assert acquired
            raise ValueError("invented failure")
    with job.metrics_lock(pg_db) as acquired:
        assert acquired


def test_postgres_run_under_memory_budget(pg_db):
    import resource
    # Twenty disjoint pools, 2,000 funds and 1.6 million prices. Insert in bounded chunks;
    # J2 must release every pool instead of retaining all those daily series.
    for pool in range(20):
        funds = seed(pg_db, 100, category=f"VM Category {pool:02}")
        identifiers = [fund.id for fund in funds]
        for identifier in identifiers:
            pg_db.execute(insert(NavHistory).on_conflict_do_nothing(), [
                {"scheme_id": identifier, "date": TODAY-timedelta(days=day),
                 "nav": Decimal("100") + Decimal(day % 17) / 100}
                for day in range(2, 802)
                if TODAY-timedelta(days=day) not in {TODAY.replace(year=2025), TODAY.replace(year=2023)}
            ])
        pg_db.commit()
        pg_db.expunge_all()
    started = time.monotonic()
    report = job.run_explore_metrics(pg_db, TODAY)
    assert report.pools_total == 20 and report.pools_failed == 0
    assert report.rows_written == 2000 and report.exit_code == 0
    assert time.monotonic() - started < 900
    # Linux ru_maxrss is KiB; this gate runs on the LeapSwitch VM.
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss < 1024 * 1024
    assert len(pg_db.identity_map) < 200
