from collections.abc import Callable
from datetime import datetime, timezone
from ipaddress import ip_address, ip_network

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import session
from app.services.admin.roles import has_permission
from app.services.auth.device_info import get_client_ip


ANY_ADMIN = "any"


def check_admin_ip(request: Request) -> None:
    if settings.admin_ip_allowlist:
        try:
            address = ip_address(get_client_ip(request))
            allowed = any(address in ip_network(network.strip()) for network in settings.admin_ip_allowlist.split(","))
        except (ValueError, TypeError):
            allowed = False
        if not allowed:
            raise HTTPException(status_code=403, detail="ip_not_allowed")


def require_admin(permission: str, *, touch: bool = True) -> Callable[..., AdminUser]:
    def dependency(request: Request, db: Session = Depends(get_db)) -> AdminUser:
        token = request.cookies.get(session.ADMIN_COOKIE)
        if not token:
            raise HTTPException(status_code=401, detail="unauthorized")
        now = datetime.now(timezone.utc)
        row = session.resolve(db, token, now=now, touch=False)
        if row is None or row.stage != "active":
            raise HTTPException(status_code=401, detail="unauthorized")
        check_admin_ip(request)
        admin = db.get(AdminUser, row.admin_id, populate_existing=True)
        if admin is None or admin.status != "active":
            raise HTTPException(status_code=401, detail="unauthorized")
        if permission != ANY_ADMIN and not has_permission(admin.role, permission):
            raise HTTPException(status_code=403, detail="permission_denied")
        if touch:
            row = session.resolve(db, token, now=now, touch=True)
            if row is None:
                raise HTTPException(status_code=401, detail="unauthorized")
            db.commit()
        request.state.admin_session = row
        return admin

    return dependency
