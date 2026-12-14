from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.api.admin.reason import ReasonBody
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import scorer_v2_admin as service
from app.services.admin.settings_admin import SettingsError

router = APIRouter(prefix="/admin/api/scorer-v2", tags=["admin-scorer-v2"])


class ReviewBody(ReasonBody):
    as_of: date
    scheme_ids: list[UUID] | None = None
    reason: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class ReviewResult(BaseModel):
    changed: int


@router.get("/held", response_model=service.HeldScores)
def held(on: date | None = None, actor: AdminUser = Depends(require_admin("scorer.review")),
         db: Session = Depends(get_db)):
    return service.held_scores(db, on if on is not None else datetime.now(timezone.utc).date())


@router.post("/publish", response_model=ReviewResult)
def publish(body: ReviewBody, actor: AdminUser = Depends(require_admin("scorer.review")),
            db: Session = Depends(get_db)):
    try:
        return ReviewResult(changed=service.publish_held(db, body.as_of, body.scheme_ids, actor, reason=body.reason))
    except SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None


@router.post("/keep", response_model=ReviewResult)
def keep(body: ReviewBody, actor: AdminUser = Depends(require_admin("scorer.review")),
         db: Session = Depends(get_db)):
    try:
        return ReviewResult(changed=service.keep_held(db, body.as_of, body.scheme_ids, actor, reason=body.reason))
    except SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
