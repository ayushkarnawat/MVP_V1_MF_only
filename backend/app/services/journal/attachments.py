"""Journal file access always checks the note and its encrypted-object association."""
from sqlalchemy import select

from app.models.journal import JournalAttachment
from app.models.user import User
from app.services.journal.notes import NoteNotFound, _owned
from app.services.settings import get_setting
from app.services.stored_objects import store

_MB = 1024*1024


def _mime(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    raise ValueError("Only JPEG, PNG and PDF attachments are allowed")


def attach(db, *, user_id, note_id, data: bytes, name: str, mime: str) -> JournalAttachment:
    # Serialize the shared family quota check before storing any bytes.
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())
    _owned(db, user_id, note_id)
    if not isinstance(name, str) or not name.strip() or any(ord(c) < 32 for c in name):
        raise ValueError("Invalid attachment name")
    if len(data) > min(10, get_setting(db, "vault.upload_max_mb", 10))*_MB:
        raise ValueError("Attachment exceeds upload limit")
    detected = _mime(data)
    if mime != detected:
        raise ValueError("Attachment content does not match its MIME type")
    if store.usage_bytes(db, user_id)+len(data) > get_setting(db, "vault.storage_mb", 500)*_MB:
        raise ValueError("Family storage limit reached")
    obj = store.put(db, owner_user_id=user_id, data=data, name=name, mime=detected, kind="journal_attachment")
    row = JournalAttachment(note_id=note_id, stored_object_id=obj.id, kind=detected, name=name, bytes=len(data))
    db.add(row)
    db.flush()
    return row


def _attachment(db, user_id, note_id, stored_object_id):
    _owned(db, user_id, note_id)
    row = db.get(JournalAttachment, (note_id, stored_object_id))
    if row is None:
        raise NoteNotFound("Attachment not found")
    return row


def read_attachment(db, *, user_id, note_id, stored_object_id) -> bytes:
    _attachment(db, user_id, note_id, stored_object_id)
    return store.read(db, stored_object_id, user_id=user_id)


def remove_attachment(db, *, user_id, note_id, stored_object_id) -> None:
    row = _attachment(db, user_id, note_id, stored_object_id)
    store.delete(db, stored_object_id, user_id=user_id)
    db.delete(row)
    db.flush()
