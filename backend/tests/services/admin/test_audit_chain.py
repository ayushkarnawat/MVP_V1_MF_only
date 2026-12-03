import hashlib
import json
from datetime import timezone

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser
from app.services.admin.audit import audit, audit_system, scrub, verify_chain
from app.services.admin.crypto import mask_ip


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminAuditLog.__table__])
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture
def owner(db):
    owner = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner", status="active")
    db.add(owner)
    db.commit()
    return owner


def rows(db):
    return db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id)).all()


def test_first_line_has_genesis_prev_hash(db, owner):
    audit(db, owner, "rules.schedule", "test", reason="Invented reason")
    db.commit()
    row, = rows(db)
    assert row.prev_hash == "0" * 64
    assert row.actor_id == owner.id
    assert row.actor_label == "Invented Owner (owner)"
    at = row.at.replace(tzinfo=timezone.utc).isoformat(timespec="microseconds")
    payload = {"actor_id": str(owner.id), "actor_label": "Invented Owner (owner)",
               "action": "rules.schedule", "target": "test", "before": None,
               "after": None, "reason": "Invented reason", "at": at}
    expected = hashlib.sha256(("0" * 64 + json.dumps(payload, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()
    assert row.hash == expected


def test_each_line_chains_to_the_one_before(db, owner):
    for index in range(3):
        audit(db, owner, "rules.schedule", str(index), reason="Test")
    db.commit()
    first, second, third = rows(db)
    assert second.prev_hash == first.hash
    assert third.prev_hash == second.hash


@pytest.mark.parametrize("reason,action", [("  ", "rules.schedule"), ("Test", "schedule")])
def test_reason_and_dotted_action_are_required(db, owner, reason, action):
    with pytest.raises(ValueError):
        audit(db, owner, action, "test", reason=reason)
    assert rows(db) == []


def test_update_and_delete_blocked_by_trigger(db, owner):
    audit(db, owner, "rules.schedule", "test", reason="Test")
    db.commit()
    for statement in ("UPDATE admin_audit_log SET reason='changed'", "DELETE FROM admin_audit_log"):
        with pytest.raises(DBAPIError, match="admin_audit_log_append_only"):
            with db.begin_nested():
                db.execute(text(statement))
    assert verify_chain(db).ok


def test_verify_ok_on_untouched_chain(db, owner):
    empty = verify_chain(db)
    assert (empty.ok, empty.checked, empty.first_bad_id, empty.head_id, empty.head_hash) == (True, 0, None, None, None)
    for index in range(3):
        audit(db, owner, "rules.schedule", str(index), after={"z": 1, "a": {"value": "é"}}, reason="Test")
    db.commit()
    report = verify_chain(db)
    assert (report.ok, report.checked, report.first_bad_id) == (True, 3, None)
    assert (report.head_id, report.head_hash) == (rows(db)[-1].id, rows(db)[-1].hash)


@pytest.mark.parametrize("column,value", [("reason", "tampered"), ("prev_hash", "wrong"), ("hash", "wrong")])
def test_verify_names_first_bad_line(db, owner, column, value):
    for index in range(3):
        audit(db, owner, "rules.schedule", str(index), reason="Test")
    db.commit()
    middle = rows(db)[1].id
    db.execute(text("DROP TRIGGER admin_audit_log_no_update"))
    db.execute(text(f"UPDATE admin_audit_log SET {column}=:value WHERE id=:id"), {"value": value, "id": middle})
    report = verify_chain(db)
    assert (report.ok, report.checked, report.first_bad_id) == (False, 2, middle)


def test_verify_detects_removed_tail_via_head(db, owner):
    for index in range(3):
        audit(db, owner, "rules.schedule", str(index), reason="Test")
    db.commit()
    earlier = verify_chain(db)
    db.execute(text("DROP TRIGGER admin_audit_log_no_delete"))
    db.execute(text("DELETE FROM admin_audit_log WHERE id=:id"), {"id": earlier.head_id})
    current = verify_chain(db, expected_head=(earlier.head_id, earlier.head_hash))
    assert not current.ok and current.first_bad_id == earlier.head_id
    assert current.head_id != earlier.head_id
    assert current.head_hash != earlier.head_hash


def test_verify_since_id_checks_boundary_link(db, owner):
    for index in range(3):
        audit(db, owner, "rules.schedule", str(index), reason="Test")
    db.commit()
    middle = rows(db)[1].id
    report = verify_chain(db, since_id=middle)
    assert report.ok and report.checked == 2
    db.execute(text("DROP TRIGGER admin_audit_log_no_update"))
    db.execute(text("UPDATE admin_audit_log SET prev_hash='wrong' WHERE id=:id"), {"id": middle})
    report = verify_chain(db, since_id=middle)
    assert not report.ok and report.first_bad_id == middle


def test_verify_since_id_past_head_returns_checkpoint(db, owner):
    audit(db, owner, "rules.schedule", "test", reason="Test")
    row, = rows(db)
    report = verify_chain(db, since_id=row.id + 1)
    assert (report.ok, report.checked, report.head_id, report.head_hash) == (True, 0, row.id, row.hash)


def test_audit_scrubs_secret_keys(db, owner):
    payload = {"Password": "invented", "nested": [{"apiToken": "invented", "note": "visible"}],
               "totp_secret": "invented", "pan": "invented", "recovery": "invented", "otp": "invented"}
    expected = {"Password": "[removed]", "nested": [{"apiToken": "[removed]", "note": "visible"}],
                "totp_secret": "[removed]", "pan": "[removed]", "recovery": "[removed]", "otp": "[removed]"}
    assert scrub(payload) == expected
    assert payload["Password"] == "invented"
    audit(db, owner, "rules.schedule", "test", before=payload, after=payload, reason="Test")
    db.commit()
    row, = rows(db)
    assert row.before == expected and row.after == expected
    assert verify_chain(db).ok


def test_audit_system_has_no_actor(db):
    audit_system(db, "signin.locked", "invented", after={"token": "invented"}, reason="IP " + mask_ip("192.0.2.7"))
    db.commit()
    row, = rows(db)
    assert row.actor_id is None and row.actor_label == "system"
    assert row.reason == "IP 192.0.•.•"
    assert row.before is None and row.after == {"token": "[removed]"}
    assert verify_chain(db).ok


def test_caller_rollback_removes_change_and_audit(db, owner):
    owner.name = "Changed Owner"
    audit(db, owner, "admins.edit", "test", reason="Test")
    db.rollback()
    assert rows(db) == []
    assert owner.name == "Invented Owner"


def test_audit_failure_rolls_back_caller_change(db, owner):
    owner.name = "Changed Owner"
    db.flush()
    with pytest.raises(TypeError):
        audit(db, owner, "admins.edit", "test", after={"unsupported": object()}, reason="Test")
    db.commit()
    assert owner.name == "Invented Owner"
    assert rows(db) == []


def test_audit_works_in_existing_deferred_transaction(db, owner):
    db.execute(text("BEGIN"))
    assert rows(db) == []
    audit(db, owner, "rules.schedule", "test", reason="Test")
    db.commit()
    assert verify_chain(db).ok
