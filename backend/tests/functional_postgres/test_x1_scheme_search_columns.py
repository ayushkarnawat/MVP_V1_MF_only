"""Manager-only: real Postgres index operators and migration round trip."""
import importlib.util
import os
import uuid
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text


def test_x1_search_key_postgres_trigram_and_prefix_indexes():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    spec = importlib.util.spec_from_file_location(
        "x1_search_columns", Path(__file__).resolve().parents[2] /
        "alembic/versions/x1_searchcols_x1_scheme_search_columns.py",
    )
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = "x1_search_" + uuid.uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
                connection.execute(text("CREATE TABLE schemes (id UUID PRIMARY KEY, name TEXT)"))
                scheme_id = uuid.uuid4()
                connection.execute(text("INSERT INTO schemes VALUES (:id, 'Synthetic Fund')"), {"id": scheme_id})
                with Operations.context(MigrationContext.configure(connection)):
                    migration.upgrade()
                    indexes = dict(connection.execute(text(
                        "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname=:schema"
                    ), {"schema": schema}).all())
                    assert "gin" in indexes["ix_schemes_search_key_trgm"]
                    assert "gin_trgm_ops" in indexes["ix_schemes_search_key_trgm"]
                    assert "text_pattern_ops" in indexes["ix_schemes_search_key"]
                    migration.downgrade()
                    assert {c["name"] for c in inspect(connection).get_columns("schemes")} == {"id", "name"}
                    assert connection.execute(text("SELECT id FROM schemes")).scalar_one() == scheme_id
                    migration.upgrade()
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
