from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.calc_series import CalcSeriesResult, calc_series

router = APIRouter()


@router.get("/funds/{scheme_id}/calc-series", response_model=CalcSeriesResult)
def get_calc_series(
    scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> CalcSeriesResult:
    return calc_series(db, user.id, scheme_id, now=now)
