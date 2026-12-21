"""Postgres-only (database migrated to head): the rc4 index P/E fix and the wired holdings backfill.

Everything runs in one transaction that is rolled back, so the database is left as it was.
"""
import os
import subprocess
import sys
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.reference import IndexPeMonthly, Scheme, SchemeHoldingHistory

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent


@pytest.fixture
def pg_session():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    # Earlier files in the same run (test_consent_trigger_postgres.py, the migration round trips) leave
    # the database at base; bring it to head first so this file does not depend on test order.
    up = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND_DIR,
                        env={**os.environ, "DATABASE_URL": url}, capture_output=True, text=True)
    assert up.returncode == 0, up.stderr
    engine = create_engine(url)
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()


def test_index_pe_upsert_for_the_two_indices(pg_session):
    import httpx
    from app.services.explore import valuation as v
    from app.services.explore.valuation_archive import NseValuationArchive
    from tests.services.explore.test_valuation_archive_indices import LIVE, _transport

    month = date(2026, 11, 1)
    now = datetime(2026, 12, 21, tzinfo=timezone.utc)
    with httpx.Client(transport=_transport(LIVE, [])) as client:
        reader = NseValuationArchive(pg_session, client=client, today=now.date(), pace_seconds=Decimal("0"))
        v.stage_index_month(pg_session, reader, month, now=now, dry_run=False)
        v.stage_index_month(pg_session, reader, month, now=now, dry_run=False)  # upsert, no duplicate
    rows = {row.index_key: row.pe for row in pg_session.query(IndexPeMonthly).filter_by(month=month)}
    assert rows["nifty_largemidcap_250"] == Decimal("23.81")
    assert rows["nifty_smallcap_250"] == Decimal("32.54")


def test_wired_backfill_commit_and_rerun_on_postgres(pg_session):
    from scripts import backfill_holdings_history as runner
    from app.services.analytics.portfolio_disclosure_backfill import DisclosureArchiveReader
    from tests.scripts.test_backfill_holdings_history import _StubSource, _wired_file

    scheme = Scheme(id=uuid.uuid4(), name="Quantum Example Fund - Direct " + uuid.uuid4().hex[:6],
                    amc_name="Quantum Mutual Fund", base_name="Quantum Example Fund",
                    sebi_category="Equity Scheme - Flexi Cap Fund")
    pg_session.add(scheme)
    pg_session.flush()
    source = _StubSource({date(2024, 10, 1): [_wired_file(date(2024, 10, 31))]})
    today = date(2026, 12, 7)
    first = runner.run(pg_session, DisclosureArchiveReader(pg_session, "quantum", [source]),
                       amc="quantum", months=26, today=today, dry_run=False)
    assert first.rows_written == 1
    second = runner.run(pg_session, DisclosureArchiveReader(pg_session, "quantum", [source]),
                        amc="quantum", months=26, today=today, dry_run=False)
    assert second.rows_written == 0
    rows = pg_session.query(SchemeHoldingHistory).filter_by(scheme_id=scheme.id).all()
    assert len(rows) == 1 and rows[0].month == date(2024, 10, 1) and str(rows[0].run_id) == first.run_id
