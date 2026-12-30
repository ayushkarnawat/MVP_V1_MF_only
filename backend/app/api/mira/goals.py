"""Routes for goals: list, replace, and parse from words (B5)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.dates import today_ist
from app.services.mira.goals import list_goals, read_goal, save_goals
from app.services.mira.schemas import Goal, GoalDraft, Strict
from app.services.mira.status import load_status

router = APIRouter(route_class=MiraRoute)


class GoalReadIn(Strict):
    text: str
    draft: GoalDraft | None = None


@router.get('/goals', response_model=list[Goal])
def get_goals(member_id: str | None = None, db: Session = Depends(get_db),
              user: User = Depends(consented_user)):
    result = list_goals(db, user, member_id=member_id)
    db.commit()
    return result


@router.put('/goals', response_model=list[Goal])
def put_goals(body: list[Goal], db: Session = Depends(get_db),
              user: User = Depends(consented_user)):
    result = save_goals(db, user, body)
    db.commit()
    return result


@router.post('/goals/read', response_model=GoalDraft)
def post_read_goal(body: GoalReadIn, db: Session = Depends(get_db),
                   user: User = Depends(consented_user)):
    language = load_status(db, user).language
    return read_goal(body.text, today_ist(), draft=body.draft, language=language)
