from typing import Literal

from fastapi import APIRouter, Depends, Response
from pydantic import Field
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user, signed_in_user
from app.db.session import get_db
from app.models.user import User
from app.services.mira.memory import (
    MAX_MEMORY_LENGTH,
    create_memory,
    delete_memory,
    list_memories,
    update_memory,
)
from app.services.mira.schemas import Strict

router = APIRouter(route_class=MiraRoute)


class Memory(Strict):
    id: str
    kind: Literal['fact', 'alias', 'limit', 'other']
    text: str
    source: str
    confirmed_at: str


class MemoryIn(Strict):
    kind: Literal['fact', 'alias', 'limit', 'other']
    text: str = Field(min_length=1, max_length=MAX_MEMORY_LENGTH)


class MemoryPatchIn(Strict):
    text: str = Field(min_length=1, max_length=MAX_MEMORY_LENGTH)


def _out(item) -> Memory:
    return Memory(id=item.id, kind=item.kind, text=item.text, source=item.source, confirmed_at=item.confirmed_at)


@router.get('/memories', response_model=list[Memory])
def get_memories(db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    return [_out(item) for item in list_memories(db, user)]


@router.post('/memories', response_model=Memory)
def post_memory(body: MemoryIn, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    item = create_memory(db, user, kind=body.kind, text=body.text)
    db.commit()
    return _out(item)


@router.patch('/memories/{memory_id}', response_model=Memory)
def patch_memory(memory_id: str, body: MemoryPatchIn, db: Session = Depends(get_db),
                 user: User = Depends(consented_user)):
    item = update_memory(db, user, memory_id, text=body.text)
    db.commit()
    return _out(item)


@router.delete('/memories/{memory_id}', status_code=204)
def remove_memory(memory_id: str, db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    delete_memory(db, user, memory_id)
    db.commit()
    return Response(status_code=204)
