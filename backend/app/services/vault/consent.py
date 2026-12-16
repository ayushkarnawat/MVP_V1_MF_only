"""The two Vault consents (storing, forwarding): the admin-published notice and the user's latest choice."""
import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
from app.services.admin import content
from app.services.legal.consent import ConsentEvidence, latest_state, record_consent
from app.services.legal.registry import LegalDocument

KEYS = ("vault_storing", "vault_forwarding")


class NoPublishedText(LookupError):
    """No published notice: nobody can be asked to agree, so the feature is closed (403 consent_required)."""


def current_document(db: Session, key: str, *, on=None) -> LegalDocument:
    row = content.current(db, "consent", key, on=on or datetime.now(timezone.utc).date())
    if row is None or not isinstance(row.body, dict) or not row.body.get("text"):
        raise NoPublishedText(key)
    text = row.body["text"]
    return LegalDocument(ConsentDocumentType(key), str(row.version), text.splitlines()[0].strip("*"),
                         (ConsentPurpose(key),), text, hashlib.sha256(text.encode()).hexdigest())


def is_given(db: Session, user_id, key: str, *, version: str | None = None) -> bool:
    row = latest_state(db, user_id).get(ConsentPurpose(key))
    return row is not None and row.action == ConsentAction.GIVEN and (version is None or row.document_version == version)


def give(db: Session, *, user_id, key: str, version: str, evidence: ConsentEvidence, now: datetime, surface: str = "vault"):
    """Record agreement to the current published text. Never commits."""
    doc = current_document(db, key)
    if doc.version != version:
        raise NoPublishedText(key)
    return record_consent(db, user_id=user_id, documents=[doc], action=ConsentAction.GIVEN, surface=surface,
                          evidence=evidence, recorded_at=now)
