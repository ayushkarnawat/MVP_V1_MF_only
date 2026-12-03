import uuid
from unittest.mock import Mock

import pytest

from app.models.vault import StatementPassword
from app.services.vault import passwords
from tests.services.vault.test_vault_documents import family


def test_password_never_returned_or_logged(db_session, family, caplog):
    users, members = family
    passwords.remember(db_session, user_id=users[0].id, member_id=members[0].id, registrar="cams",
        sender_domain="camsonline.com", password="InventedSecret123")
    row = db_session.query(StatementPassword).one()
    assert "InventedSecret123" not in row.password_enc
    assert passwords.try_remembered(db_session, member_id=members[0].id, registrar="cams") == "InventedSecret123"
    result = passwords.list_remembered(db_session, user_id=users[0].id)
    assert "InventedSecret123" not in str(result) + caplog.text
    assert not hasattr(result[0], "password_enc")
    with pytest.raises(Exception):
        passwords.forget(db_session, user_id=users[1].id, password_id=row.id)
    passwords.forget(db_session, user_id=users[0].id, password_id=row.id)
    assert passwords.try_remembered(db_session, member_id=members[0].id, registrar="cams") is None


def test_password_ciphertext_bound_to_owner_scope(monkeypatch):
    user, member = uuid.uuid4(), uuid.uuid4()
    row = StatementPassword(user_id=user, member_id=member, registrar="cams", sender_domain="camsonline.com")
    db = Mock()
    db.scalar.return_value = row
    monkeypatch.setattr(passwords, "_member", lambda *a: None)
    passwords.remember(db, user_id=user, member_id=member, registrar="cams", sender_domain="camsonline.com", password="invented")
    assert passwords.try_remembered(db, member_id=member, registrar="cams") == "invented"
    row.member_id = uuid.uuid4()
    with pytest.raises(Exception):
        passwords.try_remembered(db, member_id=row.member_id, registrar="cams")
