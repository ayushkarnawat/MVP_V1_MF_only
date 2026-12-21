import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.folio_health.checks import CheckKind
from app.services.folio_health.fix import dismiss_missing, mark_submitted
from app.services.folio_health.view import FolioHealthOut, health_view

router = APIRouter(tags=['folio-health'])


@router.get('/folio-health', response_model=FolioHealthOut)
def get_health(member_id: uuid.UUID | None = None, view: Literal['attention', 'all'] = 'attention',
               user: User = Depends(get_data_user), db: Session = Depends(get_db),
               now: datetime = Depends(get_now_ist)):
    return health_view(db, user_id=user.id, member_id=member_id, now=now)


@router.post('/folio-health/{folio_id}/{check}/submitted', status_code=204)
def submit(folio_id: uuid.UUID, check: CheckKind, user: User = Depends(get_data_user),
           db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)):
    mark_submitted(db, user_id=user.id, folio_id=folio_id, check=check, now=now)
    db.commit()
    return Response(status_code=204)


@router.post('/folio-health/{folio_id}/missing/dismiss', status_code=204)
def dismiss(folio_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
            now: datetime = Depends(get_now_ist)):
    dismiss_missing(db, user_id=user.id, folio_id=folio_id, now=now)
    db.commit()
    return Response(status_code=204)
