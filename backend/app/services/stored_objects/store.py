"""Per-file encryption with live-system crypto-shredding.

Because database backups hold wrapped keys, deleted files are unreadable once backups older than 7 days expire.
Mutations flush into the caller's transaction; the caller owns commit or rollback.
Returned ORM rows are internal metadata and must never be serialized with their keys.
"""

import re
import logging
from contextlib import contextmanager
from contextvars import ContextVar
import uuid
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Literal

from cryptography.exceptions import InvalidTag
from botocore.exceptions import BotoCoreError, ClientError
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember
from app.services.import_.file_storage import FileStorage
from app.services.stored_objects import envelope
from app.services.stored_objects.storage import vault_file_storage


class ObjectNotFound(LookupError):
    pass


class StoreIntegrityError(RuntimeError):
    pass


_pending_writes = ContextVar("stored_object_pending_writes", default=None)


@event.listens_for(Session, 'after_commit')
def _delete_committed_blobs(db):
    pending = db.info.get('stored_object_deletes', {})
    transaction = db.get_nested_transaction() or db.get_transaction()
    deletes = pending.pop(transaction, [])
    if transaction is not None and transaction.parent is not None:
        pending.setdefault(transaction.parent, []).extend(deletes)
        return
    for storage, ref in deletes:
        try:
            storage.delete(ref)
        except Exception:
            logging.getLogger(__name__).exception('Committed stored-object blob cleanup failed')


@event.listens_for(Session, 'after_soft_rollback')
def _cancel_blob_deletes(db, transaction):
    db.info.get('stored_object_deletes', {}).pop(transaction, None)


@event.listens_for(Session, 'after_transaction_end')
def _clear_blob_deletes(db, transaction):
    if transaction.parent is None:
        db.info.pop('stored_object_deletes', None)


@contextmanager
def cleanup_on_failure():
    """Include the caller's commit in this scope; rollback alone cannot remove blobs."""
    writes = []
    token = _pending_writes.set(writes)
    try:
        yield
    except Exception:
        try:
            for storage, ref in reversed(writes):
                storage.delete(ref)
        finally:
            _pending_writes.reset(token)
        raise
    else:
        _pending_writes.reset(token)


def put(
    db: Session, *, owner_user_id: uuid.UUID, data: bytes, name: str, mime: str,
    kind: Literal["vault_document", "journal_attachment", "report"],
    member_id: uuid.UUID | None = None, storage: FileStorage | None = None,
) -> StoredObject:
    if re.search(r"[A-Z]{5}[0-9]{4}[A-Z]", name, re.IGNORECASE):
        raise ValueError("name looks like it contains a PAN")
    if kind not in ("vault_document", "journal_attachment", "report"):
        raise ValueError("unknown stored object kind")
    if member_id is not None and db.scalar(select(HouseholdMember.id).where(
        HouseholdMember.id == member_id, HouseholdMember.user_id == owner_user_id,
    )) is None:
        raise ValueError("member does not belong to owner")
    object_id = uuid.uuid4()
    aad = envelope.aad_for(object_id, owner_user_id)
    key = envelope.new_file_key()
    nonce, ciphertext = envelope.encrypt_blob(data, key, aad)
    version = settings.vault_master_key_version
    wrapped = envelope.wrap_key(key, version=version, aad=aad)
    digest = envelope.content_hmac(data, owner_user_id=owner_user_id)
    storage = storage if storage is not None else vault_file_storage
    ref = storage.save(f"stored/{owner_user_id}/{object_id}", ciphertext)
    pending = _pending_writes.get()
    if pending is not None:
        pending.append((storage, ref))
    obj = StoredObject(id=object_id, owner_user_id=owner_user_id, member_id=member_id,
                       kind=kind, name=name, mime=mime, size_bytes=len(data), storage_ref=ref,
                       wrapped_key=wrapped, key_version=version, nonce=nonce, content_hmac=digest)
    db.add(obj)
    try:
        db.flush()
    except Exception:
        storage.delete(ref)
        raise
    return obj


def _owned(db: Session, object_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False) -> StoredObject:
    query = select(StoredObject).where(StoredObject.id == object_id, StoredObject.owner_user_id == user_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    obj = db.scalar(query)
    if obj is None:
        raise ObjectNotFound("Object not found")
    return obj


def read(db: Session, object_id: uuid.UUID, *, user_id: uuid.UUID, storage: FileStorage | None = None) -> bytes:
    obj = _owned(db, object_id, user_id)
    if obj.deleted_at is not None:
        raise ObjectNotFound("Object not found")
    if obj.wrapped_key is None or obj.nonce is None or obj.storage_ref is None:
        raise StoreIntegrityError("Stored object failed integrity validation")
    aad = envelope.aad_for(obj.id, obj.owner_user_id)
    storage = storage if storage is not None else vault_file_storage
    try:
        key = envelope.unwrap_key(obj.wrapped_key, version=obj.key_version, aad=aad)
        return envelope.decrypt_blob(obj.nonce, storage.read(obj.storage_ref), key, aad)
    except (InvalidTag, ValueError, FileNotFoundError, BotoCoreError, ClientError):
        raise StoreIntegrityError("Stored object failed integrity validation") from None


def delete(db: Session, object_id: uuid.UUID, *, user_id: uuid.UUID, storage: FileStorage | None = None) -> None:
    obj = _owned(db, object_id, user_id, lock=True)
    if obj.deleted_at is not None:
        return
    storage = storage if storage is not None else vault_file_storage
    if obj.storage_ref is not None:
        transaction = db.get_nested_transaction() or db.get_transaction()
        db.info.setdefault('stored_object_deletes', {}).setdefault(transaction, []).append((storage, obj.storage_ref))
    obj.storage_ref = obj.wrapped_key = obj.nonce = None
    obj.content_hmac = None
    obj.name = obj.mime = ""
    obj.size_bytes = 0
    obj.deleted_at = datetime.now(timezone.utc)
    db.flush()


def usage_bytes(db: Session, user_id: uuid.UUID, *, kinds: Sequence[str] | None = None) -> int:
    query = select(func.coalesce(func.sum(StoredObject.size_bytes), 0)).where(
        StoredObject.owner_user_id == user_id, StoredObject.deleted_at.is_(None),
    )
    if kinds is not None:
        query = query.where(StoredObject.kind.in_(kinds))
    return db.scalar(query)


def delete_all_for_user(db: Session, user_id: uuid.UUID, *, storage: FileStorage | None = None) -> int:
    ids = db.scalars(select(StoredObject.id).where(
        StoredObject.owner_user_id == user_id, StoredObject.deleted_at.is_(None),
    ).order_by(StoredObject.id)).all()
    for object_id in ids:
        delete(db, object_id, user_id=user_id, storage=storage)
    return len(ids)


def find_duplicate(db: Session, *, owner_user_id: uuid.UUID, data: bytes) -> StoredObject | None:
    return db.scalar(select(StoredObject).where(
        StoredObject.owner_user_id == owner_user_id, StoredObject.deleted_at.is_(None),
        StoredObject.content_hmac == envelope.content_hmac(data, owner_user_id=owner_user_id),
    ).order_by(StoredObject.created_at, StoredObject.id).limit(1))


def rewrap_all(db: Session, *, batch: int = 500) -> int:
    if batch < 1:
        raise ValueError("batch must be positive")
    version = settings.vault_master_key_version
    envelope.master_key(version)
    count = 0
    while True:
        objects = db.scalars(select(StoredObject).where(
            StoredObject.deleted_at.is_(None), StoredObject.key_version != version,
        ).order_by(StoredObject.id).limit(batch).with_for_update().execution_options(populate_existing=True)).all()
        if not objects:
            return count
        for obj in objects:
            if obj.wrapped_key is None:
                raise StoreIntegrityError("Stored object failed integrity validation")
            aad = envelope.aad_for(obj.id, obj.owner_user_id)
            key = envelope.unwrap_key(obj.wrapped_key, version=obj.key_version, aad=aad)
            obj.wrapped_key = envelope.wrap_key(key, version=version, aad=aad)
            obj.key_version = version
            count += 1
        db.flush()
