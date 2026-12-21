import uuid
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.deps import ANY_ADMIN, require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import settings_admin as writers


router = APIRouter(prefix="/admin/api", tags=["admin-settings"])


class ReasonRequest(ReasonBody):
    reason: str = Field(max_length=2000)


class SettingRequest(ReasonRequest):
    key: str
    value: Any
    effective_from: date


class RollbackRequest(ReasonRequest):
    key: str
    to_row_id: int
    effective_from: date


class FlagTarget(ReasonRequest):
    key: str
    environment: Literal["staging", "production"]


class FlagRequest(FlagTarget):
    on: bool = Field(strict=True)
    allow_list: list[uuid.UUID] = Field(default_factory=list)


class CreatedRow(BaseModel):
    id: int


@router.post("/settings", status_code=201, response_model=CreatedRow)
def propose_setting(body: SettingRequest, actor: AdminUser = Depends(require_admin("settings.draft")),
                    db: Session = Depends(get_db)) -> CreatedRow:
    try:
        row_id = writers.propose_setting(db, actor, **body.model_dump())
    except writers.SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return CreatedRow(id=row_id)


@router.post("/settings/{row_id}/approve", status_code=204)
def approve_setting(row_id: int, body: ReasonRequest, actor: AdminUser = Depends(require_admin("settings.approve")),
                    db: Session = Depends(get_db)) -> Response:
    try:
        writers.approve_setting(db, actor, row_id, reason=body.reason)
    except writers.SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return Response(status_code=204)


@router.post("/settings/{row_id}/reject", status_code=204)
def reject_setting(row_id: int, body: ReasonRequest, actor: AdminUser = Depends(require_admin("settings.approve")),
                   db: Session = Depends(get_db)) -> Response:
    try:
        writers.reject_setting(db, actor, row_id, reason=body.reason)
    except writers.SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return Response(status_code=204)


@router.post("/settings/rollback", status_code=201, response_model=CreatedRow)
def rollback_setting(body: RollbackRequest, actor: AdminUser = Depends(require_admin("settings.approve")),
                     db: Session = Depends(get_db)) -> CreatedRow:
    try:
        row_id = writers.rollback_setting(db, actor, **body.model_dump())
    except writers.SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return CreatedRow(id=row_id)


@router.post("/flags", status_code=201, response_model=CreatedRow)
def propose_flag(body: FlagRequest, actor: AdminUser = Depends(require_admin(ANY_ADMIN)),
                 db: Session = Depends(get_db)) -> CreatedRow:
    try:
        row_id = writers.propose_flag(db, actor, **body.model_dump())
    except writers.SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return CreatedRow(id=row_id)


@router.post("/flags/{row_id}/approve", status_code=204)
def approve_flag(row_id: int, body: ReasonRequest, actor: AdminUser = Depends(require_admin(ANY_ADMIN)),
                 db: Session = Depends(get_db)) -> Response:
    try:
        writers.approve_flag(db, actor, row_id, reason=body.reason)
    except writers.SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return Response(status_code=204)


@router.post("/flags/kill", status_code=201, response_model=CreatedRow)
def kill_switch(body: FlagTarget, actor: AdminUser = Depends(require_admin("flags.edit_production")),
                db: Session = Depends(get_db)) -> CreatedRow:
    try:
        row_id = writers.kill_switch(db, actor, **body.model_dump())
    except writers.SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
    return CreatedRow(id=row_id)
