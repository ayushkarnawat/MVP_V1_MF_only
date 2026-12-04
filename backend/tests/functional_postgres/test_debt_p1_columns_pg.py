"""Debt P1 migration on Postgres, isolated from application tables."""
import importlib.util
import os
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Column, MetaData, String, Table, Uuid, create_engine, inspect, select, text


def test_debt_p1_columns_and_footer_row():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    from app.models.reference import SchemeReportedValuation

    engine = create_engine(url)
    assert engine.dialect.name == "postgresql"
    schema = "debt_p1_" + uuid.uuid4().hex
    try:
        with engine.connect() as conn:
            transaction = conn.begin()
            try:
                conn.execute(text(f'CREATE SCHEMA "{schema}"'))
                conn.execute(text(f'SET LOCAL search_path TO "{schema}"'))
                metadata = MetaData()
                schemes = Table("schemes", metadata, Column("id", Uuid, primary_key=True))
                Table("stock_master", metadata, Column("isin", String(12), primary_key=True))
                metadata.create_all(conn)
                with Operations.context(MigrationContext.configure(conn)):
                    for name in ("0039_disclosure_batches_and_scheme_holdings",
                                 "0047_scheme_reported_valuation", "0070_debt_p1_columns"):
                        path = Path(__file__).resolve().parents[2] / f"alembic/versions/{name}.py"
                        spec = importlib.util.spec_from_file_location(name, path)
                        migration = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(migration)
                        migration.upgrade()
                columns = {c["name"]: c for c in inspect(conn).get_columns("scheme_holdings")}
                for name in ("rating_raw", "rating_bucket", "ytm", "maturity_date", "instrument_kind"):
                    assert columns[name]["nullable"] is True
                assert (columns["ytm"]["type"].precision, columns["ytm"]["type"].scale) == (8, 4)
                scheme_id = uuid.uuid4()
                conn.execute(schemes.insert().values(id=scheme_id))
                table = SchemeReportedValuation.__table__
                conn.execute(table.insert().values(
                    id=uuid.uuid4(), scheme_id=scheme_id, reference_period=date(2026, 9, 30),
                    metric="portfolio_ytm", value=Decimal("6.4200"), basis="not_stated",
                    method="file_footer", source_file="synthetic.xlsx", page=0,
                    parsed_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
                ))
                assert conn.execute(select(table.c.value)).scalar_one() == Decimal("6.4200")
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
