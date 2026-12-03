from __future__ import annotations

from datetime import datetime
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.analytics import fund_xray as service
from app.services.analytics.fund_xray_schemas import FundXrayResponse
from app.services.auth.session import get_data_user
from app.services.home.context import resolve_scope


router = APIRouter(tags=["portfolio"])


async def _xray(db: Session, user: User, member_id: uuid.UUID | None, now: datetime) -> FundXrayResponse:
    ctx = resolve_scope(db, user, member_id)
    return await service.build_fund_xray(db, member_ids=ctx.member_ids, member_name=ctx.member_name, now=now)


@router.get("/household/aggregate/fund-xray", response_model=FundXrayResponse)
async def aggregate_fund_xray(
    user: User = Depends(get_data_user), db: Session = Depends(get_db), now: datetime = Depends(get_now_ist),
):
    return await _xray(db, user, None, now)


@router.get("/household-members/{member_id}/fund-xray", response_model=FundXrayResponse)
async def member_fund_xray(
    member_id: uuid.UUID, user: User = Depends(get_data_user),
    db: Session = Depends(get_db), now: datetime = Depends(get_now_ist),
):
    return await _xray(db, user, member_id, now)
