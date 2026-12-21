import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.models.journal import JournalAttachment
from app.models.stored_objects import StoredObject
from app.services.import_.file_storage import LocalFileStorage
from app.services.journal.attachments import attach, read_attachment, remove_attachment
from app.services.journal.notes import NoteNotFound, purge_trash, restore_from_trash, soft_delete
from app.services.stored_objects import store
from tests.services.journal.test_links import NOW, linked_note, portfolio

PDF = b"%PDF-1.7\nsynthetic journal attachment\n%%EOF"


@pytest.fixture
def storage(tmp_path, monkeypatch):
    storage = LocalFileStorage(str(tmp_path))
    monkeypatch.setattr(store, "vault_file_storage", storage)
    return storage


def upload(db, portfolio, note):
    return attach(db, user_id=portfolio.user_id, note_id=note.id, data=PDF, name="letter.pdf", mime="application/pdf")


def test_other_account_404(db_session, portfolio, storage):
    note = linked_note(db_session, portfolio)
    row = upload(db_session, portfolio, note)
    for operation in (read_attachment, remove_attachment):
        with pytest.raises(NoteNotFound):
            operation(db_session, user_id=uuid.uuid4(), note_id=note.id, stored_object_id=row.stored_object_id)
    with pytest.raises(NoteNotFound):
        attach(db_session, user_id=uuid.uuid4(), note_id=note.id, data=PDF, name="x.pdf", mime="application/pdf")
    assert read_attachment(db_session, user_id=portfolio.user_id, note_id=note.id,
                           stored_object_id=row.stored_object_id) == PDF


@pytest.mark.parametrize("data,mime", [(b"MZfake", "image/png"), (PDF, "image/png")])
def test_rejects_exe_named_png(db_session, portfolio, storage, data, mime):
    note = linked_note(db_session, portfolio)
    with pytest.raises(ValueError):
        attach(db_session, user_id=portfolio.user_id, note_id=note.id, data=data, name="image.png", mime=mime)
    assert list(db_session.scalars(select(StoredObject))) == []


def test_rejects_over_10_mb(db_session, portfolio, storage):
    note = linked_note(db_session, portfolio)
    with pytest.raises(ValueError):
        attach(db_session, user_id=portfolio.user_id, note_id=note.id, data=PDF+b"x"*(10*1024*1024),
               name="big.pdf", mime="application/pdf")


def test_storage_quota_includes_other_store_kinds(db_session, portfolio, storage, monkeypatch):
    from app.services.journal import attachments
    note = linked_note(db_session, portfolio)
    obj = store.put(db_session, owner_user_id=portfolio.user_id, data=b"vault", name="vault.pdf",
                    mime="application/pdf", kind="vault_document")
    obj.size_bytes = 500*1024*1024-len(PDF)+1
    db_session.flush()
    with pytest.raises(ValueError):
        upload(db_session, portfolio, note)
    assert list(db_session.scalars(select(JournalAttachment))) == []


def test_purge_after_30_days_shreds(db_session, portfolio, storage):
    note = linked_note(db_session, portfolio)
    row = upload(db_session, portfolio, note)
    obj = db_session.get(StoredObject, row.stored_object_id)
    ref = obj.storage_ref
    assert obj.kind == "journal_attachment" and storage.read(ref) != PDF
    soft_delete(db_session, user_id=portfolio.user_id, note_id=note.id, now=NOW)
    assert purge_trash(db_session, NOW+timedelta(days=29)) == 0
    assert store.read(db_session, obj.id, user_id=portfolio.user_id) == PDF
    restore_from_trash(db_session, user_id=portfolio.user_id, note_id=note.id, now=NOW)
    soft_delete(db_session, user_id=portfolio.user_id, note_id=note.id, now=NOW)
    assert purge_trash(db_session, NOW+timedelta(days=31)) == 1
    assert obj.wrapped_key is None and obj.storage_ref is None
    assert list(db_session.scalars(select(JournalAttachment))) == []
    db_session.commit()
    with pytest.raises(FileNotFoundError):
        storage.read(ref)
    with pytest.raises(store.ObjectNotFound):
        store.read(db_session, obj.id, user_id=portfolio.user_id)


def test_remove_attachment_shreds_and_unlinks(db_session, portfolio, storage):
    note = linked_note(db_session, portfolio)
    row = upload(db_session, portfolio, note)
    object_id = row.stored_object_id
    remove_attachment(db_session, user_id=portfolio.user_id, note_id=note.id, stored_object_id=object_id)
    assert store.usage_bytes(db_session, portfolio.user_id) == 0
    assert db_session.get(JournalAttachment, (note.id, object_id)) is None
    with pytest.raises(store.ObjectNotFound):
        store.read(db_session, object_id, user_id=portfolio.user_id)
