from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import mfc_admin
from app.services.settings import flag_enabled

router = APIRouter(prefix="/admin/api/mf-central", tags=["admin-mf-central"])


@router.get("", response_model=mfc_admin.MfcPage)
def page(actor: AdminUser = Depends(require_admin("settings.draft")), db: Session = Depends(get_db)):
    if not flag_enabled(db, "mfcentral"):
        raise HTTPException(404, "not_available")
    return mfc_admin.page(db, datetime.now(timezone.utc))
