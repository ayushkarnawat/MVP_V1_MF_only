"""All uploaded bytes, drafts and undo rows remain encrypted in the existing job tables."""
import json
from uuid import UUID

from sqlalchemy import select

from app.models.mira import MiraJob
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.import_.preview_store import deserialize, serialize
from app.services.mira.errors import MiraError


def seal(value: dict) -> str:
    return encrypt_bytes(json.dumps(serialize(value), ensure_ascii=False, separators=(',', ':')).encode())


def unseal(value: str) -> dict:
    result = deserialize(json.loads(decrypt_bytes(value)))
    result.pop('lock', None)
    return result


def owned(db, user, job_id, *, lock=False) -> MiraJob:
    try:
        key = UUID(str(job_id))
    except (ValueError, TypeError):
        raise MiraError('not_found') from None
    query = select(MiraJob).where(MiraJob.id == key, MiraJob.user_id == user.id)
    if lock:
        query = query.with_for_update()
    row = db.scalar(query.execution_options(populate_existing=True))
    if row is None:
        raise MiraError('not_found')
    return row
