"""Promise Book (package 31): family-scoped promises vs. filed Vault papers."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mira import MiraPitch, MiraPromise
from app.models.user import User
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Strict
from app.services.mira.status import load_status
from app.services.settings import flag_enabled
from app.models.vault import VaultDocument

PromiseStatus = Literal['differs', 'matches', 'waiting']


class DocumentRef(Strict):
    id: str
    name: str
    page: int


class PromiseOut(Strict):
    id: str
    about: str
    person: str | None
    promised: str
    found: str | None
    status: PromiseStatus
    return_by: str | None
    document: DocumentRef | None


def _out_status(raw: str) -> PromiseStatus:
    if raw in ('differs', 'matches', 'waiting'):
        return raw  # type: ignore[return-value]
    return 'waiting'


def _to_out(db: Session, row: MiraPromise, user: User) -> PromiseOut:
    person = decrypt_bytes(row.told_by_encrypted).decode('utf-8') if row.told_by_encrypted else None
    found_dict = row.found if isinstance(row.found, dict) else {}
    found_text = found_dict.get('text')
    doc_ref: DocumentRef | None = None
    if row.vault_document_id is not None:
        doc = db.scalar(
            select(VaultDocument).where(
                VaultDocument.id == row.vault_document_id,
                VaultDocument.user_id == user.id,
                VaultDocument.deleted_at.is_(None),
            )
        )
        if doc is not None:
            doc_ref = DocumentRef(id=str(doc.id), name=doc.title, page=int(found_dict.get('page') or 1))

    countdown_on = flag_enabled(db, 'mira_promise_countdown', account_id=user.id)
    return_by = row.return_by.isoformat() if countdown_on and row.return_by is not None else None

    return PromiseOut(
        id=str(row.id),
        about=row.claim_key,
        person=person,
        promised=row.promised or '',
        found=found_text,
        status=_out_status(row.status),
        return_by=return_by,
        document=doc_ref,
    )


def list_promises(db: Session, user: User) -> list[PromiseOut]:
    rows = db.scalars(
        select(MiraPromise).where(MiraPromise.user_id == user.id).order_by(MiraPromise.id.desc())
    ).all()
    return [_to_out(db, r, user) for r in rows]


def save_promise(
    db: Session,
    user: User,
    *,
    pitch_id: str | None = None,
    about: str | None = None,
    person: str | None = None,
    promised: str | None = None,
    found: str | None = None,
    status: PromiseStatus | None = None,
    return_by: date | None = None,
    vault_document_id: str | None = None,
    page: int = 1,
) -> PromiseOut:
    language = load_status(db, user).language
    if pitch_id is None:
        raise MiraError('not_found', language)
    try:
        pid = UUID(str(pitch_id))
    except ValueError:
        raise MiraError('not_found', language) from None

    pitch = db.scalar(select(MiraPitch).where(MiraPitch.id == pid, MiraPitch.user_id == user.id))
    if pitch is None:
        raise MiraError('not_found', language)

    existing = db.scalar(
        select(MiraPromise).where(MiraPromise.user_id == user.id, MiraPromise.pitch_id == pitch.id)
    )
    if existing is not None:
        return _to_out(db, existing, user)

    doc_uuid: UUID | None = None
    if vault_document_id is not None:
        try:
            doc_uuid = UUID(str(vault_document_id))
        except ValueError:
            raise MiraError('not_found', language) from None
        doc = db.scalar(
            select(VaultDocument).where(
                VaultDocument.id == doc_uuid,
                VaultDocument.user_id == user.id,
                VaultDocument.deleted_at.is_(None),
            )
        )
        if doc is None:
            raise MiraError('not_found', language)

    pitch_text = decrypt_bytes(pitch.text_encrypted).decode('utf-8')
    first_claim = (pitch.claims or [{}])[0]
    claim_about = about or first_claim.get('kind') or 'pitch'
    promised_text = promised if promised is not None else pitch_text
    found_payload = {'text': found, 'page': page} if found is not None else None
    resolved_status: PromiseStatus = status or ('differs' if found is not None else 'waiting')

    row = MiraPromise(
        user_id=user.id,
        pitch_id=pitch.id,
        claim_key=claim_about,
        promised=promised_text,
        told_on=today_ist(),
        told_by_encrypted=encrypt_bytes(person.encode('utf-8')) if person else None,
        vault_document_id=doc_uuid,
        found=found_payload,
        status=resolved_status,
        return_by=return_by or (today_ist() + timedelta(days=30)),
    )
    db.add(row)
    db.flush()
    return _to_out(db, row, user)


def update_promise(
    db: Session,
    user: User,
    promise_id: str,
    *,
    about: str | None = None,
    person: str | None = None,
    promised: str | None = None,
    found: str | None = None,
    status: PromiseStatus | None = None,
    return_by: date | None = None,
    vault_document_id: str | None = None,
    page: int | None = None,
) -> PromiseOut:
    language = load_status(db, user).language
    try:
        pid = UUID(str(promise_id))
    except ValueError:
        raise MiraError('not_found', language) from None

    row = db.scalar(select(MiraPromise).where(MiraPromise.id == pid, MiraPromise.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)

    if about is not None:
        row.claim_key = about
    if person is not None:
        row.told_by_encrypted = encrypt_bytes(person.encode('utf-8')) if person else None
    if promised is not None:
        row.promised = promised
    if found is not None or page is not None:
        current = dict(row.found or {})
        if found is not None:
            current['text'] = found
        if page is not None:
            current['page'] = page
        row.found = current
    if status is not None:
        row.status = status
    if return_by is not None:
        row.return_by = return_by
    if vault_document_id is not None:
        try:
            doc_uuid = UUID(str(vault_document_id))
        except ValueError:
            raise MiraError('not_found', language) from None
        doc = db.scalar(
            select(VaultDocument).where(
                VaultDocument.id == doc_uuid,
                VaultDocument.user_id == user.id,
                VaultDocument.deleted_at.is_(None),
            )
        )
        if doc is None:
            raise MiraError('not_found', language)
        row.vault_document_id = doc_uuid

    db.flush()
    return _to_out(db, row, user)


def delete_promise(db: Session, user: User, promise_id: str) -> None:
    language = load_status(db, user).language
    try:
        pid = UUID(str(promise_id))
    except ValueError:
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraPromise).where(MiraPromise.id == pid, MiraPromise.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    db.delete(row)
    db.flush()
