from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import lists, screener

router = APIRouter()


class ScreenParams:
    def __init__(self, category: str | None = None, amc: str | None = None,
                 plan: str = "direct", cost_max: Decimal | None = None,
                 size_min: Decimal | None = None, ret3y_min: Decimal | None = None,
                 risk: str | None = None, history_min: int | None = None,
                 sort: str = "ret_3y", dir: str = "desc", page: int = 1,
                 size: int = 25, scope: str = "family"):
        self.filters = screener.ScreenFilters(category, amc, plan, cost_max, size_min,
                                              ret3y_min, risk, history_min, sort, dir, page, size, scope)


@router.get("/funds", response_model=screener.ScreenResult)
def funds(params: ScreenParams = Depends(), user: User = Depends(get_data_user),
          db: Session = Depends(get_db), now: datetime = Depends(lists.utc_now)):
    return screener.screen(db, user.id, params.filters, now=now)
