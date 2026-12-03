import os
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminSession, AdminUser, JobExecution, JobRegistry


ADMIN_TABLES = [AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                JobRegistry.__table__, JobExecution.__table__]


def test_admin_users_have_no_link_to_users():
    assert not any(fk.column.table.name == "users"
                   for table in (AdminUser.__table__, AdminSession.__table__)
                   for fk in table.foreign_keys)
    assert not any(name.startswith("totp_") or name in {"last_totp_step", "recovery_code_hashes"}
                   for name in AdminUser.__table__.columns.keys())


def test_admin_models_defaults_and_email_normalization():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=ADMIN_TABLES)
    with Session(engine) as db:
        admin = AdminUser(email="Invented.Owner@EXAMPLE.TEST", name="Invented Owner", role="owner")
        db.add(admin)
        db.flush()
        assert isinstance(admin.id, uuid.UUID)
        assert admin.email == "invented.owner@example.test"
        assert admin.status == "invited"
        assert admin.failed_attempts == 0
        assert admin.created_at is not None
        db.add(AdminUser(email="invented.owner@example.test", name="Duplicate", role="ops"))
        with pytest.raises(IntegrityError):
            db.flush()
    engine.dispose()


@pytest.mark.parametrize("stage,accepted", [("email", True), ("active", True), ("totp", False), ("enroll", False)])
def test_session_stage_is_email_or_active(stage, accepted):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=ADMIN_TABLES)
    with Session(engine) as db:
        db.add(AdminSession(admin_id=uuid.uuid4(), token_hash="a" * 64, stage=stage,
                            expires_at=datetime.now(timezone.utc)))
        if accepted:
            db.flush()
        else:
            with pytest.raises(IntegrityError):
                db.flush()
    engine.dispose()


def _check_audit_trigger(connection):
    connection.execute(AdminAuditLog.__table__.insert().values(
        actor_label="system", action="test.created", target="test", reason="Test",
        at=datetime.now(timezone.utc), prev_hash="0" * 64, hash="1" * 64))
    for statement in ("UPDATE admin_audit_log SET reason = 'changed'", "DELETE FROM admin_audit_log"):
        with pytest.raises(DBAPIError, match="admin_audit_log_append_only"):
            with connection.begin_nested():
                connection.execute(text(statement))
    if connection.dialect.name == "postgresql":
        with pytest.raises(DBAPIError, match="admin_audit_log_append_only"):
            with connection.begin_nested():
                connection.execute(text("TRUNCATE admin_audit_log"))
    assert connection.execute(text("SELECT count(*) FROM admin_audit_log")).scalar_one() == 1


def test_update_and_delete_blocked_by_trigger():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=ADMIN_TABLES)
    with engine.begin() as connection:
        _check_audit_trigger(connection)
    engine.dispose()


@pytest.mark.postgres
def test_postgres_update_and_delete_blocked_by_trigger():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    schema = "admin_test_" + uuid.uuid4().hex
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            Base.metadata.create_all(connection, tables=ADMIN_TABLES)
            from app.db.admin_audit_trigger_sql import install_admin_audit_triggers
            install_admin_audit_triggers(connection)
            _check_audit_trigger(connection)
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    finally:
        engine.dispose()


def test_only_missed_job_slots_are_unique():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=ADMIN_TABLES)
    now = datetime.now(timezone.utc)
    with Session(engine) as db:
        db.add(JobRegistry(name="test", group="test", display_name="Test", schedule="0 * * * *",
                           owner="ops", expected_minutes=5, late_after_minutes=10))
        db.flush()
        for status in ("ok", "ok", "missed"):
            row = JobExecution(job="test", started_at=now, expected_at=now,
                               status=status, triggered_by="cron")
            db.add(row)
            db.flush()
            assert isinstance(row.id, int)
            assert row.counts == {} and row.warnings == [] and row.params == {}
            assert row.dry_run is False
        db.add(JobExecution(job="test", started_at=now, expected_at=now,
                            status="missed", triggered_by="watcher"))
        with pytest.raises(IntegrityError):
            db.flush()
    engine.dispose()
