import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminSession, AdminUser, AdminAuditLog
from app.services.admin import admins, session


router = APIRouter(prefix="/admin/api/admins", tags=["admin-management"])
Role = Literal["owner", "ops", "support", "reviewer"]


class SessionView(BaseModel):
    id: uuid.UUID
    started: datetime
    last_seen: datetime
    ip_masked: str = "Unavailable"


class AdminView(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    role: Role
    status: Literal["invited", "active", "deactivated"]
    last_sign_in_at: datetime | None
    sessions: list[SessionView]
    pending_owner_grant_id: int | None = None


class ReasonRequest(ReasonBody):
    reason: str = Field(max_length=2000)


class InviteRequest(ReasonRequest):
    email: str = Field(max_length=320)
    name: str = Field(max_length=200)
    role: Role


class RoleRequest(ReasonRequest):
    role: Role


def _view(db: Session, admin: AdminUser) -> AdminView:
    rows = db.scalars(select(AdminSession).where(AdminSession.admin_id == admin.id, AdminSession.ended_at.is_(None))
                      .order_by(AdminSession.created_at, AdminSession.id))
    latest_change = db.scalar(select(AdminAuditLog).where(AdminAuditLog.target == str(admin.id),
                              AdminAuditLog.action.like("admins.%")).order_by(AdminAuditLog.id.desc()).limit(1))
    return AdminView(pending_owner_grant_id=latest_change.id if latest_change and latest_change.action == "admins.owner_propose" else None,
                     id=admin.id, name=admin.name, email=admin.email, role=admin.role, status=admin.status,
                     last_sign_in_at=session._utc(admin.last_sign_in_at) if admin.last_sign_in_at else None,
                     sessions=[SessionView(id=row.id, started=session._utc(row.created_at),
                                           last_seen=session._utc(row.last_seen_at)) for row in rows])


@router.get("", response_model=list[AdminView])
def list_admins(actor: AdminUser = Depends(require_admin("admins.manage")), db: Session = Depends(get_db)) -> list[AdminView]:
    return [_view(db, row) for row in db.scalars(select(AdminUser).order_by(AdminUser.name, AdminUser.id))]


@router.post("", status_code=201, response_model=AdminView)
def invite(body: InviteRequest, actor: AdminUser = Depends(require_admin("admins.manage")),
           db: Session = Depends(get_db)) -> AdminView:
    try:
        target = admins.invite_admin(db, actor, **body.model_dump())
    except admins.AdminError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return _view(db, target)


@router.post("/{admin_id}/role", response_model=AdminView)
def change_role(admin_id: uuid.UUID, body: RoleRequest, actor: AdminUser = Depends(require_admin("admins.manage")),
                db: Session = Depends(get_db)) -> AdminView:
    try:
        target = admins.change_role(db, actor, admin_id, body.role, reason=body.reason)
    except admins.AdminError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return _view(db, target)


@router.post("/{admin_id}/deactivate", response_model=AdminView)
def deactivate(admin_id: uuid.UUID, body: ReasonRequest, actor: AdminUser = Depends(require_admin("admins.manage")),
               db: Session = Depends(get_db)) -> AdminView:
    try:
        target = admins.deactivate_admin(db, actor, admin_id, reason=body.reason)
    except admins.AdminError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return _view(db, target)


@router.post("/{admin_id}/reset-second-factor", response_model=AdminView)
def reset_signin(admin_id: uuid.UUID, body: ReasonRequest, actor: AdminUser = Depends(require_admin("admins.manage")),
                 db: Session = Depends(get_db)) -> AdminView:
    try:
        target = admins.reset_second_factor(db, actor, admin_id, reason=body.reason)
    except admins.AdminError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return _view(db, target)


@router.delete("/sessions/{session_id}", status_code=204)
def revoke_session(session_id: uuid.UUID, body: ReasonRequest, actor: AdminUser = Depends(require_admin("admins.manage")),
                   db: Session = Depends(get_db)) -> Response:
    try:
        admins.revoke_admin_session(db, actor, session_id, reason=body.reason)
    except admins.AdminError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return Response(status_code=204)


@router.post("/owner-grants/{row_id}/approve", response_model=AdminView)
def approve_owner(row_id: int, body: ReasonRequest, actor: AdminUser = Depends(require_admin("admins.manage")),
                  db: Session = Depends(get_db)) -> AdminView:
    try:
        target = admins.approve_owner(db, actor, row_id, reason=body.reason)
    except admins.AdminError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return _view(db, target)
