import base64
import uuid

from sqlalchemy import select

from app.config import settings
from app.models.folio import Folio
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember
from app.models.vault import StatementInbox, StatementInboxItem, StatementPassword, StatementRequest, VaultDocument
from app.services.stored_objects import envelope, store


def delete_for_user(db, user_id):
    documents = list(db.scalars(select(VaultDocument).where(VaultDocument.user_id == user_id)))
    items = list(db.scalars(select(StatementInboxItem).where(StatementInboxItem.user_id == user_id)))
    object_ids = {d.stored_object_id for d in documents} | {i.held_object_id for i in items if i.held_object_id}
    for object_id in object_ids:
        store.delete(db, object_id, user_id=user_id)
    # Break the two optional cross-references before deleting either side.
    for doc in documents:
        doc.inbox_item_id = None
    for item in items:
        item.document_id, item.held_object_id, item.name_enc = None, None, None
    db.flush()
    for model in (StatementRequest, StatementPassword, VaultDocument, StatementInboxItem, StatementInbox):
        db.query(model).filter(model.user_id == user_id).delete(synchronize_session="fetch")
    db.flush()


def export_for_user(db, user_id):
    from app.services.admin.user_data import USER_DATA, _FIELDS, _safe
    models = {VaultDocument, StatementRequest, StatementInbox, StatementInboxItem, StatementPassword}
    result = []
    for entry in USER_DATA:
        if entry.model in models:
            for row in db.scalars(select(entry.model).where(entry.model.user_id == user_id).order_by(entry.model.id)):
                result.append({"table": entry.model.__tablename__, "data": _safe({key: getattr(row, key)
                    for key in _FIELDS[entry.model.__tablename__].split()})})
    return result


def on_member_removed(db, *, member_id):
    member = db.get(HouseholdMember, member_id)
    if member is None:
        return
    # A saved PDF cannot have one person's contents removed. Shred shared reports too.
    for doc in db.scalars(select(VaultDocument).where(VaultDocument.user_id == member.user_id)):
        if doc.member_id == member_id or str(member_id) in doc.member_ids:
            store.delete(db, doc.stored_object_id, user_id=member.user_id)
            doc.deleted_at = db.get(StoredObject, doc.stored_object_id).deleted_at
            doc.member_id, doc.member_ids, doc.folio_id = None, [], None
            doc.report_params = None
    db.flush()


def on_member_merged(db, *, from_member_id, into_member_id):
    source, target = db.get(HouseholdMember, from_member_id), db.get(HouseholdMember, into_member_id)
    if source is None or target is None or source.user_id != target.user_id or source.id == target.id:
        raise ValueError("Members must be distinct and in the same family")
    user_id = source.user_id
    target_folios = {(f.scheme_id, f.folio_key): f.id for f in db.scalars(select(Folio).where(Folio.household_member_id == target.id))}
    remap = {f.id: target_folios.get((f.scheme_id, f.folio_key), f.id)
        for f in db.scalars(select(Folio).where(Folio.household_member_id == source.id))}
    for doc in db.scalars(select(VaultDocument).where(VaultDocument.user_id == user_id)):
        if doc.member_id == source.id:
            doc.member_id = target.id
        doc.member_ids = list(dict.fromkeys(str(target.id) if i == str(source.id) else i for i in doc.member_ids))
        doc.folio_id = remap.get(doc.folio_id, doc.folio_id)
    for row in db.scalars(select(StatementRequest).where(StatementRequest.user_id == user_id)):
        if row.member_id == source.id:
            row.member_id = target.id
        row.folio_ids = list(dict.fromkeys(str(remap.get(uuid.UUID(i), uuid.UUID(i))) for i in row.folio_ids))
    db.query(StoredObject).filter(StoredObject.owner_user_id == user_id, StoredObject.member_id == source.id).update(
        {StoredObject.member_id: target.id}, synchronize_session="fetch")
    for row in db.scalars(select(StatementPassword).where(StatementPassword.user_id == user_id,
        StatementPassword.member_id.in_([source.id, target.id]))).all():
        row.password_enc = ""
        db.delete(row)
    db.flush()


def rewrap_secrets(db):
    count = 0
    version = settings.vault_master_key_version
    for model, field in ((StatementPassword, "password_enc"), (StatementInbox, "gmail_code_enc"), (StatementInboxItem, "name_enc")):
        for row in db.scalars(select(model).where(getattr(model, field).is_not(None)).with_for_update()):
            encoded = getattr(row, field)
            if not encoded:
                continue
            token = base64.b64decode(encoded)
            old = int.from_bytes(token[:4], "big")
            if old == version:
                continue
            if model is StatementPassword:
                aad = f"statement-password:{row.user_id}:{row.member_id}:{row.registrar}"
            elif model is StatementInbox:
                aad = f"vault-gmail:{row.user_id}:{row.id}"
            else:
                aad = f"vault-name:{row.user_id}:{row.id}"
            setattr(row, field, base64.b64encode(envelope.rewrap_small(token, old, version, aad=aad.encode())).decode())
            count += 1
    db.flush()
    return count
