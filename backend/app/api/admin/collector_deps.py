import hashlib
import re
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.api.admin.deps import check_admin_ip
from app.db.session import get_db
from app.models.admin import AdminUser
from app.models.pipelines import CollectorDevice
from app.services.admin.roles import has_permission


def require_collector(request: Request, db: Session = Depends(get_db)) -> tuple[AdminUser, CollectorDevice]:
    headers = request.headers.getlist("authorization")
    match = re.fullmatch(r"Collector ([A-Za-z0-9_-]+)", headers[0]) if len(headers) == 1 else None
    if match is None:
        raise HTTPException(status_code=401, detail="collector_key_invalid")
    now = datetime.now(timezone.utc)
    device = db.scalar(select(CollectorDevice).where(
        CollectorDevice.token_hash == hashlib.sha256(match[1].encode()).hexdigest(),
        CollectorDevice.revoked_at.is_(None), CollectorDevice.expires_at > now,
    ).execution_options(populate_existing=True))
    if device is None:
        raise HTTPException(status_code=401, detail="collector_key_invalid")
    admin = db.get(AdminUser, device.admin_id, populate_existing=True)
    if admin is None or admin.status != "active" or not has_permission(admin.role, "pipelines.run"):
        raise HTTPException(status_code=401, detail="collector_key_invalid")
    check_admin_ip(request)
    changed = db.execute(update(CollectorDevice).where(
        CollectorDevice.id == device.id,
        or_(CollectorDevice.last_used_at.is_(None), CollectorDevice.last_used_at <= now - timedelta(minutes=1)),
    ).values(last_used_at=now).execution_options(synchronize_session=False))
    if changed.rowcount:
        db.commit()
        db.refresh(device)
        if device.revoked_at is not None:  # revoked while this request waited for the row
            raise HTTPException(status_code=401, detail="collector_key_invalid")
    return admin, device
