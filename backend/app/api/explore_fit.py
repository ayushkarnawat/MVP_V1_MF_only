"""Explore portfolio fit, independently mounted under the Explore router."""
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.fit import FitResult, Unavailable, portfolio_fit

router = APIRouter()


@router.get("/funds/{scheme_id}/portfolio-fit", response_model=FitResult | Unavailable)
def get_portfolio_fit(
    scheme_id: UUID,
    scope: str = "family",
    user: User = Depends(get_data_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> FitResult | Unavailable:
    return portfolio_fit(db, user.id, scheme_id, scope, now=now)
