"""Postgres gate for the J2 price loader: identical rows to the explore-history-rc4 statement on
the real partitioned nav_history, and index probes, not whole-history aggregates, in the plan.

TEST_DATABASE_URL must point at a disposable database migrated to head (partitions included)."""
import os
from datetime import date

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.services.analytics.scheme_universe import load_pool
from app.services.explore import metrics_job as job
from tests.services.explore.test_metrics_prices import (
    CATEGORIES, TODAY, assert_same, build_universe, run_both,
)

pytestmark = pytest.mark.postgres


@pytest.fixture
def pg(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    assert engine.dialect.name == "postgresql"
    with engine.connect() as conn:
        if not conn.scalar(text("SELECT count(*) FROM pg_partitioned_table p JOIN pg_class c ON c.oid = p.partrelid "
                                "WHERE c.relname = 'nav_history'")):
            pytest.skip("nav_history is not partitioned: migrate TEST_DATABASE_URL to head")
    # Everything happens inside one outer transaction that is rolled back, so the migrated
    # database is left as it was; the job's own commits become savepoint releases.
    connection = engine.connect()
    outer = connection.begin()
    db = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield db
    finally:
        db.close()
        outer.rollback()
        connection.close()
        engine.dispose()


@pytest.mark.parametrize("today", [TODAY, date(2024, 2, 29), date(2026, 3, 31)])
def test_loader_matches_the_j2_statement_on_postgres(pg, today):
    build_universe(pg, seed=11)
    assert_same(pg, today)


def test_loader_matches_in_small_chunks_on_postgres(pg, monkeypatch):
    # Per-fund targets go through the VALUES form here; the chunking mimics a legacy pool of thousands.
    build_universe(pg, seed=19)
    monkeypatch.setattr(job, "_WINDOW_BRANCHES", 2)
    monkeypatch.setattr(job, "_PROBE_FUNDS", 7)
    monkeypatch.setattr(job, "_PROBE_BRANCHES", 3)
    assert_same(pg)


def test_job_output_is_identical_on_postgres(pg, monkeypatch):
    build_universe(pg, seed=13)
    # The job takes a session-level advisory lock on its own connection from the engine.
    monkeypatch.setattr(job, "metrics_lock", _no_lock)
    run_both(pg, monkeypatch)


def test_boundary_probe_uses_the_primary_key(pg):
    build_universe(pg, seed=17)
    pool = load_pool(pg, CATEGORIES[0], "direct", on=TODAY)
    ends = {r.scheme_id: TODAY for r in pool if r.nav_date is not None}
    statement = job._newest_on_or_before({sid: TODAY.replace(year=2021) for sid in ends})
    sql = str(statement.compile(dialect=pg.get_bind().dialect, compile_kwargs={"literal_binds": True}))
    plan = "\n".join(row[0] for row in pg.execute(text("EXPLAIN " + sql)))
    assert "nav_history_pkey" in plan or "Index" in plan
    assert "HashAggregate" not in plan and "GroupAggregate" not in plan


from contextlib import contextmanager  # noqa: E402


@contextmanager
def _no_lock(db):
    yield True
