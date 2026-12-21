"""Note types and the explicitly supplied starting headings."""
import uuid
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func, select, update

from app.models.journal import JournalNote, JournalNoteType
from app.services.journal.doc import validate_doc
from app.services.journal.notes import NoteNotFound


@dataclass(frozen=True)
class BuiltinType:
    key: str
    label: str
    token: str | None


BUILTIN_TYPES = (
    BuiltinType("fund_note", "Fund note", "--c3"), BuiltinType("goal", "Goal", "--c1"),
    BuiltinType("life_event", "Life event", "--c7"), BuiltinType("market_view", "Market view", "--c6"),
    BuiltinType("advisor_ca", "Advisor / CA", "--c4"), BuiltinType("idea_watchlist", "Idea / watchlist", "--c2"),
    BuiltinType("lesson", "Lesson learnt", "--c5"), BuiltinType("free_note", "Free note", None),
)
_HEADINGS = {
    "fund_note": ("Why I'm holding", "What would change my mind"),
    "advisor_ca": ("What we discussed", "What we decided", "Action items"),
}
_COLOURS = frozenset({"violet", "sky", "amber", "pink", "teal", "slate"})


def _template(headings) -> dict:
    content = []
    for heading in headings:
        if not isinstance(heading, str) or not heading.strip():
            raise ValueError("Headings must be nonempty text")
        content.extend([{"type": "heading", "attrs": {"level": 2},
                         "content": [{"type": "text", "text": heading}]}, {"type": "paragraph"}])
    return validate_doc({"type": "doc", "content": content or [{"type": "paragraph"}]})


def template_for(type_key: str, custom: JournalNoteType | None = None) -> dict:
    if type_key == "custom":
        if custom is None:
            raise ValueError("Custom type required")
        return validate_doc(deepcopy(custom.template))
    if type_key not in {t.key for t in BUILTIN_TYPES}:
        raise ValueError("Unknown note type")
    return _template(_HEADINGS.get(type_key, ()))


def _name(name: str) -> str:
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 200:
        raise ValueError("Name must be 1 to 200 characters")
    return name.strip()


def _colour(colour: str) -> str:
    if colour not in _COLOURS:
        raise ValueError("Unknown palette key")
    return colour


def _owned(db, user_id, type_id) -> JournalNoteType:
    row = db.scalar(select(JournalNoteType).where(JournalNoteType.id == type_id, JournalNoteType.user_id == user_id))
    if row is None:
        raise NoteNotFound("Note type not found")
    return row


def create_type(db, *, user_id: uuid.UUID, name: str, colour: str, headings=()) -> JournalNoteType:
    row = JournalNoteType(user_id=user_id, name=_name(name), colour=_colour(colour), template=_template(headings))
    db.add(row)
    db.flush()
    return row


def rename_type(db, *, user_id, type_id, name: str) -> JournalNoteType:
    row = _owned(db, user_id, type_id)
    row.name = _name(name)
    db.flush()
    return row


def recolour_type(db, *, user_id, type_id, colour: str) -> JournalNoteType:
    row = _owned(db, user_id, type_id)
    row.colour = _colour(colour)
    db.flush()
    return row


def archive_type(db, *, user_id, type_id, now=None) -> JournalNoteType:
    row = _owned(db, user_id, type_id)
    row.archived_at = now or datetime.now(timezone.utc)
    db.flush()
    return row


def merge_types(db, *, user_id, source_id, target_id) -> int:
    if source_id == target_id:
        raise ValueError("Types must differ")
    source, target = _owned(db, user_id, source_id), _owned(db, user_id, target_id)
    if target.archived_at is not None:
        raise ValueError("Target type is archived")
    count = db.execute(update(JournalNote).where(
        JournalNote.user_id == user_id, JournalNote.type == "custom", JournalNote.custom_type_id == source.id,
    ).values(custom_type_id=target.id)).rowcount
    source.archived_at = datetime.now(timezone.utc)
    db.flush()
    return count


def type_counts(db, *, user_id) -> dict[str, int]:
    counts = {t.key: 0 for t in BUILTIN_TYPES}
    counts.update({str(t.id): 0 for t in db.scalars(select(JournalNoteType).where(JournalNoteType.user_id == user_id))})
    for key, custom_id, count in db.execute(select(JournalNote.type, JournalNote.custom_type_id, func.count()).where(
        JournalNote.user_id == user_id, JournalNote.deleted_at.is_(None),
    ).group_by(JournalNote.type, JournalNote.custom_type_id)):
        counts[str(custom_id) if key == "custom" else key] = count
    return counts
