from fastapi import APIRouter, Depends
from pydantic import Field as PField
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.api.mira.jobs import picture_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.errors import MiraError
from app.services.mira.order_check import check_order, is_order
from app.services.mira.schemas import Strict, WideSheet
from app.services.mira.status import load_status

router = APIRouter(route_class=MiraRoute)


class OrderCheckIn(Strict):
    lines: list[str] | None = PField(default=None, max_length=200)
    fields: dict[str, str] | None = None


@router.post('/order-check', response_model=WideSheet)
def post_order_check(
    body: OrderCheckIn,
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
):
    if body.lines is not None:
        picture_user(db, user)
        if not is_order(body.lines):       # the page then offers the holdings check instead
            raise MiraError('not_found', load_status(db, user).language)
    return check_order(db, user, lines=body.lines, fields=body.fields)
