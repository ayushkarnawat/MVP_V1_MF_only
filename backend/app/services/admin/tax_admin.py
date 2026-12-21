"""Tax administration seam. The registered owning adapter audits its writes."""
import uuid
from datetime import date
from typing import Any, Protocol

from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.services.admin.roles import has_permission


class TaxRulesAdmin(Protocol):
    def versions(self, db: Session, tax_year: str) -> list[dict[str, Any]]: ...
    def diff(self, db: Session, tax_year: str, a: int, b: int) -> list[Any]: ...
    def case_suite(self, db: Session, tax_year: str, version_no: int) -> list[Any]: ...
    def draft(self, db: Session, actor: AdminUser, tax_year: str, rows: list[dict[str, Any]], *, effective_from: date, reason: str) -> int: ...
    def approve(self, db: Session, actor: AdminUser, tax_year: str, version_no: int, *, reason: str) -> Any: ...
    def send_back(self, db: Session, actor: AdminUser, tax_year: str, version_no: int, *, note: str) -> Any: ...
    def activate(self, db: Session, actor: AdminUser, tax_year: str, version_no: int, *, reason: str) -> Any: ...
    def drafted_by(self, db: Session, tax_year: str, version_no: int) -> uuid.UUID | str: ...
    def page(self, db: Session, actor: AdminUser) -> dict[str, Any]: ...
    def change(self, db: Session, actor: AdminUser, tax_year: str, version_no: int, changes: list[dict[str, Any]], *, effective_from: date, reason: str) -> Any: ...


class TaxAdminError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code, self.detail = status_code, detail
        super().__init__(detail)


_adapter: TaxRulesAdmin | None = None


def register_tax_rules_admin(impl: TaxRulesAdmin) -> None:
    global _adapter
    _adapter = impl


def _access(db: Session, actor: AdminUser, permission: str | None = None) -> tuple[TaxRulesAdmin, AdminUser]:
    current = db.get(AdminUser, actor.id, populate_existing=True)
    # Tax D3: every active admin may read the tax rules (read-only); writes need their permission.
    if current is None or current.status != "active" or (permission is not None and not has_permission(current.role, permission)):
        raise TaxAdminError(403, "permission_denied")
    if _adapter is None:
        raise TaxAdminError(404, "not_available")
    return _adapter, current


def versions(db: Session, actor: AdminUser, tax_year: str):
    impl, _ = _access(db, actor)
    return impl.versions(db, tax_year)


def diff(db: Session, actor: AdminUser, tax_year: str, a: int, b: int):
    impl, _ = _access(db, actor)
    return impl.diff(db, tax_year, a, b)


def case_suite(db: Session, actor: AdminUser, tax_year: str, version_no: int):
    impl, _ = _access(db, actor)
    return impl.case_suite(db, tax_year, version_no)


def page(db: Session, actor: AdminUser):
    impl, current = _access(db, actor)
    return impl.page(db, current)


def change(db: Session, actor: AdminUser, tax_year: str, version_no: int, changes: list[dict[str, Any]], *,
           effective_from: date, reason: str):
    # Tax D3 guard: only the Owner (taxrules.edit), always with a reason; the adapter audits the change.
    impl, actor = _access(db, actor, "taxrules.edit")
    _reason(reason)
    return impl.change(db, actor, tax_year, version_no, changes, effective_from=effective_from, reason=reason)


def _reason(reason: str) -> None:
    if not reason.strip():
        raise TaxAdminError(422, "reason_required")


def draft(db: Session, actor: AdminUser, tax_year: str, rows: list[dict[str, Any]], *, effective_from: date, reason: str):
    impl, actor = _access(db, actor, "taxrules.draft")
    _reason(reason)
    return impl.draft(db, actor, tax_year, rows, effective_from=effective_from, reason=reason)


def approve(db: Session, actor: AdminUser, tax_year: str, version_no: int, *, reason: str):
    impl, actor = _access(db, actor, "taxrules.approve")
    _reason(reason)
    if str(impl.drafted_by(db, tax_year, version_no)) == str(actor.id):
        raise TaxAdminError(403, "own_draft")
    return impl.approve(db, actor, tax_year, version_no, reason=reason)


def send_back(db: Session, actor: AdminUser, tax_year: str, version_no: int, *, note: str):
    impl, actor = _access(db, actor, "taxrules.approve")
    _reason(note)
    return impl.send_back(db, actor, tax_year, version_no, note=note)


def activate(db: Session, actor: AdminUser, tax_year: str, version_no: int, *, reason: str):
    impl, actor = _access(db, actor, "taxrules.activate")
    _reason(reason)
    return impl.activate(db, actor, tax_year, version_no, reason=reason)
