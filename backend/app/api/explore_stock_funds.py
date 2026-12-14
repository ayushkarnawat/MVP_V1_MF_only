from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import lists, stock_funds

router = APIRouter()


@router.get("/stocks/{isin}/funds", response_model=stock_funds.StockFundsResult)
def funds_holding(isin: str, plan: lists.Plan = "direct", scope: str = "family",
                  page: int = Query(1, ge=1, le=10000), size: int = Query(25, ge=25, le=50),
                  user: User = Depends(get_data_user), db: Session = Depends(get_db),
                  now: datetime = Depends(lists.utc_now)):
    return stock_funds.funds_holding(db, user.id, isin, plan, now=now, scope=scope, page=page, size=size)
