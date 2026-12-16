"""Withdrawing the Vault consents (owner decision 3, 14 Dec 2026: "option A", recorded in
`Docs/orchestration/2026-12-14-owner-decisions-with-options.md`).

- Withdrawing **storing** withdraws forwarding too (forwarding files into the Vault, so it cannot outlive it),
  stops forwarding at once (every address revoked, saved PDF passwords and held mail files removed) and keeps
  the stored documents for ``GRACE`` so the user can take a copy, unless they ask to delete them now. When the
  grace ends with the consent still withdrawn, the hourly job erases the Vault through the existing deletion
  path (`privacy.delete_for_user`: rows removed, each file's key crypto-shredded and its object deleted from the
  store after commit). Agreeing again inside the grace stops the clock.
- Withdrawing **forwarding** alone only stops forwarding; the Vault stays.
- A **head-of-family change** asks the new head to agree again (owner, 14 Dec: hold, move, re-consent): the
  consents are withdrawn with surface ``head_change``, forwarding stops, and the Vault is held, never deleted.

The trail is the append-only consent records plus one `vault.erase` admin-audit row per erasure carrying only
counts, never a title, file name, subject or password.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.consent import ConsentRecord
from app.models.enums import ConsentAction, ConsentPurpose
from app.models.user import User
from app.models.vault import StatementInbox, StatementInboxItem, StatementPassword, StatementRequest, VaultDocument
from app.services.legal.consent import ConsentEvidence, latest_state, record_consent
from app.services.legal.registry import LegalDocument
from app.services.stored_objects import store
from app.services.vault import privacy

GRACE = timedelta(days=30)
SURFACE = "vault_withdraw"
HEAD_CHANGE_SURFACE = "head_change"
STORING, FORWARDING = ConsentPurpose.VAULT_STORING, ConsentPurpose.VAULT_FORWARDING


class NotGiven(Exception):
    """The consent being withdrawn is not currently given (409 not_given)."""


class NotWithdrawn(Exception):
    """Delete-now needs the user's own storing withdrawal (409 not_withdrawn)."""


class ConsentWithdrawn(Exception):
    """A document reached filing after the storing consent was withdrawn (403 consent_required)."""


@dataclass(frozen=True)
class Status:
    storing: str  # "given" | "withdrawn" | "none"
    forwarding: str
    withdrawn_at: datetime | None
    delete_after: datetime | None
    documents_left: int
    on_hold: bool


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _given(row: ConsentRecord | None) -> bool:
    return row is not None and row.action == ConsentAction.GIVEN


def _word(row: ConsentRecord | None) -> str:
    return "none" if row is None else "given" if row.action == ConsentAction.GIVEN else "withdrawn"


def _lock(db: Session, user_id) -> None:
    # One account's consent changes and erasures are serialized (two tabs, or the hourly job), and with
    # uploads, which take the same lock in storage.check_room before filing.
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())


def _lock_inboxes(db: Session, user_id) -> None:
    # Taken BEFORE the account lock: the inbound worker locks its inbox (inbox.accept) and then the account
    # (check_room), so the same order here cannot deadlock with a statement arriving at that moment.
    db.scalars(select(StatementInbox.id).where(StatementInbox.user_id == user_id).with_for_update()).all()


def refuse_if_withdrawn(db: Session, user_id) -> None:
    """Called by documents.file_document under the account lock, so an upload whose consent check ran just
    before a withdrawal committed cannot slip a new document in afterwards."""
    if storing_withdrawn(db, user_id):
        raise ConsentWithdrawn()


def _record(db: Session, user_id, rows: list[ConsentRecord], *, surface: str, evidence: ConsentEvidence, now: datetime):
    # A withdrawal names the exact text that was agreed to (version and hash of the GIVEN row), not whatever
    # is published today: the published text may have changed, or been unpublished, since.
    documents = [LegalDocument(row.document_type, row.document_version, "", (row.purpose_code,), "", row.document_sha256)
                 for row in rows]
    record_consent(db, user_id=user_id, documents=documents, action=ConsentAction.WITHDRAWN, surface=surface,
                   evidence=evidence, recorded_at=now)


def _stop_forwarding(db: Session, user_id, now: datetime) -> None:
    for box in db.scalars(select(StatementInbox).where(StatementInbox.user_id == user_id,
                                                       StatementInbox.status != "revoked").with_for_update()):
        box.status, box.revoked_at, box.gmail_code_enc, box.gmail_code_at = "revoked", now, None, None


def _forget_mail_secrets(db: Session, user_id) -> None:
    for row in db.scalars(select(StatementPassword).where(StatementPassword.user_id == user_id)).all():
        row.password_enc = ""
        db.delete(row)
    for item in db.scalars(select(StatementInboxItem).where(StatementInboxItem.user_id == user_id,
                                                            StatementInboxItem.held_object_id.is_not(None))):
        store.delete(db, item.held_object_id, user_id=user_id)
        item.held_object_id, item.name_enc = None, None


def _documents_left(db: Session, user_id) -> int:
    return db.scalar(select(func.count()).select_from(VaultDocument).where(
        VaultDocument.user_id == user_id, VaultDocument.deleted_at.is_(None)))


def _has_vault_data(db: Session, user_id) -> bool:
    return any(db.scalar(select(model.id).where(model.user_id == user_id).limit(1)) is not None
               for model in (VaultDocument, StatementInboxItem, StatementInbox, StatementPassword, StatementRequest))


def _erase(db: Session, user_id, *, trigger: str) -> int:
    from app.services.admin.audit import audit_system

    count = _documents_left(db, user_id)
    privacy.delete_for_user(db, user_id)
    audit_system(db, "vault.erase", "vault_documents", after={"user_id": str(user_id), "documents": count, "trigger": trigger},
                 reason="Vault storing consent withdrawn")
    return count


def storing_withdrawn(db: Session, user_id) -> bool:
    row = latest_state(db, user_id).get(STORING)
    return row is not None and row.action == ConsentAction.WITHDRAWN


def on_hold(db: Session, user_id) -> bool:
    row = latest_state(db, user_id).get(STORING)
    return row is not None and row.action == ConsentAction.WITHDRAWN and row.surface == HEAD_CHANGE_SURFACE


def status(db: Session, *, user_id, now: datetime) -> Status:
    state = latest_state(db, user_id)
    storing, forwarding = state.get(STORING), state.get(FORWARDING)
    left = _documents_left(db, user_id)
    withdrawn_at = _utc(storing.recorded_at) if storing is not None and storing.action == ConsentAction.WITHDRAWN else None
    own = withdrawn_at is not None and storing.surface == SURFACE
    return Status(storing=_word(storing), forwarding=_word(forwarding), withdrawn_at=withdrawn_at,
                  delete_after=withdrawn_at + GRACE if own and left else None, documents_left=left,
                  on_hold=withdrawn_at is not None and storing.surface == HEAD_CHANGE_SURFACE)


def withdraw(db: Session, *, user_id, key: str, delete_now: bool, evidence: ConsentEvidence, now: datetime) -> Status:
    """Never commits: the caller commits, and only then are files deleted from the object store."""
    purpose = ConsentPurpose(key)
    if purpose not in (STORING, FORWARDING):
        raise ValueError("Not a Vault consent")
    _lock_inboxes(db, user_id)
    _lock(db, user_id)
    state = latest_state(db, user_id)
    if not _given(state.get(purpose)):
        raise NotGiven(key)
    rows = [state[purpose]]
    if purpose == STORING and _given(state.get(FORWARDING)):
        rows.append(state[FORWARDING])
    _record(db, user_id, rows, surface=SURFACE, evidence=evidence, now=now)
    _stop_forwarding(db, user_id, now)
    if purpose == STORING:
        _forget_mail_secrets(db, user_id)
        if delete_now:
            _erase(db, user_id, trigger="withdrawn_delete_now")
    db.flush()
    return status(db, user_id=user_id, now=now)


def delete_now(db: Session, *, user_id, now: datetime) -> int:
    """Erase the Vault during the grace period of the user's own storing withdrawal. Never commits."""
    _lock(db, user_id)
    row = latest_state(db, user_id).get(STORING)
    if row is None or row.action != ConsentAction.WITHDRAWN or row.surface != SURFACE:
        raise NotWithdrawn()
    return _erase(db, user_id, trigger="withdrawn_delete_now")


def purge_due(db: Session, now: datetime) -> int:
    """Hourly: erase every Vault whose own storing withdrawal is older than GRACE and still the latest choice."""
    cutoff = _utc(now) - GRACE
    candidates = db.scalars(select(ConsentRecord.user_id).where(
        ConsentRecord.purpose_code == STORING, ConsentRecord.action == ConsentAction.WITHDRAWN,
        ConsentRecord.surface == SURFACE).distinct()).all()
    erased = 0
    for user_id in candidates:
        if not _has_vault_data(db, user_id):
            continue
        _lock(db, user_id)
        row = latest_state(db, user_id).get(STORING)
        if row is None or row.action != ConsentAction.WITHDRAWN or row.surface != SURFACE or _utc(row.recorded_at) > cutoff:
            continue
        _erase(db, user_id, trigger="withdrawn_grace_ended")
        erased += 1
    db.flush()
    return erased


def on_head_change(db: Session, *, user_id, evidence: ConsentEvidence, now: datetime) -> None:
    """The new head must agree again; the old head's Vault is held (never erased by this). Never commits.

    A storing consent the user had already withdrawn is left as it is, so its deletion clock keeps running."""
    state = latest_state(db, user_id)
    rows = [state[p] for p in (STORING, FORWARDING) if _given(state.get(p))]
    if not rows:
        return
    _record(db, user_id, rows, surface=HEAD_CHANGE_SURFACE, evidence=evidence, now=now)
    _stop_forwarding(db, user_id, now)
    db.flush()
