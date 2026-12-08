"""Manager-only: list escaping, siblings and household counts on Postgres."""
import os
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, Scheme
from app.services.explore import lists
from tests.services.explore.test_x2_list_gaps import NOW, USER, add, funds


def test_list_gaps_postgres(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    monkeypatch.setattr(lists, "held_scheme_ids", lambda *a: frozenset(UUID(int=n) for n in range(1, 402)))
    monkeypatch.setattr(lists, "get_setting", lambda *a, **kw: False)
    monkeypatch.setattr(lists, "overrides_for", lambda *a, **kw: {})
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = "x2_list_gaps_" + uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
                connection.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
                for model in (Scheme, ExploreFundMetrics):
                    model.__table__.create(connection)
                with Session(bind=connection) as db:
                    add(db, 1, name="Example a_ 100% Fund", family_key="a")
                    add(db, 2, name="Example ab 1000 Fund", family_key="a", plan_type="regular")
                    add(db, 3, name="Example inactive", family_key="a", is_live=False)
                    add(db, 4, name="Example side pocket", family_key="a", eligibility="side_pocket")
                    add(db, 5, name="Example \u00c9lan Fund")
                    for q in ("a_", "100%"):
                        assert [r.scheme_id.int for r in funds(db, q=q).rows] == [1]
                    assert [r.scheme_id.int for r in funds(db, q="\u00e9lan").rows] == [5]
                    assert [v.scheme_id.int for v in funds(db, q="a_").rows[0].variants] == [2]
                    for n in range(6, 402):
                        add(db, n, family_key=f"family-{n // 2}", plan_type="regular" if n % 2 else "direct")
                    summary = lists.categories(db, USER, now=NOW).rows[0]
                    # Family a + null-family scheme 5 + 198 paired families.
                    assert summary.held_count == 200
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
