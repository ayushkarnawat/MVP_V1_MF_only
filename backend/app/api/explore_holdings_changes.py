from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.holdings_changes import (
    ChangesResult, HoldingsMonths, Unavailable, holdings_changes, holdings_months,
)

router = APIRouter()


@router.get("/funds/{scheme_id}/months", response_model=HoldingsMonths | Unavailable)
def get_holdings_months(
    scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> HoldingsMonths | Unavailable:
    return holdings_months(db, scheme_id, now=now)


@router.get("/funds/{scheme_id}/holdings-changes", response_model=ChangesResult | Unavailable)
def get_holdings_changes(
    scheme_id: UUID, month: date | None = None, user: User = Depends(get_data_user),
    db: Session = Depends(get_db), now: datetime = Depends(get_now_ist),
) -> ChangesResult | Unavailable:
    return holdings_changes(db, scheme_id, month, now=now)
