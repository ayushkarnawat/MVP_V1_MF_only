from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.admin.reason import ReasonBody
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin_modules import ContentVersion
from app.services.admin import content

router = APIRouter(prefix="/admin/api/content", tags=["admin-content"])

Kind = Literal["consent", "tutorial", "email_template", "registrar_steps", "mira_explainer"]

# Human names for the Consent texts table. Unknown keys fall back to the key itself.
DISPLAY_NAMES = {
    "vault_storing": "Vault: storing documents",
    "vault_forwarding": "Vault: forwarding statements by email",
    "mfcentral_fetch": "MF Central fetch",
    "explore_portfolio_fit": "Explore: fit with your portfolio",
}


class Reason(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000)

class Draft(Reason):
    kind: Kind
    key: str = Field(min_length=1, max_length=200)
    body: Any
    effective_from: date
    needs_legal_ok: bool = False


class ContentRowOut(BaseModel):
    id: UUID
    kind: str
    key: str
    version: int
    body: Any
    status: str
    needs_legal_ok: bool
    effective_from: date | None
    created_by: UUID
    approved_by: UUID | None
    published_at: datetime | None
    label: str
    version_label: str
    effective_label: str
    accepted_label: str


def _day(value: date) -> str:
    return f"{value.day} {value.strftime('%b %Y')}"


def _accepted(db, row) -> int | None:
    if row.kind != "consent" or row.status != "published":
        return None
    from app.models.consent import ConsentRecord
    from app.models.enums import ConsentAction, ConsentDocumentType
    try:
        doc_type = ConsentDocumentType(row.key)
    except ValueError:
        return None
    return db.scalar(select(func.count(func.distinct(ConsentRecord.user_id))).where(
        ConsentRecord.document_type == doc_type, ConsentRecord.document_version == str(row.version),
        ConsentRecord.action == ConsentAction.GIVEN)) or 0


def present(db, row) -> ContentRowOut:
    accepted = _accepted(db, row)
    if row.needs_legal_ok and row.approved_by is None:
        effective = "Needs legal OK"  # the page shows this exact text as a warning chip
    else:
        effective = _day(row.effective_from) if row.effective_from else "On release"
    return ContentRowOut(
        id=row.id, kind=row.kind, key=row.key, version=row.version, body=row.body, status=row.status,
        needs_legal_ok=row.needs_legal_ok, effective_from=row.effective_from, created_by=row.created_by,
        approved_by=row.approved_by, published_at=row.published_at,
        label=DISPLAY_NAMES.get(row.key, row.key),
        version_label=f"v{row.version}" if row.status == "published" else f"v{row.version} {row.status}",
        effective_label=effective,
        accepted_label="—" if accepted is None else f"{accepted:,}",
    )


def write(db, action):
    try:
        result = action()
        db.commit()
        return result
    except (PermissionError, ValueError) as exc:
        db.rollback()
        raise HTTPException(403 if isinstance(exc, PermissionError) else 422, str(exc)) from exc

@router.get("", response_model=list[ContentRowOut])
def versions(kind: Kind | None = Query(default=None), actor=Depends(require_admin("today.view")), db: Session=Depends(get_db)):
    query = select(ContentVersion)
    if kind is not None:
        query = query.where(ContentVersion.kind == kind)
    rows = db.scalars(query.order_by(ContentVersion.kind, ContentVersion.key, ContentVersion.version.desc())).all()
    return [present(db, row) for row in rows]

@router.post("", status_code=201)
def draft(body: Draft, actor=Depends(require_admin("settings.draft")), db: Session=Depends(get_db)):
    return write(db, lambda: {"id":str(content.draft(db, actor, **body.model_dump()).id)})

@router.post("/seed")
def seed(actor=Depends(require_admin("settings.draft")), db: Session=Depends(get_db)):
    return write(db, lambda: {"created": [f"{row.key}:v{row.version}" for row in content.seed_consents(db, actor)]})

@router.post("/{row_id}/approve", response_model=ContentRowOut)
def approve(row_id: UUID, body: Reason, actor=Depends(require_admin("settings.approve")), db: Session=Depends(get_db)):
    return write(db, lambda: present(db, content.approve(db, actor, row_id, reason=body.reason)))

@router.post("/{row_id}/publish", response_model=ContentRowOut)
def publish(row_id: UUID, body: Reason, actor=Depends(require_admin("settings.approve")), db: Session=Depends(get_db)):
    return write(db, lambda: present(db, content.publish(db, actor, row_id, reason=body.reason)))

@router.post("/{row_id}/test-send")
def test_send(row_id: UUID, actor=Depends(require_admin("settings.draft")), db: Session=Depends(get_db)):
    return write(db, lambda: content.test_send(db, actor, row_id))
