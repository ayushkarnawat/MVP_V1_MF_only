import json
import uuid
from datetime import timedelta

from sqlalchemy import select

from app.models.journal import (JournalAttachment, JournalCollection, JournalNote, JournalNoteLink,
                                JournalNoteType, JournalNoteVersion, PortfolioEvent)
from app.models.user import User
from app.services.journal.lifecycle import delete_journal_for_user, export_journal_for_user
from app.services.journal.notes import NoteChanges, update_note
from app.services.journal.search import CollectionFilter, create_collection
from app.services.journal.types import create_type
from app.services.stored_objects import store
from tests.services.journal.test_attachments import PDF, storage, upload
from tests.services.journal.test_links import NOW, linked_note, portfolio


def test_delete_and_export_cover_all_tables(db_session, portfolio, storage):
    custom = create_type(db_session, user_id=portfolio.user_id, name="Insurance", colour="pink")
    saved = linked_note(db_session, portfolio, type_key="custom", custom_type_id=custom.id)
    update_note(db_session, user_id=portfolio.user_id, note_id=saved.id, expected_version=1,
                changes=NoteChanges(title="Review"), now=NOW+timedelta(seconds=121))
    attachment = upload(db_session, portfolio, saved)
    obj = db_session.get(store.StoredObject, attachment.stored_object_id)
    create_collection(db_session, user_id=portfolio.user_id, name="Alpha", filter=CollectionFilter())
    db_session.add(PortfolioEvent(user_id=portfolio.user_id, member_id=portfolio.member_id, kind="scheme_changed",
        subject="alpha", occurred_on=NOW.date(), facts={"text": "Renamed"}, dedupe_key="lifecycle", noted_by_note_id=saved.id))
    other = User(phone_number="+919000009109", created_at=NOW)
    db_session.add(other)
    db_session.flush()
    foreign = linked_note(db_session, portfolio, title="Other account", user_id=other.id, member_id=None, links=[])
    exported = export_journal_for_user(db_session, portfolio.user_id)
    tables = (JournalNote, JournalNoteType, JournalNoteLink, JournalNoteVersion, JournalCollection, JournalAttachment, PortfolioEvent)
    assert set(exported) == {m.__tablename__ for m in tables}
    assert all(exported[m.__tablename__] for m in tables)
    assert exported["journal_notes"][0]["body_json"]["type"] == "doc"
    encoded = json.dumps(exported)
    assert "wrapped_key" not in encoded and "storage_ref" not in encoded and str(foreign.id) not in encoded
    assert delete_journal_for_user(db_session, portfolio.user_id) == sum(map(len, exported.values()))
    assert all(not rows for rows in export_journal_for_user(db_session, portfolio.user_id).values())
    assert db_session.get(JournalNote, foreign.id) is not None
    assert obj.wrapped_key is None and obj.deleted_at is not None
    assert delete_journal_for_user(db_session, portfolio.user_id) == 0
