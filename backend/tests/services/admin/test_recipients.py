import importlib

import pytest

from app.models.admin import AdminUser


def test_recipients_split_trim_dedupe(db_session, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_EMAIL", " a@x.in, b@x.in,,a@x.in, c@x.in, ")
    service = importlib.import_module("app.services.admin.recipients")
    assert service.alert_recipients(db_session) == ["a@x.in", "b@x.in", "c@x.in"]


@pytest.mark.parametrize("setting", [None, " , , "])
def test_recipients_fall_back_to_owners(db_session, monkeypatch, setting):
    monkeypatch.delenv("OPS_ALERT_EMAIL", raising=False)
    if setting is not None:
        monkeypatch.setenv("OPS_ALERT_EMAIL", setting)
    db_session.add_all([
        AdminUser(email="owner@example.test", name="Owner", role="owner", status="active"),
        AdminUser(email="ops@example.test", name="Ops", role="ops", status="active"),
        AdminUser(email="inactive@example.test", name="Inactive", role="owner", status="deactivated"),
    ])
    db_session.commit()
    service = importlib.import_module("app.services.admin.recipients")
    assert service.alert_recipients(db_session) == ["owner@example.test"]
