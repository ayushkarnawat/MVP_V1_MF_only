"""Journal routes; mounted by the integration owner."""
import uuid
from datetime import date, datetime
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, object_session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.reference import Scheme
from app.models.journal import JournalAttachment, JournalCollection, JournalNote, JournalNoteLink, JournalNoteType, PortfolioEvent
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.events import worth_noting as events
from app.services.journal import attachments, links, notes, search, types
from app.services.journal.doc import UnsafeDoc
from app.services.stored_objects.store import ObjectNotFound


def _row(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def _note(db, note):
    result = _row(note)
    result["type_key"] = result.pop("type")
    result["body_doc"] = result.pop("body_json")
    result["snapshot"] = result.pop("snapshots")
    result.pop("body_text")
    result["links"] = [_link(db, r) for r in db.scalars(
        select(JournalNoteLink).where(JournalNoteLink.note_id == note.id).order_by(JournalNoteLink.kind, JournalNoteLink.target_id))]
    return result


def _link(db, row):
    # Fund links carry the fund name, as the note list already does, so an opened note
    # shows "Alpha Flexi Cap" rather than a scheme id. Other kinds have no label yet.
    link = {"kind": row.kind, "target_id": row.target_id}
    if row.kind == "scheme":
        try:
            scheme = db.get(Scheme, uuid.UUID(row.target_id))
        except ValueError:
            scheme = None
        if scheme is not None:
            link["label"] = scheme.name
    return link


def _type_out(row):
    # Custom note type as the customer sees it: no owner id.
    return {"id": row.id, "name": row.name, "colour": row.colour, "template": row.template, "archived_at": row.archived_at}


class JournalRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                response = await handler(request)
            except notes.StaleNote as exc:
                # The current document is returned explicitly; FastAPI's detail wrapper
                # would change the stale-save contract.
                db = object_session(exc.current)
                content = jsonable_encoder({"code": "stale", "current": _note(db, exc.current)})
                db.rollback()
                response = JSONResponse(status_code=409, content=content)
            except (notes.NoteNotFound, ObjectNotFound):
                response = JSONResponse(status_code=404, content={"detail": "Not found"})
            except UnsafeDoc:
                response = JSONResponse(status_code=422, content={"code": "unsafe_doc"})
            except notes.EmptyNote:
                response = JSONResponse(status_code=422, content={"code": "empty_note"})
            except ValueError:
                response = JSONResponse(status_code=422, content={"code": "invalid_input"})
            except IntegrityError:
                response = JSONResponse(status_code=409, content={"code": "conflict"})
            if "/attachments" in request.url.path:
                response.headers["Cache-Control"] = "no-store"
            return response

        return handle


router = APIRouter(tags=["journal"], route_class=JournalRoute)
Db = Annotated[Session, Depends(get_db)]
Account = Annotated[User, Depends(get_data_user)]
Now = Annotated[datetime, Depends(get_now_ist)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateNote(Input):
    member_id: uuid.UUID | None = None
    type_key: str = "free_note"
    title: str = Field(default="", max_length=200)
    body_doc: dict
    links: list[notes.NoteLinkIn] = Field(default_factory=list)
    snapshot: dict | None = None
    note_date: date | None = None
    tags: list[str] = Field(default_factory=list)
    review_on: date | None = None
    custom_type_id: uuid.UUID | None = None
    from_event_id: uuid.UUID | None = None


class SaveNote(notes.NoteChanges):
    expected_version: int = Field(ge=1)


class ExpectedVersion(Input):
    expected_version: int = Field(ge=1)


class Pin(Input):
    pinned: bool


class Snooze(Input):
    months: int = Field(default=3, ge=1, le=120)


class NewType(Input):
    name: str
    colour: str
    headings: list[str] = Field(default_factory=list)


class ChangeType(Input):
    name: str | None = None
    colour: str | None = None


class MergeType(Input):
    target_id: uuid.UUID


class NewCollection(Input):
    name: str
    filter: search.CollectionFilter


class CollectionOrder(Input):
    collection_ids: list[uuid.UUID]


class FundBlock(Input):
    scheme_id: uuid.UUID
    member_id: uuid.UUID | None = None


class TodayBlock(Input):
    block: dict
    member_id: uuid.UUID | None = None


def _today(now):
    return notes._utc(now).astimezone(notes._IST).date()


def _write(db, action):
    try:
        result = action()
        db.commit()
        return result
    except notes.StaleNote:
        # Preserve the newer row for the 409 response before rolling back.
        raise
    except Exception:
        db.rollback()
        raise


@router.get("/journal/notes")
def list_notes(db: Db, user: Account, now: Now, q: str | None = None,
               view: Literal["all", "pinned", "review_due", "trash"] = "all", type_key: str | None = None,
               custom_type_id: uuid.UUID | None = None, tag: str | None = None, member_id: uuid.UUID | None = None,
               kind: str | None = None, target_id: str | None = None, date_from: date | None = None, date_to: date | None = None):
    if member_id is not None:
        links._member_ids(db, user.id, member_id)
    if (kind is None) != (target_id is None):
        raise ValueError("Both link kind and target are required")
    return search.search_notes(db, user_id=user.id, today=_today(now), q=q, view=view, type_key=type_key,
        custom_type_id=custom_type_id, tag=tag, member_id=member_id,
        link=notes.NoteLinkIn(kind, target_id) if kind is not None else None, date_from=date_from, date_to=date_to)


@router.post("/journal/notes", status_code=201)
def create_note(body: CreateNote, db: Db, user: Account, now: Now):
    params = {key: getattr(body, key) for key in type(body).model_fields}
    return _write(db, lambda: _note(db, notes.create_note(db, user_id=user.id, now=now, **params)))


@router.get("/journal/notes/{note_id}")
def get_note(note_id: uuid.UUID, db: Db, user: Account, trash: bool = False):
    return _note(db, notes._owned(db, user.id, note_id, trash=trash))


@router.put("/journal/notes/{note_id}")
def update_note(note_id: uuid.UUID, body: SaveNote, db: Db, user: Account, now: Now):
    changes = notes.NoteChanges(**body.model_dump(exclude={"expected_version"}, exclude_unset=True))
    return _write(db, lambda: _note(db, notes.update_note(db, user_id=user.id, note_id=note_id,
        expected_version=body.expected_version, changes=changes, now=now)))


@router.delete("/journal/notes/{note_id}", status_code=204)
def delete_note(note_id: uuid.UUID, db: Db, user: Account, now: Now):
    _write(db, lambda: notes.soft_delete(db, user_id=user.id, note_id=note_id, now=now))
    return Response(status_code=204)


@router.post("/journal/notes/{note_id}/restore")
def restore_note(note_id: uuid.UUID, db: Db, user: Account, now: Now):
    return _write(db, lambda: _note(db, notes.restore_from_trash(db, user_id=user.id, note_id=note_id, now=now)))


@router.post("/journal/notes/{note_id}/pin")
def pin_note(note_id: uuid.UUID, body: Pin, db: Db, user: Account):
    return _write(db, lambda: _note(db, notes.set_pinned(db, user_id=user.id, note_id=note_id, pinned=body.pinned)))


@router.post("/journal/notes/{note_id}/review/snooze")
def snooze_note(note_id: uuid.UUID, body: Snooze, db: Db, user: Account, now: Now):
    return _write(db, lambda: _note(db, notes.snooze_review(db, user_id=user.id, note_id=note_id,
        today=_today(now), months=body.months)))


@router.post("/journal/notes/{note_id}/follow-up")
def follow_up(note_id: uuid.UUID, db: Db, user: Account, now: Now):
    return _write(db, lambda: _note(db, notes.add_follow_up(db, user_id=user.id, note_id=note_id, today=_today(now))))


@router.get("/journal/notes/{note_id}/versions")
def versions(note_id: uuid.UUID, db: Db, user: Account):
    return [_row(row) for row in notes.list_versions(db, user_id=user.id, note_id=note_id)]


@router.post("/journal/notes/{note_id}/versions/{version}/restore")
def restore_version(note_id: uuid.UUID, version: int, body: ExpectedVersion, db: Db, user: Account):
    return _write(db, lambda: _note(db, notes.restore_version(db, user_id=user.id, note_id=note_id,
        version=version, expected_version=body.expected_version)))


@router.get("/journal/types")
def list_types(db: Db, user: Account):
    return {"builtins": types.BUILTIN_TYPES, "custom": [_type_out(row) for row in db.scalars(
        select(JournalNoteType).where(JournalNoteType.user_id == user.id).order_by(JournalNoteType.name))],
        "counts": types.type_counts(db, user_id=user.id)}


@router.post("/journal/types", status_code=201)
def create_type(body: NewType, db: Db, user: Account):
    return _write(db, lambda: _type_out(types.create_type(db, user_id=user.id, **body.model_dump())))


@router.put("/journal/types/{type_id}")
def change_type(type_id: uuid.UUID, body: ChangeType, db: Db, user: Account):
    def change():
        row = types._owned(db, user.id, type_id)
        if "name" in body.model_fields_set:
            row = types.rename_type(db, user_id=user.id, type_id=type_id, name=body.name)
        if "colour" in body.model_fields_set:
            row = types.recolour_type(db, user_id=user.id, type_id=type_id, colour=body.colour)
        return _type_out(row)
    return _write(db, change)


@router.post("/journal/types/{type_id}/archive")
def archive_type(type_id: uuid.UUID, db: Db, user: Account, now: Now):
    return _write(db, lambda: _type_out(types.archive_type(db, user_id=user.id, type_id=type_id, now=now)))


@router.post("/journal/types/{type_id}/merge")
def merge_type(type_id: uuid.UUID, body: MergeType, db: Db, user: Account):
    return _write(db, lambda: {"moved": types.merge_types(db, user_id=user.id, source_id=type_id, target_id=body.target_id)})


@router.get("/journal/templates/{type_key}")
def template(type_key: str, db: Db, user: Account, custom_type_id: uuid.UUID | None = None):
    custom = types._owned(db, user.id, custom_type_id) if custom_type_id is not None else None
    return types.template_for(type_key, custom)


@router.get("/journal/collections")
def collections(db: Db, user: Account):
    return [_row(row) for row in search.list_collections(db, user_id=user.id)]


@router.post("/journal/collections", status_code=201)
def create_collection(body: NewCollection, db: Db, user: Account):
    return _write(db, lambda: _row(search.create_collection(db, user_id=user.id, name=body.name, filter=body.filter)))


@router.post("/journal/collections/reorder", status_code=204)
def reorder_collections(body: CollectionOrder, db: Db, user: Account):
    _write(db, lambda: search.reorder_collections(db, user_id=user.id, collection_ids=body.collection_ids))
    return Response(status_code=204)


@router.get("/journal/collections/{collection_id}/notes")
def collection_notes(collection_id: uuid.UUID, db: Db, user: Account, now: Now):
    row = db.scalar(select(JournalCollection).where(JournalCollection.user_id == user.id, JournalCollection.id == collection_id))
    if row is None:
        raise notes.NoteNotFound()
    filters = search.CollectionFilter.model_validate(row.filter)
    params = {key: getattr(filters, key) for key in filters.model_fields_set}
    return search.search_notes(db, user_id=user.id, today=_today(now), **params)


@router.delete("/journal/collections/{collection_id}", status_code=204)
def delete_collection(collection_id: uuid.UUID, db: Db, user: Account):
    _write(db, lambda: search.delete_collection(db, user_id=user.id, collection_id=collection_id))
    return Response(status_code=204)


@router.get("/journal/backlinks")
def backlinks(db: Db, user: Account, now: Now, kind: str, target_id: Annotated[str, Query(alias="id")]):
    return links.backlinks(db, user_id=user.id, kind=kind, target_id=target_id, today=_today(now))


@router.get("/funds/{scheme_id}/notes")
def fund_notes(scheme_id: uuid.UUID, db: Db, user: Account, now: Now):
    return links.fund_notes(db, user_id=user.id, scheme_id=scheme_id, today=_today(now))


@router.get("/journal/worth-noting")
def worth_noting(db: Db, user: Account, now: Now, member_id: uuid.UUID | None = None, limit: int = Query(default=4, ge=1, le=100)):
    return events.worth_noting(db, user_id=user.id, member_id=member_id, now=now, limit=limit)


@router.post("/journal/events/{event_id}/dismiss", status_code=204)
def dismiss(event_id: uuid.UUID, db: Db, user: Account, now: Now):
    _write(db, lambda: events.dismiss_event(db, user_id=user.id, event_id=event_id, now=now))
    return Response(status_code=204)


@router.post("/journal/events/{event_id}/draft")
def draft(event_id: uuid.UUID, db: Db, user: Account):
    return events.draft_for_event(db, user_id=user.id, event_id=event_id)


@router.get("/journal/timeline")
def timeline(db: Db, user: Account, now: Now, member_id: uuid.UUID | None = None):
    saved = search.search_notes(db, user_id=user.id, member_id=member_id, today=_today(now))
    if member_id is not None:
        links._member_ids(db, user.id, member_id)
    query = select(PortfolioEvent).where(PortfolioEvent.user_id == user.id, PortfolioEvent.occurred_on <= _today(now))
    if member_id is not None:
        query = query.where(PortfolioEvent.member_id == member_id)
    rows = [{"kind": "note", "occurred_on": n.note_date, "note": n} for n in saved]
    rows.extend({"kind": "event", "occurred_on": e.occurred_on, "event": _row(e)} for e in db.scalars(query))
    return sorted(rows, key=lambda r: (r["occurred_on"], str(r.get("event", {}).get("id", ""))), reverse=True)


@router.post("/journal/fund-blocks")
def capture_block(body: FundBlock, db: Db, user: Account, now: Now):
    return links.capture_fund_block(db, user_id=user.id, on=_today(now), **body.model_dump())


@router.post("/journal/fund-blocks/today")
def today_block(body: TodayBlock, db: Db, user: Account, now: Now):
    return links.fund_block_today(db, user_id=user.id, on=_today(now), **body.model_dump())


@router.get("/journal/context")
async def context(db: Db, user: Account, now: Now, scheme_id: uuid.UUID, member_id: uuid.UUID | None = None):
    return await links.context_facts(db, user_id=user.id, scheme_id=scheme_id, member_id=member_id, now=now)


@router.get("/journal/notes/{note_id}/attachments")
def list_attachments(note_id: uuid.UUID, db: Db, user: Account):
    notes._owned(db, user.id, note_id)
    return [_row(row) for row in db.scalars(select(JournalAttachment).where(JournalAttachment.note_id == note_id))]


@router.post("/journal/notes/{note_id}/attachments", status_code=201)
async def upload_attachment(note_id: uuid.UUID, db: Db, user: Account, file: UploadFile = File()):
    data = await file.read(10*1024*1024+1)
    return _write(db, lambda: _row(attachments.attach(db, user_id=user.id, note_id=note_id,
        data=data, name=file.filename or "", mime=file.content_type or "")))


@router.get("/journal/notes/{note_id}/attachments/{stored_object_id}")
def download_attachment(note_id: uuid.UUID, stored_object_id: uuid.UUID, db: Db, user: Account):
    data = attachments.read_attachment(db, user_id=user.id, note_id=note_id, stored_object_id=stored_object_id)
    row = attachments._attachment(db, user.id, note_id, stored_object_id)
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if row.kind == 'application/pdf':
        headers['Content-Disposition'] = "attachment; filename*=UTF-8''" + quote(row.name, safe='')
    return Response(content=data, media_type=row.kind, headers=headers)


@router.delete("/journal/notes/{note_id}/attachments/{stored_object_id}", status_code=204)
def delete_attachment(note_id: uuid.UUID, stored_object_id: uuid.UUID, db: Db, user: Account):
    _write(db, lambda: attachments.remove_attachment(db, user_id=user.id, note_id=note_id, stored_object_id=stored_object_id))
    return Response(status_code=204)
