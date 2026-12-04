"""Task 2: run on a migrated disposable Postgres database, never SQLite."""
import os
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics.tbill_series import load_series
from scripts.jobs import tbill_series_daily as job

pytestmark = pytest.mark.postgres


def test_tbill_job_and_idempotent_load_pg(monkeypatch):
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL not set')
    engine = create_engine(url)
    assert engine.dialect.name == 'postgresql'
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, join_transaction_mode='create_savepoint') as db:
            series = 'test_tbill_task2'
            rows = [(date(2026, 3, 11), Decimal('5.2')), (date(2026, 3, 18), Decimal('5.3171'))]
            monkeypatch.setattr(job, 'get_setting', lambda db, key, default, **kw: series if key == 'risk_free.series' else 10)
            monkeypatch.setattr(job, 'backfill', lambda db, **kw: load_series(db, series, rows))
            assert job.run(db, today=date(2026, 3, 18)) == 0
            assert job.run(db, today=date(2026, 3, 18)) == 0
            assert load_series(db, series, rows) == 0
            stored = db.query(BenchmarkIndexHistory).filter_by(index_name=series, return_type=BenchmarkReturnType.PRICE).order_by(BenchmarkIndexHistory.date).all()
            assert [(r.date, r.value) for r in stored] == rows
        transaction.rollback()
    engine.dispose()
