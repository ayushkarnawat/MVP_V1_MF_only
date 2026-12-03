from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin.today import TodayPage, today


router = APIRouter(prefix="/admin/api", tags=["admin-today"])


@router.get("/today", response_model=TodayPage)
def get_today(actor: AdminUser = Depends(require_admin("today.view")), db: Session = Depends(get_db)) -> TodayPage:
    return today(db, datetime.now(timezone.utc))
