from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.models.user import User
from app.services.auth.account_deletion import (
    DELETION_GRACE_PERIOD,
    hard_delete_expired_accounts,
    reactivate_account,
    schedule_account_deletion,
)


def test_schedule_account_deletion_records_anonymous_survey_and_five_day_deadline(db_session):
    from app.models.account_deletion import AccountDeletionSurvey

    now = datetime(2026, 9, 11, 8, 0, tzinfo=timezone.utc)
    user = User(phone_number="+919100000001", created_at=now)
    db_session.add(user)
    db_session.flush()

    scheduled_at = schedule_account_deletion(
        db_session,
        user,
        reason="missing_feature",
        feedback="I need capital-gains reports.",
        now=now,
    )

    assert user.pending_deletion is True
    assert scheduled_at == now + timedelta(days=30)
    persisted_deadline = user.deletion_scheduled_at
    if persisted_deadline.tzinfo is None:  # SQLite drops timezone metadata on reload.
        persisted_deadline = persisted_deadline.replace(tzinfo=timezone.utc)
    assert persisted_deadline == scheduled_at
    survey = db_session.query(AccountDeletionSurvey).one()
    assert survey.reason == "missing_feature"
    assert survey.feedback == "I need capital-gains reports."


def test_reactivate_account_clears_pending_deletion_without_other_side_effects(db_session):
    now = datetime(2026, 9, 11, 8, 0, tzinfo=timezone.utc)
    user = User(
        phone_number="+919100000002",
        created_at=now,
        pending_deletion=True,
        deletion_scheduled_at=now + timedelta(days=5),
    )
    db_session.add(user)
    db_session.commit()

    reactivate_account(db_session, user)

    assert user.pending_deletion is False
    assert user.deletion_scheduled_at is None
    assert db_session.get(User, user.id) is user


def test_hard_delete_removes_expired_household_and_preserves_anonymous_survey(db_session, monkeypatch):
    from app.models.account_deletion import AccountDeletionSurvey
    from app.models.analytics import AnalyticsRecomputeStatus, AnalyticsSection
    from app.models.auth import AuthIdentity, OtpRequest, PendingIdentityVerification, Session
    from app.models.enums import AuthIdentityProvider, ImportStatus, PlanType, Relationship, TransactionType
    from app.models.folio import Folio
    from app.models.imports import Import
    from app.models.reference import Scheme
    from app.models.snapshot import PortfolioSnapshot
    from app.models.transaction import Transaction
    from app.models.user import HouseholdMember
    from app.services.analytics.recompute import bump_recompute_generation as real_bump
    import app.services.auth.account_deletion as account_deletion_service

    now = datetime(2026, 9, 20, 8, 0, tzinfo=timezone.utc)
    user = User(
        phone_number="+919100000003",
        created_at=now - timedelta(days=30),
        pending_deletion=True,
        deletion_scheduled_at=now - timedelta(seconds=1),
    )
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(
        user_id=user.id,
        name="Alice",
        relationship=Relationship.SELF,
        created_at=user.created_at,
    )
    db_session.add(member)
    db_session.flush()
    scheme = Scheme(amfi_code="HARD-DELETE", name="Delete Fund", amc_name="AMC", sebi_category="Equity")
    db_session.add(scheme)
    db_session.flush()
    import_record = Import(
        household_member_id=member.id,
        status=ImportStatus.IMPORT_SUCCESSFUL,
        uploaded_at=user.created_at,
    )
    folio = Folio(
        household_member_id=member.id,
        scheme_id=scheme.id,
        folio_number="DELETE-ME",
        plan_type=PlanType.DIRECT,
    )
    db_session.add_all([import_record, folio])
    db_session.flush()
    db_session.add_all([
        AuthIdentity(
            user_id=user.id,
            provider=AuthIdentityProvider.PHONE_OTP,
            provider_subject=user.phone_number,
            identifier_verified_at=user.created_at,
            created_at=user.created_at,
            last_used_at=user.created_at,
        ),
        Session(
            user_id=user.id,
            session_token_hash="hash",
            auth_method=AuthIdentityProvider.PHONE_OTP,
            created_at=user.created_at,
            expires_at=now + timedelta(days=1),
            last_active_at=user.created_at,
        ),
        PendingIdentityVerification(
            provider=AuthIdentityProvider.EMAIL_OTP,
            provider_subject="pending@example.com",
            email="pending@example.com",
            email_verified=True,
            matched_user_id=user.id,
            token_hash="pending-hash",
            expires_at=now + timedelta(hours=1),
            created_at=user.created_at,
        ),
        Transaction(
            folio_id=folio.id,
            import_id=import_record.id,
            type=TransactionType.PURCHASE,
            date=date(2026, 8, 1),
            amount=Decimal("100.00"),
            units=Decimal("10.000"),
            nav=Decimal("10.0000"),
        ),
        PortfolioSnapshot(
            household_member_id=member.id,
            snapshot_month=date(2026, 8, 1),
            total_value=Decimal("100.00"),
            computed_at=user.created_at,
        ),
        AnalyticsSection(
            user_id=user.id,
            scope_key=str(member.id),
            section="allocation",
            household_member_id=member.id,
            payload={"total_value": "100.00"},
            computed_at=user.created_at,
        ),
        AnalyticsSection(
            user_id=user.id,
            scope_key="combined",
            section="allocation",
            payload={"total_value": "100.00"},
            computed_at=user.created_at,
        ),
        AnalyticsRecomputeStatus(user_id=user.id, started_at=user.created_at, generation=4),
        AccountDeletionSurvey(reason="other", feedback="Leaving", created_at=user.created_at),
        OtpRequest(
            phone_number=user.phone_number,
            otp_hash="hash",
            expires_at=user.created_at + timedelta(minutes=5),
            created_at=user.created_at,
        ),
    ])
    db_session.commit()

    generation_bumped = False

    def observe_bump(db, user_id):
        nonlocal generation_bumped
        assert db.get(AnalyticsRecomputeStatus, user_id).generation == 4
        real_bump(db, user_id)
        assert db.get(AnalyticsRecomputeStatus, user_id).generation == 5
        generation_bumped = True

    monkeypatch.setattr(account_deletion_service, "bump_recompute_generation", observe_bump)

    deleted = hard_delete_expired_accounts(db_session, now=now)

    assert deleted == 1
    assert db_session.query(User).count() == 0
    assert db_session.query(HouseholdMember).count() == 0
    assert db_session.query(AuthIdentity).count() == 0
    assert db_session.query(Session).count() == 0
    assert db_session.query(PendingIdentityVerification).count() == 0
    assert db_session.query(Transaction).count() == 0
    assert db_session.query(Import).count() == 0
    assert db_session.query(Folio).count() == 0
    assert db_session.query(PortfolioSnapshot).count() == 0
    assert db_session.query(AnalyticsSection).count() == 0
    assert db_session.query(AnalyticsRecomputeStatus).count() == 0
    assert db_session.query(OtpRequest).count() == 0
    assert generation_bumped is True
    assert db_session.query(AccountDeletionSurvey).count() == 1
    assert db_session.query(Scheme).count() == 1


def test_hard_delete_removes_audit_rows_and_each_file_once(db_session):
    import uuid

    from app.models.enums import ImportStatus, NameChangeReason, Relationship
    from app.models.imports import Import
    from app.models.member_history import HouseholdMemberMerge, HouseholdMemberNameChange
    from app.models.user import HouseholdMember

    now = datetime(2026, 9, 20, 8, 0, tzinfo=timezone.utc)
    user = User(phone_number="+919100000077", created_at=now - timedelta(days=30),
                pending_deletion=True, deletion_scheduled_at=now - timedelta(seconds=1))
    db_session.add(user)
    db_session.flush()
    members = [
        HouseholdMember(user_id=user.id, name=n, relationship=r, created_at=user.created_at)
        for n, r in (("Me", Relationship.SELF), ("Sp", Relationship.SPOUSE))
    ]
    db_session.add_all(members)
    db_session.flush()
    group = uuid.uuid4()
    imports = [
        Import(household_member_id=m.id, status=ImportStatus.CONFIRMED, uploaded_at=now,
               upload_group_id=group, file_reference="u/shared.pdf", file_expires_at=now)
        for m in members
    ]
    imports.append(Import(household_member_id=members[0].id, status=ImportStatus.CONFIRMED, uploaded_at=now,
                          file_reference="u/solo.pdf", file_expires_at=now))
    db_session.add_all(imports)
    db_session.flush()
    db_session.add_all([
        HouseholdMemberNameChange(household_member_id=members[1].id, old_name="a", new_name="b",
                                  reason=NameChangeReason.USER_EDIT, import_id=imports[1].id, changed_at=now),
        HouseholdMemberMerge(user_id=user.id, kept_member_id=members[0].id, removed_member_id=uuid.uuid4(),
                             removed_member_name="Gone", folios_moved=1, transactions_dropped=0, merged_at=now),
    ])
    db_session.commit()

    deleted_refs: list[str] = []

    class Recorder:
        def save(self, key, data):  # pragma: no cover
            return key

        def read(self, reference):  # pragma: no cover
            return b""

        def delete(self, reference):
            # Called only after the rows are committed away.
            assert db_session.query(Import).count() == 0
            deleted_refs.append(reference)

    assert hard_delete_expired_accounts(db_session, now=now, storage=Recorder()) == 1

    assert sorted(deleted_refs) == ["u/shared.pdf", "u/solo.pdf"]
    assert db_session.query(HouseholdMemberNameChange).count() == 0
    assert db_session.query(HouseholdMemberMerge).count() == 0
    assert db_session.query(HouseholdMember).count() == 0


# ---------------------------------------------- Task 9: consent rows on deletion


def test_schedule_deletion_writes_withdrawn_rows(db_session):
    from app.models.consent import ConsentRecord
    from app.models.enums import ConsentAction
    from app.services.legal.consent import ConsentEvidence

    now = datetime(2026, 10, 1, 8, 0, tzinfo=timezone.utc)
    user = User(phone_number="+919100000091", created_at=now)
    db_session.add(user)
    db_session.commit()
    evidence = ConsentEvidence(ip_truncated="203.0.113.0", ip_hmac="h" * 64, user_agent="ua", device_id="dev")

    schedule_account_deletion(db_session, user, reason="other", now=now, evidence=evidence)

    rows = db_session.query(ConsentRecord).filter_by(user_id=user.id).all()
    assert {r.action for r in rows} == {ConsentAction.WITHDRAWN}
    assert {r.purpose_code.value for r in rows} == {
        "service_agreement",
        "account_and_authentication",
        "portfolio_tracking_analytics",
        "cas_pan_processing",
    }
    assert {r.surface for r in rows} == {"account_deletion"}
    assert {r.ip_truncated for r in rows} == {"203.0.113.0"}


def test_schedule_deletion_without_evidence_still_writes_withdrawn_rows(db_session):
    from app.models.consent import ConsentRecord

    now = datetime(2026, 10, 1, 8, 0, tzinfo=timezone.utc)
    user = User(phone_number="+919100000092", created_at=now)
    db_session.add(user)
    db_session.commit()

    schedule_account_deletion(db_session, user, reason="other", now=now)

    rows = db_session.query(ConsentRecord).filter_by(user_id=user.id).all()
    assert len(rows) == 4
    assert {r.ip_truncated for r in rows} == {None}


def test_hard_delete_keeps_consent_rows(db_session):
    from app.models.consent import ConsentRecord
    from app.models.enums import ConsentAction, ConsentDocumentType
    from app.services.legal.consent import ConsentEvidence, record_consent
    from app.services.legal.registry import current_document

    now = datetime(2026, 10, 1, 8, 0, tzinfo=timezone.utc)
    user = User(phone_number="+919100000093", created_at=now)
    db_session.add(user)
    db_session.flush()
    uid = user.id
    record_consent(
        db_session,
        user_id=uid,
        documents=[current_document(ConsentDocumentType.TERMS_OF_SERVICE)],
        action=ConsentAction.GIVEN,
        surface="signup_phone",
        evidence=ConsentEvidence(None, None, None, None),
        recorded_at=now,
    )
    db_session.commit()

    schedule_account_deletion(db_session, user, reason="other", now=now)
    deleted = hard_delete_expired_accounts(db_session, now=now + DELETION_GRACE_PERIOD + timedelta(seconds=1))

    assert deleted == 1
    assert db_session.query(User).filter_by(id=uid).first() is None
    assert db_session.query(ConsentRecord).filter_by(user_id=uid).count() >= 1
    assert db_session.query(ConsentRecord).filter_by(user_id=uid, action=ConsentAction.GIVEN).count() == 1



def test_hard_delete_discards_member_review_and_memory(db_session):
    import uuid
    from tests.services.import_.test_deletion import _world, _preview_for, FakeStorage
    from app.services.import_.service import _preview_sessions
    from app.models.imports import Import
    w = _world(db_session)
    sid = _preview_for(db_session,w["me"])
    w["user"].pending_deletion = True
    w["user"].deletion_scheduled_at = datetime.now(timezone.utc)-timedelta(days=1)
    db_session.commit()
    assert hard_delete_expired_accounts(db_session,storage=FakeStorage()) == 1
    assert sid not in _preview_sessions
    assert db_session.get(Import,uuid.UUID(sid)) is None


def test_account_erasure_removes_admin_notes(db_session):
    from app.models.admin import AdminUser
    from app.models.admin_modules import AdminNote
    now = datetime.now(timezone.utc)
    user = User(phone_number="+919100005555", created_at=now, pending_deletion=True, deletion_scheduled_at=now-timedelta(days=1))
    admin = AdminUser(name="Ops", email="notes@example.test", role="ops", status="active")
    db_session.add_all([user, admin])
    db_session.flush()
    db_session.add(AdminNote(account_id=user.id, by_admin_id=admin.id, note="Invented support note"))
    db_session.commit()
    assert hard_delete_expired_accounts(db_session, now=now) == 1
    assert db_session.query(AdminNote).count() == 0
    assert db_session.query(User).count() == 0


def test_erasure_keeps_consent_and_removes_vault_notifications_and_admin_notes(db_session, tmp_path):
    from pathlib import Path

    from app.models.admin import AdminUser
    from app.models.admin_modules import AdminNote
    from app.models.consent import ConsentRecord
    from app.models.notifications import Notification, NotificationDelivery, NotificationPreference
    from app.models.stored_objects import StoredObject
    from app.services.import_.file_storage import LocalFileStorage
    from app.services.stored_objects import store

    now = datetime.now(timezone.utc)
    user = User(phone_number="+919100005556", created_at=now)
    admin = AdminUser(name="Invented Ops", email="erasure@example.test", role="ops", status="active")
    db_session.add_all([user, admin])
    db_session.flush()
    uid = user.id
    storage = LocalFileStorage(str(tmp_path))
    obj = store.put(db_session, owner_user_id=uid,
                    data=(Path(__file__).parents[2] / "fixtures/vault/invented_soa.pdf").read_bytes(),
                    name="invented_soa.pdf", mime="application/pdf", kind="vault_document", storage=storage)
    reference = obj.storage_ref
    db_session.add_all([
        AdminNote(account_id=uid, by_admin_id=admin.id, note="Invented note"),
        Notification(account_id=uid, kind="security_account", title="Invented", body="Invented", dedupe_key="erase"),
        NotificationDelivery(account_id=uid, kind="security_account", channel="email", dedupe_key="erase"),
        NotificationPreference(account_id=uid, kind="*", channel="*", on=True),
    ])
    schedule_account_deletion(db_session, user, reason="other", now=now)
    consent_ids = {row.id for row in db_session.query(ConsentRecord).filter_by(user_id=uid)}
    assert consent_ids
    assert storage.read(reference)

    assert hard_delete_expired_accounts(db_session, now=now + DELETION_GRACE_PERIOD, storage=storage) == 1

    for model in (User, StoredObject, AdminNote, Notification, NotificationDelivery, NotificationPreference):
        assert db_session.query(model).count() == 0
    assert {row.id for row in db_session.query(ConsentRecord).filter_by(user_id=uid)} == consent_ids
    assert not (tmp_path / reference).exists()
