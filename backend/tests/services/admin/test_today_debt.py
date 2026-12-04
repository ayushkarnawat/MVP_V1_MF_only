import json
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.models.admin import AdminUser, JobExecution
from app.models.app_settings import AppSetting
from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, FundClassLog
from app.services.admin import reference, today, today_modules
from app.services.admin.job_catalog import sync_registry
from tests.services.fund_page.factories import add_scheme, make_session

NOW = datetime(2026, 12, 4, 9, tzinfo=timezone.utc)
ON = NOW.date()


def fund(db, key):
    return add_scheme(db, key, "Debt Scheme - Corporate Bond Fund", SchemePlanType.DIRECT, key)


def actor(db, role="owner"):
    row = AdminUser(name="Invented Admin", email=f"{role}@example.test", role=role, status="active")
    db.add(row)
    db.flush()
    return row


def log(db, scheme, on, asset_class="debt", debt_type="medium_long"):
    row = FundClassLog(id=uuid.uuid7(), scheme_id=scheme.id, seen_on=on, asset_class=asset_class,
                       debt_type=debt_type, tax_class="specified", source="category")
    db.add(row)
    db.flush()
    return row


def test_rating_alert_stub_is_empty():
    from app.services.analytics.debt_file_alerts import rating_alert_state
    with make_session() as db:
        assert rating_alert_state(db) == []


def test_today_provider_appears_in_today_page_response(monkeypatch):
    from app.services.analytics import debt_file_alerts
    monkeypatch.setattr(today, "_PROVIDERS", {})
    today_modules.register_providers()
    assert "debt" in today._PROVIDERS
    # Keep the registered debt callback, without invoking unrelated providers.
    monkeypatch.setattr(today, "_PROVIDERS", {"debt": today._PROVIDERS["debt"]})
    with make_session() as db:
        scheme = fund(db, "a")
        log(db, scheme, ON-timedelta(days=1), "equity", None)
        log(db, scheme, ON)
        state = debt_file_alerts.RatingAlertState(scheme.id, scheme.name, "Alpha AMC", date(2026, 11, 1))
        monkeypatch.setattr(debt_file_alerts, "rating_alert_state", lambda session: [state, state])
        db.add(BenchmarkIndexHistory(index_name="tbill_91d", return_type=BenchmarkReturnType.PRICE,
                 date=ON-timedelta(days=11), value="5.62"))
        db.flush()
        page = today.today(db, NOW)
        lines = page.model_dump(mode="json")["needs_a_person"]["lines"]
        assert len(lines) == 3
        assert "1 house" in lines[0]["text"] and "Alpha AMC" in lines[0]["text"]
        assert "11 days" in lines[1]["text"] and lines[1]["link"] == "/admin/jobs"
        assert "1 fund" in lines[2]["text"] and lines[2]["link"] == "/admin/reference"


def test_today_fresh_series_and_no_changed_funds_are_quiet():
    from app.services.admin.today_debt import contribution
    with make_session() as db:
        db.add(BenchmarkIndexHistory(index_name="tbill_91d", return_type=BenchmarkReturnType.PRICE,
                 date=ON-timedelta(days=10), value="5.62"))
        db.flush()
        assert contribution(db, NOW).lines == []


def test_provider_registration_uses_current_registry_and_is_idempotent(monkeypatch):
    from app.services.admin import today_debt
    for _ in range(2):
        monkeypatch.setattr(today, "_PROVIDERS", {})
        today_debt.register_provider()
        today_debt.register_provider()
        assert list(today._PROVIDERS) == ["debt"]


def test_application_admin_startup_registers_debt_provider(monkeypatch):
    from app import main
    monkeypatch.setattr(today, "_PROVIDERS", {})
    monkeypatch.setattr(main, "register_tax_admin", lambda: None)
    monkeypatch.setattr(main, "_lock_admin_state", lambda db: None)
    monkeypatch.setattr(main, "_seed_consent_drafts", lambda: None)
    with make_session() as db:
        monkeypatch.setattr(main, "SessionLocal", lambda: db)
        main._initialize_admin_registry()
    assert "debt" in today._PROVIDERS


def test_classes_changed_tab_lists_only_changed_since():
    with make_session() as db:
        owner = actor(db)
        changed, old, first = [fund(db, key) for key in ("changed", "old", "first")]
        log(db, changed, ON-timedelta(days=3), "equity", None)
        log(db, changed, ON)
        log(db, old, ON-timedelta(days=3), "equity", None)
        log(db, old, ON-timedelta(days=2))
        log(db, first, ON)
        rows = reference.rows(db, owner, "classes_changed", since=ON, on=ON)
        assert len(rows) == 1
        assert rows[0]["scheme_id"] == changed.id
        assert rows[0]["before"]["asset_class"] == "equity"
        assert rows[0]["now"]["debt_type"] == "medium_long"
        assert rows[0]["seen_on"] == ON


def test_latest_completed_run_with_no_changes_clears_today_count():
    from app.services.admin.today_debt import classes_changed
    with make_session() as db:
        scheme = fund(db, "a")
        log(db, scheme, ON-timedelta(days=2), "equity", None)
        log(db, scheme, ON-timedelta(days=1))
        sync_registry(db)
        db.add(JobExecution(job="classify-funds-daily", started_at=NOW-timedelta(hours=1),
                           ended_at=NOW-timedelta(minutes=59), status="ok", triggered_by="cron"))
        db.flush()
        assert classes_changed(db, on=ON) == []


def test_future_run_does_not_hide_changes_in_a_past_view():
    from app.services.admin.today_debt import classes_changed
    with make_session() as db:
        scheme = fund(db, "a")
        log(db, scheme, ON-timedelta(days=1), "equity", None)
        log(db, scheme, ON)
        sync_registry(db)
        db.add(JobExecution(job="classify-funds-daily", started_at=NOW+timedelta(days=1),
                           ended_at=NOW+timedelta(days=1, minutes=1), status="ok", triggered_by="cron"))
        db.flush()
        assert len(classes_changed(db, on=ON)) == 1


def test_later_unchanged_run_on_same_day_clears_classes_changed():
    from app.services.admin.today_debt import classes_changed
    with make_session() as db:
        scheme = fund(db, "same-day")
        log(db, scheme, ON-timedelta(days=1), "equity", None)
        changed = log(db, scheme, ON)
        changed.seen_at = NOW+timedelta(seconds=30)
        sync_registry(db)
        db.add(JobExecution(job="classify-funds-daily", started_at=NOW,
                           ended_at=NOW+timedelta(minutes=1), status="ok", triggered_by="cron"))
        db.flush()
        assert len(classes_changed(db, on=ON)) == 1
        db.add(JobExecution(job="classify-funds-daily", started_at=NOW+timedelta(hours=1),
                           ended_at=NOW+timedelta(hours=1, minutes=1), status="ok", triggered_by="cron"))
        db.flush()
        assert classes_changed(db, on=ON) == []
        assert len(classes_changed(db, since=ON, on=ON)) == 1


def test_class_overrides_tab_lists_approved_rows():
    with make_session() as db:
        owner, scheme = actor(db), fund(db, "a")
        value = json.dumps({"asset_class": "debt", "debt_type": "medium_long", "tax_class": "specified",
                            "reason": "Reviewed", "until": "2026-12-31"})
        db.add_all([AppSetting(key=f"classifier.override.{scheme.id}", value=value,
                             effective_from=ON, approved_by="reviewer", reason="Reviewed"),
                    AppSetting(key=f"classifier.override.{scheme.id}", value=value,
                             effective_from=ON, approved_by=None)])
        db.flush()
        rows = reference.rows(db, owner, "class_overrides", on=ON)
        assert len(rows) == 1
        assert rows[0]["scheme_id"] == scheme.id and rows[0]["approved_by"] == "reviewer"
        assert rows[0]["value"] == value


@pytest.mark.parametrize("tab", ["classes_changed", "class_overrides"])
def test_reference_tabs_require_admin_permission(tab):
    with make_session() as db:
        support = actor(db, "support")
        with pytest.raises(reference.ReferenceError) as error:
            reference.rows(db, support, tab, on=ON)
        assert error.value.status_code == 403


def test_admin_reference_route_is_mounted():
    from app.main import app
    # No lifespan: verify the actual mounted route and authentication boundary.
    client = TestClient(app)
    try:
        for tab in ("classes_changed", "class_overrides"):
            assert client.get(f"/admin/api/reference/{tab}").status_code == 401
    finally:
        client.close()
