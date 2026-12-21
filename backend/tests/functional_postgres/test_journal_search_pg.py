import importlib.util
import os
import uuid
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text


@pytest.fixture
def journal_connection():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset; Postgres unavailable")
    engine = create_engine(url)
    with engine.connect() as conn, conn.begin():
        schema = "journal_test_" + uuid.uuid4().hex
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        conn.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        for name in ("users", "household_members", "stored_objects"):
            conn.execute(text(f"CREATE TABLE {name} (id uuid PRIMARY KEY)"))
        path = Path(__file__).resolve().parents[2] / "alembic/versions/0065_journal.py"
        spec = importlib.util.spec_from_file_location("journal_migration", path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        with Operations.context(MigrationContext.configure(conn)):
            migration.upgrade()
        yield conn
        conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    engine.dispose()


def test_fts_index_simple_config(journal_connection):
    definition = journal_connection.execute(text(
        "SELECT indexdef FROM pg_indexes WHERE schemaname = current_schema() AND indexname = 'ix_journal_notes_fts'"
    )).scalar_one()
    assert "gin" in definition.lower()
    assert "'simple'::regconfig" in definition


def test_migration_additive(journal_connection):
    for name in ("users", "household_members", "stored_objects"):
        assert [c["name"] for c in inspect(journal_connection).get_columns(name)] == ["id"]
    assert len(inspect(journal_connection).get_table_names()) == 10


def test_fts_simple_does_not_stem(journal_connection):
    from datetime import date
    from sqlalchemy.orm import Session

    from app.models.journal import JournalNote
    from app.services.journal.search import search_notes

    user_id = uuid.uuid4()
    journal_connection.execute(text("INSERT INTO users (id) VALUES (:id)"), {"id": user_id})
    journal_connection.execute(text("CREATE TABLE schemes (id uuid PRIMARY KEY, name text NOT NULL)"))
    with Session(bind=journal_connection) as db:
        db.add(JournalNote(user_id=user_id, type="free_note", title="Investments by Priya", body_json={"type": "doc"},
                           body_text="Her records", note_date=date(2026, 12, 2), tags=["review"]))
        db.flush()
        assert len(search_notes(db, user_id=user_id, q="investments", today=date(2026, 12, 2))) == 1
        assert search_notes(db, user_id=user_id, q="invest", today=date(2026, 12, 2)) == []
        assert len(search_notes(db, user_id=user_id, q="review", tag="review", today=date(2026, 12, 2))) == 1
