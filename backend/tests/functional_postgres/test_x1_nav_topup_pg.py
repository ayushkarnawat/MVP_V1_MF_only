"""Run against a migrated disposable Postgres database."""
import os
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.reference import NavHistory
from app.services.explore.nav_topup import topup_prices
from tests.services.explore.test_nav_topup import amfi_row, scheme

pytestmark = pytest.mark.postgres


def test_topup_partitioned_nav_history_is_idempotent():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    assert engine.dialect.name == "postgresql"
    try:
        with engine.connect() as conn:
            transaction = conn.begin()
            try:
                with Session(bind=conn, join_transaction_mode="create_savepoint") as db:
                    fund = scheme(db, "X1TEST900001")
                    rows = [amfi_row(fund.amfi_code, Decimal("12.3456"), date(2026, 12, 7))]
                    assert topup_prices(db, rows, date(2026, 12, 7)).inserted == 1
                    assert topup_prices(db, rows, date(2026, 12, 7)).inserted == 0
                    assert db.query(NavHistory).filter_by(scheme_id=fund.id).one().nav == Decimal("12.3456")
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
