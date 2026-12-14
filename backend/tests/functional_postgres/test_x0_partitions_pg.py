"""X0 partition migration in a disposable schema, never application tables."""
import importlib.util
import os
import uuid
from datetime import date
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

pytestmark = pytest.mark.postgres


def load_migration(name):
    path = Path(__file__).resolve().parents[2] / f"alembic/versions/{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


@pytest.fixture
def partitions():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    assert engine.dialect.name == "postgresql"
    try:
        with engine.connect() as conn:
            transaction = conn.begin()
            try:
                schema = "x0_partitions_" + uuid.uuid4().hex
                conn.execute(text(f'CREATE SCHEMA "{schema}"'))
                conn.execute(text(f'SET LOCAL search_path TO "{schema}"'))
                for table in ("schemes", "folios", "imports"):
                    conn.execute(text(f"CREATE TABLE {table} (id UUID PRIMARY KEY)"))
                    conn.execute(text(f"INSERT INTO {table} VALUES (:id)"), {"id": uuid.UUID(int=1)})
                with Operations.context(MigrationContext.configure(conn)):
                    initial = load_migration("0001_initial_schema")
                    initial._create_nav_history_postgres()
                    initial._create_transactions_postgres()
                    yield conn, load_migration("0072_x0_partitions")
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


def insert_row(conn, table, year, day=2):
    if table == "nav_history":
        sql = "INSERT INTO nav_history (scheme_id, date, nav) VALUES (:id, :date, 10.0000)"
    else:
        sql = ("INSERT INTO transactions (folio_id, import_id, type, date, amount, units, nav) "
               "VALUES (:id, :id, 'purchase', :date, 10.00, 1.000, 10.0000)")
    conn.execute(text(sql), {"id": uuid.UUID(int=1), "date": date(year, 1, day)})


def created_partitions(conn):
    return conn.execute(text("SELECT relname FROM pg_class WHERE relnamespace = "
                             "current_schema()::regnamespace AND relname IN "
                             "('nav_history_2027', 'nav_history_2028', "
                             "'transactions_2027', 'transactions_2028')")).scalars().all()


@pytest.mark.parametrize("table", ["nav_history", "transactions"])
def test_2027_row_lands_in_2027_partition(partitions, table):
    conn, migration = partitions
    migration.upgrade()
    insert_row(conn, table, 2027)
    assert conn.scalar(text(f"SELECT tableoid::regclass::text FROM {table}")) == f"{table}_2027"


def test_2028_partitions_exist(partitions):
    conn, migration = partitions
    migration.upgrade()
    migration.upgrade()
    assert set(created_partitions(conn)) == {
        "nav_history_2027", "nav_history_2028", "transactions_2027", "transactions_2028"}
    for table in ("nav_history", "transactions"):
        insert_row(conn, table, 2028)
        assert conn.scalar(text(f"SELECT tableoid::regclass::text FROM {table}")) == f"{table}_2028"


@pytest.mark.parametrize("table", ["nav_history", "transactions"])
@pytest.mark.parametrize("year", [2027, 2028])
def test_upgrade_stops_when_default_holds_2027_rows(partitions, table, year):
    conn, migration = partitions
    insert_row(conn, table, year, 2)
    insert_row(conn, table, year, 3)
    with pytest.raises(RuntimeError, match=rf"{table}_default holds 2 rows"):
        migration.upgrade()
    assert created_partitions(conn) == []
    assert conn.scalar(text(f"SELECT count(*) FROM {table}_default")) == 2


@pytest.mark.parametrize("table", ["nav_history", "transactions"])
@pytest.mark.parametrize("year", [2027, 2028])
def test_downgrade_refuses_non_empty_partition(partitions, table, year):
    conn, migration = partitions
    migration.upgrade()
    insert_row(conn, table, year)
    with pytest.raises(RuntimeError, match=rf"{table}_{year}: holds 1 rows"):
        migration.downgrade()
    assert len(created_partitions(conn)) == 4


def test_empty_downgrade_and_upgrade_roundtrip(partitions):
    conn, migration = partitions
    migration.upgrade()
    migration.downgrade()
    assert created_partitions(conn) == []
    migration.upgrade()
    assert len(created_partitions(conn)) == 4


def test_guard_checks_inheritance_not_just_table_names(partitions):
    from app.services.ops.partition_guard import missing_partitions

    conn, migration = partitions
    with Session(bind=conn) as db:
        assert missing_partitions(db, date(2027, 12, 1)) == ["nav_history_2028", "transactions_2028"]
        conn.execute(text("CREATE TABLE nav_history_2028 (date DATE)"))
        assert missing_partitions(db, date(2027, 12, 1)) == ["nav_history_2028", "transactions_2028"]
        conn.execute(text("DROP TABLE nav_history_2028"))
        migration.upgrade()
        assert missing_partitions(db, date(2027, 12, 1)) == []


def test_downgrade_with_transaction_imports_foreign_key(partitions):
    """transaction_imports (migration 0027) references the partitioned transactions table, so
    Postgres clones its foreign key onto every partition; a plain DROP of a partition fails."""
    conn, migration = partitions
    conn.execute(text(
        "CREATE TABLE transaction_imports (transaction_id UUID NOT NULL, transaction_date DATE NOT NULL, "
        "import_id UUID NOT NULL REFERENCES imports(id) ON DELETE CASCADE, "
        "PRIMARY KEY (transaction_id, import_id), "
        "FOREIGN KEY (transaction_id, transaction_date) REFERENCES transactions (id, date) ON DELETE CASCADE)"))
    migration.upgrade()
    migration.downgrade()
    assert created_partitions(conn) == []
    migration.upgrade()
    assert len(created_partitions(conn)) == 4
    # The parent-level foreign key survived and covers the re-created 2027 partition.
    insert_row(conn, "transactions", 2027)
    tid = conn.scalar(text("SELECT id FROM transactions"))
    conn.execute(text("INSERT INTO transaction_imports VALUES (:t, :d, :i)"),
                 {"t": tid, "d": date(2027, 1, 2), "i": uuid.UUID(int=1)})
    conn.execute(text("DELETE FROM transactions"))
    assert conn.scalar(text("SELECT count(*) FROM transaction_imports")) == 0


def test_alembic_0072_round_trip_on_full_schema():
    """upgrade to 0072, downgrade to 0071, upgrade to 0072 again, on the real migration chain."""
    import subprocess
    import sys

    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    backend = Path(__file__).resolve().parents[2]
    env = {**os.environ, "DATABASE_URL": url}

    def alembic(*args):
        result = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=backend, env=env,
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stderr[-3000:]

    alembic("downgrade", "base")
    alembic("upgrade", "0072")
    alembic("downgrade", "0071")
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT to_regclass('public.transactions_2028')")) is None
        alembic("upgrade", "0072")
        with engine.connect() as conn:
            assert conn.scalar(text(
                "SELECT count(*) FROM pg_constraint WHERE contype = 'f' "
                "AND conrelid = 'transaction_imports'::regclass "
                "AND confrelid = 'transactions_2028'::regclass")) == 1
        alembic("upgrade", "head")
    finally:
        engine.dispose()
