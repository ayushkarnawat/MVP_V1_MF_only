from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.manager import ManagerSection, Unavailable, manager_section

router = APIRouter()


@router.get('/funds/{scheme_id}/manager', response_model=ManagerSection | Unavailable)
def get_manager(
    scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> ManagerSection | Unavailable:
    return manager_section(db, scheme_id, now=now)
