"""Vault consent withdrawal on a migrated Postgres (Claude runs these against a disposable TEST_DATABASE_URL).

Postgres adds what SQLite cannot show: the real append-only consent trigger, the real foreign keys between
the Vault tables, timezone-aware timestamps in the 30-day comparison and the audit writer's advisory lock."""
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog
from app.models.consent import ConsentRecord
from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember, User
from app.models.vault import StatementInbox, StatementInboxItem, StatementPassword, VaultDocument
from app.services.import_.file_storage import S3FileStorage
from app.services.legal.consent import ConsentEvidence, latest_state, record_consent
from app.services.legal.registry import LegalDocument
from app.services.stored_objects import store
from app.services.vault import inbox, withdrawal
from app.services.vault.documents import file_document
from tests.services.vault.test_vault_withdrawal import FakeS3Client

pytestmark = pytest.mark.postgres
EVIDENCE = ConsentEvidence(ip_truncated=None, ip_hmac=None, user_agent="pytest", device_id=None)


@pytest.fixture
def pg_db(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is required")
    storage = S3FileStorage.__new__(S3FileStorage)
    storage._bucket_name, storage._client = "vault-test-bucket", FakeS3Client()
    monkeypatch.setattr(store, "vault_file_storage", storage)
    engine = create_engine(url)
    with engine.connect() as conn:
        transaction = conn.begin()
        with Session(bind=conn, join_transaction_mode="create_savepoint") as db:
            yield db
        transaction.rollback()
    engine.dispose()


def seed(db, *, given_days_ago=60):
    now = datetime.now(timezone.utc)
    user = User(phone_number="+919" + uuid.uuid4().hex[:9], created_at=now)
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name="Synthetic Vault holder", created_at=now)
    db.add(member)
    db.flush()
    for key in ("vault_storing", "vault_forwarding"):
        doc = LegalDocument(ConsentDocumentType(key), "1", "", (ConsentPurpose(key),), "", "0" * 64)
        record_consent(db, user_id=user.id, documents=[doc], action=ConsentAction.GIVEN, surface="vault",
                       evidence=EVIDENCE, recorded_at=now - timedelta(days=given_days_ago))
    doc = file_document(db, user_id=user.id, member_id=member.id, data=b"synthetic photo " + uuid.uuid4().bytes,
                        name="photo.png", mime="image/png", kind="other", source="upload", title="Synthetic document")
    box = inbox.ensure_inbox(db, user_id=user.id)
    db.add(StatementInboxItem(inbox_id=box.id, user_id=user.id, received_at=now, sender_domain="camsonline.com",
                              sender_masked="s***@camsonline.com", subject="Synthetic", outcome="filed", reasons=[],
                              document_id=doc.id))
    db.add(StatementPassword(user_id=user.id, member_id=member.id, registrar="cams", sender_domain="camsonline.com",
                             password_enc="synthetic ciphertext"))
    db.flush()
    return user, member, doc, box


def test_postgres_withdraw_and_delete_now_removes_every_vault_row(pg_db):
    user, _, doc, box = seed(pg_db)
    object_id = doc.stored_object_id
    withdrawal.withdraw(pg_db, user_id=user.id, key="vault_storing", delete_now=True, evidence=EVIDENCE,
                        now=datetime.now(timezone.utc))
    pg_db.flush()
    for model in (VaultDocument, StatementInbox, StatementInboxItem, StatementPassword):
        assert pg_db.query(model).filter(model.user_id == user.id).count() == 0
    obj = pg_db.get(StoredObject, object_id)
    assert obj.wrapped_key is None and obj.storage_ref is None and obj.deleted_at is not None
    state = latest_state(pg_db, user.id)
    assert state[ConsentPurpose.VAULT_STORING].action == ConsentAction.WITHDRAWN
    assert state[ConsentPurpose.VAULT_FORWARDING].action == ConsentAction.WITHDRAWN
    audit = pg_db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "vault.erase")
                          .order_by(AdminAuditLog.id.desc()).limit(1)).one()
    assert audit.after == {"user_id": str(user.id), "documents": 1, "trigger": "withdrawn_delete_now"}


def test_postgres_withdrawal_rows_are_append_only(pg_db):
    user, _, _, _ = seed(pg_db)
    withdrawal.withdraw(pg_db, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE,
                        now=datetime.now(timezone.utc))
    pg_db.flush()
    row_id = pg_db.scalars(select(ConsentRecord.id).where(ConsentRecord.user_id == user.id,
                                                          ConsentRecord.action == ConsentAction.WITHDRAWN)).first()
    with pytest.raises(DBAPIError):
        with pg_db.begin_nested():
            pg_db.execute(text("UPDATE consent_records SET surface = 'edited' WHERE id = :id"), {"id": row_id})
    with pytest.raises(DBAPIError):
        with pg_db.begin_nested():
            pg_db.execute(text("DELETE FROM consent_records WHERE id = :id"), {"id": row_id})


def test_postgres_purge_respects_the_30_days_with_aware_timestamps(pg_db):
    user, _, _, box = seed(pg_db)
    withdrawn_at = datetime.now(timezone.utc) - timedelta(days=30, hours=1)
    withdrawal.withdraw(pg_db, user_id=user.id, key="vault_storing", delete_now=False, evidence=EVIDENCE, now=withdrawn_at)
    pg_db.flush()
    assert pg_db.get(StatementInbox, box.id).status == "revoked"
    assert withdrawal.purge_due(pg_db, withdrawn_at + timedelta(days=29)) == 0
    assert pg_db.query(VaultDocument).filter(VaultDocument.user_id == user.id).count() == 1
    assert withdrawal.purge_due(pg_db, datetime.now(timezone.utc)) >= 1
    assert pg_db.query(VaultDocument).filter(VaultDocument.user_id == user.id).count() == 0


def test_postgres_head_change_hold_is_never_purged(pg_db):
    user, _, doc, _ = seed(pg_db, given_days_ago=120)
    withdrawal.on_head_change(pg_db, user_id=user.id, evidence=EVIDENCE,
                              now=datetime.now(timezone.utc) - timedelta(days=90))
    pg_db.flush()
    assert withdrawal.on_hold(pg_db, user.id)
    withdrawal.purge_due(pg_db, datetime.now(timezone.utc))
    assert pg_db.get(VaultDocument, doc.id) is not None
