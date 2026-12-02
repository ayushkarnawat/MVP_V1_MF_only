from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.admin.csv import csv_response
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import settings_catalog

router = APIRouter(prefix="/admin/api/flags", tags=["admin-flags"])


@router.get("", response_model=list[settings_catalog.FlagRow])
def page(actor: AdminUser = Depends(require_admin("flags.edit_staging")), db: Session = Depends(get_db)):
    return settings_catalog.flags(db, actor)


@router.get("/export.csv")
def export(actor: AdminUser = Depends(require_admin("flags.edit_staging")), db: Session = Depends(get_db)):
    rows = [{"key": r.key, "label": r.label, "note": r.note, **{e: c.on for e, c in r.cells.items()},
             "last_change": r.last_change} for r in page(actor, db)]
    return csv_response(rows, [(k, k.replace("_", " ").capitalize()) for k in
        ("key", "label", "note", "local", "staging", "production", "last_change")], "flags.csv")
