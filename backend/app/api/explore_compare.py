from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import compare

router = APIRouter()


@router.get("/compare", response_model=compare.CompareResult)
def funds(ids: str | None = None, scope: str = "family", user: User = Depends(get_data_user),
          db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    try:
        return compare.compare(db, user.id, compare.parse_ids(ids), scope, now=now)
    except compare.TooManyFunds:
        raise HTTPException(422, detail={"code": "too_many", "max": 3,
                                       "message": "Compare takes up to 3 funds."}) from None
