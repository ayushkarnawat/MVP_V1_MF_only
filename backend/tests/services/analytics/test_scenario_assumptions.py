import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser
from app.models.app_settings import AppSetting
from app.services.admin.audit import verify_chain
from app.services.admin.settings_admin import SettingSpec, setting_spec
from app.services.analytics.scenario_assumptions import (
    get_rate_change_pp,
    get_spread_pp,
    seed_draft_assumptions,
)
from app.services.settings import clear_settings_cache

SCENARIO = uuid.UUID(int=1)
ON = date(2026, 11, 1)
BUCKETS = ("sovereign", "aaa_a1plus", "aa", "a_and_below", "unrated")


@pytest.fixture
def db():
    clear_settings_cache()
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[
        AdminUser.__table__, AdminAuditLog.__table__, AppSetting.__table__,
    ])
    with Session(engine) as session:
        yield session
    engine.dispose()
    clear_settings_cache()


def add(db, suffix, value, effective_from=ON, *, approved_by="invented-owner"):
    db.add(AppSetting(key=f"scenario.{SCENARIO}.{suffix}", value=value,
                      effective_from=effective_from, approved_by=approved_by))
    db.commit()


def test_unapproved_rows_not_used(db):
    add(db, "rate_change_pp", "1.00", approved_by=None)
    add(db, "spread_pp.aa", "0.40", approved_by=None)
    assert get_rate_change_pp(db, SCENARIO, on=ON) is None
    assert get_spread_pp(db, SCENARIO, on=ON) == {}


def test_newest_effective_row_wins(db):
    for suffix in ("rate_change_pp", "spread_pp.aa"):
        add(db, suffix, "0.25", date(2026, 8, 1))
        add(db, suffix, "0.75", date(2026, 9, 1))
        add(db, suffix, "0.50", date(2026, 9, 1))
        add(db, suffix, "99", date(2026, 10, 1), approved_by=None)
        add(db, suffix, "2.00", date(2027, 1, 1))
    assert get_rate_change_pp(db, SCENARIO, on=ON) == Decimal("0.50")
    assert get_spread_pp(db, SCENARIO, on=ON) == {"aa": Decimal("0.50")}
    assert get_rate_change_pp(db, SCENARIO, on=date(2026, 8, 1)) == Decimal("0.25")
    assert get_rate_change_pp(db, uuid.UUID(int=2), on=ON) is None


def test_missing_key_returns_none(db):
    assert get_rate_change_pp(db, SCENARIO, on=ON) is None
    assert get_spread_pp(db, SCENARIO, on=ON) == {}


def test_seed_writes_draft_rows_only(db):
    actor = AdminUser(email="invented.ops@example.test", name="Invented Ops",
                      role="ops", status="active")
    db.add(actor)
    db.commit()
    # Task 0 draft table: rate followed by the five P1 rating buckets.
    drafts = (
        ("1.00", "0.00", "0.10", "0.40", "1.50", "2.00"),
        ("-1.00", "0.00", "0.15", "0.60", "2.00", "2.50"),
        ("0.25", "0.00", "0.05", "0.20", "0.75", "1.00"),
        ("1.50", "0.00", "0.15", "0.50", "1.75", "2.25"),
        ("-0.50", "0.00", "0.00", "0.10", "0.30", "0.50"),
    )
    suffixes = ("rate_change_pp", *(f"spread_pp.{bucket}" for bucket in BUCKETS))
    rows = [(uuid.UUID(int=index), suffix, Decimal(value))
            for index, values in enumerate(drafts, start=1)
            for suffix, value in zip(suffixes, values)]
    assert seed_draft_assumptions(db, rows, actor=actor, effective_from=ON,
                                  reason="Task 0 drafts pending sign-off") == 30
    saved = db.scalars(select(AppSetting).order_by(AppSetting.id)).all()
    assert [(row.key, row.value) for row in saved] == [
        (f"scenario.{scenario_id}.{suffix}", str(value)) for scenario_id, suffix, value in rows
    ]
    assert all(row.approved_by is None and row.set_by == str(actor.id)
               and row.effective_from == ON and row.reason == "Task 0 drafts pending sign-off"
               for row in saved)
    assert len(db.scalars(select(AdminAuditLog).where(
        AdminAuditLog.action == "settings.propose")).all()) == 30
    assert verify_chain(db).ok
    for scenario_id, _, _ in rows:
        assert get_rate_change_pp(db, scenario_id, on=ON) is None
        assert get_spread_pp(db, scenario_id, on=ON) == {}


def test_seed_rejects_owner_before_writing(db):
    actor = AdminUser(email="invented.owner@example.test", name="Invented Owner",
                      role="owner", status="active")
    db.add(actor)
    db.commit()
    with pytest.raises(ValueError, match="owner"):
        seed_draft_assumptions(db, [(SCENARIO, "rate_change_pp", Decimal("1"))],
                               actor=actor, effective_from=ON, reason="Draft only")
    assert db.scalars(select(AppSetting)).all() == []
    assert db.scalars(select(AdminAuditLog)).all() == []


def test_five_rating_keys_and_decimal_family(db):
    for bucket in BUCKETS:
        add(db, f"spread_pp.{bucket}", "0.00")
    add(db, "spread_pp.other", "3.00")
    assert get_spread_pp(db, SCENARIO, on=ON) == dict.fromkeys(BUCKETS, Decimal("0.00"))
    assert setting_spec(f"scenario.{SCENARIO}.rate_change_pp") == SettingSpec(
        "decimal", Decimal("-100"), Decimal("100"))
