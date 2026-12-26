import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.deps import ANY_ADMIN, require_admin
from app.config import settings
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import session
from app.services.admin.roles import PERMISSIONS, has_permission
from app.services.reg_watch.admin import waiting_count
from app.services.settings import flag_enabled, get_setting


router = APIRouter(prefix="/admin/api", tags=["admin-session"])


class MeView(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    role: str
    permissions: list[str]
    environment: str
    idle_seconds_left: int
    session_seconds_left: int
    features: dict[str, bool]
    counts: dict[str, int] = Field(default_factory=dict)


def _view(request: Request, db: Session, actor: AdminUser) -> MeView:
    now = datetime.now(timezone.utc)
    row = request.state.admin_session
    idle_end = session._utc(row.last_seen_at) + timedelta(minutes=get_setting(db, session.IDLE_MINUTES_KEY, 30))
    absolute_end = min(session._utc(row.expires_at), session._utc(row.created_at) + session._max_age(db, now))
    return MeView(id=actor.id, name=actor.name, email=actor.email, role=actor.role,
                  permissions=sorted(PERMISSIONS.get(actor.role, frozenset())), environment=settings.environment,
                  idle_seconds_left=max(0, int((min(idle_end, absolute_end) - now).total_seconds())),
                  session_seconds_left=max(0, int((absolute_end - now).total_seconds())),
                  features={"mfcentral": flag_enabled(db, "mfcentral")},
                  counts={"radar": waiting_count(db)} if has_permission(actor.role, 'radar.view') else {})


@router.get("/me", response_model=MeView)
def me(request: Request, actor: AdminUser = Depends(require_admin(ANY_ADMIN, touch=False)),
       db: Session = Depends(get_db)) -> MeView:
    return _view(request, db, actor)


@router.post("/session/extend", response_model=MeView)
def extend(request: Request, actor: AdminUser = Depends(require_admin(ANY_ADMIN)),
           db: Session = Depends(get_db)) -> MeView:
    return _view(request, db, actor)
