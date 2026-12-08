from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.growth import GrowthPeriod, GrowthReady, PerfUnavailable, growth
from app.services.explore.returns_table import ReturnsTable, returns_table

router = APIRouter()

@router.get("/funds/{scheme_id}/growth", response_model=GrowthReady | PerfUnavailable)
def get_fund_growth(scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
                    now: datetime = Depends(get_now_ist), period: GrowthPeriod = "1Y") -> GrowthReady | PerfUnavailable:
    return growth(db, scheme_id, period, now=now)

@router.get("/funds/{scheme_id}/returns", response_model=ReturnsTable | PerfUnavailable)
def get_fund_returns(scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
                     now: datetime = Depends(get_now_ist)) -> ReturnsTable | PerfUnavailable:
    return returns_table(db, scheme_id, now=now)
