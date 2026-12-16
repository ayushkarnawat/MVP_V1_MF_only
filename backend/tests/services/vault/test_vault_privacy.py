import uuid
from datetime import timedelta
from unittest.mock import Mock

import pytest

from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember
from app.models.vault import StatementPassword, StatementInbox, StatementInboxItem
from app.services.vault import privacy
from tests.services.vault.test_vault_documents import family, file
from tests.services.vault.test_inbox import NOW


def test_merge_and_account_deletion_shred_documents_and_passwords(db_session, family):
    user, member = family[0][0], family[1][0]
    target = HouseholdMember(user_id=user.id, name="Invented target", created_at=NOW)
    db_session.add(target)
    db_session.flush()
    doc = file(db_session, user, member)
    password = StatementPassword(user_id=user.id, member_id=member.id, registrar="cams",
        sender_domain="camsonline.com", password_enc="invented ciphertext")
    box = StatementInbox(user_id=user.id, token="abcdefgh12")
    db_session.add_all([password, box])
    db_session.flush()
    privacy.on_member_merged(db_session, from_member_id=member.id, into_member_id=target.id)
    assert doc.member_id == target.id and doc.member_ids == [str(target.id)]
    assert db_session.query(StatementPassword).count() == 0
    object_id = doc.stored_object_id
    privacy.delete_for_user(db_session, user.id)
    obj = db_session.get(StoredObject, object_id)
    assert obj.wrapped_key is None and obj.storage_ref is None
    assert db_session.query(StatementInbox).count() == 0


def test_export_has_no_bytes_pan_or_password(db_session, family):
    users, members = family
    doc = file(db_session, users[0], members[0])
    file(db_session, users[1], members[1])
    result = privacy.export_for_user(db_session, users[0].id)
    text = str(result)
    assert str(doc.id) in text
    assert str(users[1].id) not in text
    assert not any(secret in text for secret in ("wrapped_key", "storage_ref", "password_enc", "pan_hash", "name_enc", "gmail_code_enc"))


def test_hourly_prints_job_summary(monkeypatch, capsys):
    from scripts.jobs import vault_hourly
    db = Mock()
    monkeypatch.setattr(vault_hourly, "tick_requests", lambda *a: (1, 2))
    monkeypatch.setattr(vault_hourly, "purge_held", lambda *a: 3)
    monkeypatch.setattr(vault_hourly, "purge_withdrawn", lambda *a: 4)
    assert vault_hourly.run(db, now=NOW) == 0
    assert 'JOB_SUMMARY {"expired":2,"overdue":1,"purged":3,"withdrawn_erased":4}' in capsys.readouterr().out
    db.commit.assert_called_once()


def test_rewrap_job_audits_without_secrets(monkeypatch):
    from scripts.jobs import vault_rewrap_keys
    db = Mock()
    monkeypatch.setattr(vault_rewrap_keys, "rewrap_all", lambda *a: 2)
    monkeypatch.setattr(vault_rewrap_keys, "rewrap_secrets", lambda *a: 3)
    audit = Mock()
    monkeypatch.setattr(vault_rewrap_keys, "audit_system", audit)
    assert vault_rewrap_keys.run(db) == 0
    assert audit.call_args.args[1:3] == ("vault.rewrap", "stored_objects")
    assert audit.call_args.kwargs["reason"] == "key rotation"


def test_every_vault_setting_has_a_spec():
    from app.services.admin.settings_admin import setting_spec
    for key in ("storage_mb", "upload_max_mb", "request_overdue_hours", "request_expire_hours",
                "held_cas_hours", "sender_allow_list", "inbox_per_hour", "registrar_by_amc"):
        assert setting_spec("vault." + key)


def test_vault_jobs_in_admin_catalog():
    from app.services.admin.job_catalog import CATALOG
    assert {"vault-inbox-worker", "vault-hourly", "vault-rewrap-keys"} <= {row.name for row in CATALOG}
