from fastapi import APIRouter, Depends
from pydantic import Field as PField
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.pitch.checks import create_pitch, update_pitch
from app.services.mira.schemas import Strict, WideSheet

router = APIRouter(route_class=MiraRoute)


class PitchIn(Strict):
    text: str = PField(min_length=1, max_length=5000)
    source: str = 'paste'
    sliders: dict[str, str] | None = None


class PitchPatchIn(Strict):
    text: str | None = PField(default=None, min_length=1, max_length=5000)
    source: str | None = None
    sliders: dict[str, str] | None = None


@router.post('/pitches', response_model=WideSheet)
def post_pitch(
    body: PitchIn,
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
):
    sheet = create_pitch(db, user, text=body.text, source=body.source, sliders=body.sliders)
    db.commit()
    return sheet


@router.patch('/pitches/{pitch_id}', response_model=WideSheet)
def patch_pitch(
    pitch_id: str,
    body: PitchPatchIn,
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
):
    sheet = update_pitch(db, user, pitch_id, text=body.text, source=body.source, sliders=body.sliders)
    db.commit()
    return sheet
