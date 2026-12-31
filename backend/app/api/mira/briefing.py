from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import enabled_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.briefing import current
from app.services.mira.schemas import Briefing
from app.services.mira.second_you import second_you_sheet  # Register the wide sheet when these routes are discovered.

router = APIRouter(route_class=MiraRoute)


@router.get('/briefing', response_model=Briefing, responses={204: {'description': 'Nothing to show'}})
def briefing(db: Session = Depends(get_db), user: User = Depends(enabled_user)):
    value = current(db, user, datetime.now(timezone.utc))
    db.commit()
    return value if value is not None else Response(status_code=204)
