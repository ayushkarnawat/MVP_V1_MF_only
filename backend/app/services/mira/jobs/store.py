"""All uploaded bytes, drafts and undo rows remain encrypted in the existing job tables."""
import json
from contextlib import contextmanager
from threading import Lock
from uuid import UUID

from sqlalchemy import select, text

from app.models.mira import MiraJob
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.import_.preview_store import deserialize, serialize
from app.services.mira.errors import MiraError


def seal(value: dict) -> str:
    return encrypt_bytes(json.dumps(serialize(value), ensure_ascii=False, separators=(',', ':')).encode())


def unseal(value: str) -> dict:
    result = json.loads(value) if value.startswith('{') else deserialize(json.loads(decrypt_bytes(value)))
    if 'summary' in result and 'payload' in result:
        return unseal(result['payload'])
    result.pop('lock', None)
    return result


def seal_preview(value: dict) -> str:
    preview = {key: item for key, item in value.get('preview', {}).items() if key != 'draft'}
    summary = {'preview': preview, 'members': value.get('members', []), 'toast': value.get('toast')}
    return json.dumps({'summary': seal(summary), 'payload': seal(value)}, separators=(',', ':'))


def summary(value: str) -> dict:
    envelope = json.loads(value) if value.startswith('{') else deserialize(json.loads(decrypt_bytes(value)))
    envelope.pop('lock', None)
    return unseal(envelope['summary']) if 'summary' in envelope else envelope


_running: set[int] = set()
_running_guard = Lock()


@contextmanager
def job_lock(db, job_id):
    """Session lock on a dedicated connection, held across all recipe transactions."""
    key = int.from_bytes(UUID(str(job_id)).bytes[:8], 'big', signed=True)
    bind = db.get_bind()
    if bind.dialect.name == 'sqlite':
        with _running_guard:
            acquired = key not in _running
            if acquired:
                _running.add(key)
        try:
            yield key if acquired else None
        finally:
            if acquired:
                with _running_guard:
                    _running.discard(key)
        return
    # Autocommit: a connection idle in a transaction may be closed by the server, and the lock would go with it.
    with bind.engine.connect().execution_options(isolation_level='AUTOCOMMIT') as connection:
        acquired = connection.scalar(text('SELECT pg_try_advisory_lock(:key)'), {'key': key})
        try:
            yield connection if acquired else None
        finally:
            if acquired and not connection.invalidated:
                try:
                    connection.execute(text('SELECT pg_advisory_unlock(:key)'), {'key': key})
                except BaseException:
                    connection.invalidate()
                    raise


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
