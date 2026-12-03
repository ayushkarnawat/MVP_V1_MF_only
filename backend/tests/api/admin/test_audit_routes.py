import csv
from io import StringIO

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog, AdminUser
from tests.api.admin.test_today_routes import api


def test_audit_pagination_filters_and_verify(api):
    client, _ = api
    first = client.get("/admin/api/audit?limit=2&module=settings").json()
    assert set(first) == {"rows", "total", "next"}
    assert first["total"] == 3 and len(first["rows"]) == 2 and isinstance(first["next"], str)
    assert set(first["rows"][0]) == {"id", "at", "who", "role", "module", "action_text", "before_after", "reason"}
    assert "xray.change_pct" in first["rows"][0]["action_text"]
    second = client.get("/admin/api/audit", params={"limit": 2, "module": "Rules", "cursor": first["next"]}).json()
    assert len(second["rows"]) == 1 and second["next"] is None and second["total"] == 3
    assert client.get("/admin/api/audit?person=Invented%20Owner").json()["total"] == 3
    assert client.get("/admin/api/audit?since=2000-01-01&until=2000-01-02").json()["total"] == 0
    assert client.get("/admin/api/audit?cursor=invalid").status_code == 422
    assert client.get("/admin/api/audit/verify").json()["ok"]


def test_csv_all_columns_escapes_formula_and_audits_export(api):
    client, engine = api
    response = client.get("/admin/api/audit/export.csv?module=Rules")
    assert response.status_code == 200 and "text/csv" in response.headers["content-type"]
    rows = list(csv.DictReader(StringIO(response.text)))
    assert len(rows) == 3 and rows[-1]["reason"] == "'=1+1"
    assert set(rows[0]) == {"id", "at", "who", "role", "module", "action_text", "before_after", "reason"}
    with Session(engine) as db:
        assert db.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "audit.export")) is not None


@pytest.mark.parametrize("role", ["ops", "support", "reviewer"])
def test_audit_routes_owner_only(api, role):
    client, engine = api
    with Session(engine) as db:
        db.scalar(select(AdminUser)).role = role
        db.commit()
    for path in ("/admin/api/audit", "/admin/api/audit/export.csv", "/admin/api/audit/verify"):
        assert client.get(path).status_code == 403
