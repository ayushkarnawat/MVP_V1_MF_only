from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, StrictBool
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.watchlist import (
    WatchlistItem, WatchlistResult, delete_watchlist, get_watchlist, put_watchlist,
)

router = APIRouter()


class WatchlistIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alerts: StrictBool | None = None


@router.get("/watchlist", response_model=WatchlistResult)
def read_watchlist(user: User = Depends(get_data_user), db: Session = Depends(get_db),
                   now: datetime = Depends(get_now_ist), scope: str = "family") -> WatchlistResult:
    return get_watchlist(db, user.id, now=now, scope=scope)


@router.put("/watchlist/{scheme_id}", response_model=WatchlistItem)
def save_watchlist(scheme_id: UUID, body: WatchlistIn, user: User = Depends(get_data_user),
                   db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)) -> WatchlistItem:
    result = put_watchlist(db, user.id, scheme_id, alerts=body.alerts, now=now)
    db.commit()
    return result


@router.delete("/watchlist/{scheme_id}", status_code=204)
def remove_watchlist(scheme_id: UUID, user: User = Depends(get_data_user),
                     db: Session = Depends(get_db)) -> Response:
    delete_watchlist(db, user.id, scheme_id)
    db.commit()
    return Response(status_code=204)
