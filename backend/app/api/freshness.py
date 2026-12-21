from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.freshness import _ist_date, family_freshness
from app.services.freshness_schemas import FreshnessResponse, FreshnessRowOut
from app.services.settings import flag_enabled, get_setting

router = APIRouter(tags=["freshness"])


@router.get("/freshness", response_model=FreshnessResponse)
def get_freshness(user: User = Depends(get_data_user), db: Session = Depends(get_db),
                  now: datetime = Depends(get_now_ist)):
    today = _ist_date(now)
    return FreshnessResponse(as_of=today,
        amber_days=get_setting(db, "freshness.amber_days", 30, on=today),
        red_days=get_setting(db, "freshness.red_days", 35, on=today),
        mfc_live=flag_enabled(db, "mfcentral", account_id=user.id),
        rows=[FreshnessRowOut.from_row(r) for r in family_freshness(db, user.id, now)])
