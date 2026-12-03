from datetime import date
from typing import Any, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.admin.reason import ReasonBody
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin_modules import ContentVersion
from app.services.admin import content

router = APIRouter(prefix="/admin/api/content", tags=["admin-content"])

class Reason(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000)

class Draft(Reason):
    kind: Literal["consent", "tutorial", "email_template", "registrar_steps"]
    key: str = Field(min_length=1, max_length=200)
    body: Any
    effective_from: date
    needs_legal_ok: bool = False

def write(db, action):
    try:
        result = action()
        db.commit()
        return result
    except (PermissionError, ValueError) as exc:
        db.rollback()
        raise HTTPException(403 if isinstance(exc, PermissionError) else 422, str(exc)) from exc

@router.get("")
def versions(actor=Depends(require_admin("today.view")), db: Session=Depends(get_db)):
    return db.scalars(select(ContentVersion).order_by(ContentVersion.kind, ContentVersion.key, ContentVersion.version.desc())).all()

@router.post("", status_code=201)
def draft(body: Draft, actor=Depends(require_admin("settings.draft")), db: Session=Depends(get_db)):
    return write(db, lambda: {"id":str(content.draft(db, actor, **body.model_dump()).id)})

@router.post("/seed")
def seed(actor=Depends(require_admin("settings.draft")), db: Session=Depends(get_db)):
    return write(db, lambda: content.seed_consents(db, actor))

@router.post("/{row_id}/approve")
def approve(row_id: UUID, body: Reason, actor=Depends(require_admin("settings.approve")), db: Session=Depends(get_db)):
    return write(db, lambda: content.approve(db, actor, row_id, reason=body.reason))

@router.post("/{row_id}/publish")
def publish(row_id: UUID, body: Reason, actor=Depends(require_admin("settings.approve")), db: Session=Depends(get_db)):
    return write(db, lambda: content.publish(db, actor, row_id, reason=body.reason))

@router.post("/{row_id}/test-send")
def test_send(row_id: UUID, actor=Depends(require_admin("settings.draft")), db: Session=Depends(get_db)):
    return write(db, lambda: content.test_send(db, actor, row_id))
