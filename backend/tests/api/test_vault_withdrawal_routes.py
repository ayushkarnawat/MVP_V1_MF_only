"""Routes for Vault consent withdrawal (option A) and the head-of-family hold."""
import uuid
from datetime import datetime, timedelta, timezone

from app.models.consent import ConsentRecord
from app.models.enums import ConsentAction, ConsentPurpose
from app.models.stored_objects import StoredObject
from app.models.vault import StatementInbox, VaultDocument
from app.services.legal.consent import ConsentEvidence, latest_state
from app.services.vault import inbox, withdrawal
from tests.api.test_vault_documents_routes import FIXTURES, consent, upload, vault  # noqa: F401 (fixture)

EVIDENCE = ConsentEvidence(ip_truncated=None, ip_hmac=None, user_agent="pytest", device_id=None)


def stored(vault):
    consent(vault)
    response = upload(vault)
    assert response.status_code == 201
    return response.json()["id"]


def test_status_before_anything_is_none(vault):
    response = vault[0]("GET", "/consent/status")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"storing": "none", "forwarding": "none", "withdrawn_at": None, "delete_after": None,
                               "documents_left": 0, "on_hold": False}


def test_withdraw_keeps_documents_30_days_and_blocks_new_uploads(vault, db_session):
    call = vault[0]
    doc_id = stored(vault)
    response = call("POST", "/consent/withdraw", json={"document_type": "vault_storing", "delete_now": False})
    assert response.status_code == 200
    body = response.json()
    assert body["storing"] == "withdrawn" and body["documents_left"] == 1 and body["on_hold"] is False
    withdrawn_at = datetime.fromisoformat(body["withdrawn_at"])
    assert datetime.fromisoformat(body["delete_after"]) == withdrawn_at + timedelta(days=30)
    # The user can still see and download what is kept.
    assert [row["id"] for row in call("GET", "/documents").json()] == [doc_id]
    assert call("GET", f"/documents/{doc_id}/file?download=true").status_code == 200
    # Nothing new is kept, and nothing is read, without the consent.
    assert upload(vault).json()["detail"]["code"] == "consent_required"
    read = call("POST", "/upload/read", files={"file": ("s.pdf", (FIXTURES / "invented_soa.pdf").read_bytes(), "application/pdf")})
    assert read.status_code == 403 and read.json()["detail"]["code"] == "consent_required"
    assert call("GET", "/consents?document_type=vault_storing").json()[0]["accepted"] is False


def test_withdraw_with_delete_now_removes_everything(vault, db_session):
    call = vault[0]
    doc_id = stored(vault)
    object_id = db_session.get(VaultDocument, uuid.UUID(doc_id)).stored_object_id
    response = call("POST", "/consent/withdraw", json={"document_type": "vault_storing", "delete_now": True})
    assert response.status_code == 200 and response.json()["documents_left"] == 0
    assert response.json()["delete_after"] is None
    assert call("GET", "/documents").json() == []
    assert call("GET", f"/documents/{doc_id}/file").status_code == 404
    db_session.expire_all()
    assert db_session.query(VaultDocument).count() == 0
    assert db_session.get(StoredObject, object_id).wrapped_key is None


def test_delete_now_needs_a_withdrawal_first(vault, db_session):
    call = vault[0]
    stored(vault)
    response = call("POST", "/consent/delete-now")
    assert response.status_code == 409 and response.json()["detail"]["code"] == "not_withdrawn"
    call("POST", "/consent/withdraw", json={"document_type": "vault_storing"})
    response = call("POST", "/consent/delete-now")
    assert response.status_code == 200 and response.json() == {"deleted": 1}
    assert call("GET", "/documents").json() == []


def test_withdraw_twice_or_unknown_type(vault):
    call = vault[0]
    response = call("POST", "/consent/withdraw", json={"document_type": "vault_storing"})
    assert response.status_code == 409 and response.json()["detail"]["code"] == "not_given"
    assert call("POST", "/consent/withdraw", json={"document_type": "terms_of_service"}).status_code == 422


def test_agree_again_after_withdrawal(vault, db_session):
    call = vault[0]
    stored(vault)
    call("POST", "/consent/withdraw", json={"document_type": "vault_storing"})
    consent(vault)
    body = call("GET", "/consent/status").json()
    assert body["storing"] == "given" and body["delete_after"] is None
    assert call("GET", "/consents?document_type=vault_storing").json()[0]["accepted"] is True
    # Every choice is a new row; nothing was rewritten.
    actions = [row.action for row in db_session.query(ConsentRecord).filter_by(user_id=vault[1][0].id,
               purpose_code=ConsentPurpose.VAULT_STORING).order_by(ConsentRecord.recorded_at)]
    assert actions == [ConsentAction.GIVEN, ConsentAction.WITHDRAWN, ConsentAction.GIVEN]


def test_withdrawing_forwarding_revokes_the_address(vault, db_session, monkeypatch):
    call = vault[0]
    user = vault[1][0]
    consent(vault)
    assert call("POST", "/consent", json={"document_type": "vault_forwarding", "document_version": "1"}).status_code == 204
    monkeypatch.setattr(inbox, "configured_domain", lambda: "vault.example.test")
    box = inbox.ensure_inbox(db_session, user_id=user.id)
    db_session.commit()
    response = call("POST", "/consent/withdraw", json={"document_type": "vault_forwarding"})
    assert response.status_code == 200
    assert response.json()["storing"] == "given" and response.json()["forwarding"] == "withdrawn"
    db_session.expire_all()
    assert db_session.get(StatementInbox, box.id).status == "revoked"


def test_head_change_hold_blocks_the_vault_until_the_new_head_agrees(vault, db_session, monkeypatch):
    from app.services.auth import head_change
    call = vault[0]
    user = vault[1][0]
    doc_id = stored(vault)
    withdrawal.on_head_change(db_session, user_id=user.id, evidence=EVIDENCE, now=datetime.now(timezone.utc))
    db_session.commit()
    for method, path in (("GET", "/documents"), ("GET", f"/documents/{doc_id}/file"), ("GET", "/storage"),
                         ("GET", "/by-folio"), ("DELETE", f"/documents/{doc_id}")):
        response = call(method, path)
        assert response.status_code == 403 and response.json()["detail"]["code"] == "vault_on_hold", path
    status = call("GET", "/consent/status").json()
    assert status["on_hold"] is True and status["storing"] == "withdrawn" and status["delete_after"] is None
    assert call("GET", "/consents").status_code == 200
    # While the old head can still undo the change, the new head cannot take the Vault over.
    monkeypatch.setattr(head_change, "undo_window_open_until",
                        lambda db, user: datetime.now(timezone.utc) + timedelta(hours=3))
    response = call("POST", "/consent", json={"document_type": "vault_storing", "document_version": "1"})
    assert response.status_code == 409 and response.json()["detail"]["code"] == "head_change_undo_open"
    monkeypatch.setattr(head_change, "undo_window_open_until", lambda db, user: None)
    consent(vault)
    assert [row["id"] for row in call("GET", "/documents").json()] == [doc_id]
    assert latest_state(db_session, user.id)[ConsentPurpose.VAULT_STORING].action == ConsentAction.GIVEN


def test_no_statement_is_read_before_the_storing_consent(vault, db_session):
    response = vault[0]("POST", "/upload/read", files={"file": ("s.pdf", (FIXTURES / "invented_soa.pdf").read_bytes(), "application/pdf")})
    assert response.status_code == 403 and response.json()["detail"]["code"] == "consent_required"
