from datetime import date

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.promises import (
    PromiseOut,
    PromiseStatus,
    delete_promise,
    list_promises,
    save_promise,
    update_promise,
)
from app.services.mira.schemas import Strict

router = APIRouter(route_class=MiraRoute)


class PromiseIn(Strict):
    pitch_id: str | None = None
    about: str | None = None
    person: str | None = None
    promised: str | None = None
    found: str | None = None
    status: PromiseStatus | None = None
    return_by: date | None = None
    vault_document_id: str | None = None
    page: int = 1


class PromisePatchIn(Strict):
    about: str | None = None
    person: str | None = None
    promised: str | None = None
    found: str | None = None
    status: PromiseStatus | None = None
    return_by: date | None = None
    vault_document_id: str | None = None
    page: int | None = None


@router.get('/promises', response_model=list[PromiseOut])
def get_promises(
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
):
    return list_promises(db, user)


@router.post('/promises', response_model=PromiseOut)
def post_promise(
    body: PromiseIn,
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
):
    out = save_promise(
        db,
        user,
        pitch_id=body.pitch_id,
        about=body.about,
        person=body.person,
        promised=body.promised,
        found=body.found,
        status=body.status,
        return_by=body.return_by,
        vault_document_id=body.vault_document_id,
        page=body.page,
    )
    db.commit()
    return out


@router.patch('/promises/{promise_id}', response_model=PromiseOut)
def patch_promise(
    promise_id: str,
    body: PromisePatchIn,
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
):
    out = update_promise(
        db,
        user,
        promise_id,
        about=body.about,
        person=body.person,
        promised=body.promised,
        found=body.found,
        status=body.status,
        return_by=body.return_by,
        vault_document_id=body.vault_document_id,
        page=body.page,
    )
    db.commit()
    return out


@router.delete('/promises/{promise_id}', status_code=204)
def remove_promise(
    promise_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
):
    delete_promise(db, user, promise_id)
    db.commit()
    return Response(status_code=204)
