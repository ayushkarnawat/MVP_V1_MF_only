import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


@pytest.fixture
def migration():
    path = Path(__file__).parents[1] / "alembic/versions/0063_folio_health_and_reminder_columns.py"
    spec = importlib.util.spec_from_file_location("p1b", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def connection():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        conn.exec_driver_sql("CREATE TABLE imports (id CHAR(32) PRIMARY KEY)")
        conn.exec_driver_sql("CREATE TABLE household_members (id CHAR(32) PRIMARY KEY, name TEXT NOT NULL)")
        conn.exec_driver_sql("CREATE TABLE folios (id CHAR(32) PRIMARY KEY, folio_number TEXT NOT NULL)")
        yield conn
    engine.dispose()


def upgrade(migration, connection):
    with Operations.context(MigrationContext.configure(connection)):
        migration.upgrade()


def test_upgrade_adds_four_nullable_columns(migration, connection):
    assert migration.down_revision == "0062"
    upgrade(migration, connection)
    inspector = sa.inspect(connection)
    for table, names in (("folios", {"fix_marked_at", "last_seen_import_id", "missing_dismissed_at"}),
                         ("household_members", {"reminders_off_at"})):
        columns = {c["name"]: c for c in inspector.get_columns(table)}
        assert all(columns[name]["nullable"] and columns[name]["default"] is None for name in names)
    fk, = inspector.get_foreign_keys("folios")
    assert (fk["referred_table"], fk["options"]["ondelete"]) == ("imports", "SET NULL")
    from app.models.folio import Folio
    from app.models.user import HouseholdMember
    for model, names in ((Folio, ("fix_marked_at", "last_seen_import_id", "missing_dismissed_at")),
                         (HouseholdMember, ("reminders_off_at",))):
        assert all(model.__table__.c[name].nullable for name in names)


def test_downgrade_removes_them(migration, connection):
    upgrade(migration, connection)
    with Operations.context(MigrationContext.configure(connection)):
        migration.downgrade()
    assert {c["name"] for c in sa.inspect(connection).get_columns("folios")} == {"id", "folio_number"}
    assert {c["name"] for c in sa.inspect(connection).get_columns("household_members")} == {"id", "name"}


def test_old_insert_still_works(migration, connection):
    upgrade(migration, connection)
    connection.exec_driver_sql("INSERT INTO household_members (id, name) VALUES ('a', 'Asha')")
    connection.exec_driver_sql("INSERT INTO folios (id, folio_number) VALUES ('b', '1234')")
    assert connection.exec_driver_sql("SELECT fix_marked_at, last_seen_import_id, missing_dismissed_at FROM folios").one() == (None, None, None)
    assert connection.exec_driver_sql("SELECT reminders_off_at FROM household_members").scalar() is None
    connection.exec_driver_sql("INSERT INTO imports VALUES ('c')")
    connection.exec_driver_sql("UPDATE folios SET last_seen_import_id = 'c'")
    connection.exec_driver_sql("DELETE FROM imports WHERE id = 'c'")
    assert connection.exec_driver_sql("SELECT last_seen_import_id FROM folios").scalar() is None
