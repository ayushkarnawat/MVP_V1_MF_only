from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.real_estate.stamp_duty import AreaKind, BuyerKind, PropertyKind, StampDutyEstimate, estimate

router = APIRouter()


@router.get("/real-estate/stamp-duty", response_model=StampDutyEstimate | None)
def stamp_duty_estimate(
    state_code: Annotated[str, Query(pattern=r"^[A-Z]{2}$")],
    property_kind: PropertyKind,
    area_kind: AreaKind,
    buyer_kind: BuyerKind,
    price: Annotated[Decimal, Query(ge=0, allow_inf_nan=False)],
    rr_value: Annotated[Decimal | None, Query(ge=0, allow_inf_nan=False)] = None,
    on: date | None = None,
    user: User = Depends(get_data_user),  # TODO(gre): get_asset_user after H-F2
    db: Session = Depends(get_db),
) -> StampDutyEstimate | None:
    return estimate(db, state_code=state_code, property_kind=property_kind, area_kind=area_kind,
                    buyer_kind=buyer_kind, price=price, rr_value=rr_value,
                    on=on if on is not None else datetime.now(ZoneInfo("Asia/Kolkata")).date())
