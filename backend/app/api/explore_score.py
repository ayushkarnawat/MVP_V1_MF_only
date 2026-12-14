from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.methodology import MethodologySection, methodology_sections
from app.services.explore.score_card import ScoreCard, Unavailable, score_card
from app.services.explore.score_config import METHODOLOGY_VERSION
from app.services.settings import get_setting

router = APIRouter()


class MethodologyResult(BaseModel):
    status: Literal["ready"] = "ready"
    methodology_version: str = METHODOLOGY_VERSION
    sections: list[MethodologySection]


class MethodologyUnavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["methodology_missing"] = "methodology_missing"


@router.get("/funds/{scheme_id}/score", response_model=ScoreCard | Unavailable)
def get_score(
    scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> ScoreCard | Unavailable:
    return score_card(db, scheme_id, now=now)


@router.get("/score/methodology", response_model=MethodologyResult | MethodologyUnavailable | Unavailable)
def get_methodology(
    user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist),
) -> MethodologyResult | MethodologyUnavailable | Unavailable:
    # Owner decision 8 Dec: the methodology is shown only while the score card's switch is on,
    # so the text is not even read while it is off.
    if not get_setting(db, "explore.score_visible", False, on=now.date()):
        return Unavailable()
    sections = methodology_sections()
    return MethodologyResult(sections=sections) if sections else MethodologyUnavailable()
