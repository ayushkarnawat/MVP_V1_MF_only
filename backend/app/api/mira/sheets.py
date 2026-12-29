from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira import compare_app, load_sheet, sheet  # noqa: F401
from app.services.mira.schemas import Sheet, WideSheet

router = APIRouter(route_class=MiraRoute)


@router.get('/sheets/{name}', response_model=WideSheet)
def get_sheet(name: Sheet, id: str | None = None, month: str | None = None,
              member_id: str | None = None, db: Session = Depends(get_db),
              user: User = Depends(consented_user)):
    return load_sheet(db, user, name, id=id, month=month, member_id=member_id)
