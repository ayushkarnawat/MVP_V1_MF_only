from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin.system import SystemSnapshot, snapshot

router = APIRouter(prefix="/admin/api/system", tags=["admin-system"])


@router.get("", response_model=SystemSnapshot)
def get_system(actor: AdminUser = Depends(require_admin("system.view")), db: Session = Depends(get_db)):
    return snapshot(db, datetime.now(timezone.utc))
