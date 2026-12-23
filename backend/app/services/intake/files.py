import hashlib
import io
import os
import re
import zipfile
from datetime import datetime, timezone
from typing import BinaryIO
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.pipelines import PipelineIntake
from app.schemas.pipelines import IntakeFile
from app.services.admin.degraded import record_degraded
from app.services.analytics.portfolio_disclosure_parsing import check_unpacked_size, sniff_workbook_format
from app.services.import_.file_storage import FileStorage, LocalFileStorage, S3FileStorage

MAX_FILE_BYTES = 60 * 1024 * 1024
_ACTIVE = {'open', 'checking', 'ready', 'needs_look'}


class IntakeError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _storage() -> FileStorage:
    bucket = os.environ.get('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET')
    return S3FileStorage(bucket) if bucket else LocalFileStorage(settings.intake_file_dir)


def _delete_object(key: str) -> None:
    try:
        _storage().delete(key)
    except Exception:
        record_degraded(feature='pipeline_intakes', kind='storage_cleanup_failed', scope_key='', detail='Upload cleanup failed')


def _last_part(name: str) -> str:
    return name.replace('\\', '/').rsplit('/', 1)[-1]


def file_label(name: str) -> str:
    label = _last_part(name).rsplit('.', 1)[0]
    label = re.sub(r'\s*\(\d+\)$', '', label)
    uuid = r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}'
    label = re.sub(rf'^(?:{uuid}|\d{{9,}})[ _-]*|[ _-]*(?:{uuid}|\d{{9,}})$', '', label, flags=re.I)
    label = re.sub(r'[_-]+', ' ', label)
    months = r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
    pattern = rf'\b(?:\d{{1,2}}\s*{months}\s*\d{{4}}|{months}\s+\d{{1,2}},?\s+\d{{4}}|{months}\s+\d{{4}}|\d{{1,2}}\s+\d{{1,2}}\s+\d{{4}})\b'
    matches = list(re.finditer(pattern, label, re.I))
    if matches:
        last = matches[-1]
        label = label[:last.start()] + label[last.end():]
    label = re.sub(r'monthly\s+portfolio|portfolio\s+as\s+on|as\s+on', '', label, flags=re.I)
    return re.sub(r'\s+', ' ', label).strip()


def _lock(db: Session, intake: PipelineIntake) -> PipelineIntake:
    return db.execute(select(PipelineIntake).where(PipelineIntake.id == intake.id)
                      .with_for_update().execution_options(populate_existing=True)).scalar_one()


def _public(entry: dict) -> IntakeFile:
    return IntakeFile.model_validate({k: v for k, v in entry.items() if k != 'key'})


def _allowed(kind: str, data: bytes) -> bool:
    if kind == 'factsheet':
        return b'%PDF-' in data[:1024]
    try:
        sniff_workbook_format(data)
        return True
    except (ValueError, zipfile.BadZipFile):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                return any(not info.is_dir() and info.filename.lower().endswith(('.xls', '.xlsx'))
                           for info in archive.infolist())
        except zipfile.BadZipFile:
            return False


def add_file(db: Session, intake: PipelineIntake, *, name: str, stream: BinaryIO,
             page_url: str | None, device_id: UUID | None) -> tuple[IntakeFile, bool]:
    digest = hashlib.sha256()
    buffer = io.BytesIO()
    size = 0
    while chunk := stream.read(min(1024 * 1024, MAX_FILE_BYTES - size + 1)):
        size += len(chunk)
        if size > MAX_FILE_BYTES:
            raise IntakeError('file_too_large')
        digest.update(chunk)
        buffer.write(chunk)
    data = buffer.getvalue()
    if not _allowed(intake.kind, data):
        raise IntakeError('file_type_not_allowed')
    if intake.kind == 'holdings':
        try:
            check_unpacked_size(data)
        except ValueError:
            raise IntakeError('file_too_large') from None
    intake = _lock(db, intake)
    if intake.status not in _ACTIVE:
        raise IntakeError('intake_closed')
    sha = digest.hexdigest()
    for entry in intake.files:
        if entry['sha256'] == sha:
            return _public(entry), True
    name = _last_part(name)
    safe = re.sub(r'[^a-zA-Z0-9.\-_]', '_', name)[:120] or 'file'
    # Unique per upload: a late delete of a removed file never hits the same file sent again.
    key = f'intake/{intake.id}/{sha}-{uuid4().hex[:8]}-{safe}'
    file = IntakeFile(name=name, sha256=sha, size=size, page_url=page_url,
                      received_at=datetime.now(timezone.utc), device_id=device_id,
                      label=file_label(name) or name, date_found=None, date_from=None,
                      result='received', reason=None, other_house=None)
    try:
        storage = _storage()
        storage.save(key, data)
    except Exception as exc:
        raise IntakeError('storage_unavailable') from exc
    try:
        intake.files = [*intake.files, {**file.model_dump(mode='json'), 'key': key}]
        if intake.status != 'checking':
            intake.status, intake.result = 'open', None
        db.commit()
    except Exception:
        db.rollback()
        _delete_object(key)
        raise
    return file, False


def read_file(intake: PipelineIntake, sha256: str) -> bytes:
    entry = next(e for e in intake.files if e['sha256'] == sha256)
    try:
        return _storage().read(entry['key'])
    except Exception as exc:
        raise IntakeError('storage_unavailable') from exc


def remove_file(db: Session, intake: PipelineIntake, sha256: str) -> None:
    intake = _lock(db, intake)
    if intake.status not in _ACTIVE:
        raise IntakeError('intake_closed')
    entry = next((e for e in intake.files if e['sha256'] == sha256), None)
    if entry is None:
        return
    intake.files = [e for e in intake.files if e['sha256'] != sha256]
    if intake.status != 'checking':
        intake.status, intake.result = 'open', None
    db.commit()
    # The entry is gone, so for the person the file is removed. A leftover object goes into the daily digest.
    _delete_object(entry['key'])
