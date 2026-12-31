"""Routes for 1,000 lives: setup, batch simulation, and single life (B6)."""
from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.dates import today_ist
from app.services.mira.goals import list_goals
from app.services.mira.lives import (
    _resolve_member_ids,
    monthly_returns,
    one_life,
    run_lives,
    seed_for,
    setup_lives,
    validate_lives_input,
)
from app.services.mira.schemas import LivesIn, LivesOut, LivesSetup, OneLife
from app.services.mira.status import load_status

router = APIRouter(route_class=MiraRoute)


class OneLifeIn(LivesIn):
    life: int = Field(ge=0, le=999)


@router.get('/lives/setup', response_model=LivesSetup)
def get_lives_setup(member_id: str | None = None, db: Session = Depends(get_db),
                    user: User = Depends(consented_user)):
    return setup_lives(db, user, member_id=member_id, today=today_ist())


@router.post('/lives', response_model=LivesOut)
def post_lives(body: LivesIn, db: Session = Depends(get_db),
               user: User = Depends(consented_user)):
    today = today_ist()
    language = load_status(db, user).language
    validate_lives_input(body, language)
    member_ids = _resolve_member_ids(db, user, body.member_id, language)
    months = monthly_returns(db, member_ids, today)
    goals = list_goals(db, user)
    seed = seed_for(user.id, body.mode, body.goal_ids)
    return run_lives(body, months, seed, goals=goals, today=today, language=language)


@router.post('/lives/one', response_model=OneLife)
def post_one_life(body: OneLifeIn, db: Session = Depends(get_db),
                  user: User = Depends(consented_user)):
    today = today_ist()
    language = load_status(db, user).language
    validate_lives_input(body, language)
    member_ids = _resolve_member_ids(db, user, body.member_id, language)
    months = monthly_returns(db, member_ids, today)
    goals = list_goals(db, user)
    seed = seed_for(user.id, body.mode, body.goal_ids)
    return one_life(body, months, seed, body.life, goals=goals, today=today, language=language)
