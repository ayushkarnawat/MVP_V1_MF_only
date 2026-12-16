import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.base import Base
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.admin import AdminAuditLog, AdminUser
from app.services.admin.audit import verify_chain
from app.services.settings import clear_settings_cache, flag_enabled, get_setting


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    clear_settings_cache()
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AppSetting.__table__, FeatureFlag.__table__])
    with Session(engine) as db:
        yield db
    engine.dispose()
    clear_settings_cache()


def test_setting_reader_ignores_unapproved_ops_draft(db):
    owner, ops = str(uuid.uuid4()), str(uuid.uuid4())
    db.add_all([
        AppSetting(key="freshness.amber_days", value=30, effective_from=date(2026, 1, 1),
                   set_by=owner, approved_by=owner, reason="Approved baseline"),
        AppSetting(key="freshness.amber_days", value=20, effective_from=date(2026, 12, 1),
                   set_by=ops, approved_by=None, reason="Pending review"),
    ])
    db.commit()
    assert get_setting(db, "freshness.amber_days", 30, on=date(2026, 12, 1)) == 30


def test_flag_reader_ignores_unapproved_production_proposal(db):
    db.add(FeatureFlag(key="mfcentral", environment="production", on=True, allow_list=[],
                       set_by=str(uuid.uuid4()), approved_by=None))
    db.commit()
    assert flag_enabled(db, "mfcentral") is False


@pytest.fixture
def writers(db):
    from app.services.admin import settings_admin

    Base.metadata.create_all(db.get_bind(), tables=[AdminUser.__table__, AdminAuditLog.__table__])
    actors = [AdminUser(email=f"invented.{name}@example.test", name=f"Invented {name}", role=role, status="active")
              for name, role in (("owner", "owner"), ("second", "owner"), ("ops", "ops"), ("support", "support"))]
    db.add_all(actors)
    db.commit()
    return settings_admin, *actors


def test_ops_draft_is_not_effective_until_owner_approves(db, writers):
    admin, owner, _, ops, _ = writers
    row_id = admin.propose_setting(db, ops, "freshness.amber_days", 20, effective_from=date(2026, 1, 1), reason="Test")
    row = db.get(AppSetting, row_id)
    assert row.set_by == str(ops.id) and row.approved_by is None
    assert get_setting(db, row.key, 30, on=date(2026, 12, 1)) == 30
    admin.approve_setting(db, owner, row_id, reason="Reviewed")
    assert row.approved_by == str(owner.id)
    assert get_setting(db, row.key, 30, on=date(2026, 12, 1)) == 20


def test_owner_proposal_effective_from_its_date_only(db, writers):
    admin, owner, *_ = writers
    admin.propose_setting(db, owner, "xray.change_pct", "0.75", effective_from=date(2027, 1, 1), reason="Test")
    assert get_setting(db, "xray.change_pct", Decimal("0.25"), on=date(2026, 12, 31)) == Decimal("0.25")
    assert get_setting(db, "xray.change_pct", Decimal("0.25"), on=date(2027, 1, 1)) == Decimal("0.75")


@pytest.mark.parametrize("key,value", [("unknown", 1), ("xray.change_pct", "-1"), ("xray.change_pct", "NaN"),
                                      ("freshness.amber_days", 35), ("freshness.red_days", 30),
                                      ("reminders.day_of_month", 32), ("notify.quiet_from", "25:00"),
                                      ("vault.storage_mb", True), ("xray.change_pct", 0.5)])
def test_unknown_key_and_out_of_range_value_refused(db, writers, key, value):
    admin, owner, *_ = writers
    with pytest.raises(admin.SettingsError):
        admin.propose_setting(db, owner, key, value, effective_from=date(2026, 1, 1), reason="Test")
    assert db.scalars(select(AppSetting)).all() == []


def test_approval_revalidates_changed_thresholds(db, writers):
    admin, owner, _, ops, _ = writers
    pending = admin.propose_setting(db, ops, "freshness.amber_days", 34, effective_from=date(2026, 1, 1), reason="Test")
    admin.propose_setting(db, owner, "freshness.red_days", 32, effective_from=date(2026, 1, 1), reason="Test")
    with pytest.raises(admin.SettingsError):
        admin.approve_setting(db, owner, pending, reason="Review")
    assert db.get(AppSetting, pending).approved_by is None


def test_future_threshold_changes_remain_consistent(db, writers):
    admin, owner, *_ = writers
    admin.propose_setting(db, owner, "freshness.amber_days", 34, effective_from=date(2027, 2, 1), reason="Test")
    with pytest.raises(admin.SettingsError):
        admin.propose_setting(db, owner, "freshness.red_days", 32, effective_from=date(2027, 1, 1), reason="Test")


def test_rollback_adds_row_and_keeps_history(db, writers):
    admin, owner, *_ = writers
    first = admin.propose_setting(db, owner, "xray.change_pct", "0.5", effective_from=date(2026, 1, 1), reason="Test")
    admin.propose_setting(db, owner, "xray.change_pct", "0.75", effective_from=date(2026, 1, 1), reason="Test")
    restored = admin.rollback_setting(db, owner, "xray.change_pct", first, effective_from=date(2026, 1, 1), reason="Restore")
    assert restored != first and len(db.scalars(select(AppSetting)).all()) == 3
    assert db.get(AppSetting, first).value == "0.5"
    assert get_setting(db, "xray.change_pct", Decimal("0.25"), on=date(2026, 12, 1)) == Decimal("0.5")


def test_rejected_draft_cannot_be_approved_or_rolled_back(db, writers):
    admin, owner, _, ops, _ = writers
    pending = admin.propose_setting(db, ops, "reminders.weekly_cap", 2, effective_from=date(2026, 1, 1), reason="Test")
    admin.reject_setting(db, owner, pending, reason="Rejected")
    with pytest.raises(admin.SettingsError):
        admin.approve_setting(db, owner, pending, reason="Review")
    with pytest.raises(admin.SettingsError):
        admin.rollback_setting(db, owner, "reminders.weekly_cap", pending, effective_from=date(2026, 1, 1), reason="Restore")
    assert db.get(AppSetting, pending) is not None and db.get(AppSetting, pending).approved_by is None


@pytest.mark.parametrize("key", ["secret_limit", "api_key", "access_token", "PasswordLimit"])
def test_secret_like_keys_refused(db, writers, key):
    admin, owner, *_ = writers
    with pytest.raises(admin.SettingsError):
        admin.register_setting_spec(key, admin.SettingSpec("int", min=0, max=10, default=1))
    with pytest.raises(admin.SettingsError):
        admin.propose_setting(db, owner, key, 1, effective_from=date(2026, 1, 1), reason="Test")


def test_registered_spec_validates_new_key(db, writers):
    admin, owner, *_ = writers
    key = "test.setting_limit"
    admin.register_setting_spec(key, admin.SettingSpec("int", min=1, max=5, default=1))
    try:
        row_id = admin.propose_setting(db, owner, key, 3, effective_from=date(2026, 1, 1), reason="Test")
        assert db.get(AppSetting, row_id).value == 3
        with pytest.raises(admin.SettingsError):
            admin.propose_setting(db, owner, key, 6, effective_from=date(2026, 1, 1), reason="Test")
    finally:
        admin.SETTING_SPECS.pop(key, None)


def test_production_flag_needs_second_owner_and_keeps_live_value(db, writers):
    admin, owner, second, *_ = writers
    pending = admin.propose_flag(db, owner, "mfcentral", "production", True, [], reason="Test")
    assert not flag_enabled(db, "mfcentral")
    with pytest.raises(admin.SettingsError) as error:
        admin.approve_flag(db, owner, pending, reason="Review")
    assert error.value.status_code == 403
    admin.approve_flag(db, second, pending, reason="Reviewed")
    assert flag_enabled(db, "mfcentral")
    off = admin.propose_flag(db, owner, "mfcentral", "production", False, [], reason="Test off")
    assert off != pending and flag_enabled(db, "mfcentral")
    admin.approve_flag(db, second, off, reason="Reviewed")
    assert not flag_enabled(db, "mfcentral")


def test_ops_can_stage_but_cannot_propose_or_approve_production(db, writers, monkeypatch):
    admin, owner, _, ops, _ = writers
    with pytest.raises(admin.SettingsError):
        admin.propose_flag(db, ops, "mfcentral", "production", True, [], reason="Test")
    pending = admin.propose_flag(db, owner, "mfcentral", "production", True, [], reason="Test")
    with pytest.raises(admin.SettingsError):
        admin.approve_flag(db, ops, pending, reason="Review")
    admin.propose_flag(db, ops, "mfcentral", "staging", True, [], reason="Stage")
    monkeypatch.setattr(settings, "environment", "staging")
    assert flag_enabled(db, "mfcentral")


def test_deactivated_proposer_cannot_supply_first_owner_approval(db, writers):
    admin, owner, second, *_ = writers
    pending = admin.propose_flag(db, owner, "mfcentral", "production", True, [], reason="Test")
    owner.status = "deactivated"
    db.commit()
    with pytest.raises(admin.SettingsError):
        admin.approve_flag(db, second, pending, reason="Review")
    assert not flag_enabled(db, "mfcentral")


def test_kill_switch_immediate_clears_allowlist_and_blocks_stale_approval(db, writers):
    admin, owner, second, *_ = writers
    account = uuid.uuid4()
    pending = admin.propose_flag(db, owner, "mfcentral", "production", False, [account], reason="Rollout")
    admin.approve_flag(db, second, pending, reason="Review")
    assert flag_enabled(db, "mfcentral", account_id=account)
    later_pending = admin.propose_flag(db, owner, "mfcentral", "production", True, [], reason="Expand")
    killed = admin.kill_switch(db, owner, "mfcentral", "production", reason="Emergency off")
    assert db.get(FeatureFlag, killed).allow_list == []
    assert not flag_enabled(db, "mfcentral", account_id=account)
    with pytest.raises(admin.SettingsError):
        admin.approve_flag(db, second, later_pending, reason="Stale review")
    assert not flag_enabled(db, "mfcentral")


def test_every_writer_needs_reason_and_audits_before_after(db, writers):
    admin, owner, second, ops, support = writers
    with pytest.raises(admin.SettingsError):
        admin.propose_setting(db, owner, "reminders.weekly_cap", 2, effective_from=date(2026, 1, 1), reason="  ")
    with pytest.raises(admin.SettingsError):
        admin.propose_setting(db, support, "reminders.weekly_cap", 2, effective_from=date(2026, 1, 1), reason="Test")
    pending = admin.propose_setting(db, ops, "reminders.weekly_cap", 2, effective_from=date(2026, 1, 1), reason="Propose")
    admin.approve_setting(db, owner, pending, reason="Review")
    pending_flag = admin.propose_flag(db, owner, "mfcentral", "production", True, [], reason="Propose")
    admin.approve_flag(db, second, pending_flag, reason="Review")
    admin.kill_switch(db, owner, "mfcentral", "production", reason="Off")
    rows = db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id)).all()
    assert [row.action for row in rows] == ["settings.propose", "settings.approve", "flags.propose", "flags.approve", "flags.kill"]
    assert all(row.before is not None and row.after is not None and row.reason for row in rows)
    assert verify_chain(db).ok


def test_audit_failure_rolls_back_writer(db, writers, monkeypatch):
    admin, owner, *_ = writers
    def failed(*args, **kwargs):
        raise RuntimeError("Invented audit failure")
    monkeypatch.setattr(admin, "audit", failed)
    with pytest.raises(RuntimeError):
        admin.propose_setting(db, owner, "reminders.weekly_cap", 2, effective_from=date(2026, 1, 1), reason="Test")
    assert db.scalars(select(AppSetting)).all() == []




@pytest.mark.parametrize("max_hours,age_hours,expired", [(None, 25, True), (None, 24, False), (48, 25, False)])
def test_production_flag_approval_age_is_bounded_and_configurable(db, writers, monkeypatch, max_hours, age_hours, expired):
    from datetime import datetime, timedelta, timezone
    admin, owner, second, *_ = writers
    fixed = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed
    monkeypatch.setattr(admin, "datetime", Clock)
    if max_hours is not None:
        admin.propose_setting(db, owner, "admin.flag_approval_max_hours", max_hours,
                              effective_from=date(2026, 1, 1), reason="Expiry setting")
    pending = admin.propose_flag(db, owner, "mfcentral", "production", True, [], reason="Propose")
    db.get(FeatureFlag, pending).at = fixed - timedelta(hours=age_hours)
    db.commit()
    if expired:
        with pytest.raises(admin.SettingsError) as error:
            admin.approve_flag(db, second, pending, reason="Review")
        assert error.value.detail == "flag_proposal_expired"
        assert db.get(FeatureFlag, pending).approved_by is None
        assert not flag_enabled(db, "mfcentral")
    else:
        admin.approve_flag(db, second, pending, reason="Review")
        assert db.get(FeatureFlag, pending).approved_by == str(second.id)


@pytest.mark.parametrize("key,value,invalid", [
    ("journal.overlap_rise_pct", "12.5", "101"),
    ("journal.stock_line_pct", "6.5", "-1"),
    ("journal.silence_months", 9, 0),
])
def test_journal_settings_can_be_changed_with_validation(db, writers, key, value, invalid):
    admin, owner, *_ = writers
    row_id = admin.propose_setting(db, owner, key, value, effective_from=date(2026, 1, 1), reason="Reviewed")
    assert db.get(AppSetting, row_id).approved_by == str(owner.id)
    assert str(get_setting(db, key, value, on=date(2026, 12, 1))) == str(value)
    with pytest.raises(admin.SettingsError):
        admin.propose_setting(db, owner, key, invalid, effective_from=date(2026, 1, 1), reason="Invalid")


def test_the_api_process_registers_every_module_setting_spec():
    # Found 16 Dec 2026 (reverse-order full run): debt.computed_min_coverage was registered only when
    # something happened to import debt_numbers first, so the live API (app.main alone) left it off the
    # Settings page and refused edits to it. A fresh interpreter has no earlier imports to hide that.
    import subprocess
    import sys
    from pathlib import Path

    code = ("import app.main\n"
            "from app.services.admin.settings_admin import SETTING_SPECS\n"
            "missing = [k for k in ('debt.computed_min_coverage', 'debt.peer_min_funds', 'debt.stale_nav_days',\n"
            "           'risk_free.series', 'explore.score_visible') if k not in SETTING_SPECS]\n"
            "print('MISSING', missing)\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[3],
                         capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "MISSING []" in out.stdout, out.stdout
