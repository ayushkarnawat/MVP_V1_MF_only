import importlib.util
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from app.services import settings as reader
from app.models.app_settings import AppSetting, FeatureFlag
from app.services.settings import (
    KNOWN_FLAG_KEYS, KNOWN_SETTING_KEYS, clear_settings_cache, flag_enabled, get_setting,
)


@pytest.fixture(autouse=True)
def reset_cache():
    clear_settings_cache()
    yield
    clear_settings_cache()


def add(db, key, value, effective_from=date(2026, 1, 1), *, approved_by="test-approver"):
    row = AppSetting(key=key, value=value, effective_from=effective_from, approved_by=approved_by)
    db.add(row)
    db.flush()
    return row


def set_flag(db, *, on=False, allow_list=None, environment=None, approved_by="test-approver", at=None):
    row = FeatureFlag(
        key="mfcentral", environment=environment or reader.settings.environment,
        on=on, allow_list=allow_list or [], approved_by=approved_by,
    )
    if at is not None:
        row.at = at
    db.add(row)
    db.flush()
    return row


def test_missing_key_returns_default(db_session):
    assert get_setting(db_session, "freshness.amber_days", 30) == 30


def test_setting_newer_draft_never_wins(db_session):
    add(db_session, "days", 28)
    add(db_session, "days", 25, date(2026, 6, 1), approved_by=None)
    assert get_setting(db_session, "days", 30, on=date(2026, 7, 1)) == 28


def test_draft_only_setting_returns_default_without_conversion(db_session, caplog):
    add(db_session, "days", "invalid draft", approved_by=None)
    assert get_setting(db_session, "days", 30) == 30
    assert "SETTING_BAD_VALUE" not in caplog.text


@pytest.mark.parametrize("approved_on,draft_on", [(False, True), (True, False)])
def test_flag_newer_draft_never_wins(db_session, approved_on, draft_on):
    set_flag(db_session, on=approved_on, at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    set_flag(db_session, on=draft_on, approved_by=None, at=datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert flag_enabled(db_session, "mfcentral") is approved_on


def test_pending_production_flag_reads_false_until_approved(db_session, monkeypatch):
    monkeypatch.setattr(reader.settings, "environment", "production")
    row = set_flag(db_session, on=True, approved_by=None, allow_list=[str(uuid.UUID(int=1))])
    assert flag_enabled(db_session, "mfcentral") is False
    assert flag_enabled(db_session, "mfcentral", account_id=uuid.UUID(int=1)) is False
    row.approved_by = "second-test-approver"
    db_session.flush()
    clear_settings_cache()
    assert flag_enabled(db_session, "mfcentral") is True


def test_flag_newest_approved_timestamp_wins_over_insert_order(db_session):
    set_flag(db_session, on=False, at=datetime(2026, 1, 2, tzinfo=timezone.utc))
    set_flag(db_session, on=True, at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert flag_enabled(db_session, "mfcentral") is False


def test_flag_tie_on_timestamp_takes_the_later_approved_row(db_session):
    at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    set_flag(db_session, on=True, at=at)
    set_flag(db_session, on=False, at=at)
    assert flag_enabled(db_session, "mfcentral") is False


def test_flag_uses_only_the_newest_approved_allow_list(db_session):
    set_flag(db_session, allow_list=[str(uuid.UUID(int=1))], at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    set_flag(db_session, allow_list=[str(uuid.UUID(int=2))], at=datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert flag_enabled(db_session, "mfcentral", account_id=uuid.UUID(int=1)) is False
    assert flag_enabled(db_session, "mfcentral", account_id=uuid.UUID(int=2)) is True


def test_approval_becomes_visible_when_the_cache_expires(db_session, monkeypatch):
    now = [0]
    monkeypatch.setattr(reader, "_clock", lambda: now[0])
    setting = add(db_session, "days", 25, approved_by=None)
    flag = set_flag(db_session, on=True, approved_by=None)
    assert get_setting(db_session, "days", 30) == 30
    assert flag_enabled(db_session, "mfcentral") is False
    setting.approved_by = flag.approved_by = "test-approver"
    db_session.flush()
    now[0] = 59
    assert get_setting(db_session, "days", 30) == 30
    assert flag_enabled(db_session, "mfcentral") is False
    now[0] = 60
    assert get_setting(db_session, "days", 30) == 25
    assert flag_enabled(db_session, "mfcentral") is True


def test_flag_model_allows_history_and_indexes_approved_row_lookup(db_session):
    schema = inspect(db_session.get_bind())
    assert not any(item["column_names"] == ["key", "environment"] for item in schema.get_unique_constraints("feature_flags"))
    assert any(item["column_names"] == ["key", "environment", "at"] for item in schema.get_indexes("feature_flags"))


def test_newest_effective_from_on_or_before_wins(db_session):
    add(db_session, "freshness.amber_days", 28)
    add(db_session, "freshness.amber_days", 25, date(2026, 6, 1))
    assert get_setting(db_session, "freshness.amber_days", 30, on=date(2026, 7, 1)) == 25
    assert get_setting(db_session, "freshness.amber_days", 30, on=date(2026, 3, 1)) == 28


def test_default_date_is_today_in_ist(db_session, monkeypatch):
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 6, 1, 20, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(reader, "datetime", FixedDatetime)
    add(db_session, "days", 25, date(2026, 6, 2))
    add(db_session, "days", 20, date(2026, 6, 3))
    assert get_setting(db_session, "days", 30) == 25


def test_future_dated_row_is_not_used_early(db_session):
    add(db_session, "days", 25, date(2026, 6, 2))
    assert get_setting(db_session, "days", 30, on=date(2026, 6, 1)) == 30


def test_tie_on_effective_from_takes_the_later_row(db_session):
    add(db_session, "days", 28)
    add(db_session, "days", 25)
    assert get_setting(db_session, "days", 30) == 25


def test_decimal_default_returns_decimal_not_float(db_session):
    add(db_session, "xray.change_pct", "0.35")
    value = get_setting(db_session, "xray.change_pct", Decimal("0.25"))
    assert value == Decimal("0.35") and isinstance(value, Decimal)


@pytest.mark.parametrize(("stored", "default", "expected"), [
    ("25", 30, 25), ("false", True, False), ("true", False, True),
    (0, True, False), (1, False, True), (23, "", "23"),
    ("2026-06-01", date(2026, 1, 1), date(2026, 6, 1)),
    (["a"], [], ["a"]), ({"a": 1}, {}, {"a": 1}),
])
def test_stored_value_is_returned_as_default_type(db_session, stored, default, expected):
    add(db_session, "typed", stored)
    value = get_setting(db_session, "typed", default)
    assert value == expected and type(value) is type(default)


@pytest.mark.parametrize(("stored", "default"), [
    ("private-invalid-value", 30), ("private-invalid-value", False),
    ("private-invalid-value", date(2026, 1, 1)), ("private-invalid-value", []),
    ("private-invalid-value", {}), ("NaN", Decimal("0.25")),
    ("Infinity", Decimal("0.25")), ("1.5", 30), (None, 30),
])
def test_bad_value_falls_back_and_logs_without_the_value(db_session, caplog, stored, default):
    add(db_session, "bad", stored)
    assert get_setting(db_session, "bad", default) == default
    assert "SETTING_BAD_VALUE key=bad" in caplog.text
    assert "private-invalid-value" not in caplog.text


def test_cache_expires_after_60_seconds(db_session, monkeypatch):
    now = [0]
    monkeypatch.setattr(reader, "_clock", lambda: now[0])
    row = add(db_session, "days", 28)
    assert get_setting(db_session, "days", 30) == 28
    row.value = 25
    db_session.flush()
    now[0] = 59
    assert get_setting(db_session, "days", 30) == 28
    now[0] = 60
    assert get_setting(db_session, "days", 30) == 25


def test_cache_is_per_on_date(db_session):
    add(db_session, "days", 28)
    add(db_session, "days", 25, date(2026, 6, 1))
    assert get_setting(db_session, "days", 30, on=date(2026, 3, 1)) == 28
    assert get_setting(db_session, "days", 30, on=date(2026, 7, 1)) == 25


def test_cached_value_respects_each_callers_default_type(db_session):
    add(db_session, "typed", "25")
    assert get_setting(db_session, "typed", 30) == 25
    assert get_setting(db_session, "typed", "") == "25"
    assert get_setting(db_session, "missing", 30) == 30
    assert get_setting(db_session, "missing", 40) == 40


def test_clear_settings_cache_refreshes_readers(db_session):
    row = add(db_session, "days", 28)
    flag = set_flag(db_session)
    assert get_setting(db_session, "days", 30) == 28
    assert flag_enabled(db_session, "mfcentral") is False
    row.value, flag.on = 25, True
    db_session.flush()
    clear_settings_cache()
    assert get_setting(db_session, "days", 30) == 25
    assert flag_enabled(db_session, "mfcentral") is True


def test_flag_missing_is_false(db_session):
    assert flag_enabled(db_session, "mfcentral") is False


def test_flag_on_is_true_for_everyone(db_session):
    set_flag(db_session, on=True, allow_list=[str(uuid.UUID(int=1))])
    assert flag_enabled(db_session, "mfcentral") is True
    assert flag_enabled(db_session, "mfcentral", account_id=uuid.UUID(int=2)) is True


def test_flag_allow_list_limits_reach(db_session):
    set_flag(db_session, allow_list=[str(uuid.UUID(int=1))])
    assert flag_enabled(db_session, "mfcentral", account_id=uuid.UUID(int=1)) is True
    assert flag_enabled(db_session, "mfcentral", account_id=uuid.UUID(int=2)) is False
    assert flag_enabled(db_session, "mfcentral") is False


def test_flag_row_of_another_environment_is_ignored(db_session, monkeypatch):
    monkeypatch.setattr(reader.settings, "environment", "development")
    set_flag(db_session, on=True, environment="production")
    assert flag_enabled(db_session, "mfcentral") is False
    monkeypatch.setattr(reader.settings, "environment", "production")
    assert flag_enabled(db_session, "mfcentral") is True


def test_flag_cache_expires_after_60_seconds(db_session, monkeypatch):
    now = [0]
    monkeypatch.setattr(reader, "_clock", lambda: now[0])
    row = set_flag(db_session)
    assert flag_enabled(db_session, "mfcentral") is False
    row.on = True
    db_session.flush()
    now[0] = 59
    assert flag_enabled(db_session, "mfcentral") is False
    now[0] = 61
    assert flag_enabled(db_session, "mfcentral") is True


def test_known_keys_match_the_contracts_file():
    assert KNOWN_SETTING_KEYS == {
        "admin.invite_expiry_days": (7, "days"), "admin.flag_approval_max_hours": (24, "hours"),
        "freshness.amber_days": (30, "days"), "freshness.red_days": (35, "days"),
        "reminders.day_of_month": (10, "day of month"), "reminders.weekly_cap": (1, "emails per week"),
        "overview.small_holding_pct": (2, "%"), "xray.change_pct": (Decimal("0.25"), "%"),
        "xray.highlight_pct": (1, "%"), "xray.highlight_sector_pct": (2, "%"),
        "vault.storage_mb": (500, "MB"), "vault.upload_max_mb": (10, "MB"),
        # Mira (added 31 December 2026)
        "mira.questions_a_day": (60, "questions"), "mira.characters": (500, "characters"),
        "notify.quiet_from": ("21:00", "IST"), "notify.quiet_until": ("08:00", "IST"),
        # Gold and Real Estate (added 10 Dec; each value is the shipped default)
        "assets.xirr_valuation_max_age_months": (12, "months"),
        "gold.anchor_low_confidence_days": (60, "days"),
        "gold.anchor_stop_days": (120, "days"),
        "gold.anchor_warn_days": (45, "days"),
        "gold.making_pct.bar": (1, "%"),
        "gold.making_pct.coin": (3, "%"),
        "gold.making_pct.jewellery": (12, "%"),
        "gold.median_outlier_pct": (3, "%"),
        "gold.min_clean_etfs": (3, "ETFs"),
        "gold.purity_factor.14k": (Decimal("0.585"), "factor"),
        "gold.purity_factor.18k": (Decimal("0.750"), "factor"),
        "gold.purity_factor.22k": (Decimal("0.916"), "factor"),
        "gold.spread_alert_pct": (Decimal("0.30"), "%"),
        "gold.outlier_mad_k": (Decimal("3.5"), "factor"),
        "gold.outlier_floor_pct": (Decimal("0.10"), "%"),
        "gold.outlier_max_trim_pct": (Decimal("20"), "%"),
        "gold.stale_business_days": (3, "business days"),
        "gold.unit_break_factor": (3, "factor"),
        "metal.rate_chain": (["etf_nav_derived", "admin_manual"], "providers"),
        "re.index_estimate_enabled": (True, "flag"),
        "re.nhb_link_ratio_by2018_to_by2024": (None, "ratio"),
        "re.reminder_repeat_months": (6, "months"),
        "re.value_nudge_months": (12, "months"),
        "reminders.family_weekly_cap": (1, "prompts per week"),
        "reminders.loan_balance_months": (6, "months"),
        "mira.packs_off": ([], "packs"),
        "reminders.sgb_maturity_days": (60, "days"),
    }
    assert KNOWN_FLAG_KEYS == ("mfcentral", "vault_forwarding", "scenario_hypotheticals", "gold", "real_estate", "assets.minors_enabled", "mira", "mira_model", "mira_checker", "mira_suggestions", "mira_voice", "mira_pictures")


def test_settings_flags_migration_round_trip(tmp_path):
    path = Path(__file__).resolve().parents[2] / "alembic/versions/0055_settings_flags.py"
    spec = importlib.util.spec_from_file_location("settings_flags_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0054"
    engine = create_engine(f"sqlite:///{(tmp_path / 'settings.db').as_posix()}")
    try:
        with engine.begin() as connection:
            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
                assert set(inspect(connection).get_table_names()) == {"app_settings", "feature_flags"}
                indexes = inspect(connection).get_indexes("app_settings")
                assert any(i["column_names"] == ["key", "effective_from"] for i in indexes)
                flag_indexes = inspect(connection).get_indexes("feature_flags")
                assert any(i["column_names"] == ["key", "environment", "at"] for i in flag_indexes)
                assert not any(i["column_names"] == ["key", "environment"] for i in inspect(connection).get_unique_constraints("feature_flags"))
                with Session(bind=connection) as db:
                    add(db, "days", 25)
                    flag = set_flag(db, on=True, at=datetime(2026, 1, 1, tzinfo=timezone.utc))
                    assert flag.at is not None
                    assert get_setting(db, "days", 30) == 25
                    assert flag_enabled(db, "mfcentral") is True
                    set_flag(db, on=False, at=datetime(2026, 1, 2, tzinfo=timezone.utc))
                    clear_settings_cache()
                    assert flag_enabled(db, "mfcentral") is False
                    assert db.scalar(select(AppSetting.created_at)) is not None
                migration.downgrade()
                assert inspect(connection).get_table_names() == []
    finally:
        engine.dispose()


def test_malformed_flag_value_raises_only_the_reader_error(db_session):
    row = set_flag(db_session)
    row.allow_list = {"invalid": "shape"}
    db_session.flush()
    with pytest.raises(reader.FlagReadError):
        flag_enabled(db_session, "mfcentral")
