from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import Field
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user, signed_in_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.schemas import Strict
from app.services.mira.status import load_status
from app.services.mira.watches import _format_watch, create, delete_item, list_all, patch_item

router = APIRouter(route_class=MiraRoute)


class Watch(Strict):
    id: str
    label: str
    condition: str
    active: bool
    last_fired_at: str | None


class WatchConditionIn(Strict):
    key: str | None = Field(default=None, min_length=1, max_length=64)
    op: Literal['gt', 'gte', 'lt', 'lte', 'move', 'load_ends']
    value: str | None = Field(default=None, max_length=64)


class WatchIn(Strict):
    kind: str
    inputs: dict = Field(default_factory=dict)
    value: str | None = None
    op: Literal['gt', 'gte', 'lt', 'lte', 'move', 'load_ends'] = 'gt'
    member_id: UUID | None = None


class WatchPatchIn(Strict):
    active: bool | None = None
    condition: WatchConditionIn | None = None


def _out(item) -> Watch:
    return Watch(id=item.id, label=item.label, condition=item.condition,
                 active=item.active, last_fired_at=item.last_fired_at)


@router.get('/watches', response_model=list[Watch])
def get_watches(db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    return [_out(item) for item in list_all(db, user)]


@router.post('/watches', response_model=Watch)
def post_watch(body: WatchIn, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    row = create(
        db,
        user_id=user.id,
        member_id=body.member_id,
        kind=body.kind,
        inputs=body.inputs,
        value=body.value,
        op=body.op,
        now=datetime.now(timezone.utc),
    )
    db.commit()
    return _out(_format_watch(db, row, load_status(db, user).language))


@router.patch('/watches/{item_id}', response_model=Watch)
def patch_watch(item_id: str, body: WatchPatchIn, db: Session = Depends(get_db),
                user: User = Depends(consented_user)):
    item = patch_item(
        db,
        user,
        item_id,
        active=body.active,
        condition=body.condition.model_dump() if body.condition is not None else None,
    )
    db.commit()
    return _out(item)


@router.delete('/watches/{item_id}', status_code=204)
def remove_watch(item_id: str, db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    delete_item(db, user, item_id)
    db.commit()
    return Response(status_code=204)
