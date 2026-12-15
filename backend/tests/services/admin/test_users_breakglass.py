import hashlib
import re
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from sqlalchemy import select

from app.models.admin import AdminAuditLog, AdminUser
from app.models.admin_modules import AdminNote
from app.models.auth import AuthIdentity, AuthRequestGuard, HeadChangeRequest, OtpRequest
from app.models.enums import AuthIdentityProvider
from app.services.admin import breakglass, users_admin
from app.services.auth import head_change, request_guard

NOW = datetime.now(timezone.utc)


@pytest.fixture
def actors(db_session):
    rows = {r: AdminUser(name=f"Invented {r}", email=f"{r}@example.test", role=r, status="active")
            for r in ("owner", "ops", "support", "reviewer")}
    rows["owner2"] = AdminUser(name="Second Owner", email="owner2@example.test", role="owner", status="active")
    db_session.add_all(rows.values())
    db_session.commit()
    return rows


def test_search_never_matches_pan(db_session, family_sharma):
    account = family_sharma["account"]
    db_session.commit()
    for query in ("ABCDE1234F", " abcde1234f ", "%", ""):
        assert users_admin.search(db_session, query) == []
    hit = users_admin.search(db_session, "rahul.s")[0]
    assert hit.account_id == account.id and hit.email_masked == "r••••.s•••••@example.test"
    assert hit.phone_last4 == "0002"
    assert users_admin.search(db_session, "0002")[0].account_id == account.id
    view = users_admin.account(db_session, account.id)
    assert {m.name: m.route for m in view.members} == {"Rahul Sharma":"MF Central", "Asha Sharma":"CAS", "Priya Sharma":"CAS and MF Central"}
    assert account.email not in view.model_dump_json() and account.phone_number not in view.model_dump_json()
    assert "pan" not in view.model_dump_json().lower() and "current_value" not in view.model_dump_json()


def test_search_matches_member_name_and_full_account_id(db_session, family_sharma):
    # fix/admin-rc7: the Users page says "Search by email, phone or name" and the old hint promised
    # account IDs, but only email and phone matched. One hit per account, never one per member.
    account = family_sharma["account"]
    db_session.commit()
    hits = users_admin.search(db_session, "sharma")
    assert [hit.account_id for hit in hits] == [account.id]
    assert [hit.account_id for hit in users_admin.search(db_session, "Priya")] == [account.id]
    assert [hit.account_id for hit in users_admin.search(db_session, str(account.id))] == [account.id]
    assert users_admin.search(db_session, "nobody-by-this-name") == []


def test_account_projects_only_safe_fields(db_session, family_sharma):
    from app.models.imports import Import
    imp = db_session.scalar(select(Import))
    imp.raw_parser_output = {"PAN":"ABCDE1234F", "address":"Private street", "money":"99999"}
    imp.error_message, imp.file_reference = "PAN ABCDE1234F at Private street", "private/file.pdf"
    db_session.commit()
    output = users_admin.account(db_session, family_sharma["account"].id).model_dump_json()
    for private in ("ABCDE1234F", "Private street", "99999", "private/file.pdf", "raw_parser_output"):
        assert private not in output
    with pytest.raises(LookupError):
        users_admin.account(db_session, uuid.uuid4())


def test_grant_expires_at_30_minutes(db_session, family_sharma, actors, monkeypatch):
    clock = Mock(return_value=NOW)
    monkeypatch.setattr(breakglass, "_now", clock)
    monkeypatch.setattr(breakglass, "_notify", Mock())
    owner, account = actors["owner"], family_sharma["account"]
    breakglass.request(db_session, owner, account.id, ticket="SUP-1184", reason="Check values", minutes=30)
    grant = breakglass.open(db_session, owner, account.id)
    assert grant.expires_at == NOW + timedelta(minutes=30)
    assert breakglass.active_grant(db_session, owner, account.id, NOW+timedelta(minutes=29))
    assert breakglass.active_grant(db_session, owner, account.id, NOW+timedelta(minutes=30)) is None
    clock.return_value = NOW+timedelta(minutes=31)
    with pytest.raises(PermissionError):
        breakglass.open(db_session, owner, account.id)


@pytest.mark.parametrize("role", ["owner", "ops", "support"])
def test_120_minutes_rejected_for_every_role(db_session, family_sharma, actors, role):
    with pytest.raises(ValueError):
        breakglass.request(db_session, actors[role], family_sharma["account"].id,
            ticket="SUP-1184", reason="Check", minutes=120)
    assert db_session.query(AdminAuditLog).count() == 0


def test_support_needs_owner_ok(db_session, family_sharma, actors, monkeypatch):
    monkeypatch.setattr(breakglass, "_notify", Mock())
    account, support, owner = family_sharma["account"], actors["support"], actors["owner"]
    pending = breakglass.request(db_session, support, account.id, ticket="SUP-1184", reason="Check", minutes=30)
    with pytest.raises(PermissionError):
        breakglass.open(db_session, support, account.id)
    with pytest.raises(PermissionError):
        breakglass.approve(db_session, support, pending, reason="Self approval")
    breakglass.approve(db_session, owner, pending, reason="Ticket checked")
    grant = breakglass.open(db_session, support, account.id)
    assert breakglass.active_grant(db_session, actors["ops"], account.id, NOW) is None
    assert breakglass.open(db_session, support, account.id).expires_at == grant.expires_at
    owner.role = "ops"
    db_session.commit()
    assert breakglass.active_grant(db_session, support, account.id, datetime.now(timezone.utc)) is None


@pytest.mark.parametrize("ticket,reason", [("", "Check"), ("SUP-1184", " ")])
def test_breakglass_requires_ticket_reason_and_role(db_session, actors, family_sharma, ticket, reason):
    with pytest.raises(ValueError):
        breakglass.request(db_session, actors["owner"], family_sharma["account"].id, ticket=ticket, reason=reason, minutes=30)
    with pytest.raises(PermissionError):
        breakglass.request(db_session, actors["reviewer"], family_sharma["account"].id, ticket="SUP-1184", reason="Check", minutes=30)


def test_unlock_identifier_is_scoped_and_normalized(db_session, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth_guard_secret", "invented-test-secret")
    for email in ("rahul.sharma@example.test", "other@example.test"):
        request_guard.begin(db_session, client_ip="192.0.2.1", identifier=email, channel="email", route="login", now=NOW)
    assert request_guard.unlock_identifier(db_session, " RAHUL.SHARMA@example.test ", "email") == 1
    db_session.commit()
    assert db_session.query(AuthRequestGuard).count() == 1


def test_support_actions_audited_and_no_code_returned(db_session, family_sharma, actors, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth_guard_secret", "invented-test-secret")
    actor, account = actors["support"], family_sharma["account"]
    db_session.add(AuthIdentity(user_id=account.id, provider=AuthIdentityProvider.PHONE_OTP,
        provider_subject=account.phone_number, identifier_verified_at=NOW, created_at=NOW, last_used_at=NOW))
    db_session.commit()
    assert users_admin.resend_code(db_session, actor, account.id, channel="phone", reason="User requested") is None
    assert db_session.query(OtpRequest).count() == 1
    users_admin.unlock(db_session, actor, account.id, channel="phone", reason="Check sign-in")
    users_admin.add_note(db_session, actor, account.id, note="Checked the issue", reason="Ticket SUP-1184")
    users_admin.request_deletion(db_session, actor, account.id, reason="User requested deletion")
    assert account.pending_deletion
    users_admin.restore_in_grace(db_session, actor, account.id, reason="User changed their mind")
    assert not account.pending_deletion
    assert db_session.query(AdminNote).one().note == "Checked the issue"
    assert {r.action for r in db_session.scalars(select(AdminAuditLog))} == {
        "users.resend_code", "users.unlock", "users.add_note", "users.request_deletion", "users.restore_in_grace"}


def test_cannot_restore_after_grace_or_bypass_undo_window(db_session, family_sharma, actors, monkeypatch):
    actor, account = actors["support"], family_sharma["account"]
    monkeypatch.setattr(users_admin, "undo_window_open_until", lambda *a:NOW+timedelta(hours=1))
    with pytest.raises(ValueError):
        users_admin.request_deletion(db_session, actor, account.id, reason="Check")
    account.pending_deletion, account.deletion_scheduled_at = True, NOW-timedelta(days=1)
    db_session.commit()
    with pytest.raises(ValueError):
        users_admin.restore_in_grace(db_session, actor, account.id, reason="Too late")


@pytest.mark.parametrize("role,reason", [("reviewer", "Check"), ("support", " ")])
def test_support_actions_require_role_and_reason(db_session, actors, family_sharma, role, reason):
    with pytest.raises((PermissionError, ValueError)):
        users_admin.add_note(db_session, actors[role], family_sharma["account"].id, note="Check", reason=reason)
    assert db_session.query(AdminNote).count() == 0


def test_reissue_undo_rotates_token_without_extending_window(db_session, family_sharma, actors, monkeypatch):
    account, expiry = family_sharma["account"], NOW+timedelta(hours=1)
    change = HeadChangeRequest(user_id=account.id, from_member_id=family_sharma["rahul"].id,
        to_member_id=family_sharma["asha"].id, status="completed", expires_at=NOW,
        undo_expires_at=expiry, undo_token_hash="old-hash", snapshot={"account_contact":{"email":"previous@example.test"}, "identities":[]})
    db_session.add(change)
    db_session.commit()
    sent = Mock()
    monkeypatch.setattr(head_change, "send_required_now", sent)
    monkeypatch.setattr(head_change, "get_email_provider", lambda:Mock())
    assert users_admin.reissue_undo_link(db_session, actors["support"], account.id, reason="Previous head requested")
    db_session.refresh(change)
    assert head_change._aware(change.undo_expires_at) == expiry and change.undo_token_hash != "old-hash"
    message = sent.call_args.kwargs
    assert message["to"] == "previous@example.test"
    token = re.search(r"#token=([A-Za-z0-9_-]+)", message["text"])[1]
    assert hashlib.sha256(token.encode()).hexdigest() == change.undo_token_hash
    assert token not in str([r.after for r in db_session.scalars(select(AdminAuditLog))])
    assert head_change.reissue_undo_link(db_session, account, now=expiry) is False


@pytest.fixture
def admin_api(db_session, actors, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.admin.users import router as users_router
    from app.api.admin.search import router as search_router
    from app.config import settings
    from app.db.session import get_db
    from app.services.admin import session
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    app = FastAPI()
    from app.api.admin.origin import AdminOriginMiddleware
    monkeypatch.setattr(settings, "admin_origin", "")
    app.add_middleware(AdminOriginMiddleware)
    app.include_router(users_router)
    app.include_router(search_router)
    def database():
        yield db_session
    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        def login(role):
            pending, _ = session.start_pending(db_session, actors[role], ip=None, user_agent=None, now=datetime.now(timezone.utc))
            token = session.promote(db_session, pending, "active", now=datetime.now(timezone.utc))
            db_session.commit()
            client.cookies.set(session.ADMIN_COOKIE, token)
            return client
        yield login


def test_every_breakglass_read_is_audited(admin_api, db_session, actors, family_sharma, monkeypatch):
    from app.api.admin import users
    sent = Mock()
    monkeypatch.setattr(breakglass, "_notify", sent)
    account, owner = family_sharma["account"], admin_api("owner")
    url = f"/admin/api/users/{account.id}"
    assert owner.get(url+"/breakglass/portfolio").status_code == 403
    assert owner.post(url+"/breakglass/request", json={"minutes":120,"ticket":"SUP-1184","reason":"Check"}).status_code == 422
    assert owner.post(url+"/breakglass/request", json={"minutes":30,"ticket":"SUP-1184","reason":"Check"}).status_code == 201
    assert owner.post(url+"/breakglass/open").status_code == 200
    async def holdings(db, ids, **kwargs):
        assert kwargs == {"stored_only":True}
        return []
    monkeypatch.setattr(users, "compute_holdings", holdings)
    for _ in range(2):
        response = owner.get(url+"/breakglass/portfolio")
        assert response.status_code == 200 and response.json()["holdings"] == []
    assert db_session.query(AdminAuditLog).filter_by(action="breakglass.read").count() == 2
    assert set(sent.call_args.args[0]) == {"owner@example.test", "owner2@example.test"}
    assert owner.get(url+"/statements").status_code == 404 and owner.get(url+"/vault").status_code == 404
    assert owner.post(url+"/breakglass/portfolio", json={}).status_code == 405
    assert admin_api("reviewer").get(url).status_code == 403
    assert admin_api("support").get("/admin/api/search?q=ABCDE1234F").json() == []


def test_users_csv_exports_every_match(admin_api, db_session, family_sharma):
    import csv
    import io
    from app.models.user import User
    db_session.add_all([User(phone_number=f"+919811{i:06}", email=f"person{i}@example.test", created_at=NOW) for i in range(105)])
    db_session.commit()
    response = admin_api("support").get("/admin/api/users/export.csv?q=person")
    assert response.status_code == 200
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert len(rows) == 105
    assert all("•••" in r["Email"] for r in rows)


def test_failed_reissue_rolls_back_token_and_audit(db_session, family_sharma, actors, monkeypatch):
    from app.services.auth.email_provider import EmailSendError
    change = HeadChangeRequest(user_id=family_sharma["account"].id, from_member_id=family_sharma["rahul"].id,
        to_member_id=family_sharma["asha"].id, status="completed", expires_at=NOW,
        undo_expires_at=NOW+timedelta(hours=1), undo_token_hash="old-hash",
        snapshot={"account_contact":{"email":"previous@example.test"}})
    db_session.add(change)
    db_session.commit()
    monkeypatch.setattr(head_change, "get_email_provider", lambda:Mock())
    monkeypatch.setattr(head_change, "send_required_now", Mock(side_effect=EmailSendError("Unavailable")))
    with pytest.raises(EmailSendError):
        users_admin.reissue_undo_link(db_session, actors["support"], family_sharma["account"].id, reason="User request")
    db_session.refresh(change)
    assert change.undo_token_hash == "old-hash"
    assert db_session.query(AdminAuditLog).count() == 0


def test_deactivated_requester_loses_grant(db_session, family_sharma, actors, monkeypatch):
    monkeypatch.setattr(breakglass, "_notify", Mock())
    owner, account = actors["owner"], family_sharma["account"]
    breakglass.request(db_session, owner, account.id, ticket="SUP-1184", reason="Check", minutes=30)
    breakglass.open(db_session, owner, account.id)
    owner.status = "deactivated"
    db_session.commit()
    assert breakglass.active_grant(db_session, owner, account.id, datetime.now(timezone.utc)) is None


def test_portfolio_rechecks_grant_and_blocks_read_on_audit_failure(admin_api, db_session, family_sharma, actors, monkeypatch):
    from app.api.admin import users
    client, account = admin_api("owner"), family_sharma["account"]
    monkeypatch.setattr(breakglass, "_notify", Mock())
    breakglass.request(db_session, actors["owner"], account.id, ticket="SUP-1184", reason="Check", minutes=30)
    grant = breakglass.open(db_session, actors["owner"], account.id)
    async def holdings(*args, **kwargs):
        return []
    monkeypatch.setattr(users, "compute_holdings", holdings)
    active = Mock(side_effect=[grant, None])
    monkeypatch.setattr(breakglass, "active_grant", active)
    assert client.get(f"/admin/api/users/{account.id}/breakglass/portfolio").status_code == 403
    assert db_session.query(AdminAuditLog).filter_by(action="breakglass.read").count() == 0
    monkeypatch.setattr(breakglass, "active_grant", Mock(return_value=grant))
    monkeypatch.setattr(users, "audit", Mock(side_effect=RuntimeError("Audit unavailable")))
    with pytest.raises(RuntimeError, match="Audit unavailable"):
        client.get(f"/admin/api/users/{account.id}/breakglass/portfolio")


def test_action_routes_enforce_roles_and_destinations(admin_api, db_session, family_sharma, actors, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth_guard_secret", "invented-test-secret")
    account = family_sharma["account"]
    client = admin_api("support")
    url = f"/admin/api/users/{account.id}"
    assert client.post(url+"/resend-code", json={"channel":"phone", "reason":"Check"}).status_code == 422
    db_session.add(AuthIdentity(user_id=account.id, provider=AuthIdentityProvider.PHONE_OTP,
        provider_subject=account.phone_number, identifier_verified_at=NOW, created_at=NOW, last_used_at=NOW))
    db_session.commit()
    assert client.post(url+"/resend-code", json={"channel":"phone", "reason":"Check"}).status_code == 204
    assert client.post(url+"/resend-code", json={"channel":"phone", "reason":"Check"}).status_code == 429
    assert client.post(url+"/notes", json={"note":"Checked", "reason":" "}).status_code == 422
    assert client.post(url+"/notes", json={"note":"Checked", "reason":"Ticket checked"}).status_code == 204
    assert client.post(url+"/unlock", json={"channel":"phone", "reason":"Check"}).status_code == 204
    assert client.post(url+"/request-deletion", json={"reason":"User requested"}).status_code == 204
    assert client.post(url+"/restore-in-grace", json={"reason":"User requested"}).status_code == 204
    assert client.post(url+"/reissue-undo-link", json={"reason":"Check"}).json() == {"sent":False}
    pending = client.post(url+"/breakglass/request", json={"ticket":"SUP-1184", "reason":"Check", "minutes":30}).json()["request_id"]
    assert client.post(url+"/breakglass/open").status_code == 403
    assert client.post(url+f"/breakglass/{pending}/approve", json={"reason":"Check"}).status_code == 403
    owner = admin_api("owner")
    assert owner.post(f"/admin/api/users/{uuid.uuid4()}/breakglass/{pending}/approve", json={"reason":"Check"}).status_code == 404
    assert owner.post(url+f"/breakglass/{pending}/approve", json={"reason":"Check"}).status_code == 204
    assert admin_api("support").post(url+"/breakglass/open").status_code == 200
    reviewer = admin_api("reviewer")
    assert reviewer.post(url+"/notes", json={"note":"Checked", "reason":"Check"}).status_code == 403
    assert reviewer.get("/admin/api/users/export.csv?q=rahul").status_code == 403


@pytest.mark.parametrize("path,action", [
    ("/admin/api/search?q=rahul.sharma@example.test", "users.search"),
    ("/admin/api/users?q=rahul.sharma@example.test", "users.search"),
    ("/admin/api/users/export.csv?q=rahul.sharma@example.test", "users.export"),
    ("account", "users.read"),
])
def test_private_user_reads_are_audited_without_search_identifiers(admin_api, db_session, family_sharma, path, action):
    account = family_sharma["account"]
    client = admin_api("support")
    if path == "account":
        path = f"/admin/api/users/{account.id}"
    assert client.get(path).status_code == 200
    rows = db_session.scalars(select(AdminAuditLog).where(AdminAuditLog.action == action)).all()
    assert len(rows) == 1
    assert rows[0].actor_id is not None
    assert account.email not in str([(r.target, r.after, r.reason) for r in rows])
    from app.services.admin.audit import verify_chain
    assert verify_chain(db_session).ok


def test_user_read_fails_closed_if_audit_fails(admin_api, family_sharma, monkeypatch):
    from app.api.admin import users
    def fail(*args, **kwargs):
        raise RuntimeError("Audit unavailable")
    monkeypatch.setattr(users, "audit", fail)
    with pytest.raises(RuntimeError, match="Audit unavailable"):
        admin_api("support").get(f"/admin/api/users/{family_sharma['account'].id}")


def test_reason_header_is_audited_and_does_not_leak_to_next_request(admin_api, db_session, family_sharma):
    client = admin_api("support")
    url = f"/admin/api/users/{family_sharma['account'].id}/notes"
    body = {"note":"Checked", "reason":"Body reason"}
    assert client.post(url, json=body, headers={"X-Admin-Reason":"Ticket SUP-1199"}).status_code == 204
    assert client.post(url, json=body).status_code == 204
    rows = db_session.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "users.add_note").order_by(AdminAuditLog.id)).all()
    assert [r.reason for r in rows] == ["Ticket SUP-1199", "Body reason"]


@pytest.mark.parametrize("offset,allowed", [(timedelta(microseconds=-1), True), (timedelta(), False), (timedelta(seconds=1), False)])
def test_unused_breakglass_approval_expires_after_24_hours(db_session, family_sharma, actors, monkeypatch, offset, allowed):
    account = family_sharma["account"]
    support, owner = actors["support"], actors["owner"]
    request_id = breakglass.request(db_session, support, account.id, ticket="SUP-1200", reason="Check", minutes=30)
    breakglass.approve(db_session, owner, request_id, reason="Reviewed")
    approval = db_session.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "breakglass.approve"))
    now = approval.at.replace(tzinfo=timezone.utc) + timedelta(hours=24) + offset
    monkeypatch.setattr(breakglass, "_now", lambda:now)
    monkeypatch.setattr(breakglass, "_notify", Mock())
    if allowed:
        grant = breakglass.open(db_session, support, account.id)
        assert breakglass.active_grant(db_session, support, account.id, now+timedelta(minutes=29)) is not None
        assert grant.expires_at == now+timedelta(minutes=30)
    else:
        with pytest.raises(PermissionError, match="This approval has expired. Ask for access again."):
            breakglass.open(db_session, support, account.id)
        assert db_session.query(AdminAuditLog).filter_by(action="breakglass.open").count() == 0


def test_expired_breakglass_api_uses_owner_supplied_wording(admin_api, db_session, family_sharma, actors, monkeypatch):
    account = family_sharma["account"]
    request_id = breakglass.request(db_session, actors["support"], account.id, ticket="SUP-1200", reason="Check", minutes=30)
    breakglass.approve(db_session, actors["owner"], request_id, reason="Reviewed")
    approval = db_session.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "breakglass.approve"))
    monkeypatch.setattr(breakglass, "_now", lambda:approval.at.replace(tzinfo=timezone.utc)+timedelta(hours=24))
    response = admin_api("support").post(f"/admin/api/users/{account.id}/breakglass/open")
    assert response.status_code == 403
    assert response.json()["detail"] == "This approval has expired. Ask for access again."



def test_reason_header_can_supply_the_required_write_reason(admin_api, db_session, family_sharma):
    client = admin_api("support")
    url = f"/admin/api/users/{family_sharma['account'].id}/notes"
    assert client.post(url, json={"note":"Checked"}).status_code == 422
    response = client.post(url, json={"note":"Checked"}, headers={"X-Admin-Reason":"Ticket SUP-1201"})
    assert response.status_code == 204
    row = db_session.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "users.add_note"))
    assert row.reason == "Ticket SUP-1201"
