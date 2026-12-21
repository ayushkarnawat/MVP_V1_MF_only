from datetime import datetime, timezone
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.admin.deps import require_admin
from app.api.admin.content import Reason, write
from app.db.session import get_db
from app.models.notifications import EmailSuppression
from app.services.admin import email_admin, banners

router = APIRouter(prefix="/admin/api/email", tags=["admin-email"])

class Banner(Reason):
    text: str = Field(min_length=1, max_length=300)
    tone: Literal["info", "warn"]
    starts_at: datetime
    ends_at: datetime | None = None

@router.get("/tiles")
def tiles(actor=Depends(require_admin("today.view")), db: Session=Depends(get_db)):
    return email_admin.tiles(db, datetime.now(timezone.utc))

@router.get("/log")
def log(cursor: datetime | None=None, actor=Depends(require_admin("today.view")),
        db: Session=Depends(get_db), status: Literal["sent"] | None=None):
    return email_admin.log(db, cursor=cursor, status=status)

@router.get("/suppressions")
def suppressions(actor=Depends(require_admin("today.view")), db: Session=Depends(get_db)):
    return [{"to_masked":r.address_masked, "reason":r.reason, "at":r.first_seen_at} for r in
        db.scalars(select(EmailSuppression).order_by(EmailSuppression.first_seen_at.desc()).limit(100))]

@router.post("/banner", status_code=201)
def banner(body: Banner, actor=Depends(require_admin("settings.approve")), db: Session=Depends(get_db)):
    return write(db, lambda: {"id":str(banners.set_banner(db, actor, **body.model_dump()).id)})

@router.post("/banner/{row_id}/end")
def end(row_id: UUID, body: Reason, actor=Depends(require_admin("settings.approve")), db: Session=Depends(get_db)):
    return write(db, lambda: banners.end_banner(db, actor, row_id, reason=body.reason))
