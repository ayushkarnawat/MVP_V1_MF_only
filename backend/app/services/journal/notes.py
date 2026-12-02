"""Journal mutations flush into the caller's transaction; they never commit."""
import calendar
import uuid
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.journal import (LINK_KINDS, JournalAttachment, JournalNote, JournalNoteLink,
                                JournalNoteType, JournalNoteVersion, PortfolioEvent)
from app.models.user import HouseholdMember
from app.services.journal.doc import doc_text, mention_links, validate_doc

_BUILTIN_KEYS = frozenset({"fund_note", "goal", "life_event", "market_view", "advisor_ca",
                           "idea_watchlist", "lesson", "free_note"})
_IST = timezone(timedelta(hours=5, minutes=30))


@dataclass(frozen=True)
class NoteLinkIn:
    kind: str
    target_id: str


class NoteChanges(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    body_doc: dict | None = None
    type_key: str | None = None
    links: list[NoteLinkIn] | None = None
    snapshot: dict | None = None
    note_date: date | None = None
    tags: list[str] | None = None
    pinned: bool | None = None
    review_on: date | None = None
    custom_type_id: uuid.UUID | None = None


class NoteNotFound(LookupError):
    pass


class StaleNote(Exception):
    current: JournalNote

    def __init__(self, current: JournalNote):
        super().__init__("Note has a newer version")
        self.current = current


class EmptyNote(ValueError):
    pass


def _utc(now: datetime | None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now.astimezone(timezone.utc)


def _owned(db: Session, user_id: uuid.UUID, note_id: uuid.UUID, *, trash: bool = False) -> JournalNote:
    query = select(JournalNote).where(JournalNote.id == note_id, JournalNote.user_id == user_id)
    query = query.where(JournalNote.deleted_at.is_not(None) if trash else JournalNote.deleted_at.is_(None))
    note = db.scalar(query.execution_options(populate_existing=True))
    if note is None:
        raise NoteNotFound("Note not found")
    return note


def _check_type(db: Session, user_id: uuid.UUID, type_key: str, custom_type_id: uuid.UUID | None) -> None:
    if type_key == "custom":
        if custom_type_id is None or db.scalar(select(JournalNoteType.id).where(
            JournalNoteType.id == custom_type_id, JournalNoteType.user_id == user_id,
            JournalNoteType.archived_at.is_(None),
        )) is None:
            raise NoteNotFound("Note type not found")
    elif type_key not in _BUILTIN_KEYS or custom_type_id is not None:
        raise ValueError("Invalid note type")


def _link_pairs(db: Session, user_id: uuid.UUID, links: Sequence[NoteLinkIn], body: dict,
                member_id: uuid.UUID | None = None) -> set[tuple[str, str]]:
    pairs = {(link.kind, link.target_id) for link in links} | mention_links(body)
    if member_id is not None:
        pairs.add(("member", str(member_id)))
    for kind, target in pairs:
        if kind not in LINK_KINDS or not isinstance(target, str) or not target or len(target) > 64:
            raise ValueError("Invalid note link")
        if kind == "member":
            try:
                member_uuid = uuid.UUID(target)
            except ValueError:
                raise NoteNotFound("Member not found") from None
            if db.scalar(select(HouseholdMember.id).where(
                HouseholdMember.id == member_uuid, HouseholdMember.user_id == user_id,
            )) is None:
                raise NoteNotFound("Member not found")
    return pairs


def _replace_links(db: Session, note_id: uuid.UUID, pairs: set[tuple[str, str]], explicit: set[tuple[str, str]]) -> None:
    db.execute(delete(JournalNoteLink).where(JournalNoteLink.note_id == note_id))
    db.add_all(JournalNoteLink(note_id=note_id, kind=kind, target_id=target,
                              is_explicit=(kind, target) in explicit) for kind, target in sorted(pairs))


def _property_links(db: Session, note: JournalNote) -> list[NoteLinkIn]:
    return [NoteLinkIn(link.kind, link.target_id) for link in db.scalars(
        select(JournalNoteLink).where(JournalNoteLink.note_id == note.id))
        if link.is_explicit]


def _content(title: str, body: dict) -> tuple[str, dict, str]:
    if not isinstance(title, str) or len(title) > 200:
        raise ValueError("Title must be at most 200 characters")
    clean = validate_doc(body)
    text = doc_text(clean)
    if not title.strip() and not text.strip() and not any(
        node.get("type") in {"fundBlock", "factsBlock", "attachment"}
        for node in _nodes(clean)
    ):
        raise EmptyNote("An empty draft is never saved")
    return title, clean, text


def _nodes(doc: dict):
    yield doc
    for node in doc.get("content", []):
        yield from _nodes(node)


def create_note(db, *, user_id: uuid.UUID, member_id: uuid.UUID | None, type_key: str, title: str, body_doc: dict,
                links: Sequence[NoteLinkIn], snapshot: dict | None = None, note_date: date | None = None, tags: Sequence[str] = (),
                review_on: date | None = None, custom_type_id: uuid.UUID | None = None, from_event_id: uuid.UUID | None = None,
                now: datetime | None = None) -> JournalNote:
    now = _utc(now)
    title, body, text = _content(title, body_doc)
    _check_type(db, user_id, type_key, custom_type_id)
    pairs = _link_pairs(db, user_id, links, body, member_id)
    event = None
    if from_event_id is not None:
        event = db.scalar(select(PortfolioEvent).where(
            PortfolioEvent.id == from_event_id, PortfolioEvent.user_id == user_id,
        ).with_for_update().execution_options(populate_existing=True))
        if event is None:
            raise NoteNotFound("Event not found")
        if event.noted_by_note_id is not None:
            raise ValueError("Event already noted")
    note = JournalNote(user_id=user_id, type=type_key, custom_type_id=custom_type_id,
                       title=title, body_json=body, body_text=text,
                       note_date=note_date or now.astimezone(_IST).date(), tags=list(tags),
                       review_on=review_on, snapshots=deepcopy(snapshot), version=1,
                       created_at=now, updated_at=now)
    db.add(note)
    db.flush()
    explicit = {(link.kind, link.target_id) for link in links}
    if member_id is not None:
        explicit.add(("member", str(member_id)))
    _replace_links(db, note.id, pairs, explicit)
    if event is not None:
        event.noted_by_note_id = note.id
    db.flush()
    return note


def _save(db: Session, *, note: JournalNote, expected_version: int, values: dict,
          pairs: set[tuple[str, str]] | None, now: datetime, keep_version: bool = False,
          trash: bool = False, explicit: set[tuple[str, str]] | None = None) -> JournalNote:
    old_version, old_title, old_body = note.version, note.title, deepcopy(note.body_json)
    old_updated_at = _utc(note.updated_at)
    query = update(JournalNote).where(
        JournalNote.id == note.id, JournalNote.user_id == note.user_id,
        JournalNote.version == expected_version,
        JournalNote.deleted_at.is_not(None) if trash else JournalNote.deleted_at.is_(None),
    ).values(**values, version=JournalNote.version + 1, updated_at=now)
    result = db.execute(query.execution_options(synchronize_session=False))
    if result.rowcount != 1:
        current = _owned(db, note.user_id, note.id, trash=trash)
        raise StaleNote(current)
    if keep_version or now - old_updated_at >= timedelta(seconds=120):
        db.add(JournalNoteVersion(note_id=note.id, version=old_version, title=old_title,
                                  body_json=old_body, saved_at=now))
    if pairs is not None:
        _replace_links(db, note.id, pairs, explicit if explicit is not None else pairs)
    db.flush()
    db.refresh(note)
    return note


def update_note(db, *, user_id, note_id, expected_version: int, changes: NoteChanges, now=None) -> JournalNote:
    note = _owned(db, user_id, note_id)
    if note.version != expected_version:
        raise StaleNote(note)
    fields = changes.model_fields_set
    for name in ("title", "body_doc", "type_key", "links", "note_date", "tags", "pinned"):
        if name in fields and getattr(changes, name) is None:
            raise ValueError(f"{name} cannot be null")
    title, body, text = _content(changes.title if "title" in fields else note.title,
                                  changes.body_doc if "body_doc" in fields else note.body_json)
    type_key = changes.type_key if "type_key" in fields else note.type
    custom_type_id = changes.custom_type_id if "custom_type_id" in fields else note.custom_type_id
    _check_type(db, user_id, type_key, custom_type_id)
    pairs = None
    explicit = None
    if "links" in fields or "body_doc" in fields:
        links = changes.links if "links" in fields else _property_links(db, note)
        pairs = _link_pairs(db, user_id, links, body)
        explicit = {(link.kind, link.target_id) for link in links}
    values = {"title": title, "body_json": body, "body_text": text, "type": type_key, "custom_type_id": custom_type_id}
    for name in ("note_date", "tags", "pinned", "review_on"):
        if name in fields:
            values[name] = getattr(changes, name)
    if "snapshot" in fields:
        values["snapshots"] = deepcopy(changes.snapshot)
    return _save(db, note=note, expected_version=expected_version, values=values, pairs=pairs, explicit=explicit, now=_utc(now))


def restore_version(db, *, user_id, note_id, version: int, expected_version: int) -> JournalNote:
    note = _owned(db, user_id, note_id)
    if note.version != expected_version:
        raise StaleNote(note)
    previous = db.get(JournalNoteVersion, (note_id, version))
    if previous is None:
        raise NoteNotFound("Version not found")
    title, body, text = _content(previous.title, previous.body_json)
    links = _property_links(db, note)
    return _save(db, note=note, expected_version=expected_version,
                 values={"title": title, "body_json": body, "body_text": text},
                 pairs=_link_pairs(db, user_id, links, body), explicit={(link.kind, link.target_id) for link in links},
                 now=_utc(None), keep_version=True)


def list_versions(db, *, user_id, note_id) -> list[JournalNoteVersion]:
    _owned(db, user_id, note_id)
    return list(db.scalars(select(JournalNoteVersion).where(
        JournalNoteVersion.note_id == note_id).order_by(JournalNoteVersion.version.desc())))


def set_pinned(db, *, user_id, note_id, pinned: bool) -> JournalNote:
    note = _owned(db, user_id, note_id)
    return update_note(db, user_id=user_id, note_id=note_id, expected_version=note.version,
                       changes=NoteChanges(pinned=pinned))


def snooze_review(db, *, user_id, note_id, today: date, months: int = 3) -> JournalNote:
    if type(months) is not int or months < 1:
        raise ValueError("Months must be positive")
    year, month = divmod(today.year * 12 + today.month - 1 + months, 12)
    review_on = date(year, month + 1, min(today.day, calendar.monthrange(year, month + 1)[1]))
    note = _owned(db, user_id, note_id)
    return update_note(db, user_id=user_id, note_id=note_id, expected_version=note.version,
                       changes=NoteChanges(review_on=review_on))


def add_follow_up(db, *, user_id, note_id, today: date) -> JournalNote:
    note = _owned(db, user_id, note_id)
    body = deepcopy(note.body_json)
    body.setdefault("content", []).extend([
        {"type": "heading", "attrs": {"level": 2}, "content": [
            {"type": "text", "text": f"Follow-up · {today.day} {today.strftime('%b %Y')}"}]},
        {"type": "paragraph"},
    ])
    return update_note(db, user_id=user_id, note_id=note_id, expected_version=note.version,
                       changes=NoteChanges(body_doc=body, review_on=None))


def soft_delete(db, *, user_id, note_id, now=None) -> JournalNote:
    note = _owned(db, user_id, note_id)
    now = _utc(now)
    return _save(db, note=note, expected_version=note.version, values={"deleted_at": now}, pairs=None, now=now)


def restore_from_trash(db, *, user_id, note_id, now=None) -> JournalNote:
    note = _owned(db, user_id, note_id, trash=True)
    return _save(db, note=note, expected_version=note.version, values={"deleted_at": None},
                 pairs=None, now=_utc(now), trash=True)


def purge_trash(db, now) -> int:
    now = _utc(now)
    notes = list(db.scalars(select(JournalNote).where(
        JournalNote.deleted_at <= now - timedelta(days=30),
    ).with_for_update().execution_options(populate_existing=True)))
    for note in notes:
        attachments = list(db.scalars(select(JournalAttachment).where(JournalAttachment.note_id == note.id)))
        for attachment in attachments:
            from app.services.stored_objects.store import delete as delete_object

            delete_object(db, attachment.stored_object_id, user_id=note.user_id)
        # Keep a noted event suppressed even after its SET NULL note FK is cleared.
        db.execute(update(PortfolioEvent).where(
            PortfolioEvent.noted_by_note_id == note.id, PortfolioEvent.dismissed_at.is_(None),
        ).values(dismissed_at=now))
        db.execute(delete(JournalNote).where(JournalNote.id == note.id))
    db.flush()
    return len(notes)
