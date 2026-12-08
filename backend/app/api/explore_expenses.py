from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.expenses import ExpenseHistory, Unavailable, expense_history

router = APIRouter()


@router.get("/funds/{scheme_id}/expense-history", response_model=ExpenseHistory | Unavailable)
def get_expense_history(
    scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> ExpenseHistory | Unavailable:
    return expense_history(db, scheme_id, now=now)
