"""Manager-only PostgreSQL migration and guarded ON CONFLICT regression."""
import importlib.util
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.orm import Session

from app.models.enums import SchemePlanType
from app.models.reference import FundScoreV2, Scheme
from app.services.analytics.scorer_v2 import persist
from tests.services.analytics.scorer_v2.test_persist import BEFORE, MONTH, result


def test_migration_and_guarded_upsert_postgres(monkeypatch):
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL unset')
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = 'sv2_persist_' + uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
                Scheme.__table__.create(connection)
                root = Path(__file__).resolve().parents[2] / 'alembic/versions'
                def load(name):
                    spec = importlib.util.spec_from_file_location(name, root / name)
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    return module
                with Operations.context(MigrationContext.configure(connection)):
                    load('0079_x2_fund_score_v2.py').upgrade()
                    migration = load('pipeline_sv2_score_hold_columns.py')
                    migration.upgrade()
                    columns = {c['name']: c for c in inspect(connection).get_columns('fund_score_v2')}
                    assert columns['published_at']['type'].timezone
                    with Session(connection) as db:
                        sid = result().scheme_id
                        db.add(Scheme(id=sid, amfi_code='100001', name='Cedar Growth', amc_name='Cedar',
                                      sebi_category='Equity Scheme - Large Cap Fund', plan_type=SchemePlanType.DIRECT))
                        db.flush()
                        monkeypatch.setattr(persist, '_now', lambda: datetime(2026, 12, 9, tzinfo=timezone.utc))
                        persist.write_month(db, BEFORE, [result('60')])
                        persist.write_month(db, MONTH, [result('80')])
                        persist.write_month(db, MONTH, [result('81')])
                        assert db.get(FundScoreV2, (sid, MONTH)).score == 81
                        table = FundScoreV2.__table__
                        # Simulate an owner decision between the read and the upsert.
                        def owner_keeps(conn, cursor, statement, parameters, context, executemany):
                            if statement.startswith('INSERT INTO fund_score_v2'):
                                conn.execute(table.update().where(table.c.as_of == MONTH).values(held_reason='owner_kept'))
                        event.listen(connection, 'before_cursor_execute', owner_keeps)
                        try:
                            summary = persist.write_month(db, MONTH, [result('82')])
                        finally:
                            event.remove(connection, 'before_cursor_execute', owner_keeps)
                        db.expire_all()
                        row = db.get(FundScoreV2, (sid, MONTH))
                        assert row.score == 81 and row.held_reason == 'owner_kept'
                        assert summary.held == 1
                        assert len(db.scalars(select(FundScoreV2)).all()) == 2
                    migration.downgrade()
                    assert 'held_reason' not in {c['name'] for c in inspect(connection).get_columns('fund_score_v2')}
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
