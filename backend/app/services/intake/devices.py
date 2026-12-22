import hashlib
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.pipelines import CollectorDevice, PipelineIntake
from app.schemas.pipelines import CollectorDevice as CollectorDeviceShape
from app.services.admin.audit import audit


_INDIA = timezone(timedelta(hours=5, minutes=30))


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def create_device(db: Session, admin: AdminUser, name: str) -> tuple[CollectorDevice, str]:
    key = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    device = CollectorDevice(admin_id=admin.id, name=name,
                             token_hash=hashlib.sha256(key.encode()).hexdigest(),
                             created_at=now, expires_at=now + timedelta(days=90))
    try:
        db.add(device)
        db.flush()
        audit(db, admin, "pipelines.collector_connected", str(device.id),
              after={"name": name}, reason="Collector connected")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return device, key


def list_devices(db: Session) -> list[CollectorDeviceShape]:
    devices = db.scalars(select(CollectorDevice).order_by(CollectorDevice.created_at.desc())
                         .execution_options(populate_existing=True)).all()
    now = datetime.now(_INDIA).astimezone(_INDIA)
    counts: Counter[str] = Counter()
    ids = {str(device.id) for device in devices}
    for files in db.scalars(select(PipelineIntake.files)):
        for file in files:
            device_id = file["device_id"]
            if device_id in ids:
                received = datetime.fromisoformat(file["received_at"]).astimezone(_INDIA)
                if (received.year, received.month) == (now.year, now.month):
                    counts[device_id] += 1
    return [CollectorDeviceShape(
        id=device.id, name=device.name, connected_at=_utc(device.created_at),
        last_used_at=_utc(device.last_used_at) if device.last_used_at is not None else None,
        files_this_month=counts[str(device.id)], expires_at=_utc(device.expires_at),
        revoked_at=_utc(device.revoked_at) if device.revoked_at is not None else None,
    ) for device in devices]


def revoke(db: Session, admin: AdminUser, device_id: UUID) -> None:
    try:
        device = db.scalar(select(CollectorDevice).where(CollectorDevice.id == device_id)
                           .with_for_update().execution_options(populate_existing=True))
        if device is None:
            raise LookupError("Collector device not found")
        if device.revoked_at is not None:
            return
        device.revoked_at = datetime.now(timezone.utc)
        audit(db, admin, "pipelines.collector_revoked", str(device.id),
              after={"name": device.name}, reason="Collector revoked")
        db.commit()
    except Exception:
        db.rollback()
        raise
