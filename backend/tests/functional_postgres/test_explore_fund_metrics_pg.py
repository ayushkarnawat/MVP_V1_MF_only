"""Manager-only: migration, trigram/prefix operators and partial category index."""
import importlib.util
import os
import uuid
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text


def test_metrics_postgres_trigram_and_prefix_indexes():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    path = Path(__file__).resolve().parents[2] / "alembic/versions/0078_x2_explore_fund_metrics.py"
    spec = importlib.util.spec_from_file_location("x2_metrics_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = "x2_metrics_" + uuid.uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
                # Installed by 0076 in production; this test owns only an isolated schema.
                assert connection.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'pg_trgm'")).scalar_one() == 1
                connection.execute(text("CREATE TABLE schemes (id UUID PRIMARY KEY)"))
                with Operations.context(MigrationContext.configure(connection)):
                    migration.upgrade()
                    assert connection.execute(text("SELECT count(*) FROM explore_fund_metrics")).scalar_one() == 0
                    # The inspector's default schema is fixed at connect time (public), not this
                    # SET LOCAL path, and public holds a migrated explore_fund_metrics: name the schema.
                    columns = {column["name"]: column for column in inspect(connection).get_columns("explore_fund_metrics", schema=schema)}
                    assert columns["computed_at"]["type"].timezone
                    indexes = dict(connection.execute(text(
                        "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname=:schema"
                    ), {"schema": schema}).all())
                    assert "USING gin" in indexes["ix_explore_fund_metrics_search_key_trgm"]
                    assert "gin_trgm_ops" in indexes["ix_explore_fund_metrics_search_key_trgm"]
                    assert "text_pattern_ops" in indexes["ix_explore_fund_metrics_search_key_prefix"]
                    partial = indexes["ix_explore_fund_metrics_category_plan"]
                    assert "(category_key, plan_type)" in partial
                    assert "WHERE" in partial and "is_live" in partial and "eligibility = 'ok'" in partial
                    connection.execute(text("INSERT INTO schemes VALUES (:id)"), {"id": uuid.UUID(int=21)})
                    connection.execute(text(
                        "INSERT INTO explore_fund_metrics (scheme_id, name, amc_name, search_key, eligibility, "
                        "computed_at, formula_version) VALUES (:id, 'Synthetic Fund', 'Synthetic AMC', "
                        "'synthetic growth', 'ok', '2026-12-05 00:00:00+00', 'explore-v1')"
                    ), {"id": uuid.UUID(int=21)})
                    connection.execute(text("SET LOCAL enable_seqscan = off"))
                    for predicate, index_name in (
                        ("search_key % 'synthetic growth'", "ix_explore_fund_metrics_search_key_trgm"),
                        ("is_live AND eligibility = 'ok' AND category_key = 'flexi_cap' AND plan_type = 'direct'",
                         "ix_explore_fund_metrics_category_plan"),
                    ):
                        plan = connection.execute(text(
                            "EXPLAIN (COSTS OFF) SELECT scheme_id FROM explore_fund_metrics WHERE " + predicate
                        )).scalars().all()
                        assert index_name in " ".join(plan)
                    # Both search indexes can serve LIKE; isolate the prefix operator check.
                    connection.execute(text("DROP INDEX ix_explore_fund_metrics_search_key_trgm"))
                    prefix_plan = connection.execute(text(
                        "EXPLAIN (COSTS OFF) SELECT scheme_id FROM explore_fund_metrics "
                        "WHERE search_key LIKE 'synthetic%'"
                    )).scalars().all()
                    assert "ix_explore_fund_metrics_search_key_prefix" in " ".join(prefix_plan)
                    migration.downgrade()
                    assert "explore_fund_metrics" not in inspect(connection).get_table_names(schema=schema)
                    assert connection.execute(text("SELECT count(*) FROM schemes")).scalar_one() == 1
                    migration.upgrade()
                    assert connection.execute(text("SELECT count(*) FROM explore_fund_metrics")).scalar_one() == 0
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
