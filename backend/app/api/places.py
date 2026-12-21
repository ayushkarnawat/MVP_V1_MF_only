from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.assets import flag_gate
from app.services.auth.session import get_asset_user
from app.services.places.pin import PinInfo, lookup

router = APIRouter(dependencies=[Depends(flag_gate.require_real_estate)])


@router.get("/places/pin/{pin}", response_model=PinInfo | None)
def pin_lookup(
    pin: Annotated[str, Path(pattern=r"^[1-9][0-9]{5}$")],
    user: User = Depends(get_asset_user),
    db: Session = Depends(get_db),
) -> PinInfo | None:
    return lookup(db, pin)
