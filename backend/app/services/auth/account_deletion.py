import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from sqlalchemy import or_, select

from app.models.account_deletion import AccountDeletionSurvey
from app.models.admin_modules import AdminNote, PrivacyRequest
from app.models.analytics import AnalyticsRecomputeStatus, AnalyticsSection
from app.models.auth import (
    AuthIdentity,
    ContactChangeEvent,
    HeadChangeRequest,
    OtpRequest,
    PendingIdentityVerification,
    Session as SessionModel,
)
from app.models.enums import AuthIdentityProvider, ConsentAction
from app.models.folio import Folio
from app.models.imports import Import
from app.services.import_.preview_store import PREVIEW_STATUSES, discard_member_reviews
from app.models.member_history import HouseholdMemberMerge, HouseholdMemberNameChange
from app.models.snapshot import PortfolioSnapshot
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.analytics.recompute import bump_recompute_generation
from app.services.import_.file_storage import FileStorage, default_file_storage
from app.services.contacts.privacy import delete_for_user as delete_contacts_for_user
from app.services.legal.consent import ConsentEvidence, record_consent
from app.services.legal.registry import current_documents
from app.services.notifications.cleanup import delete_for_user as delete_notifications_for_user
from app.services.tax.profiles import delete_for_user as delete_tax_profiles_for_user
from app.services.stored_objects.store import delete_all_for_user

logger = logging.getLogger(__name__)

DELETION_GRACE_PERIOD = timedelta(days=30)


def schedule_account_deletion(
    db: Session,
    user: User,
    *,
    reason: str,
    feedback: str | None = None,
    now: datetime | None = None,
    evidence: ConsentEvidence | None = None,
) -> datetime:
    requested_at = now or datetime.now(timezone.utc)
    scheduled_at = requested_at + DELETION_GRACE_PERIOD
    db.add(
        AccountDeletionSurvey(
            reason=reason,
            feedback=feedback.strip() if feedback and feedback.strip() else None,
            created_at=requested_at,
        )
    )
    user.pending_deletion = True
    user.deletion_scheduled_at = scheduled_at
    # Scheduling deletion withdraws every purpose, for every document type --
    # including ones this user never consented to (a legacy account, or one
    # that never uploaded a CAS). Those extra WITHDRAWN rows are harmless and
    # keep the trail uniform: every deletion request reads the same way.
    record_consent(
        db,
        user_id=user.id,
        documents=list(current_documents().values()),
        action=ConsentAction.WITHDRAWN,
        surface="account_deletion",
        evidence=evidence or ConsentEvidence(ip_truncated=None, ip_hmac=None, user_agent=None, device_id=None),
        recorded_at=requested_at,
    )
    db.commit()
    return scheduled_at


def reactivate_account(db: Session, user: User) -> None:
    from app.services.admin.audit import _lock_writer, audit_system

    try:
        _lock_writer(db)
        user = db.scalar(select(User).where(User.id == user.id).with_for_update())
        user.pending_deletion = False
        user.deletion_scheduled_at = None
        requests = db.scalars(select(PrivacyRequest).where(PrivacyRequest.account_id == user.id,
            PrivacyRequest.kind == "erasure", PrivacyRequest.status == "in_grace").with_for_update())
        for row in requests:
            row.status, row.closed_at = "open", None
            row.record = {k:v for k,v in row.record.items() if k != "erasure_started_at"}
            row.record = {**row.record, "erasure_cancelled_at":datetime.now(timezone.utc).isoformat()}
            audit_system(db, "privacy.erasure_cancelled", str(row.id), after={"status":"open"},
                         reason="Account reactivated during deletion grace period")
        # The caller's consent rows commit atomically with reactivation and reconciliation.
        db.commit()
    except Exception:
        db.rollback()
        raise


def hard_delete_expired_accounts(
    db: Session, *, now: datetime | None = None, storage: FileStorage | None = None
) -> int:
    cutoff = now or datetime.now(timezone.utc)
    expired_users = (
        db.query(User)
        .filter(
            User.pending_deletion.is_(True),
            User.deletion_scheduled_at.is_not(None),
            User.deletion_scheduled_at <= cutoff,
        )
        .all()
    )

    file_references: set[str] = set()
    for user in expired_users:
        from app.services.assets.privacy import delete_for_user as delete_assets_for_user
        delete_assets_for_user(db, user.id)
        from app.services.vault.privacy import delete_for_user
        delete_for_user(db, user.id)
        delete_contacts_for_user(db, user.id)
        delete_notifications_for_user(db, user.id)
        delete_tax_profiles_for_user(db, user.id)
        from app.services.journal.lifecycle import delete_journal_for_user

        delete_journal_for_user(db, user.id)
        delete_all_for_user(db, user.id, storage=storage)
        # Make an already-running analytics worker stale in the same
        # transaction that removes the household graph.
        bump_recompute_generation(db, user.id)
        member_ids = [row[0] for row in db.query(HouseholdMember.id).filter_by(user_id=user.id).all()]
        if member_ids:
            discard_member_reviews(db, member_ids)
            file_references.update(
                ref
                for (ref,) in db.query(Import.file_reference)
                .filter(Import.household_member_id.in_(member_ids), Import.file_reference.isnot(None), Import.status.notin_(PREVIEW_STATUSES))
                .distinct()
                .all()
            )
            db.query(HouseholdMemberNameChange).filter(
                HouseholdMemberNameChange.household_member_id.in_(member_ids)
            ).delete(synchronize_session=False)
            import_ids = [row[0] for row in db.query(Import.id).filter(Import.household_member_id.in_(member_ids), Import.status.notin_(PREVIEW_STATUSES)).all()]
            if import_ids:
                db.query(Transaction).filter(Transaction.import_id.in_(import_ids)).delete(synchronize_session=False)
            db.query(Import).filter(Import.household_member_id.in_(member_ids)).delete(synchronize_session=False)
            db.query(PortfolioSnapshot).filter(PortfolioSnapshot.household_member_id.in_(member_ids)).delete(
                synchronize_session=False
            )
            db.query(AnalyticsSection).filter(AnalyticsSection.household_member_id.in_(member_ids)).delete(
                synchronize_session=False
            )
            db.query(Folio).filter(Folio.household_member_id.in_(member_ids)).delete(synchronize_session=False)

        db.query(HouseholdMemberMerge).filter_by(user_id=user.id).delete(synchronize_session=False)
        db.query(AnalyticsSection).filter_by(user_id=user.id).delete(synchronize_session=False)
        db.query(AnalyticsRecomputeStatus).filter_by(user_id=user.id).delete(synchronize_session=False)
        db.query(PendingIdentityVerification).filter_by(matched_user_id=user.id).delete(synchronize_session=False)
        db.query(SessionModel).filter_by(user_id=user.id).delete(synchronize_session=False)
        db.query(HeadChangeRequest).filter_by(user_id=user.id).delete(
            synchronize_session=False
        )
        db.query(ContactChangeEvent).filter_by(user_id=user.id).delete(synchronize_session=False)

        # otp_requests has no user_id FK -- OTPs are looked up by the raw
        # phone/email identifier (see services/auth/otp.py), so every
        # identifier this user ever verified must be collected from the
        # user row and their identities before those rows are gone.
        identifiers: set[str] = {user.phone_number}
        if user.email:
            identifiers.add(user.email)
        identities = db.query(AuthIdentity).filter_by(user_id=user.id).all()
        for identity in identities:
            if identity.provider in (AuthIdentityProvider.PHONE_OTP, AuthIdentityProvider.EMAIL_OTP):
                identifiers.add(identity.provider_subject)
            if identity.email:
                identifiers.add(identity.email)
        if identifiers:
            db.query(OtpRequest).filter(
                or_(OtpRequest.phone_number.in_(identifiers), OtpRequest.email.in_(identifiers))
            ).delete(synchronize_session=False)

        db.query(AuthIdentity).filter_by(user_id=user.id).delete(synchronize_session=False)
        db.query(HouseholdMember).filter_by(user_id=user.id).delete(synchronize_session=False)
        db.query(AdminNote).filter_by(account_id=user.id).delete(synchronize_session=False)
        db.delete(user)

    db.commit()
    # After commit (F15): a failed commit must not leave rows pointing at
    # deleted objects. One delete per distinct file -- a family CAS is shared
    # by several Import rows. A failure is logged, not raised: the account is
    # already gone and the bucket's 30-day lifecycle rule reaps the object.
    for reference in sorted(file_references):
        try:
            (storage if storage is not None else default_file_storage).delete(reference)
        except Exception:
            logger.exception("Could not delete stored CAS file %s during account deletion", reference)
    return len(expired_users)
