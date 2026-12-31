from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin.settings_admin import SettingsError
from app.services.mira import admin

router = APIRouter(prefix='/admin/api/mira', tags=['admin-mira'])


class SwitchBody(BaseModel):
    key: str
    on: bool = Field(strict=True)
    reason: str | None = Field(default=None, max_length=2000)


class LimitsBody(BaseModel):
    questions_a_day: int
    characters: int


class TestersBody(BaseModel):
    account_ids: list[str]


@router.get('', response_model=admin.MiraAdminOverview)
def get_overview(
    q: str | None = None,
    actor: AdminUser = Depends(require_admin('mira.view')),
    db: Session = Depends(get_db),
) -> admin.MiraAdminOverview:
    return admin.overview(db, q=q)


@router.get('/suggestions', response_model=list[admin.MiraSuggestionMonth])
def get_suggestions(
    actor: AdminUser = Depends(require_admin('mira.view')),
    db: Session = Depends(get_db),
) -> list[admin.MiraSuggestionMonth]:
    return admin.suggestions_summary(db)


@router.put('/switch', response_model=admin.MiraAdminOverview)
def update_switch(
    body: SwitchBody,
    actor: AdminUser = Depends(require_admin('mira.manage')),
    db: Session = Depends(get_db),
) -> admin.MiraAdminOverview:
    try:
        return admin.set_switch(db, actor, body.key, body.on, body.reason)
    except SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None


@router.put('/limits', response_model=admin.MiraAdminOverview)
def update_limits(
    body: LimitsBody,
    actor: AdminUser = Depends(require_admin('mira.manage')),
    db: Session = Depends(get_db),
) -> admin.MiraAdminOverview:
    try:
        return admin.set_limits(db, actor, body.questions_a_day, body.characters)
    except SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None


@router.put('/testers', response_model=admin.MiraAdminOverview)
def update_testers(
    body: TestersBody,
    actor: AdminUser = Depends(require_admin('mira.manage')),
    db: Session = Depends(get_db),
) -> admin.MiraAdminOverview:
    try:
        return admin.set_testers(db, actor, body.account_ids)
    except SettingsError as error:
        raise HTTPException(error.status_code, error.detail) from None
