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
from app.services.explore.rolling_stats import RollingStats, Unavailable, rolling_stats

router = APIRouter()


def _query_months(value: object) -> object:
    # Query values arrive as strings; integer Literals do not coerce them.
    if isinstance(value, str) and value in ("12", "36", "60", "84", "120"):
        return int(value)
    return value


@router.get("/funds/{scheme_id}/rolling-stats", response_model=RollingStats | Unavailable)
def get_rolling_stats(
    scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
    window: Annotated[Literal[12, 36, 60, 84, 120], BeforeValidator(_query_months)] = 36,
) -> RollingStats | Unavailable:
    return rolling_stats(db, scheme_id, window, now=now)
