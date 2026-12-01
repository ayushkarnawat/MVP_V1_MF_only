import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser


@pytest.fixture
def database():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminAuditLog.__table__])
    yield sessionmaker(bind=engine)
    engine.dispose()


def test_healthy_audit_check_records_head_counts(database, monkeypatch, capsys):
    from scripts.jobs import verify_admin_audit

    monkeypatch.setattr(verify_admin_audit, "SessionLocal", database)
    assert verify_admin_audit.main() == 0
    output = capsys.readouterr().out
    assert json.loads(output.removeprefix("JOB_SUMMARY ")) == {"checked": 0, "head_id": 0, "head_hash": "", "chain_ok": 1}


def test_broken_chain_emails_active_owners_only(database, monkeypatch, capsys):
    from scripts.jobs import verify_admin_audit

    monkeypatch.setattr(verify_admin_audit, "SessionLocal", database)
    sent = []
    monkeypatch.setattr(verify_admin_audit, "send_owner_alert", lambda email, report: sent.append(email))
    with database() as db:
        db.add_all([AdminUser(email="invented.owner@example.test", name="Owner", role="owner", status="active"),
                    AdminUser(email="invented.ops@example.test", name="Ops", role="ops", status="active"),
                    AdminUser(email="invented.inactive@example.test", name="Inactive", role="owner", status="deactivated"),
                    AdminAuditLog(actor_label="system", action="test.created", target="test", reason="Test", prev_hash="0" * 64, hash="1" * 64)])
        db.commit()
    assert verify_admin_audit.main() == 1
    assert sent == ["invented.owner@example.test"]
    assert json.loads(capsys.readouterr().out.removeprefix("JOB_SUMMARY "))["head_id"] == 1


def test_audit_check_database_failure_does_not_print_private_exception(monkeypatch, capsys):
    from scripts.jobs import verify_admin_audit

    def failed():
        raise RuntimeError("invented-private-database-detail")
    monkeypatch.setattr(verify_admin_audit, "SessionLocal", failed)
    assert verify_admin_audit.main() == 1
    assert "invented-private" not in capsys.readouterr().err
