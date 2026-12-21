import importlib.util
import logging
from datetime import date
from pathlib import Path
from unittest.mock import Mock

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from app.services.ops.partition_guard import missing_partitions
from scripts.jobs.partition_guard import run


def postgres_session(*present: bool) -> Mock:
    db = Mock(spec=Session)
    db.get_bind.return_value.dialect.name = "postgresql"
    db.scalar.side_effect = present
    return db


def test_guard_lists_missing_next_year():
    db = postgres_session(False, False)
    assert missing_partitions(db, date(2027, 12, 1)) == [
        "nav_history_2028", "transactions_2028"]
    assert [call.args[1] for call in db.scalar.call_args_list] == [
        {"parent": "nav_history", "partition": "nav_history_2028"},
        {"parent": "transactions", "partition": "transactions_2028"}]


def test_guard_silent_when_present(caplog):
    db = postgres_session(True, True)
    with caplog.at_level(logging.WARNING):
        assert run(db, today=date(2027, 12, 1)) == 0
    assert "PARTITIONS_MISSING" not in caplog.text


def test_guard_returns_empty_on_sqlite():
    engine = create_engine("sqlite://")
    try:
        with Session(engine) as db:
            assert missing_partitions(db, date(2027, 12, 1)) == []
    finally:
        engine.dispose()


def test_guard_emits_existing_ops_alert(caplog):
    db = postgres_session(True, False)
    with caplog.at_level(logging.WARNING):
        assert run(db, today=date(2027, 12, 1)) == 0
    assert "BENCHMARK_ALERT PARTITIONS_MISSING transactions_2028" in caplog.text


def test_guard_query_failure_alerts_and_fails(caplog):
    db = postgres_session()
    db.scalar.side_effect = RuntimeError("synthetic query failure")
    with caplog.at_level(logging.ERROR):
        assert run(db, today=date(2027, 12, 1)) == 1
    db.rollback.assert_called_once()
    assert "BENCHMARK_ALERT partition_guard_failed" in caplog.text


def test_partition_migration_is_noop_on_sqlite():
    path = Path(__file__).resolve().parents[3] / "alembic/versions/0072_x0_partitions.py"
    spec = importlib.util.spec_from_file_location("x0_partitions", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0071"
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn, Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
            migration.downgrade()
            migration.upgrade()
            assert inspect(conn).get_table_names() == []
    finally:
        engine.dispose()


def test_guard_catalogue_and_cron_use_existing_wrapper():
    from app.services.admin.job_catalog import CATALOG

    job = next(item for item in CATALOG if item.name == "partition-guard-yearly")
    assert job.schedule == "30 7 * 12 *"
    assert job.expected_minutes == 120
    assert job.argv == ("scripts/jobs/partition_guard.py",)
    deploy = Path(__file__).resolve().parents[4] / "deploy/leapswitch"
    assert "30 7 * 12 * $RUN partition-guard-yearly scripts/jobs/partition_guard.py" in (
        deploy / "crontab.leapswitch").read_text(encoding="utf-8")
    assert "BENCHMARK_ALERT" in (deploy / "scripts/run-job.sh").read_text(encoding="utf-8")
