import importlib.util
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import IntegrityError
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


def add(db, key, value, effective_from=date(2026, 1, 1)):
    row = AppSetting(key=key, value=value, effective_from=effective_from)
    db.add(row)
    db.flush()
    return row


def set_flag(db, *, on=False, allow_list=None, environment=None):
    row = FeatureFlag(
        key="mfcentral", environment=environment or reader.settings.environment,
        on=on, allow_list=allow_list or [],
    )
    db.add(row)
    db.flush()
    return row


def test_missing_key_returns_default(db_session):
    assert get_setting(db_session, "freshness.amber_days", 30) == 30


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
        "freshness.amber_days": (30, "days"), "freshness.red_days": (35, "days"),
        "reminders.day_of_month": (10, "day of month"), "reminders.weekly_cap": (1, "emails per week"),
        "overview.small_holding_pct": (2, "%"), "xray.change_pct": (Decimal("0.25"), "%"),
        "xray.highlight_pct": (1, "%"), "xray.highlight_sector_pct": (2, "%"),
        "vault.storage_mb": (500, "MB"), "vault.upload_max_mb": (10, "MB"),
        "notify.quiet_from": ("21:00", "IST"), "notify.quiet_until": ("08:00", "IST"),
    }
    assert KNOWN_FLAG_KEYS == ("mfcentral", "vault_forwarding", "scenario_hypotheticals")


def test_settings_flags_migration_round_trip(tmp_path):
    path = Path(__file__).resolve().parents[2] / "alembic/versions/p1_0a_settings_flags.py"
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
                with Session(bind=connection) as db:
                    add(db, "days", 25)
                    flag = set_flag(db, on=True)
                    assert flag.at is not None
                    assert get_setting(db, "days", 30) == 25
                    assert flag_enabled(db, "mfcentral") is True
                    with pytest.raises(IntegrityError), db.begin_nested():
                        set_flag(db)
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
