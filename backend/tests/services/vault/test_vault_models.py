from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.enums import ConsentDocumentType
from app.models.user import HouseholdMember, User
from app.models.vault import DOCUMENT_KINDS, StatementInbox, StatementPassword, VaultDocument


def test_document_kinds_have_no_cas():
    assert set(DOCUMENT_KINDS) == {"soa", "gains", "confirmation", "form", "kyc_ack", "nomination_ack", "other", "report"}
    assert ConsentDocumentType.VAULT_STORING.value == "vault_storing"
    assert ConsentDocumentType.VAULT_FORWARDING.value == "vault_forwarding"
    assert not {"pan", "file_key", "wrapped_key", "file_sha256"} & set(VaultDocument.__table__.columns.keys())


def test_vault_migration_extends_postgres_consent_purposes(monkeypatch):
    import importlib.util
    from pathlib import Path
    from types import SimpleNamespace
    path = Path(__file__).resolve().parents[3] / "alembic/versions/p2_b2_vault.py"
    spec = importlib.util.spec_from_file_location("vault_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    statements = []
    monkeypatch.setattr(migration.op, "get_bind", lambda: SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
    monkeypatch.setattr(migration.op, "execute", lambda sql: statements.append(str(sql)))
    monkeypatch.setattr(migration.op, "create_table", lambda *a, **kw: None)
    monkeypatch.setattr(migration.op, "create_index", lambda *a, **kw: None)
    monkeypatch.setattr(migration.op, "create_foreign_key", lambda *a, **kw: None)
    monkeypatch.setattr(migration.op, "create_check_constraint", lambda *a, **kw: None)
    migration.upgrade()
    for key in ("vault_storing", "vault_forwarding"):
        assert f"ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS '{key}'" in statements


def test_one_password_per_member_and_registrar(db_session):
    user = User(phone_number="+919100000011", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Invented Member", created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    for _ in range(2):
        db_session.add(StatementPassword(user_id=user.id, member_id=member.id, registrar="cams",
                                         sender_domain="example.test", password_enc="invented ciphertext"))
    with pytest.raises(IntegrityError):
        db_session.flush()


@pytest.mark.parametrize("token", ["short", "UPPER12345", "has space!"])
def test_inbox_token_must_be_ten_lowercase_letters_or_digits(token):
    with pytest.raises(ValueError):
        StatementInbox(token=token)
