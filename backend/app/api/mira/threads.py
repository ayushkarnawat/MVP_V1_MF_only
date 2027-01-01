from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user, signed_in_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.schemas import Strict
from app.services.mira.threads import delete_all_threads, delete_thread, list_threads

router = APIRouter(route_class=MiraRoute)


class Thread(Strict):
    id: str
    title: str
    last_turn_at: str


@router.get('/threads', response_model=list[Thread])
def get_threads(db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return [Thread(id=row.id, title=row.title, last_turn_at=row.last_turn_at) for row in list_threads(db, user)]


@router.delete('/threads/{thread_id}', status_code=204)
def remove_thread(thread_id: str, db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    delete_thread(db, user, thread_id)
    db.commit()
    return Response(status_code=204)


# Deleting works for everybody, also after the permission was taken back or while Mira is switched off.
@router.delete('/threads', status_code=204)
def remove_all_threads(db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    delete_all_threads(db, user)
    db.commit()
    return Response(status_code=204)
