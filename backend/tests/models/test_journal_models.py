import importlib.util
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.models.journal import JournalNote, JournalNoteLink, PortfolioEvent
from app.models.user import User


def owner(db):
    user = User(phone_number="+919000001111", created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    return user


def test_note_defaults(db_session):
    note = JournalNote(user_id=owner(db_session).id, type="fund_note", title="Alpha",
                       body_json={"type": "doc"}, body_text="", note_date=date.today())
    db_session.add(note)
    db_session.flush()
    assert note.version == 1 and note.pinned is False
    assert note.tags == [] and note.deleted_at is None
    assert note.created_at and note.updated_at
    assert "member_id" not in JournalNote.__table__.c


def test_portfolio_event_dedupe_key_unique(db_session):
    user = owner(db_session)
    for _ in range(2):
        db_session.add(PortfolioEvent(user_id=user.id, kind="new_fund", subject="Alpha",
                                      occurred_on=date.today(), facts={}, dedupe_key="same"))
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_link_index_exists():
    assert any([c.name for c in index.columns] == ["kind", "target_id"]
               for index in JournalNoteLink.__table__.indexes)
    assert [c.name for c in JournalNoteLink.__table__.primary_key] == ["note_id", "kind", "target_id"]


def test_migration_additive(db_session):
    path = Path(__file__).resolve().parents[2] / "alembic/versions/p1c2_journal.py"
    spec = importlib.util.spec_from_file_location("journal_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = db_session.get_bind()
    names = {"journal_notes", "journal_note_types", "journal_note_links", "journal_note_versions",
             "journal_collections", "journal_attachments", "portfolio_events"}
    with engine.begin() as conn:
        before = {
            name: repr(inspect(conn).get_columns(name))
            for name in inspect(conn).get_table_names() if name not in names}
        operations = Operations(MigrationContext.configure(conn))
        with operations.context(operations.get_context()):
            migration.downgrade()
            migration.upgrade()
        assert names <= set(inspect(conn).get_table_names())
        for name, columns in before.items():
            assert repr(inspect(conn).get_columns(name)) == columns
