from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.scheme_details import SchemeDetails, scheme_details

router = APIRouter()


@router.get('/funds/{scheme_id}/scheme-details', response_model=SchemeDetails)
def get_scheme_details(
    scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> SchemeDetails:
    return scheme_details(db, scheme_id, on=now.date())
