"""Vault consent withdrawal (owner decision 3 of 14 Dec 2026, "option A").

Withdrawing the storing consent stops forwarding at once, keeps the stored documents for 30 days (or deletes
them now when the user asks), then erases them through the existing Vault deletion path. A head-of-family
change asks the new head to agree again and holds the old head's Vault, never deleting it.
"""
import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.admin import AdminAuditLog, AdminUser
from app.models.admin_modules import ContentVersion
from app.models.consent import ConsentRecord
from app.models.enums import ConsentAction, ConsentPurpose
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember, User
from app.models.vault import StatementInbox, StatementInboxItem, StatementPassword, StatementRequest, VaultDocument
from app.services.admin import content
from app.services.import_.file_storage import S3FileStorage
from app.services.legal.consent import ConsentEvidence, latest_state
from app.services.stored_objects import store
from app.services.vault import consent as vault_consent
from app.services.vault import inbox, withdrawal
from app.services.vault.documents import file_document, list_documents

NOW = datetime(2026, 12, 16, 6, 0, tzinfo=timezone.utc)
EVIDENCE = ConsentEvidence(ip_truncated="203.0.113.0", ip_hmac=None, user_agent="pytest", device_id=None)


class FakeS3Client:
    """Stands in for boto3: records every object-store call."""

    def __init__(self):
        self.objects, self.deleted = {}, []

    def put_object(self, *, Bucket, Key, Body):
        self.objects[(Bucket, Key)] = Body

    def get_object(self, *, Bucket, Key):
        body = self.objects[(Bucket, Key)]
        return {"Body": type("Body", (), {"read": lambda self: body})()}

    def delete_object(self, *, Bucket, Key):
        self.deleted.append((Bucket, Key))
        self.objects.pop((Bucket, Key), None)


@pytest.fixture
def s3(monkeypatch):
    storage = S3FileStorage.__new__(S3FileStorage)
    storage._bucket_name, storage._client = "vault-test-bucket", FakeS3Client()
    monkeypatch.setattr(store, "vault_file_storage", storage)
    return storage._client


@pytest.fixture
def account(db_session, s3, monkeypatch):
    monkeypatch.setattr(inbox, "configured_domain", lambda: "vault.example.test")
    user = User(phone_number="+919100009901", created_at=NOW)
    other = User(phone_number="+919100009902", created_at=NOW)
    db_session.add_all([user, other])
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Invented Holder", created_at=NOW)
    other_member = HouseholdMember(user_id=other.id, name="Invented Neighbour", created_at=NOW)
    actor = AdminUser(name="Invented Owner", email="withdraw@example.test", role="owner", status="active")
    db_session.add_all([member, other_member, actor])
    db_session.flush()
    content.seed_consents(db_session, actor)
    for row in db_session.scalars(select(ContentVersion).where(ContentVersion.key.in_(["vault_storing", "vault_forwarding"]))):
        content.approve(db_session, actor, row.id, reason="Owner approved wording")
        content.publish(db_session, actor, row.id, reason="Owner approved wording")
    db_session.commit()
    return user, member, other, other_member


def give(db, user, *keys, at=NOW - timedelta(days=60)):
    for key in keys or ("vault_storing", "vault_forwarding"):
        vault_consent.give(db, user_id=user.id, key=key, version=vault_consent.current_document(db, key).version,
                           evidence=EVIDENCE, now=at)
    db.flush()


def keep(db, user, member, data=b"invented statement image"):
    return file_document(db, user_id=user.id, member_id=member.id, data=data, name="photo.png", mime="image/png",
                         kind="other", source="upload", title="Invented document")


def forwarding_setup(db, user, member):
    box = inbox.ensure_inbox(db, user_id=user.id)
    held = store.put(db, owner_user_id=user.id, data=b"invented held file", name="forwarded.pdf",
                     mime="application/pdf", kind="vault_document")
    item = StatementInboxItem(inbox_id=box.id, user_id=user.id, received_at=NOW - timedelta(hours=1),
                              sender_domain="camsonline.com", sender_masked="s***@camsonline.com",
                              subject="Invented subject", outcome="needs_password", reasons=[],
                              held_object_id=held.id, held_until=NOW + timedelta(hours=10))
    password = StatementPassword(user_id=user.id, member_id=member.id, registrar="cams",
                                 sender_domain="camsonline.com", password_enc="invented ciphertext")
    db.add_all([item, password])
    db.flush()
    return box, held, item


def state(db, user, purpose):
    return latest_state(db, user.id).get(ConsentPurpose(purpose))


def test_withdrawing_storing_stops_forwarding_now_and_keeps_documents_for_30_days(db_session, account, s3):
    user, member, _, _ = account
    give(db_session, user)
    doc = keep(db_session, user, member)
    box, held, _ = forwarding_setup(db_session, user, member)
    before = db_session.query(ConsentRecord).count()
    db_session.commit()

    result = withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False,
                                 evidence=EVIDENCE, now=NOW)
    db_session.commit()

    # Append-only: two new WITHDRAWN rows (storing and the forwarding that depends on it), nothing rewritten.
    assert db_session.query(ConsentRecord).count() == before + 2
    assert state(db_session, user, "vault_storing").action == ConsentAction.WITHDRAWN
    assert state(db_session, user, "vault_forwarding").action == ConsentAction.WITHDRAWN
    assert state(db_session, user, "vault_storing").surface == withdrawal.SURFACE
    # Forwarding stops at once: the address is revoked, saved PDF passwords and held mail files are gone.
    assert db_session.get(StatementInbox, box.id).status == "revoked"
    assert db_session.query(StatementPassword).filter_by(user_id=user.id).count() == 0
    assert db_session.get(StoredObject, held.id).deleted_at is not None
    # The documents stay for the grace period so the user can download a copy.
    assert [d.id for d in list_documents(db_session, user_id=user.id, member_id=None, kind=None)] == [doc.id]
    assert result.delete_after == NOW + timedelta(days=30)
    assert result.documents_left == 1 and result.storing == "withdrawn" and result.forwarding == "withdrawn"


def test_the_old_forwarding_address_no_longer_accepts_mail(db_session, account):
    user, member, _, _ = account
    give(db_session, user)
    box = inbox.ensure_inbox(db_session, user_id=user.id)
    db_session.commit()
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    inbound = inbox.Inbound(f"statements+{box.token}@vault.example.test", "service@camsonline.com", "Statement",
                            ("camsonline.com",), True, True, "mail/invented")
    assert inbox.accept(db_session, inbound, NOW) == (None, ["revoked"])


def test_delete_now_erases_rows_and_object_store_files_and_keeps_an_audit_without_content(db_session, account, s3):
    user, member, other, other_member = account
    give(db_session, user)
    docs = [keep(db_session, user, member, data=f"invented file {i}".encode()) for i in range(2)]
    forwarding_setup(db_session, user, member)
    neighbour = keep(db_session, other, other_member)
    refs = [db_session.get(StoredObject, d.stored_object_id).storage_ref for d in docs]
    object_ids = [d.stored_object_id for d in docs]
    db_session.commit()
    assert all(("vault-test-bucket", ref) in s3.objects for ref in refs)

    result = withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=True,
                                 evidence=EVIDENCE, now=NOW)
    db_session.commit()

    # Not a soft delete: the rows are gone and each file key is crypto-shredded and deleted from the store.
    assert db_session.query(VaultDocument).filter_by(user_id=user.id).count() == 0
    assert db_session.query(StatementInboxItem).filter_by(user_id=user.id).count() == 0
    assert db_session.query(StatementInbox).filter_by(user_id=user.id).count() == 0
    for object_id in object_ids:
        obj = db_session.get(StoredObject, object_id)
        assert obj.wrapped_key is None and obj.storage_ref is None and obj.deleted_at is not None
    assert all(("vault-test-bucket", ref) in s3.deleted for ref in refs)
    assert result.documents_left == 0 and result.delete_after is None
    # Another family's Vault is untouched.
    assert db_session.get(VaultDocument, neighbour.id) is not None
    # The audit row says what happened, never what the documents were.
    row = db_session.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "vault.erase")).one()
    text = json.dumps(row.after) + row.target + row.reason
    assert row.after == {"user_id": str(user.id), "documents": 2, "trigger": "withdrawn_delete_now"}
    assert "Invented document" not in text and "photo.png" not in text and "Invented subject" not in text
    # The consent trail is kept.
    assert db_session.query(ConsentRecord).filter_by(user_id=user.id).count() >= 4


def test_a_rolled_back_withdrawal_deletes_no_file(db_session, account, s3):
    user, member, _, _ = account
    give(db_session, user)
    doc = keep(db_session, user, member)
    db_session.commit()
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=True, evidence=EVIDENCE, now=NOW)
    db_session.rollback()
    assert s3.deleted == []
    assert db_session.get(VaultDocument, doc.id) is not None
    assert state(db_session, user, "vault_storing").action == ConsentAction.GIVEN


def test_delete_now_later_in_the_grace_period(db_session, account, s3):
    user, member, _, _ = account
    give(db_session, user, "vault_storing")
    keep(db_session, user, member)
    db_session.commit()
    with pytest.raises(withdrawal.NotWithdrawn):
        withdrawal.delete_now(db_session, user_id=user.id, now=NOW)
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    assert withdrawal.delete_now(db_session, user_id=user.id, now=NOW + timedelta(days=3)) == 1
    db_session.commit()
    assert db_session.query(VaultDocument).filter_by(user_id=user.id).count() == 0
    assert len(s3.deleted) == 1


def test_withdrawing_what_was_never_given_records_nothing(db_session, account):
    user, _, _, _ = account
    with pytest.raises(withdrawal.NotGiven):
        withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    give(db_session, user, "vault_storing")
    db_session.commit()
    with pytest.raises(withdrawal.NotGiven):
        withdrawal.withdraw(db_session, user_id=user.id, key="vault_forwarding", delete_now=False, evidence=EVIDENCE, now=NOW)
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    count = db_session.query(ConsentRecord).count()
    with pytest.raises(withdrawal.NotGiven):
        withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    assert db_session.query(ConsentRecord).count() == count


def test_withdrawing_forwarding_only_keeps_the_vault(db_session, account, s3):
    user, member, _, _ = account
    give(db_session, user)
    doc = keep(db_session, user, member)
    box, held, _ = forwarding_setup(db_session, user, member)
    db_session.commit()
    result = withdrawal.withdraw(db_session, user_id=user.id, key="vault_forwarding", delete_now=False,
                                 evidence=EVIDENCE, now=NOW)
    db_session.commit()
    assert state(db_session, user, "vault_storing").action == ConsentAction.GIVEN
    assert state(db_session, user, "vault_forwarding").action == ConsentAction.WITHDRAWN
    assert db_session.get(StatementInbox, box.id).status == "revoked"
    assert db_session.get(VaultDocument, doc.id).deleted_at is None
    assert db_session.query(StatementPassword).filter_by(user_id=user.id).count() == 1
    assert result.delete_after is None and s3.deleted == []
    with pytest.raises(withdrawal.NotWithdrawn):
        withdrawal.delete_now(db_session, user_id=user.id, now=NOW)


def test_hourly_purge_erases_only_after_30_days_and_only_while_still_withdrawn(db_session, account, s3):
    user, member, other, other_member = account
    give(db_session, user)
    give(db_session, other)
    keep(db_session, user, member)
    keep(db_session, other, other_member)
    db_session.add(StatementRequest(user_id=user.id, member_id=member.id, registrar="cams", folio_ids=[],
                                    requested_at=NOW - timedelta(days=40), status="arrived"))
    db_session.commit()
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    withdrawal.withdraw(db_session, user_id=other.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    # The other user agrees again inside the 30 days: nothing of theirs may be erased.
    give(db_session, other, "vault_storing", at=NOW + timedelta(days=10))
    db_session.commit()

    assert withdrawal.purge_due(db_session, NOW + timedelta(days=29, hours=23)) == 0
    db_session.commit()
    assert db_session.query(VaultDocument).filter_by(user_id=user.id).count() == 1

    assert withdrawal.purge_due(db_session, NOW + timedelta(days=30, minutes=1)) == 1
    db_session.commit()
    assert db_session.query(VaultDocument).filter_by(user_id=user.id).count() == 0
    assert db_session.query(StatementRequest).filter_by(user_id=user.id).count() == 0
    assert db_session.query(VaultDocument).filter_by(user_id=other.id).count() == 1
    assert len(s3.deleted) == 1
    row = db_session.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "vault.erase")).one()
    assert row.after["trigger"] == "withdrawn_grace_ended"
    # Idempotent: a second run finds nothing left.
    assert withdrawal.purge_due(db_session, NOW + timedelta(days=31)) == 0


def test_agreeing_again_after_withdrawal_gives_a_fresh_consent_and_a_new_address(db_session, account):
    user, member, _, _ = account
    give(db_session, user)
    old = inbox.ensure_inbox(db_session, user_id=user.id)
    keep(db_session, user, member)
    db_session.commit()
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    give(db_session, user, at=NOW + timedelta(days=2))
    db_session.commit()
    assert state(db_session, user, "vault_storing").action == ConsentAction.GIVEN
    assert inbox.has_consent(db_session, user.id) and inbox.has_consent(db_session, user.id, "vault_storing")
    new = inbox.ensure_inbox(db_session, user_id=user.id)
    assert new.id != old.id and new.token != old.token
    status = withdrawal.status(db_session, user_id=user.id, now=NOW + timedelta(days=2))
    assert status.storing == "given" and status.delete_after is None


def test_head_change_asks_the_new_head_again_and_holds_the_vault_without_deleting(db_session, account, s3):
    user, member, _, _ = account
    give(db_session, user)
    doc = keep(db_session, user, member)
    box = inbox.ensure_inbox(db_session, user_id=user.id)
    db_session.commit()
    withdrawal.on_head_change(db_session, user_id=user.id, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    assert state(db_session, user, "vault_storing").action == ConsentAction.WITHDRAWN
    assert state(db_session, user, "vault_storing").surface == "head_change"
    assert state(db_session, user, "vault_forwarding").action == ConsentAction.WITHDRAWN
    assert db_session.get(StatementInbox, box.id).status == "revoked"
    assert withdrawal.on_hold(db_session, user.id)
    status = withdrawal.status(db_session, user_id=user.id, now=NOW)
    assert status.on_hold and status.delete_after is None
    # A hold is never a deletion, however long it lasts.
    assert withdrawal.purge_due(db_session, NOW + timedelta(days=400)) == 0
    assert db_session.get(VaultDocument, doc.id).deleted_at is None and s3.deleted == []
    with pytest.raises(withdrawal.NotWithdrawn):
        withdrawal.delete_now(db_session, user_id=user.id, now=NOW)
    # The new head agrees: the hold ends and the documents are theirs to use.
    give(db_session, user, "vault_storing", at=NOW + timedelta(days=2))
    db_session.commit()
    assert not withdrawal.on_hold(db_session, user.id)


def test_head_change_after_the_user_withdrew_keeps_the_deletion_clock(db_session, account, s3):
    user, member, _, _ = account
    give(db_session, user)
    keep(db_session, user, member)
    db_session.commit()
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    count = db_session.query(ConsentRecord).count()
    withdrawal.on_head_change(db_session, user_id=user.id, evidence=EVIDENCE, now=NOW + timedelta(days=5))
    db_session.commit()
    assert db_session.query(ConsentRecord).count() == count
    assert not withdrawal.on_hold(db_session, user.id)
    assert withdrawal.purge_due(db_session, NOW + timedelta(days=31)) == 1


def test_head_change_with_no_vault_consent_records_nothing(db_session, account):
    user, _, _, _ = account
    withdrawal.on_head_change(db_session, user_id=user.id, evidence=EVIDENCE, now=NOW)
    assert db_session.query(ConsentRecord).count() == 0
    assert not withdrawal.on_hold(db_session, user.id)


def test_storing_withdrawn_is_only_true_after_a_withdrawal(db_session, account):
    user, _, _, _ = account
    assert not withdrawal.storing_withdrawn(db_session, user.id)
    give(db_session, user, "vault_storing")
    assert not withdrawal.storing_withdrawn(db_session, user.id)
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    assert withdrawal.storing_withdrawn(db_session, user.id)


def test_withdrawal_logs_no_secret_or_document_text(db_session, account, caplog):
    user, member, _, _ = account
    give(db_session, user)
    keep(db_session, user, member)
    forwarding_setup(db_session, user, member)
    db_session.commit()
    with caplog.at_level("DEBUG"):
        withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=True, evidence=EVIDENCE, now=NOW)
        db_session.commit()
    assert "invented ciphertext" not in caplog.text and "Invented document" not in caplog.text
    assert "Invented subject" not in caplog.text


def test_the_unused_user_id_is_left_alone(db_session, account):
    assert withdrawal.purge_due(db_session, NOW) == 0
    assert withdrawal.status(db_session, user_id=uuid.uuid4(), now=NOW).storing == "none"


def test_nothing_new_is_filed_once_storing_is_withdrawn_even_after_a_stale_check(db_session, account, s3):
    # An upload whose consent check ran just before the withdrawal committed reaches file_document after the
    # account lock: the re-check there refuses it before any file reaches the object store.
    user, member, _, _ = account
    give(db_session, user)
    db_session.commit()
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    db_session.commit()
    with pytest.raises(withdrawal.ConsentWithdrawn):
        keep(db_session, user, member)
    assert s3.objects == {}


def test_withdraw_locks_the_inboxes_before_the_account(db_session, account, monkeypatch):
    # The inbound worker locks an inbox and then the account (check_room); taking them in the other order here
    # could deadlock with a statement arriving at the same moment.
    user, _, _, _ = account
    give(db_session, user)
    inbox.ensure_inbox(db_session, user_id=user.id)
    db_session.commit()
    order = []
    real_inboxes, real_account = withdrawal._lock_inboxes, withdrawal._lock
    monkeypatch.setattr(withdrawal, "_lock_inboxes", lambda db, uid: (order.append("inboxes"), real_inboxes(db, uid))[1])
    monkeypatch.setattr(withdrawal, "_lock", lambda db, uid: (order.append("account"), real_account(db, uid))[1])
    withdrawal.withdraw(db_session, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=NOW)
    assert order[:2] == ["inboxes", "account"]
