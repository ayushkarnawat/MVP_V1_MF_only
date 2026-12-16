"""Asset consent support. Notice text is always admin-published."""
import hashlib
from datetime import datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
from app.services.admin import content
from app.services.legal import consent as legal_consent
from app.services.legal.registry import LegalDocument
from app.services.settings import flag_enabled
from app.services.assets.flag_gate import enabled_classes


class ConsentOut(BaseModel):
    document_type: Literal["asset_tracking"] = "asset_tracking"
    document_version: str
    content: str
    accepted: bool = False


def status(db: Session, user_id: UUID) -> ConsentOut:
    if not enabled_classes(db, user_id):
        raise HTTPException(404, detail={"code": "not_found"})
    row = content.current(db, "consent", "asset_tracking",
                          on=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    text = row.body.get("text") if row and isinstance(row.body, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(403, detail={"code": "asset_consent_required"})
    record = legal_consent.latest_state(db, user_id).get(ConsentPurpose.ASSET_TRACKING)
    return ConsentOut(document_version=str(row.version), content=text,
                      accepted=record is not None and record.action == ConsentAction.GIVEN
                      and record.document_version == str(row.version))


def require_gold_member(db: Session, *, user_id: UUID, is_minor: bool) -> None:
    """Callers supply confirmed minority; a child relationship is not proof of age."""
    if is_minor and not flag_enabled(db, "assets.minors_enabled", account_id=user_id):
        raise HTTPException(403, detail={"code": "minor_gold_disabled"})


def change(db: Session, *, user_id: UUID, action: ConsentAction, evidence, now: datetime) -> None:
    """Record the user's choice against the admin-published notice. Withdrawal also erases the asset data
    (spec 12.E.1): the account, its other consents and its mutual fund data stay."""
    if not enabled_classes(db, user_id):
        raise HTTPException(404, detail={"code": "not_found"})
    row = content.current(db, "consent", "asset_tracking", on=now.date())
    text = row.body.get("text") if row and isinstance(row.body, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(403, detail={"code": "asset_consent_required"})
    doc = LegalDocument(ConsentDocumentType.ASSET_TRACKING, str(row.version), text.splitlines()[0].strip("*"),
                        (ConsentPurpose.ASSET_TRACKING,), text, hashlib.sha256(text.encode()).hexdigest())
    legal_consent.record_consent(db, user_id=user_id, documents=[doc], action=action, surface="assets",
                                 evidence=evidence, recorded_at=now)
    if action == ConsentAction.WITHDRAWN:
        from app.services.assets import privacy
        privacy.delete_for_user(db, user_id)
    db.commit()
