import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text


def test_reference_migration_creates_seeds_and_downgrades():
    path = Path(__file__).resolve().parents[2] / "alembic" / "versions" / "0090_gre_re_reference.py"
    spec = importlib.util.spec_from_file_location("gre_re_reference", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            assert {"pin_directory", "stamp_duty_rules"} <= set(inspect(connection).get_table_names())
            assert connection.scalar(text("SELECT count(*) FROM stamp_duty_rules")) == 18
            assert connection.scalar(text("SELECT count(*) FROM stamp_duty_rules WHERE state_code != 'MH' OR source_notification_url IS NOT NULL")) == 0
            migration.downgrade()
            assert not set(inspect(connection).get_table_names())
