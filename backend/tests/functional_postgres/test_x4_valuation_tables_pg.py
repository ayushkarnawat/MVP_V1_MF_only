"""Manager-only: monthly valuation DDL and constraints in an isolated schema."""
import os
import uuid
from datetime import date
from decimal import Decimal

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text

from tests.models.test_x4_valuation_tables import MODELS, migration_module


def test_valuation_tables_postgres():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = "x4_valuation_" + uuid.uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
                connection.execute(text("CREATE TABLE schemes (id UUID PRIMARY KEY)"))
                sid = uuid.UUID(int=1)
                connection.execute(text("INSERT INTO schemes VALUES (:id)"), {"id": sid})
                with Operations.context(MigrationContext.configure(connection)):
                    migration = migration_module()
                    migration.upgrade()
                    for model in MODELS:
                        table = model.__table__
                        assert inspect(connection).get_columns(table.name)[-1]["type"].timezone
                        assert {i["name"] for i in inspect(connection).get_indexes(table.name)} == {f"ix_{table.name}_month"}
                        values = dict(month=date(2026, 11, 1), pe=Decimal("12.345678"))
                        if table.name == "fund_pe_monthly":
                            values.update(scheme_id=sid, coverage_pct=Decimal("65.123456"))
                        else:
                            values.update(source="NSE")
                            if table.name == "stock_valuation_monthly":
                                values.update(isin="INE000000001")
                            else:
                                values.update(index_key="nifty_500")
                        connection.execute(table.insert().values(**values))
                        with pytest.raises(IntegrityError), connection.begin_nested():
                            connection.execute(table.insert().values(**values))
                        with pytest.raises(IntegrityError), connection.begin_nested():
                            connection.execute(table.insert().values(**{**values, "month": date(2026, 10, 1), "pe": Decimal("0")}))
                    migration.downgrade()
                    assert inspect(connection).get_table_names(schema=schema) == ["schemes"]
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
