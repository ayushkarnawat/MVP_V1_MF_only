from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.csv import csv_response
from app.api.admin.deps import ANY_ADMIN, require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import tax_admin

router = APIRouter(prefix="/admin/api/tax-rules", tags=["admin-tax-rules"])


class Reason(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class Draft(Reason):
    rows: list[dict[str, Any]]
    effective_from: date


class SendBack(BaseModel):
    note: str = Field(min_length=1, max_length=2000, pattern=r"\S")


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except tax_admin.TaxAdminError as error:
        raise HTTPException(error.status_code, error.detail) from None


@router.get("")
def versions(tax_year: str, actor: AdminUser = Depends(require_admin(ANY_ADMIN)), db: Session = Depends(get_db)):
    return _call(tax_admin.versions, db, actor, tax_year)


@router.get("/export.csv")
def export(tax_year: str, actor: AdminUser = Depends(require_admin(ANY_ADMIN)), db: Session = Depends(get_db)):
    rows = versions(tax_year, actor, db)
    return csv_response(rows, [("tax_year", "Tax year"), ("version_no", "Version")], "tax-rules.csv")


@router.get("/diff")
def diff(tax_year: str, a: int, b: int, actor: AdminUser = Depends(require_admin(ANY_ADMIN)), db: Session = Depends(get_db)):
    return _call(tax_admin.diff, db, actor, tax_year, a, b)


@router.get("/{tax_year}/{version_no}/case-suite")
def case_suite(tax_year: str, version_no: int, actor: AdminUser = Depends(require_admin(ANY_ADMIN)), db: Session = Depends(get_db)):
    return _call(tax_admin.case_suite, db, actor, tax_year, version_no)


@router.post("/{tax_year}/draft", status_code=201)
def draft(tax_year: str, body: Draft, actor: AdminUser = Depends(require_admin("taxrules.draft")), db: Session = Depends(get_db)):
    return {"version_no": _call(tax_admin.draft, db, actor, tax_year, **body.model_dump())}


@router.post("/{tax_year}/{version_no}/approve")
def approve(tax_year: str, version_no: int, body: Reason, actor: AdminUser = Depends(require_admin("taxrules.approve")), db: Session = Depends(get_db)):
    return _call(tax_admin.approve, db, actor, tax_year, version_no, reason=body.reason)


@router.post("/{tax_year}/{version_no}/send-back")
def send_back(tax_year: str, version_no: int, body: SendBack, actor: AdminUser = Depends(require_admin("taxrules.approve")), db: Session = Depends(get_db)):
    return _call(tax_admin.send_back, db, actor, tax_year, version_no, note=body.note)


@router.post("/{tax_year}/{version_no}/activate")
def activate(tax_year: str, version_no: int, body: Reason, actor: AdminUser = Depends(require_admin("taxrules.activate")), db: Session = Depends(get_db)):
    return _call(tax_admin.activate, db, actor, tax_year, version_no, reason=body.reason)
