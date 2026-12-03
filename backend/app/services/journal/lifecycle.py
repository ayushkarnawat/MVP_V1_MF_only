"""Account export and deletion for all seven Journal tables."""
import uuid
from datetime import date, datetime

from sqlalchemy import delete, select

from app.models.journal import (JournalAttachment, JournalCollection, JournalNote, JournalNoteLink,
                                JournalNoteType, JournalNoteVersion, PortfolioEvent)
from app.models.user import User
from app.services.stored_objects import store

_DIRECT = (JournalNote, JournalNoteType, JournalCollection, PortfolioEvent)
_CHILDREN = (JournalNoteLink, JournalNoteVersion, JournalAttachment)


def _rows(db, user_id):
    result = {model: list(db.scalars(select(model).where(model.user_id == user_id))) for model in _DIRECT}
    ids = [n.id for n in result[JournalNote]]
    result.update({model: list(db.scalars(select(model).where(model.note_id.in_(ids)))) for model in _CHILDREN})
    return result


def export_journal_for_user(db, user_id) -> dict:
    def value(item):
        return str(item) if isinstance(item, uuid.UUID) else item.isoformat() if isinstance(item, (date, datetime)) else item
    return {model.__tablename__: [{column.name: value(getattr(row, column.name)) for column in model.__table__.columns}
                                  for row in rows] for model, rows in _rows(db, user_id).items()}


def delete_journal_for_user(db, user_id) -> int:
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())
    rows = _rows(db, user_id)
    for attachment in rows[JournalAttachment]:
        store.delete(db, attachment.stored_object_id, user_id=user_id)
    ids = [note.id for note in rows[JournalNote]]
    for model in _CHILDREN:
        db.execute(delete(model).where(model.note_id.in_(ids)))
    for model in (PortfolioEvent, JournalNote, JournalNoteType, JournalCollection):
        db.execute(delete(model).where(model.user_id == user_id))
    db.flush()
    return sum(map(len, rows.values()))
