"""Account-scoped journal queries and saved filters."""
import uuid
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import String, and_, cast, func, literal_column, or_, select

from app.models.journal import FTS_EXPRESSION, JournalCollection, JournalNote, JournalNoteLink
from app.models.reference import Scheme
from app.services.journal.notes import NoteLinkIn, NoteNotFound
from app.services.journal.types import _name


class CollectionFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str | None = None
    view: Literal["all", "pinned", "review_due", "trash"] = "all"
    type_key: str | None = None
    custom_type_id: uuid.UUID | None = None
    tag: str | None = None
    link: NoteLinkIn | None = None
    member_id: uuid.UUID | None = None
    date_from: date | None = None
    date_to: date | None = None


@dataclass(frozen=True)
class FundLink:
    kind: str
    target_id: str
    label: str


@dataclass(frozen=True)
class NoteListItem:
    id: uuid.UUID
    type_key: str
    custom_type_id: uuid.UUID | None
    title: str
    excerpt: str
    note_date: date
    tags: list[str]
    chips: list[NoteLinkIn]
    has_review: bool
    pinned: bool
    links: list[FundLink] = field(default_factory=list)


def _like(q: str) -> str:
    return "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _linked(kind, target):
    return select(JournalNoteLink.note_id).where(
        JournalNoteLink.note_id == JournalNote.id, JournalNoteLink.kind == kind,
        JournalNoteLink.target_id == str(target),
    ).exists()


def search_notes(db, *, user_id, q=None, view="all", type_key=None, custom_type_id=None,
                 tag=None, link=None, member_id=None, date_from=None, date_to=None, today: date) -> list[NoteListItem]:
    filters = CollectionFilter(q=q, view=view, type_key=type_key, custom_type_id=custom_type_id,
                               tag=tag, link=link, member_id=member_id, date_from=date_from, date_to=date_to)
    query = select(JournalNote).where(JournalNote.user_id == user_id)
    query = query.where(JournalNote.deleted_at.is_not(None) if view == "trash" else JournalNote.deleted_at.is_(None))
    if view == "pinned":
        query = query.where(JournalNote.pinned.is_(True))
    elif view == "review_due":
        query = query.where(JournalNote.review_on <= today)
    for column, value in ((JournalNote.type, type_key), (JournalNote.custom_type_id, filters.custom_type_id)):
        if value is not None:
            query = query.where(column == value)
    if filters.member_id is not None:
        query = query.where(_linked("member", filters.member_id))
    if filters.link is not None:
        query = query.where(_linked(filters.link.kind, filters.link.target_id))
    if filters.date_from is not None:
        query = query.where(JournalNote.note_date >= filters.date_from)
    if filters.date_to is not None:
        query = query.where(JournalNote.note_date <= filters.date_to)
    postgres = db.get_bind().dialect.name == "postgresql"
    if tag is not None:
        tags = (func.jsonb_array_elements_text(JournalNote.tags).table_valued("value").render_derived() if postgres
                else func.json_each(JournalNote.tags).table_valued("value"))
        query = query.where(select(1).select_from(tags).where(tags.c.value == tag).exists())
    if q and q.strip():
        pattern = _like(q.strip())
        content = literal_column(FTS_EXPRESSION).op("@@")(func.plainto_tsquery("simple", q)) if postgres else or_(
            JournalNote.title.ilike(pattern, escape="\\"), JournalNote.body_text.ilike(pattern, escape="\\"))
        funds = select(JournalNoteLink.note_id).join(Scheme, cast(Scheme.id, String) == JournalNoteLink.target_id).where(
            JournalNoteLink.note_id == JournalNote.id, JournalNoteLink.kind == "scheme",
            Scheme.name.ilike(pattern, escape="\\"),
        ).exists()
        if not postgres:
            # SQLite stores UUID columns without hyphens; link targets use canonical UUID strings.
            funds = select(JournalNoteLink.note_id).join(Scheme, cast(Scheme.id, String) == func.replace(JournalNoteLink.target_id, "-", "")).where(
                JournalNoteLink.note_id == JournalNote.id, JournalNoteLink.kind == "scheme", Scheme.name.ilike(pattern, escape="\\"),
            ).exists()
        if postgres:
            tags = func.jsonb_array_elements_text(JournalNote.tags).table_valued("value").render_derived()
        else:
            tags = func.json_each(JournalNote.tags).table_valued("value")
        tag_match = select(1).select_from(tags).where(tags.c.value.ilike(pattern, escape="\\")).exists()
        query = query.where(or_(content, funds, tag_match))
    notes = list(db.scalars(query.order_by(JournalNote.note_date.desc(), JournalNote.created_at.desc(), JournalNote.id.desc())))
    links = {n.id: [] for n in notes}
    fund_links = {n.id: [] for n in notes}
    if notes:
        target = JournalNoteLink.target_id if postgres else func.replace(JournalNoteLink.target_id, '-', '')
        query = select(JournalNoteLink, Scheme.name).outerjoin(Scheme, and_(
            JournalNoteLink.kind == 'scheme', cast(Scheme.id, String) == target))
        query = query.where(JournalNoteLink.note_id.in_(links)).order_by(JournalNoteLink.kind, JournalNoteLink.target_id)
        for row, name in db.execute(query):
            links[row.note_id].append(NoteLinkIn(row.kind, row.target_id))
            if row.kind == 'scheme':
                fund_links[row.note_id].append(FundLink(row.kind, row.target_id, name or row.target_id))
    return [NoteListItem(n.id, n.type, n.custom_type_id, n.title, n.body_text[:200], n.note_date,
                         list(n.tags), links[n.id], n.review_on is not None, n.pinned, fund_links[n.id]) for n in notes]


def create_collection(db, *, user_id, name: str, filter: CollectionFilter) -> JournalCollection:
    filters = CollectionFilter.model_validate(filter)
    position = db.scalar(select(func.max(JournalCollection.position)).where(JournalCollection.user_id == user_id))
    row = JournalCollection(user_id=user_id, name=_name(name), filter=filters.model_dump(mode="json", exclude_none=True),
                            position=0 if position is None else position + 1)
    db.add(row)
    db.flush()
    return row


def list_collections(db, *, user_id) -> list[JournalCollection]:
    return list(db.scalars(select(JournalCollection).where(JournalCollection.user_id == user_id).order_by(JournalCollection.position, JournalCollection.id)))


def reorder_collections(db, *, user_id, collection_ids) -> None:
    ids = [uuid.UUID(str(value)) for value in collection_ids]
    rows = {r.id: r for r in list_collections(db, user_id=user_id)}
    if len(set(ids)) != len(ids) or set(ids) != rows.keys():
        raise ValueError("Supply each owned collection exactly once")
    for position, id_ in enumerate(ids):
        rows[id_].position = position
    db.flush()


def delete_collection(db, *, user_id, collection_id) -> None:
    row = db.scalar(select(JournalCollection).where(JournalCollection.id == collection_id, JournalCollection.user_id == user_id))
    if row is None:
        raise NoteNotFound("Collection not found")
    db.delete(row)
    db.flush()
