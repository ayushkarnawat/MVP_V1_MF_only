import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.csv import csv_response
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.models.admin_modules import PrivacyRequest
from app.services.admin import privacy
from app.services.admin.audit import audit
from app.services.legal.consent import consent_trail

router = APIRouter(prefix="/admin/api/privacy", tags=["admin-privacy"])


class Reason(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class LogRequest(Reason):
    account_id: uuid.UUID
    kind: Literal["access", "correction", "erasure", "consent_withdrawal", "grievance"]
    detail: str = Field(min_length=1, max_length=4000, pattern=r"\S")
    received_at: datetime


class EraseRequest(Reason):
    confirm: str = Field(min_length=1, max_length=200)


def _call(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except privacy.SelfApprovalRefused as exc:
        raise HTTPException(403, str(exc)) from None
    except PermissionError:
        raise HTTPException(403, "permission_denied") from None
    except LookupError:
        raise HTTPException(404, "not_found") from None
    except ValueError:
        raise HTTPException(422, "invalid_privacy_request") from None


@router.get("", response_model=list[privacy.RequestView])
def page(status: str | None = None, actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    return _call(privacy.rows, db, status=status)


@router.get("/export.csv")
def csv(status: str | None = None, actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    rows = [row.model_dump() for row in _call(privacy.rows, db, status=status)]
    return csv_response(rows, [(key,label) for key,label in (("id","Request"), ("account_label","Account"),
        ("kind","Kind"), ("detail","Detail"), ("received_at","Received"), ("due_at","Due"),
        ("status","Status"), ("closed_at","Closed"))], "privacy.csv")


@router.post("", status_code=201, response_model=privacy.RequestView)
def log(body: LogRequest, actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    return privacy.view(_call(privacy.log_request, db, actor, **body.model_dump()), db=db)


@router.post("/{request_id}/approve-download", status_code=204)
def approve_download(request_id: uuid.UUID, body: Reason,
                     actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    _call(privacy.approve_download, db, actor, request_id, **body.model_dump())


@router.get("/{request_id}/export.zip")
def export(request_id: uuid.UUID, actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    content = _call(privacy.export, db, actor, request_id, reason="Admin downloaded requested data export")
    return Response(content, media_type="application/zip", headers={"Cache-Control":"no-store",
        "Content-Disposition":f'attachment; filename="privacy-{request_id}.zip"'})


@router.get("/{request_id}/consent-trail")
def trail(request_id: uuid.UUID, actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    request = db.get(PrivacyRequest, request_id)
    if request is None:
        raise HTTPException(404, "not_found")
    records = consent_trail(db, request.account_id)
    audit(db, actor, "privacy.consent_trail", str(request_id), after={"rows":len(records)}, reason="Read requested consent evidence")
    db.commit()
    return [{"id":str(r.id), "action":r.action.value, "purpose":r.purpose_code.value,
             "document_type":r.document_type.value, "document_version":r.document_version,
             "recorded_at":r.recorded_at, "surface":r.surface} for r in records]


@router.post("/{request_id}/erase", status_code=204)
def erase(request_id: uuid.UUID, body: EraseRequest, actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    _call(privacy.start_erasure, db, actor, request_id, **body.model_dump())


@router.post("/{request_id}/close", status_code=204)
def close(request_id: uuid.UUID, body: Reason, actor: AdminUser = Depends(require_admin("privacy.manage")), db: Session = Depends(get_db)):
    _call(privacy.close_request, db, actor, request_id, **body.model_dump())
