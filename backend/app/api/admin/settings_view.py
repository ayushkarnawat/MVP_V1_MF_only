from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.admin.csv import csv_response
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import settings_catalog
from app.services.admin.settings_admin import SettingsError

router = APIRouter(prefix="/admin/api/settings", tags=["admin-settings"])


@router.get("", response_model=list[settings_catalog.SettingRow])
def page(actor: AdminUser = Depends(require_admin("settings.draft")), db: Session = Depends(get_db)):
    return settings_catalog.rows(db, datetime.now(ZoneInfo("Asia/Kolkata")).date())


@router.get("/export.csv")
def export(actor: AdminUser = Depends(require_admin("settings.draft")), db: Session = Depends(get_db)):
    return csv_response([r.model_dump(mode="json") for r in page(actor, db)],
        [("key", "Setting"), ("value", "Value"), ("from_", "From"), ("by", "By"), ("reason", "Reason")], "settings.csv")


@router.get("/{key}/history", response_model=list[settings_catalog.HistoryRow])
def history(key: str, actor: AdminUser = Depends(require_admin("settings.draft")), db: Session = Depends(get_db)):
    try:
        return settings_catalog.history(db, key, today=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    except SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
