from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin.page_speed import PageSpeedOut, read_week, today_ist

router = APIRouter(prefix="/admin/api/page-speed", tags=["admin-page-speed"])


@router.get("", response_model=PageSpeedOut)
def get_page_speed(week: Literal["this", "last", "4"] = "this",
                   actor: AdminUser = Depends(require_admin("system.view")), db: Session = Depends(get_db)):
    return read_week(db, week, today_ist())
