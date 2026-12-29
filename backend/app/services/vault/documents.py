import re
import uuid
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.folio import Folio
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember
from app.models.vault import DOCUMENT_KINDS, VaultDocument
from app.services.stored_objects import store
from app.services.vault.reading import read_document, safety_check
from app.services.vault.storage import check_room


class DuplicateDocument(Exception):
    def __init__(self, existing_id: uuid.UUID):
        self.existing_id = existing_id
        super().__init__("Document already in Vault")


def _no_pan(value: Any) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if "pan" in str(key).lower().split("_"):
                raise ValueError("PAN metadata is not allowed")
            _no_pan(key)
            _no_pan(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _no_pan(item)
    elif isinstance(value, str) and re.search(r"[A-Z]{5}[0-9]{4}[A-Z]", value, re.I):
        raise ValueError("PAN metadata is not allowed")


def _member(db, user_id, member_id):
    if member_id is not None and db.scalar(select(HouseholdMember.id).where(
        HouseholdMember.id == member_id, HouseholdMember.user_id == user_id,
    )) is None:
        raise ValueError("member does not belong to family")


def file_document(db: Session, *, user_id, data: bytes, name: str, mime: str, kind: str, source: str,
                  member_id, title: str, folio_id=None, scheme_id=None, issuer=None, period_from=None,
                  period_to=None, pages=None, status="filed", inbox_item_id=None) -> VaultDocument:
    if kind not in DOCUMENT_KINDS or source not in ("forward", "request", "upload", "created") or status not in ("filed", "needs_password", "needs_owner", "rejected"):
        raise ValueError("Invalid document metadata")
    _no_pan((name, title, issuer))
    if mime == "application/pdf" or data.lstrip().startswith(b"%PDF-"):
        if mime != "application/pdf" or safety_check(data, name, mime, max_bytes=len(data)):
            raise ValueError("Invalid PDF")
        reading = read_document(data, mime)
        if reading.locked or reading.doc_class == "cas":
            raise ValueError("CAS and unidentified locked PDFs cannot be kept in Vault")
    _member(db, user_id, member_id)
    if folio_id is not None:
        folio = db.scalar(select(Folio).join(HouseholdMember).where(Folio.id == folio_id, HouseholdMember.user_id == user_id))
        if folio is None or (member_id is not None and folio.household_member_id != member_id) or (scheme_id is not None and folio.scheme_id != scheme_id):
            raise ValueError("folio does not belong to member")
        member_id, scheme_id = folio.household_member_id, folio.scheme_id
    # Serialize writes for the family's quota and duplicate check until caller commit.
    check_room(db, user_id, len(data), datetime.now(timezone.utc))
    # Under the account lock check_room just took: nothing is filed after the storing consent was withdrawn.
    from app.services.vault.withdrawal import refuse_if_withdrawn
    refuse_if_withdrawn(db, user_id)
    duplicate = None if kind == 'report' and source == 'created' else store.find_duplicate(db, owner_user_id=user_id, data=data)
    if duplicate is not None:
        existing = db.scalar(select(VaultDocument).join(StoredObject, VaultDocument.stored_object_id == StoredObject.id).where(
            StoredObject.owner_user_id == user_id, StoredObject.content_hmac == duplicate.content_hmac,
            StoredObject.deleted_at.is_(None), VaultDocument.user_id == user_id, VaultDocument.deleted_at.is_(None),
        ).order_by(VaultDocument.created_at, VaultDocument.id).limit(1))
        if existing is not None:
            raise DuplicateDocument(existing.id)
    obj = store.put(db, owner_user_id=user_id, data=data, name=name, mime=mime,
                    kind="report" if kind == "report" else "vault_document", member_id=member_id)
    doc = VaultDocument(user_id=user_id, member_id=member_id, member_ids=[str(member_id)] if member_id else [],
                        folio_id=folio_id, scheme_id=scheme_id, stored_object_id=obj.id, kind=kind, source=source,
                        title=title, issuer=issuer, period_from=period_from, period_to=period_to, pages=pages,
                        size=len(data), status=status, inbox_item_id=inbox_item_id)
    db.add(doc)
    db.flush()
    return doc


def save_report(db: Session, *, user_id: uuid.UUID, member_ids: Sequence[uuid.UUID], kind: Literal["tax", "journal", "what_if", "mira_receipt"],
                params: dict[str, Any], pdf: bytes, title: str) -> VaultDocument:
    if kind not in ("tax", "journal", "what_if", "mira_receipt"):
        raise ValueError("Invalid report kind")
    _no_pan(params)
    ids = list(dict.fromkeys(member_ids))
    for member_id in ids:
        _member(db, user_id, member_id)
    doc = file_document(db, user_id=user_id, data=pdf, name="report.pdf", mime="application/pdf", kind="report",
                        source="created", member_id=ids[0] if len(ids) == 1 else None, title=title)
    doc.member_ids, doc.report_kind, doc.report_params = [str(i) for i in ids], kind, params
    db.flush()
    return doc


def list_documents(db: Session, *, user_id: uuid.UUID, member_id: uuid.UUID | None, kind: str | None) -> list[VaultDocument]:
    db.flush()
    query = select(VaultDocument).join(StoredObject, VaultDocument.stored_object_id == StoredObject.id).where(
        VaultDocument.user_id == user_id, VaultDocument.deleted_at.is_(None), StoredObject.owner_user_id == user_id, StoredObject.deleted_at.is_(None),
    )
    if kind is not None:
        query = query.where(VaultDocument.kind == kind)
    docs = list(db.scalars(query.order_by(VaultDocument.created_at.desc(), VaultDocument.id)))
    return [d for d in docs if member_id is None or d.member_id == member_id or str(member_id) in d.member_ids]


def _owned(db, user_id, document_id):
    doc = db.scalar(select(VaultDocument).where(VaultDocument.id == document_id, VaultDocument.user_id == user_id, VaultDocument.deleted_at.is_(None)))
    if doc is None:
        raise store.ObjectNotFound("Document not found")
    return doc


def stream_document(db: Session, *, user_id, document_id) -> tuple[bytes, str, str]:
    doc = _owned(db, user_id, document_id)
    data = store.read(db, doc.stored_object_id, user_id=user_id)
    obj = db.get(StoredObject, doc.stored_object_id)
    return data, obj.mime, obj.name


def delete_documents(db: Session, *, user_id, ids: Sequence[uuid.UUID]) -> int:
    docs = [_owned(db, user_id, id_) for id_ in dict.fromkeys(ids)]
    for doc in docs:
        store.delete(db, doc.stored_object_id, user_id=user_id)
        doc.deleted_at = datetime.now(timezone.utc)
    db.flush()
    return len(docs)
