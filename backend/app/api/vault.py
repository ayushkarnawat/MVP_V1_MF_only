import base64
import re
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timezone
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import ConsentAction, ConsentPurpose
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember, User
from app.models.vault import StatementInboxItem, StatementRequest, VaultDocument
from app.services.import_.facts import read_facts
from app.services.vault.registrars import registrar_for
from app.services.auth.session import get_data_user
from app.services.legal.consent import evidence_from_request, latest_state, record_consent
from app.services.settings import flag_enabled, get_setting
from app.services.stored_objects import envelope, store
from app.services.vault import documents, matching, reading, storage
from app.services.vault import requests as statement_requests
from app.services.vault import inbox, inbound_worker, passwords
from app.services.vault import consent as vault_consent
from app.services.vault import withdrawal


_HOLD_EXEMPT = frozenset({"/vault/consents", "/vault/consent", "/vault/consent/status", "/vault/consent/withdraw",
                          "/vault/consent/delete-now"})


def _hold_gate(request: Request, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    """After a head-of-family change the old head's Vault is held until the new head agrees to the Vault
    notice (owner decision, 14 Dec 2026). The consent routes stay open so the new head can read and agree."""
    # The matched route's template, not the raw URL: a proxy root path or a trailing segment cannot slip past.
    path = getattr(request.scope.get("route"), "path", request.url.path)
    if path not in _HOLD_EXEMPT and withdrawal.on_hold(db, user.id):
        raise HTTPException(status_code=403, detail={"code": "vault_on_hold"})


router = APIRouter(prefix="/vault", tags=["vault"], dependencies=[Depends(_hold_gate)])


class VaultDocumentOut(BaseModel):
    id: uuid.UUID
    kind: str
    report_kind: str | None = None
    title: str
    folio_masked: str | None = None
    member_id: uuid.UUID | None = None
    issuer: str | None = None
    period_label: str | None = None
    how_it_came: str
    added_on: datetime
    status: str


class UploadReadingOut(BaseModel):
    doc_class: str
    locked: bool
    member_id: uuid.UUID | None = None
    via: str
    folio_id: uuid.UUID | None = None
    folio_masked: str | None = None
    scheme_name: str | None = None
    period_label: str | None = None
    issuer: str | None = None


class ConsentIn(BaseModel):
    document_type: Literal["vault_storing", "vault_forwarding"]
    document_version: str


class ConsentOut(ConsentIn):
    content: str
    accepted: bool


class WithdrawIn(BaseModel):
    document_type: Literal["vault_storing", "vault_forwarding"]
    delete_now: bool = False


class ConsentStatusOut(BaseModel):
    storing: Literal["given", "withdrawn", "none"]
    forwarding: Literal["given", "withdrawn", "none"]
    withdrawn_at: datetime | None = None
    delete_after: datetime | None = None
    documents_left: int
    on_hold: bool


class AssignIn(BaseModel):
    member_id: uuid.UUID
    folio_id: uuid.UUID | None = None


class UnlockIn(BaseModel):
    password: str = Field(min_length=1, max_length=1024)
    remember: bool = False


class DeleteIn(BaseModel):
    ids: list[uuid.UUID] = Field(min_length=1, max_length=500)


class RequestIn(BaseModel):
    member_id: uuid.UUID
    registrar: Literal["cams", "kfintech"]
    folio_ids: list[uuid.UUID] = Field(min_length=1, max_length=500)
    period_from: date | None = None
    period_to: date | None = None


class RequestOut(RequestIn):
    id: uuid.UUID
    status: str
    requested_at: datetime
    closed_at: datetime | None = None

    model_config = {"from_attributes": True}


class FolioOut(BaseModel):
    folio_id: uuid.UUID
    member_id: uuid.UUID
    folio_masked: str
    scheme_name: str
    status: Literal["have", "requested", "missing"]
    documents: int = 0
    registrar: str | None = None
    latest_soa: date | None = None
    latest_document_id: uuid.UUID | None = None


class ByFolioOut(BaseModel):
    rows: list[FolioOut]
    counts: dict[str, int]


def _error(status, code):
    raise HTTPException(status_code=status, detail={"code": code})


@contextmanager
def _errors(db):
    try:
        yield
    except (store.ObjectNotFound, reading.WrongPassword, storage.VaultFull, documents.DuplicateDocument, ValueError,
            withdrawal.ConsentWithdrawn) as exc:
        db.rollback()
        if isinstance(exc, withdrawal.ConsentWithdrawn):
            _error(403, "consent_required")
        if isinstance(exc, store.ObjectNotFound):
            _error(404, "not_found")
        if isinstance(exc, reading.WrongPassword):
            _error(422, "wrong_password")
        if isinstance(exc, storage.VaultFull):
            _error(413, "storage_full")
        if isinstance(exc, documents.DuplicateDocument):
            raise HTTPException(409, detail={"code": "duplicate", "existing_id": str(exc.existing_id)}) from None
        _error(422, "invalid_document")


def _clean(value):
    return re.sub(r"[A-Z]{5}[0-9]{4}[A-Z]", "[removed]", value, flags=re.I) if value else value


def _period(start, end):
    return f"{start.isoformat()} to {end.isoformat()}" if start and end else end.isoformat() if end else None


def _out(db, doc):
    folio = db.get(Folio, doc.folio_id) if doc.folio_id else None
    return VaultDocumentOut(id=doc.id, kind=doc.kind, report_kind=doc.report_kind, title=_clean(doc.title),
        folio_masked="••••" + folio.folio_number[-4:] if folio else None, member_id=doc.member_id,
        issuer=_clean(doc.issuer), period_label=_period(doc.period_from, doc.period_to), how_it_came=doc.source,
        added_on=doc.created_at, status=doc.status)


def _consent_document(db, key):
    try:
        return vault_consent.current_document(db, key)
    except vault_consent.NoPublishedText:
        _error(403, "consent_required")


def _require_consent(db, user_id, key="vault_storing"):
    doc = _consent_document(db, key)
    state = latest_state(db, user_id).get(ConsentPurpose(key))
    if state is None or state.action != ConsentAction.GIVEN or state.document_version != doc.version:
        _error(403, "consent_required")


def _read(file, password, db):
    maximum = get_setting(db, "vault.upload_max_mb", 10) * storage.MB
    data = file.file.read(maximum + 1)
    name, mime = file.filename or "document.pdf", file.content_type or "application/octet-stream"
    reason = reading.safety_check(data, name, mime, max_bytes=maximum)
    if reason:
        _error(413 if reason == "too_large" else 422, reason)
    result = reading.read_document(data, mime, password=password)
    if password and mime == "application/pdf":
        data = reading.unlock(data, password)
        reason = reading.safety_check(data, name, mime, max_bytes=maximum)
        if reason:
            _error(413 if reason == "too_large" else 422, reason)
    return data, name, mime, result


def _remember(db, user_id, member_id, issuer, password):
    registrar = "cams" if issuer and issuer.lower() == "cams" else "kfintech" if issuer and "kfin" in issuer.lower() else None
    if not password or member_id is None or registrar is None:
        _error(422, "password_scope_required")
    passwords.remember(db, user_id=user_id, member_id=member_id, registrar=registrar,
        sender_domain="camsonline.com" if registrar == "cams" else "kfintech.com", password=password)


@router.get("/consents", response_model=list[ConsentOut])
def get_consents(response: Response, document_type: Literal["vault_storing", "vault_forwarding"] | None = None,
                 user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    state = latest_state(db, user.id)
    rows = []
    for key in ((document_type,) if document_type else ("vault_storing", "vault_forwarding")):
        doc = _consent_document(db, key)
        given = state.get(ConsentPurpose(key))
        rows.append(ConsentOut(document_type=key, document_version=doc.version, content=doc.content,
            accepted=given is not None and given.action == ConsentAction.GIVEN
            and given.document_type == doc.document_type and given.document_version == doc.version))
    return rows


@router.post("/consent", status_code=204)
def give_consent(body: ConsentIn, request: Request, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    doc = _consent_document(db, body.document_type)
    if doc.version != body.document_version:
        _error(403, "consent_required")
    if withdrawal.on_hold(db, user.id):
        from app.services.auth import head_change
        # Hold until the old head's undo window has closed, then the new head may agree (and take the Vault over).
        if head_change.undo_window_open_until(db, user) is not None:
            _error(409, "head_change_undo_open")
    record_consent(db, user_id=user.id, documents=[doc], action=ConsentAction.GIVEN, surface="vault",
                   evidence=evidence_from_request(request))
    db.commit()
    return Response(status_code=204)


def _status_out(result):
    return ConsentStatusOut(storing=result.storing, forwarding=result.forwarding, withdrawn_at=result.withdrawn_at,
                            delete_after=result.delete_after, documents_left=result.documents_left, on_hold=result.on_hold)


@router.get("/consent/status", response_model=ConsentStatusOut)
def consent_status(response: Response, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return _status_out(withdrawal.status(db, user_id=user.id, now=datetime.now(timezone.utc)))


@router.post("/consent/withdraw", response_model=ConsentStatusOut)
def withdraw_consent(body: WithdrawIn, request: Request, response: Response,
                     user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    try:
        result = withdrawal.withdraw(db, user_id=user.id, key=body.document_type, delete_now=body.delete_now,
                                     evidence=evidence_from_request(request), now=datetime.now(timezone.utc))
    except withdrawal.NotGiven:
        db.rollback()
        _error(409, "not_given")
    db.commit()
    return _status_out(result)


@router.post("/consent/delete-now")
def delete_after_withdrawal(user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    try:
        count = withdrawal.delete_now(db, user_id=user.id, now=datetime.now(timezone.utc))
    except withdrawal.NotWithdrawn:
        db.rollback()
        _error(409, "not_withdrawn")
    db.commit()
    return {"deleted": count}


@router.post("/upload/read", response_model=UploadReadingOut)
def read_upload(file: UploadFile = File(), password: str | None = Form(None),
                user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    # Owner decision 3 (14 Dec 2026): no statement is read (PAN, name, folio) before the storing consent.
    _require_consent(db, user.id)
    with _errors(db):
        _, _, _, result = _read(file, password, db)
        match = matching.match_owner(db, user_id=user.id, reading=result)
        folio = db.get(Folio, match.folio_id) if match.folio_id else None
        scheme = db.get(Scheme, match.scheme_id) if match.scheme_id else None
        return UploadReadingOut(doc_class=result.doc_class, locked=result.locked, member_id=match.member_id,
            via=match.via, folio_id=match.folio_id, folio_masked="••••"+folio.folio_number[-4:] if folio else None,
            scheme_name=_clean(scheme.name) if scheme else None, period_label=_period(result.period_from, result.period_to),
            issuer=_clean(result.issuer))


@router.post("/upload", response_model=VaultDocumentOut, status_code=201)
def upload(file: UploadFile = File(), password: str | None = Form(None), remember: bool = Form(False),
           kind: str = Form(...), member_id: uuid.UUID = Form(...), title: str = Form(...),
           folio_id: uuid.UUID | None = Form(None), period_from: date | None = Form(None), period_to: date | None = Form(None),
           user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _require_consent(db, user.id)
    with _errors(db):
        data, name, mime, result = _read(file, password, db)
        if result.doc_class == "cas":
            _error(422, "is_cas")
        if result.locked:
            _error(422, "wrong_password")
        documents._member(db, user.id, member_id)
        if period_from and period_to and period_from > period_to:
            _error(422, "invalid_period")
        if remember:
            _remember(db, user.id, member_id, result.issuer, password)
        doc = documents.file_document(db, user_id=user.id, data=data, name=name, mime=mime, kind=kind,
            source="upload", member_id=member_id, title=title, folio_id=folio_id, issuer=result.issuer,
            period_from=period_from or result.period_from, period_to=period_to or result.period_to, pages=result.pages)
        statement_requests.close_on_match(db, doc, datetime.now(timezone.utc))
        db.commit()
        return _out(db, doc)


@router.get("/documents", response_model=list[VaultDocumentOut])
def get_documents(member_id: uuid.UUID | None = None, view: Literal["all", "uploaded", "created"] = "all",
                  kind: str | None = None, fund: uuid.UUID | None = None, year: int | None = None, q: str = "",
                  user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    docs = documents.list_documents(db, user_id=user.id, member_id=member_id, kind=kind)
    return [_out(db, doc) for doc in docs if (view == "all" or (doc.source == "created") == (view == "created"))
        and (fund is None or doc.scheme_id == fund) and (year is None or (doc.period_to or doc.created_at.date()).year == year)
        and q.casefold() in doc.title.casefold()]


@router.get("/documents/{document_id}/file")
def document_file(document_id: uuid.UUID, download: bool = False,
                  user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    with _errors(db):
        data, mime, name = documents.stream_document(db, user_id=user.id, document_id=document_id)
        return Response(data, media_type=mime, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
            "Content-Disposition": ("attachment" if download else "inline") + "; filename*=UTF-8''" + quote(_clean(name), safe="")})


@router.post("/documents/{document_id}/assign", response_model=VaultDocumentOut)
def assign_document(document_id: uuid.UUID, body: AssignIn,
                    user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    with _errors(db):
        doc = documents._owned(db, user.id, document_id)
        documents._member(db, user.id, body.member_id)
        folio = db.scalar(select(Folio).where(Folio.id == body.folio_id, Folio.household_member_id == body.member_id)) if body.folio_id else None
        if body.folio_id and folio is None:
            _error(422, "invalid_folio")
        obj = store._owned(db, doc.stored_object_id, user.id, lock=True)
        doc.member_id, doc.member_ids, obj.member_id = body.member_id, [str(body.member_id)], body.member_id
        doc.folio_id, doc.scheme_id = (folio.id, folio.scheme_id) if folio else (None, None)
        doc.status = "filed"
        statement_requests.close_on_match(db, doc, datetime.now(timezone.utc))
        db.commit()
        return _out(db, doc)


@router.post("/documents/{document_id}/unlock", response_model=VaultDocumentOut)
def unlock_document(document_id: uuid.UUID, body: UnlockIn,
                    user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _require_consent(db, user.id)
    with _errors(db):
        doc = documents._owned(db, user.id, document_id)
        data, mime, name = documents.stream_document(db, user_id=user.id, document_id=document_id)
        plain = reading.unlock(data, body.password)
        result = reading.read_document(plain, mime)
        if result.doc_class == "cas":
            _error(422, "is_cas")
        reason = reading.safety_check(plain, name, mime, max_bytes=get_setting(db, "vault.upload_max_mb", 10) * storage.MB)
        if reason:
            _error(422, reason)
        if body.remember:
            _remember(db, user.id, doc.member_id, result.issuer, body.password)
        storage.check_room(db, user.id, max(0, len(plain)-doc.size), datetime.now(timezone.utc))
        old_id = doc.stored_object_id
        obj = store.put(db, owner_user_id=user.id, member_id=doc.member_id, data=plain, name=name, mime=mime, kind="vault_document")
        doc.stored_object_id, doc.size, doc.status = obj.id, len(plain), "filed" if doc.member_id else "needs_owner"
        store.delete(db, old_id, user_id=user.id)
        db.commit()
        return _out(db, doc)


@router.delete("/documents/{document_id}", status_code=204)
def remove_document(document_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    with _errors(db):
        documents.delete_documents(db, user_id=user.id, ids=[document_id])
        db.commit()
        return Response(status_code=204)


@router.post("/documents/delete")
def remove_documents(body: DeleteIn, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    with _errors(db):
        count = documents.delete_documents(db, user_id=user.id, ids=body.ids)
        db.commit()
        return {"deleted": count}


@router.get("/storage", response_model=storage.StorageSummary)
def get_storage(user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return storage.storage_summary(db, user.id, datetime.now(timezone.utc))


@router.get("/by-folio", response_model=ByFolioOut)
def by_folio(member_id: uuid.UUID | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    query = select(Folio, Scheme).join(HouseholdMember, Folio.household_member_id == HouseholdMember.id).join(Scheme, Folio.scheme_id == Scheme.id).where(HouseholdMember.user_id == user.id)
    if member_id is not None:
        query = query.where(HouseholdMember.id == member_id)
    docs = documents.list_documents(db, user_id=user.id, member_id=member_id, kind="soa")
    requested = {folio for row in db.scalars(select(StatementRequest).where(StatementRequest.user_id == user.id,
        StatementRequest.status.in_(["waiting", "overdue"]))) for folio in row.folio_ids}
    rows = []
    counts = {"have": 0, "requested": 0, "missing": 0}
    owned_folios = db.execute(query.order_by(Folio.id)).all()
    facts = read_facts(db, [folio.id for folio, _ in owned_folios])
    amc_map = get_setting(db, "vault.registrar_by_amc", {})
    for folio, scheme in owned_folios:
        filed = [doc for doc in docs if doc.folio_id == folio.id and doc.status == "filed"]
        count = len(filed)
        latest = max(filed, key=lambda doc: (doc.period_to or doc.created_at.date(), doc.created_at, str(doc.id)), default=None)
        registrar = registrar_for(folio, facts.get(folio.id, {}), amc_map, amc_name=scheme.amc_name)
        state = "have" if count else "requested" if str(folio.id) in requested else "missing"
        counts[state] += 1
        rows.append(FolioOut(folio_id=folio.id, member_id=folio.household_member_id, folio_masked="••••"+folio.folio_number[-4:],
                             scheme_name=_clean(scheme.name), status=state, documents=count,
                             registrar={"cams": "CAMS", "kfintech": "KFintech"}.get(registrar),
                             latest_soa=(latest.period_to or latest.created_at.date()) if latest else None,
                             latest_document_id=latest.id if latest else None))
    return ByFolioOut(rows=rows, counts=counts)

@router.get("/request-plan", response_model=statement_requests.RequestPlan)
def get_request_plan(member_id: uuid.UUID, folio_id: uuid.UUID | None = None,
                     user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    with _errors(db):
        return statement_requests.request_plan(db, user_id=user.id, member_id=member_id, folio_id=folio_id)


@router.post("/requests", response_model=RequestOut, status_code=201)
def make_request(body: RequestIn, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    with _errors(db):
        row = statement_requests.create_request(db, user_id=user.id, now=datetime.now(timezone.utc), **body.model_dump())
        db.commit()
        return row


@router.get("/requests", response_model=list[RequestOut])
def get_requests(open: bool = False, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    query = select(StatementRequest).where(StatementRequest.user_id == user.id)
    if open:
        query = query.where(StatementRequest.status.in_(["waiting", "overdue"]))
    return db.scalars(query.order_by(StatementRequest.requested_at.desc(), StatementRequest.id)).all()


@router.delete("/requests/{request_id}", status_code=204)
def remove_request(request_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    with _errors(db):
        statement_requests.cancel_request(db, user_id=user.id, request_id=request_id)
        db.commit()
        return Response(status_code=204)

class InboxIn(BaseModel):
    accepting: bool | None = None
    notify_attention: bool | None = None


class InboxItemOut(BaseModel):
    id: uuid.UUID
    received_at: datetime
    sender_domain: str
    sender_masked: str
    subject: str
    attachment_name: str | None = None
    outcome: str
    document_id: uuid.UUID | None = None
    held_until: datetime | None = None
    dismissed_at: datetime | None = None

    model_config = {"from_attributes": True}


class InboxOut(BaseModel):
    id: uuid.UUID
    address: str
    accepting: bool
    notify_attention: bool
    gmail_code: str | None = None
    items: list[InboxItemOut]


def _forwarding(db, user_id):
    if not flag_enabled(db, "vault_forwarding", account_id=user_id):
        _error(404, "not_found")


def _inbox_out(db, user_id):
    row = inbox.ensure_inbox(db, user_id=user_id)
    now = datetime.now(timezone.utc)
    code = None
    if row.gmail_code_enc and row.gmail_code_at and (now - statement_requests.utc(row.gmail_code_at)).total_seconds() < 600:
        code = envelope.decrypt_small(base64.b64decode(row.gmail_code_enc), aad=f"vault-gmail:{user_id}:{row.id}".encode()).decode()
    items = db.scalars(select(StatementInboxItem).where(StatementInboxItem.user_id == user_id,
        StatementInboxItem.dismissed_at.is_(None)).order_by(StatementInboxItem.received_at.desc(), StatementInboxItem.id).limit(100)).all()
    result = InboxOut(id=row.id, address=inbox.inbox_address(row), accepting=row.status == "active",
        notify_attention=row.notify_attention, gmail_code=code, items=[InboxItemOut.model_validate(item) for item in items])
    db.commit()
    return result


@router.get("/inbox", response_model=InboxOut)
def get_inbox(response: Response, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    response.headers["Cache-Control"] = "no-store"
    with _errors(db):
        return _inbox_out(db, user.id)


@router.post("/inbox", response_model=InboxOut)
@router.put("/inbox", response_model=InboxOut)
def update_inbox(body: InboxIn, response: Response, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    _require_consent(db, user.id, "vault_forwarding")
    _require_consent(db, user.id)
    response.headers["Cache-Control"] = "no-store"
    with _errors(db):
        inbox.set_inbox(db, user_id=user.id, **body.model_dump())
        return _inbox_out(db, user.id)


@router.post("/inbox/rotate", response_model=InboxOut)
def rotate_address(response: Response, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    _require_consent(db, user.id, "vault_forwarding")
    response.headers["Cache-Control"] = "no-store"
    with _errors(db):
        inbox.rotate_inbox(db, user_id=user.id)
        return _inbox_out(db, user.id)


def _inbox_item(db, user_id, item_id):
    item = db.scalar(select(StatementInboxItem).where(StatementInboxItem.id == item_id, StatementInboxItem.user_id == user_id))
    if item is None:
        _error(404, "not_found")
    return item


@router.get("/inbox/items/{item_id}/why")
def inbox_why(item_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    item = _inbox_item(db, user.id, item_id)
    return {"outcome": item.outcome, "reasons": item.reasons}


@router.get("/inbox/items/{item_id}/cas-file")
def held_cas(item_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    item = _inbox_item(db, user.id, item_id)
    if item.outcome != "cas_not_kept":
        _error(404, "not_found")
    if not item.held_object_id or not item.held_until or statement_requests.utc(item.held_until) <= datetime.now(timezone.utc):
        _error(410, "expired")
    with _errors(db):
        data = store.read(db, item.held_object_id, user_id=user.id)
        return Response(data, media_type="application/pdf", headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@router.post("/inbox/items/{item_id}/unlock", response_model=InboxItemOut)
def unlock_inbox_item(item_id: uuid.UUID, body: UnlockIn, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    _require_consent(db, user.id)
    with _errors(db):
        try:
            item = inbound_worker.unlock_item(db, user_id=user.id, item_id=item_id, password=body.password,
                remember=body.remember, now=datetime.now(timezone.utc))
        except TimeoutError:
            _error(410, "expired")
        db.commit()
        return item


@router.post("/inbox/items/{item_id}/dismiss", status_code=204)
def dismiss_inbox_item(item_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    with _errors(db):
        item = _inbox_item(db, user.id, item_id)
        if item.held_object_id:
            store.delete(db, item.held_object_id, user_id=user.id)
        item.held_object_id, item.name_enc, item.dismissed_at = None, None, datetime.now(timezone.utc)
        db.commit()
        return Response(status_code=204)


@router.get("/passwords", response_model=list[passwords.RememberedOut])
def get_passwords(response: Response, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    response.headers["Cache-Control"] = "no-store"
    return passwords.list_remembered(db, user_id=user.id)


@router.delete("/passwords/{password_id}", status_code=204)
def delete_password(password_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    with _errors(db):
        passwords.forget(db, user_id=user.id, password_id=password_id)
        db.commit()
        return Response(status_code=204)

@router.post("/inbox/items/{item_id}/assign", response_model=VaultDocumentOut)
def assign_inbox_item(item_id: uuid.UUID, body: AssignIn, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    _forwarding(db, user.id)
    _require_consent(db, user.id)
    with _errors(db):
        item = _inbox_item(db, user.id, item_id)
        if item.outcome != "needs_owner":
            _error(422, "invalid_document")
        if item.document_id:
            item.outcome, item.name_enc = "filed", None
            return assign_document(item.document_id, body, user, db)
        if not item.held_object_id or not item.held_until or statement_requests.utc(item.held_until) <= datetime.now(timezone.utc):
            _error(410, "expired")
        documents._member(db, user.id, body.member_id)
        data = store.read(db, item.held_object_id, user_id=user.id)
        obj = store._owned(db, item.held_object_id, user.id)
        result = reading.read_document(data, obj.mime)
        if result.doc_class == "cas" or result.locked:
            _error(422, "is_cas" if result.doc_class == "cas" else "wrong_password")
        try:
            doc = documents.file_document(db, user_id=user.id, data=data, name=obj.name, mime=obj.mime,
                kind=result.doc_class if result.doc_class in ("soa", "gains", "confirmation") else "other",
                source="forward", member_id=body.member_id, title="Forwarded statement", issuer=result.issuer,
                folio_id=body.folio_id, period_from=result.period_from, period_to=result.period_to,
                pages=result.pages, inbox_item_id=item.id)
        except documents.DuplicateDocument as exc:
            doc = documents._owned(db, user.id, exc.existing_id)
        store.delete(db, item.held_object_id, user_id=user.id)
        item.held_object_id, item.name_enc, item.outcome, item.document_id = None, None, "filed", doc.id
        statement_requests.close_on_match(db, doc, datetime.now(timezone.utc))
        db.commit()
        return _out(db, doc)
