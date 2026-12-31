from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.outgoings import OutgoingIn, add, month_sheet, remove
from app.services.mira.schemas import WideSheet

router = APIRouter(route_class=MiraRoute)


@router.get('/outgoings', response_model=WideSheet)
def get_outgoings(month: str | None = None, member_id: UUID | None = None,
                  db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return month_sheet(db, user, month=month, member_id=member_id)


@router.post('/outgoings', response_model=WideSheet)
def post_outgoing(body: OutgoingIn, month: str | None = None, member_id: UUID | None = None, db: Session = Depends(get_db),
                  user: User = Depends(consented_user)):
    add(db, user, body)
    result = month_sheet(db, user, month=month, member_id=member_id)
    db.commit()
    return result


@router.delete('/outgoings', response_model=WideSheet)
def delete_outgoing(id: UUID = Query(), month: str | None = None, member_id: UUID | None = None,
                    db: Session = Depends(get_db), user: User = Depends(consented_user)):
    remove(db, user, id)
    result = month_sheet(db, user, month=month, member_id=member_id)
    db.commit()
    return result
