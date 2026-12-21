"""Reference-data administration routes. Router registration belongs to AD2-10."""
import json
import uuid
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.csv import csv_response
from app.api.admin.deps import ANY_ADMIN, require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import reference
from app.services.admin.settings_admin import SettingsError

router = APIRouter(prefix="/admin/api/reference", tags=["admin-reference"])


class ReasonRequest(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000)


class OverrideRequest(ReasonRequest):
    value: dict[str, Any]
    effective_from: date


def _call(action):
    try:
        return action()
    except SettingsError as exc:
        raise HTTPException(exc.status_code, exc.detail) from None


@router.get("/{tab}")
def list_reference(tab: str, status: str | None = None, format: Literal["json", "csv"] = "json",
                   since: date | None = None,
                   actor: AdminUser = Depends(require_admin(ANY_ADMIN)), db: Session = Depends(get_db)):
    result = _call(lambda: reference.rows(db, actor, tab, status=status, since=since))
    if format == "csv":
        encoded = jsonable_encoder(result)
        columns = list(dict.fromkeys(key for row in encoded for key in row))
        flattened = [{key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
                      for key, value in row.items()} for row in encoded]
        return csv_response(flattened, [(key, key) for key in columns], f"reference-{tab}.csv")
    return result


@router.post("/escalation/{entry_id}/verify", status_code=204)
def verify(entry_id: uuid.UUID, body: ReasonRequest,
           actor: AdminUser = Depends(require_admin("refdata.edit")), db: Session = Depends(get_db)):
    _call(lambda: reference.decide_entry(db, actor, entry_id, action="verify", reason=body.reason))
    return Response(status_code=204)


@router.post("/escalation/{entry_id}/keep-old", status_code=204)
def keep_old(entry_id: uuid.UUID, body: ReasonRequest,
             actor: AdminUser = Depends(require_admin("refdata.edit")), db: Session = Depends(get_db)):
    _call(lambda: reference.decide_entry(db, actor, entry_id, action="keep_old", reason=body.reason))
    return Response(status_code=204)


@router.put("/exit-loads/{scheme_id}", status_code=201)
def exit_load(scheme_id: uuid.UUID, body: OverrideRequest,
              actor: AdminUser = Depends(require_admin("refdata.edit")), db: Session = Depends(get_db)):
    return {"id": _call(lambda: reference.set_exit_load(db, actor, scheme_id, **body.model_dump()))}


@router.put("/tax-class/{scheme_id}")
def tax_class(scheme_id: uuid.UUID, body: OverrideRequest,
              actor: AdminUser = Depends(require_admin("refdata.taxclass")), db: Session = Depends(get_db)):
    return _call(lambda: reference.set_tax_class(db, actor, scheme_id, **body.model_dump()))
