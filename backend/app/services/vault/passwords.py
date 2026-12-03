import base64
import uuid
from datetime import datetime, timezone

from pydantic import BaseModel
from sqlalchemy import select

from app.models.vault import StatementPassword
from app.services.stored_objects import envelope, store
from app.services.vault.documents import _member
from app.services.vault.registrars import REGISTRAR_PAGES


class RememberedOut(BaseModel):
    id: uuid.UUID
    member_id: uuid.UUID
    registrar: str
    sender_domain: str
    created_at: datetime
    last_used_at: datetime | None = None

    model_config = {"from_attributes": True}


def _aad(row):
    return f"statement-password:{row.user_id}:{row.member_id}:{row.registrar}".encode()


def remember(db, *, user_id, member_id, registrar, sender_domain, password):
    _member(db, user_id, member_id)
    if member_id is None or registrar not in REGISTRAR_PAGES or not password or len(password) > 1024:
        raise ValueError("invalid password scope")
    row = db.scalar(select(StatementPassword).where(StatementPassword.user_id == user_id,
        StatementPassword.member_id == member_id, StatementPassword.registrar == registrar).with_for_update())
    if row is None:
        row = StatementPassword(user_id=user_id, member_id=member_id, registrar=registrar, sender_domain=sender_domain)
        db.add(row)
    row.sender_domain = sender_domain
    row.password_enc = base64.b64encode(envelope.encrypt_small(password.encode(), aad=_aad(row))).decode()
    db.flush()


def try_remembered(db, *, member_id, registrar):
    row = db.scalar(select(StatementPassword).where(StatementPassword.member_id == member_id,
        StatementPassword.registrar == registrar))
    if row is None:
        return None
    value = envelope.decrypt_small(base64.b64decode(row.password_enc), aad=_aad(row)).decode()
    row.last_used_at = datetime.now(timezone.utc)
    db.flush()
    return value


def forget(db, *, user_id, password_id):
    row = db.scalar(select(StatementPassword).where(StatementPassword.id == password_id, StatementPassword.user_id == user_id))
    if row is None:
        raise store.ObjectNotFound("Password not found")
    row.password_enc = ""
    db.delete(row)
    db.flush()


def list_remembered(db, *, user_id):
    return [RememberedOut.model_validate(row) for row in db.scalars(select(StatementPassword).where(
        StatementPassword.user_id == user_id).order_by(StatementPassword.created_at, StatementPassword.id))]
