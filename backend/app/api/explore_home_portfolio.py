from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.home_portfolio import HomePortfolio, home_portfolio

router = APIRouter()


@router.get('/home/portfolio', response_model=HomePortfolio)
def get_home_portfolio(
    scope: str = 'family', user: User = Depends(get_data_user),
    db: Session = Depends(get_db), now: datetime = Depends(get_now_ist),
) -> HomePortfolio:
    return home_portfolio(db, user.id, scope, now=now)
