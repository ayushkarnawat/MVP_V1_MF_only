import asyncio
import io
import json
import uuid
from datetime import datetime, timedelta, timezone
from zipfile import ZipFile

import pytest
from sqlalchemy import select

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser
from app.models.admin_modules import PrivacyRequest
from app.models.imports import Import
from app.models.user import User
from app.services.admin import privacy, user_data

NOW = datetime(2026, 12, 2, 6, tzinfo=timezone.utc)


@pytest.fixture
def owner(db_session):
    actor = AdminUser(name="Invented Owner", email="privacy@example.test", role="owner", status="active")
    db_session.add(actor)
    db_session.commit()
    return actor


def log(db, actor, family, kind="access"):
    return privacy.log_request(db, actor, account_id=family["account"].id, kind=kind,
        detail="Requested by account holder", received_at=NOW, reason="Ticket PR-18")


def test_export_registry_covers_every_user_table():
    owned = {t.name for t in Base.metadata.tables.values()
             if set(t.columns.keys()) & {"user_id", "account_id", "owner_user_id", "household_member_id", "member_id", "matched_user_id"}}
    registered = {e.model.__tablename__ for e in user_data.USER_DATA}
    assert owned <= registered | user_data.EXCLUDED.keys()
    assert all(user_data.EXCLUDED.values())
    assert {"users", "transactions", "transaction_imports", "folio_facts", "folio_fact_history", "email_events"} <= registered


def test_export_lists_every_route_and_no_pan(db_session, family_sharma):
    from app.models.folio import Folio
    from app.models.reference import Scheme
    from app.models.transaction import Transaction
    from app.models.enums import TransactionType
    from decimal import Decimal
    other = User(phone_number="+919000000099", email="other@example.test", created_at=NOW)
    db_session.add(other)
    imp = db_session.scalar(select(Import))
    imp.raw_parser_output = {"PAN": "ABCDE1234F", "password": "hidden-password"}
    imp.preview_state = "hidden-ciphertext"
    family_sharma["rahul"].pan_encrypted = "hidden-ciphertext"
    family_sharma["rahul"].name = "Rahul ABCDE1234F"
    scheme = Scheme(name="Alpha", amc_name="Alpha", sebi_category="Equity")
    db_session.add(scheme)
    db_session.flush()
    folio = Folio(household_member_id=family_sharma["rahul"].id, scheme_id=scheme.id, folio_number="1234")
    db_session.add(folio)
    db_session.flush()
    db_session.add(Transaction(folio_id=folio.id, import_id=imp.id, date=NOW.date(),
        type=TransactionType.PURCHASE, amount=Decimal("1234.56"), units=Decimal("12.345"), nav=Decimal("100")))
    db_session.commit()
    data = user_data.export_bytes(db_session, family_sharma["account"].id)
    with ZipFile(io.BytesIO(data)) as archive:
        exported = {n: json.loads(archive.read(n)) for n in archive.namelist()}
    assert len(exported["imports.json"]) == 4
    assert {r["source_cas_type"] for r in exported["imports.json"]} == {"cams", "mfcentral"}
    assert {r["id"] for r in exported["household_members.json"]} == {str(family_sharma[k].id) for k in ("rahul", "asha", "priya")}
    assert isinstance(exported["transactions.json"][0]["amount"], str)
    assert Decimal(exported["transactions.json"][0]["amount"]) == Decimal("1234.56")
    text = json.dumps(exported)
    for forbidden in ('"pan', "ABCDE1234F", "hidden-password", "hidden-ciphertext", "other@example.test"):
        assert forbidden not in text
    with pytest.raises(LookupError):
        user_data.export_bytes(db_session, uuid.uuid4())


def test_due_days_uses_approved_setting(db_session, family_sharma, owner):
    from app.models.app_settings import AppSetting
    req = log(db_session, owner, family_sharma)
    assert req.due_at.replace(tzinfo=timezone.utc) == NOW + timedelta(days=30)
    db_session.add(AppSetting(key="privacy.due_days", value=14, effective_from=NOW.date(),
        set_by=str(owner.id), approved_by=str(owner.id), reason="Owner decision"))
    db_session.commit()
    from app.services.settings import clear_settings_cache
    clear_settings_cache()
    req = log(db_session, owner, family_sharma)
    assert req.due_at.replace(tzinfo=timezone.utc) == NOW + timedelta(days=14)
    assert req.account_label.startswith("Family ")
    assert db_session.query(AdminAuditLog).filter_by(action="privacy.log_request").count() == 2


def test_erasure_closes_only_after_cascade(db_session, family_sharma, owner):
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    req = log(db_session, owner, family_sharma, "erasure")
    with pytest.raises(ValueError):
        privacy.start_erasure(db_session, owner, req.id, confirm="Family 0000", reason="Confirmed")
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Confirmed")
    assert req.status == "in_grace"
    assert privacy.close_completed_erasures(db_session, NOW + timedelta(days=40)) == 0
    with pytest.raises(ValueError):
        privacy.close_request(db_session, owner, req.id, reason="Close early")
    assert hard_delete_expired_accounts(db_session, now=NOW + timedelta(days=40)) == 1
    assert privacy.close_completed_erasures(db_session, NOW + timedelta(days=40)) == 1
    assert req.status == "done" and req.closed_at is not None
    assert privacy.close_completed_erasures(db_session, NOW + timedelta(days=41)) == 0


def test_consent_trail_survives_account_deletion(db_session, family_sharma, owner):
    from app.services.legal.consent import consent_trail
    from scripts.consent_trail import trail_rows
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    req = log(db_session, owner, family_sharma, "erasure")
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Confirmed")
    rows = consent_trail(db_session, req.account_id)
    assert rows and all(r.action.value == "withdrawn" for r in rows)
    assert trail_rows(db_session, req.account_id) == rows
    hard_delete_expired_accounts(db_session, now=NOW + timedelta(days=40))
    assert consent_trail(db_session, req.account_id) == rows


def test_privacy_routes(db_session, family_sharma, owner):
    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient
    from app.api.admin import privacy as routes
    from app.db.session import get_db
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[get_db] = lambda: db_session
    from app.services.admin import session
    pending, _ = session.start_pending(db_session, owner, ip=None, user_agent=None, now=datetime.now(timezone.utc))
    token = session.promote(db_session, pending, "active", now=datetime.now(timezone.utc))
    db_session.commit()
    async def exercise():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            client.cookies.set(session.ADMIN_COOKIE, token)
            body = {"account_id":str(family_sharma["account"].id), "kind":"access", "detail":"My data",
                    "received_at":NOW.isoformat(), "reason":"Ticket PR-18"}
            response = await client.post("/admin/api/privacy", json=body)
            assert response.status_code == 201
            req = response.json()
            url = "/admin/api/privacy/" + req["id"]
            assert (await client.get(url + "/export.zip")).status_code == 403
            waiting = (await client.get("/admin/api/privacy")).json()[0]
            assert waiting["download_status"] == "Waiting for an Owner's approval"
            refusal = await client.post(url + "/approve-download", json={"reason":"Reviewed"})
            assert refusal.status_code == 403
            assert refusal.json()["detail"] == "You logged this request, so another Owner must approve it."
            second = AdminUser(name="Second Owner", email="second-privacy@example.test", role="owner", status="active")
            db_session.add(second)
            db_session.commit()
            pending, _ = session.start_pending(db_session, second, ip=None, user_agent=None, now=datetime.now(timezone.utc))
            other_token = session.promote(db_session, pending, "active", now=datetime.now(timezone.utc))
            db_session.commit()
            client.cookies.set(session.ADMIN_COOKIE, other_token)
            assert (await client.post(url + "/approve-download", json={"reason":"Reviewed"})).status_code == 204
            client.cookies.set(session.ADMIN_COOKIE, token)
            download = await client.get(url + "/export.zip")
            assert download.status_code == 200 and download.headers["content-type"] == "application/zip"
            assert download.headers["cache-control"] == "no-store"
            assert "attachment;" in download.headers["content-disposition"]
            assert ZipFile(io.BytesIO(download.content)).testzip() is None
            assert (await client.get("/admin/api/privacy")).json()[0]["status"] == "export_ready"
            assert (await client.get("/admin/api/privacy/export.csv")).status_code == 200
            assert (await client.post(url + "/close", json={"reason":"Delivered"})).status_code == 204
            assert (await client.get("/admin/api/privacy")).json()[0]["status"] == "done"
            assert (await client.get(url + "/export.zip")).status_code == 422
            body["kind"] = "erasure"
            req = (await client.post("/admin/api/privacy", json=body)).json()
            assert (await client.post("/admin/api/privacy/"+req["id"]+"/erase", json={"confirm":"Family 0000", "reason":"Check"})).status_code == 422
            owner.role = "ops"
            db_session.commit()
            assert (await client.post("/admin/api/privacy", json=body)).status_code == 403
    asyncio.run(exercise())


def test_rejects_invalid_requests_and_repeated_erasure(db_session, family_sharma, owner):
    with pytest.raises(ValueError):
        log(db_session, owner, family_sharma, "unknown")
    req = log(db_session, owner, family_sharma, "erasure")
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Confirmed")
    with pytest.raises(ValueError):
        privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Repeated")
    assert db_session.query(AdminAuditLog).filter_by(action="privacy.start_erasure").count() == 1


def test_export_omits_bearer_links_and_secrets_in_nested_text(db_session, family_sharma):
    from app.models.analytics import AnalyticsSection
    db_session.add(AnalyticsSection(user_id=family_sharma["account"].id, scope_key="family", section="overview",
        payload={"label":"token=private-signin-value", "nested":{"password":"secret-password", "pan":"ABCDE1234F"},
                 "link":"https://example.test/undo#private-undo-secret",
                 "message":"Open https://example.test/undo#private-fragment", "value":"1234.56"}, computed_at=NOW))
    db_session.commit()
    with ZipFile(io.BytesIO(user_data.export_bytes(db_session, family_sharma["account"].id))) as archive:
        text = archive.read("analytics_sections.json").decode()
    for secret in ("private-signin-value", "secret-password", "ABCDE1234F", "private-undo-secret", "private-fragment"):
        assert secret not in text
    assert "1234.56" in text


def test_delete_job_cascades_new_dependents_and_closes(db_session, held_cas_vs_mfc, quality_family, owner):
    from app.models.admin_modules import AdminNote
    from app.models.mfc_hit import MfcHit
    from app.models.source_difference import SourceDifference
    from scripts.jobs.delete_expired_accounts_daily import run
    family = quality_family[1]
    req = log(db_session, owner, family, "erasure")
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Confirmed")
    db_session.add_all([AdminNote(account_id=req.account_id, by_admin_id=owner.id, note="Ticket"),
        MfcHit(user_id=req.account_id, member_id=family["rahul"].id, request_ref="PR-18", reserved_at=NOW)])
    db_session.commit()
    assert run(db_session, now=NOW + timedelta(days=40)) == 1
    assert db_session.get(User, req.account_id) is None and req.status == "done"
    assert db_session.query(SourceDifference).count() == db_session.query(MfcHit).count() == 0


def test_erasure_completion_rolls_back_if_audit_fails(db_session, family_sharma, owner, monkeypatch):
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    req = log(db_session, owner, family_sharma, "erasure")
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Confirmed")
    hard_delete_expired_accounts(db_session, now=NOW + timedelta(days=40))
    def fail(*args, **kwargs):
        raise RuntimeError("Audit unavailable")
    monkeypatch.setattr(privacy, "audit_system", fail)
    with pytest.raises(RuntimeError, match="Audit unavailable"):
        privacy.close_completed_erasures(db_session, NOW + timedelta(days=40))
    # The service must leave no pending completion that a later caller can commit.
    db_session.commit()
    db_session.refresh(req)
    assert req.status == "in_grace" and req.closed_at is None


@pytest.mark.parametrize("via_admin", [False, True])
def test_reactivation_reopens_erasure_request_and_allows_rescheduling(db_session, family_sharma, owner, via_admin):
    from app.services.auth.account_deletion import reactivate_account
    from app.services.admin import users_admin
    req = log(db_session, owner, family_sharma, "erasure")
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Confirmed")
    if via_admin:
        users_admin.restore_in_grace(db_session, owner, req.account_id, reason="Changed mind")
    else:
        reactivate_account(db_session, family_sharma["account"])
    db_session.refresh(req)
    assert req.status == "open" and req.closed_at is None
    assert "erasure_started_at" not in req.record
    assert db_session.query(AdminAuditLog).filter_by(action="privacy.erasure_cancelled", target=str(req.id)).count() == 1
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Requested again")
    assert req.status == "in_grace"


def test_reactivation_rolls_back_if_erasure_audit_fails(db_session, family_sharma, owner, monkeypatch):
    from app.services.auth import account_deletion
    from app.services.admin import audit as audit_module
    req = log(db_session, owner, family_sharma, "erasure")
    privacy.start_erasure(db_session, owner, req.id, confirm=req.account_label, reason="Confirmed")
    def fail(*args, **kwargs):
        raise RuntimeError("Audit unavailable")
    monkeypatch.setattr(audit_module, "audit_system", fail)
    with pytest.raises(RuntimeError, match="Audit unavailable"):
        account_deletion.reactivate_account(db_session, family_sharma["account"])
    db_session.commit()
    db_session.refresh(req)
    assert req.status == "in_grace" and family_sharma["account"].pending_deletion


@pytest.mark.parametrize("role", ["support", "owner"])
def test_privacy_download_requires_different_owner_approval(db_session, family_sharma, owner, role):
    logger = AdminUser(name="Invented Logger", email="logger@example.test", role=role, status="active")
    db_session.add(logger)
    db_session.commit()
    req = log(db_session, logger, family_sharma)
    with pytest.raises(PermissionError):
        privacy.export(db_session, logger, req.id, reason="Download")
    with pytest.raises(PermissionError):
        privacy.approve_download(db_session, logger, req.id, reason="Self approval")
    privacy.approve_download(db_session, owner, req.id, reason="Reviewed")
    assert ZipFile(io.BytesIO(privacy.export(db_session, logger, req.id, reason="Download"))).testzip() is None
    actions = list(db_session.scalars(select(AdminAuditLog).where(AdminAuditLog.target == str(req.id)).order_by(AdminAuditLog.id)))
    assert [r.action for r in actions] == ["privacy.log_request", "privacy.approve_download", "privacy.export"]
    assert actions[1].actor_id == owner.id and actions[2].actor_id == logger.id
    assert actions[2].after["approval_id"] == actions[1].id
    owner.status = "deactivated"
    db_session.commit()
    with pytest.raises(PermissionError):
        privacy.export(db_session, logger, req.id, reason="Download again")


def test_support_cannot_approve_another_admin_download(db_session, family_sharma, owner):
    support = AdminUser(name="Invented Support", email="support-privacy@example.test", role="support", status="active")
    db_session.add(support)
    db_session.commit()
    req = log(db_session, owner, family_sharma)
    with pytest.raises(PermissionError):
        privacy.approve_download(db_session, support, req.id, reason="Reviewed")
    assert db_session.query(AdminAuditLog).filter_by(action="privacy.approve_download").count() == 0
