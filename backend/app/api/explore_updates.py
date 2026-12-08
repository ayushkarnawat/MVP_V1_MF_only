from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.fund_updates import FilterKind, FundUpdates, Unavailable, fund_updates

router = APIRouter()


@router.get("/funds/{scheme_id}/updates", response_model=FundUpdates | Unavailable)
def get_updates(
    scheme_id: UUID, kind: FilterKind | None = None,
    user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> FundUpdates | Unavailable:
    return fund_updates(db, scheme_id, kind, now=now)
