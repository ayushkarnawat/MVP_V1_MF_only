from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BeforeValidator
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.sector_history import SectorHistory, Unavailable, sector_history

router = APIRouter()


def _query_months(value: object) -> object:
    # Query values arrive as strings; integer Literals do not coerce them.
    if isinstance(value, str) and value in ("12", "24", "36"):
        return int(value)
    return value


@router.get("/funds/{scheme_id}/sectors", response_model=SectorHistory | Unavailable)
def get_sector_history(
    scheme_id: UUID, months: Annotated[Literal[12, 24, 36], BeforeValidator(_query_months)] = 12,
    user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> SectorHistory | Unavailable:
    return sector_history(db, scheme_id, months, now=now)
