from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.models.contacts import IntermediaryRegister
from app.models.enums import ArnStatus
from app.models.reference import ArnDirectory
from app.services.contacts.rules import FormatCheck, check_registration_id, normalise_arn
from app.services.contacts.schemas import FieldSource
from app.services.dashboard.arn_lookup import resolve_arn_details


class LookupResult(BaseModel):
    status: Literal["found", "not_found", "unavailable"]
    check: FormatCheck
    fields: dict[str, str | None] = Field(default_factory=dict)
    field_sources: dict[str, FieldSource] = Field(default_factory=dict)
    register_as_of: date | None = None
    valid: bool | None = None


def _as_of(value: datetime | None) -> date | None:
    return value.date() if value else None


def _check(reg: str) -> FormatCheck:
    normalised = normalise_arn(reg)
    return check_registration_id("mf_distributor" if normalised.startswith("ARN-") else "ria", normalised)


def _sebi_result(row: IntermediaryRegister, check: FormatCheck) -> LookupResult:
    fields = {
        "registration_id": row.reg_no, "name": row.name, "firm": row.name,
        "phone": row.phone, "email": row.email, "office_address": row.address,
        "contact_person": row.contact_person,
    }
    valid = None
    if row.valid_from or row.valid_to:
        today = date.today()
        valid = not ((row.valid_from is not None and today < row.valid_from) or (row.valid_to is not None and today > row.valid_to))
    return LookupResult(status="found", check=check, fields=fields,
                        field_sources={key: "sebi" for key, value in fields.items() if value is not None},
                        register_as_of=_as_of(row.synced_at), valid=valid)


def _arn_result(row: ArnDirectory, check: FormatCheck) -> LookupResult:
    if row.status == ArnStatus.INVALID:
        return LookupResult(status="not_found", check=check, register_as_of=_as_of(row.details_checked_at), valid=False)
    fields = {
        "registration_id": row.arn_code, "name": row.distributor_name, "firm": row.distributor_name,
        "phone": row.phone, "email": row.email, "office_address": row.address, "euin": row.euin,
    }
    return LookupResult(status="found", check=check, fields=fields,
                        field_sources={key: "amfi" for key, value in fields.items() if value is not None},
                        register_as_of=_as_of(row.details_checked_at), valid=row.status == ArnStatus.ACTIVE)


async def lookup_reg(db: Session, reg: str) -> LookupResult:
    check = _check(reg)
    if check.kind == "arn" and check.ok:
        row, status = await resolve_arn_details(db, check.normalised)
        if status == "found" and row is not None:
            return _arn_result(row, check)
        return LookupResult(status=status, check=check, register_as_of=_as_of(row.details_checked_at) if row else None)
    if check.kind == "euin":
        row = db.query(ArnDirectory).filter_by(euin=check.normalised).order_by(ArnDirectory.arn_code).first()
        return _arn_result(row, check) if row else LookupResult(status="not_found", check=check)
    registered = db.get(IntermediaryRegister, check.normalised)
    return _sebi_result(registered, check) if registered else LookupResult(status="not_found", check=check)


def lookup_name(db: Session, q: str, limit: int = 10) -> list[LookupResult]:
    if limit <= 0 or not q.strip():
        return []
    registered = db.query(IntermediaryRegister).filter(IntermediaryRegister.name.icontains(q.strip(), autoescape=True)).order_by(IntermediaryRegister.name, IntermediaryRegister.reg_no).limit(limit).all()
    distributors = db.query(ArnDirectory).filter(
        ArnDirectory.distributor_name.icontains(q.strip(), autoescape=True), ArnDirectory.status != ArnStatus.INVALID,
    ).order_by(ArnDirectory.distributor_name, ArnDirectory.arn_code).limit(limit).all()
    results = [_sebi_result(row, _check(row.reg_no)) for row in registered]
    results.extend(_arn_result(row, _check(row.arn_code)) for row in distributors)
    return sorted(results, key=lambda row: ((row.fields.get("name") or "").casefold(), row.check.normalised))[:limit]
