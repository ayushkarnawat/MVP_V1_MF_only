from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import get_db
from app.models.admin import AdminUser, AdminAuditLog
from app.models.contacts import EscalationEntry, IntermediaryRegister
from app.models.reference import Scheme, ArnDirectory
from app.services.admin import session
from app.services.settings import get_setting, clear_settings_cache

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)

@pytest.fixture
def owner(db_session):
    actor = AdminUser(name="Invented Owner", email="reference.owner@example.test", role="owner", status="active")
    db_session.add(actor)
    db_session.commit()
    return actor

@pytest.fixture
def entry(db_session):
    row = EscalationEntry(kind="amc", ref_key="alpha", name="Alpha Fund", email="old@alpha.example", source_url="https://alpha.example/help", status="changed", verified_by="earlier", verified_on=date(2026,11,1), fetched_at=NOW, fetched_value={"name":"Alpha Fund", "email":"new@alpha.example", "source_url":"https://alpha.example/help"})
    db_session.add(row)
    db_session.commit()
    return row

@pytest.fixture
def api(db_session, monkeypatch):
    from app.api.admin.reference import router
    from app.config import settings
    from app.services.admin import reference
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    monkeypatch.setattr(reference, "_tax_class_admin", None)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        def login(role):
            actor = AdminUser(name="Invented "+role, email=uuid4().hex+"@example.test", role=role, status="active")
            db_session.add(actor)
            pending, _ = session.start_pending(db_session, actor, ip=None, user_agent=None, now=datetime.now(timezone.utc))
            token = session.promote(db_session, pending, "active", now=datetime.now(timezone.utc))
            db_session.commit()
            client.cookies.clear()
            client.cookies.set(session.ADMIN_COOKIE, token)
            return client
        yield login

def test_reviewer_sees_only_tax_class_tab(api):
    client = api("reviewer")
    for tab in ("escalation", "exit_loads", "sebi_registers", "arn_cache"):
        assert client.get("/admin/api/reference/"+tab).status_code == 403
    assert client.get("/admin/api/reference/tax_class_overrides").status_code == 404

def test_keep_old_button_preserves_value_closes_queue_and_audits(api, db_session, entry):
    client = api("ops")
    response = client.post(f"/admin/api/reference/escalation/{entry.id}/keep-old", json={"reason":"Checked official source"})
    assert response.status_code == 204
    db_session.refresh(entry)
    assert entry.email == "old@alpha.example" and entry.status == "verified"
    assert entry.verified_on == date.today() and entry.verified_by != "earlier"
    assert client.get("/admin/api/reference/escalation").json() == []
    audit = db_session.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "reference.keep_old"))
    assert str(audit.actor_id) == entry.verified_by and audit.reason == "Checked official source"
    assert audit.before["email"] == audit.after["email"] == "old@alpha.example"

def test_verify_button_publishes_candidate(api, db_session, entry):
    client = api("owner")
    assert client.post(f"/admin/api/reference/escalation/{entry.id}/verify", json={"reason":"Checked"}).status_code == 204
    db_session.refresh(entry)
    assert entry.email == "new@alpha.example" and entry.status == "verified"

def test_support_cannot_read_or_write(api, entry):
    client = api("support")
    assert client.get("/admin/api/reference/escalation").status_code == 403
    assert client.post(f"/admin/api/reference/escalation/{entry.id}/keep-old", json={"reason":"No"}).status_code == 403

def test_keep_old_requires_reason_and_changed_entry(api, db_session, entry):
    client = api("owner")
    assert client.post(f"/admin/api/reference/escalation/{entry.id}/keep-old", json={"reason":"  "}).status_code == 400
    assert entry.status == "changed"
    entry.status = "draft"
    db_session.commit()
    assert client.post(f"/admin/api/reference/escalation/{entry.id}/keep-old", json={"reason":"No old value"}).status_code == 400
    assert client.post(f"/admin/api/reference/escalation/{uuid4()}/verify", json={"reason":"Missing"}).status_code == 404

def test_exit_load_is_a_dated_setting(owner, db_session):
    from app.services.admin import reference
    scheme = Scheme(name="Alpha Equity", amc_name="Alpha", sebi_category="Flexi Cap")
    db_session.add(scheme)
    db_session.commit()
    reference.set_exit_load(db_session, owner, scheme.id, value={"pct":"1", "days":365}, effective_from=date(2026,1,1), reason="Official load")
    clear_settings_cache()
    assert get_setting(db_session, f"exit_load.{scheme.id}", {}) == {"pct":"1", "days":365}

def test_exit_load_api_and_validation(api, db_session):
    scheme = Scheme(name="Alpha Equity", amc_name="Alpha", sebi_category="Flexi Cap")
    db_session.add(scheme)
    db_session.commit()
    client = api("owner")
    body = {"value":{"pct":"1", "days":365}, "effective_from":"2026-01-01", "reason":"Checked"}
    assert client.put(f"/admin/api/reference/exit-loads/{scheme.id}", json=body).status_code == 201
    assert client.get("/admin/api/reference/exit_loads").json()[0]["value"] == {"pct":"1", "days":365}
    assert client.put(f"/admin/api/reference/exit-loads/{scheme.id}", json={**body,"value":{"pct":"-1", "days":365}}).status_code == 400
    assert client.put(f"/admin/api/reference/exit-loads/{uuid4()}", json=body).status_code == 404

def test_reference_lists_and_csv(api, db_session, entry):
    db_session.add(IntermediaryRegister(reg_no="INR000000001", kind="rta", name="Example Registrar", synced_at=NOW))
    db_session.add(ArnDirectory(arn_code="ARN-12345", distributor_name="Example Distributor"))
    db_session.commit()
    client = api("ops")
    assert client.get("/admin/api/reference/sebi_registers").json()[0]["reg_no"] == "INR000000001"
    assert client.get("/admin/api/reference/arn_cache").json()[0]["arn_code"] == "ARN-12345"
    assert client.get("/admin/api/reference/escalation").json()[0]["fetched_value"]["email"] == "new@alpha.example"
    response = client.get("/admin/api/reference/escalation?format=csv")
    assert response.status_code == 200 and response.content.startswith(b"\xef\xbb\xbf")
    assert "old@alpha.example" in response.text
    assert client.get("/admin/api/reference/unknown").status_code == 404

def test_tax_class_adapter_is_absent_until_registered(api):
    client = api("owner")
    assert client.put(f"/admin/api/reference/tax-class/{uuid4()}", json={"value":{"tax_class":"equity"},"effective_from":"2026-01-01","reason":"Checked"}).json() == {"detail":"not_available"}

def test_tax_class_adapter_permissions_and_audit(api, db_session):
    from app.services.admin import reference
    class Adapter:
        def list_overrides(self, db):
            return [{"scheme_id":"alpha", "tax_class":"equity"}]
        def set_override(self, db, actor, scheme_id, *, value, effective_from, reason):
            return {"scheme_id":str(scheme_id), "tax_class":value["tax_class"]}
    reference.register_tax_class_admin(Adapter())
    client = api("reviewer")
    assert client.get("/admin/api/reference/tax_class_overrides").json() == [{"scheme_id":"alpha", "tax_class":"equity"}]
    result = client.put(f"/admin/api/reference/tax-class/{uuid4()}", json={"value":{"tax_class":"equity"},"effective_from":"2026-01-01","reason":"Reviewed"})
    assert result.status_code == 200
    assert db_session.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "reference.tax_class")) is not None
    client = api("ops")
    assert client.get("/admin/api/reference/tax_class_overrides").status_code == 403

