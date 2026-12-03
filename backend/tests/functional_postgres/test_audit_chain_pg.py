import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser


@pytest.fixture
def audit_database():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url, pool_size=8, max_overflow=0)
    schema = "audit_test_" + uuid.uuid4().hex
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            Base.metadata.create_all(connection, tables=[AdminUser.__table__, AdminAuditLog.__table__])
        yield engine, schema
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()


def test_concurrent_audit_writes_keep_one_chain(audit_database):
    from app.services.admin.audit import audit, verify_chain

    engine, schema = audit_database
    owner_id = uuid.uuid4()
    with Session(engine) as db:
        db.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        db.add(AdminUser(id=owner_id, email="invented.owner@example.test", name="Invented Owner", role="owner"))
        db.commit()
    barrier = Barrier(8)

    def write(worker):
        barrier.wait(timeout=30)
        for index in range(5):
            with Session(engine) as db:
                db.execute(text(f'SET LOCAL search_path TO "{schema}"'))
                owner = db.get(AdminUser, owner_id)
                audit(db, owner, "test.concurrent", f"{worker}:{index}", reason="Test")
                db.commit()

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write, range(8)))
    with Session(engine) as db:
        db.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        report = verify_chain(db)
        rows = db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id)).all()
        assert report.ok and report.checked == 40
        assert [row.id for row in rows] == list(range(1, 41))
        assert len({row.prev_hash for row in rows}) == 40


def test_update_and_delete_blocked_by_trigger(audit_database):
    from app.services.admin.audit import audit_system, verify_chain

    engine, schema = audit_database
    with Session(engine) as db:
        db.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        audit_system(db, "test.created", "test", reason="Test")
        for statement in ("UPDATE admin_audit_log SET reason='changed'", "DELETE FROM admin_audit_log"):
            with pytest.raises(DBAPIError, match="admin_audit_log_append_only"):
                with db.begin_nested():
                    db.execute(text(statement))
        assert verify_chain(db).ok
