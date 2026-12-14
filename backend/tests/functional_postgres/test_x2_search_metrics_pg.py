"""Manager-only: metrics search uses the real Postgres trigram indexes."""
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.services.explore import search
from tests.services.explore.test_search import NAMES, run, seed
from tests.services.explore.test_x2_search import store


def test_metrics_search_index_plan_and_thirty_names(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    monkeypatch.setattr(search, "held_scheme_ids", lambda db, user: frozenset())
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = "x2_search_" + uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
                connection.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
                for model in (Scheme, NavHistory, ExploreFundMetrics):
                    model.__table__.create(connection)
                with Session(bind=connection) as db:
                    rows = seed(db)
                    for stored in (False, True):
                        if stored:
                            store(db, rows)
                            for row in rows:
                                row.search_key = "obsolete"
                            db.flush()
                        for row, name in zip(rows, NAMES):
                            typo = name[:-2] + name[-1] + name[-2]
                            for query in (name[:4], f"{name} dir", f"{name} cumulative", f"{typo} equity"):
                                assert row.id in [result.scheme_id for result in run(db, query).all_funds[:5]]
                    connection.execute(text("ANALYZE explore_fund_metrics"))
                    # Assert index capability independent of the tiny synthetic table's cost.
                    connection.execute(text("SET LOCAL enable_seqscan = off"))
                    statement = search._search_statement("postgresql", "amber", "amber", ["amber"], use_metrics=True)
                    compiled = statement.compile(dialect=postgresql.dialect(paramstyle="named"),
                                                 compile_kwargs={"literal_binds": True})
                    plan = connection.execute(text("EXPLAIN (FORMAT JSON) " + str(compiled))).scalar_one()

                    def nodes(node):
                        yield node
                        for child in node.get("Plans", []):
                            yield from nodes(child)

                    assert any("Index" in node["Node Type"] and node.get("Index Name", "").startswith(
                        "ix_explore_fund_metrics_search_key_") for node in nodes(plan[0]["Plan"]))
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
