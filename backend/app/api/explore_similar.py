from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import lists, similar

router = APIRouter()


@router.get("/funds/{scheme_id}/similar", response_model=similar.SimilarFundsResult)
def similar_funds(scheme_id: UUID, scope: str = "family", user: User = Depends(get_data_user),
                  db: Session = Depends(get_db), now: datetime = Depends(lists.utc_now)):
    return similar.similar_funds(db, user.id, scheme_id, now=now, scope=scope)
