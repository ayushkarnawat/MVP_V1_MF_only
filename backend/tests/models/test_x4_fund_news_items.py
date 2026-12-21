import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import IntegrityError

from app.models.news import FundNewsItem
from app.models.reference import Scheme

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)


def record(**changes):
    values = dict(id=uuid5(NAMESPACE_URL, "FP|https://example.in/a"), family_key="FP",
                  url="https://example.in/a", title="Fund news", source="Example",
                  published_at=NOW, ingested_at=NOW, matched_by="fund_name")
    values.update(changes)
    return FundNewsItem(**values)


def migration_module():
    path = Path(__file__).resolve().parents[2] / "alembic/versions/0082_x4_fund_news_items.py"
    spec = importlib.util.spec_from_file_location("fund_news_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_round_trip(db_session):
    db_session.add(record())
    db_session.commit()
    db_session.expire_all()
    row = db_session.scalars(select(FundNewsItem)).one()
    assert (row.family_key, row.title, row.source, row.matched_by) == ("FP", "Fund news", "Example", "fund_name")
    assert row.published_at.replace(tzinfo=timezone.utc) == NOW
    assert row.ingested_at.replace(tzinfo=timezone.utc) == NOW


def test_unique_family_url(db_session):
    db_session.add(record())
    db_session.commit()
    db_session.add(record(id=uuid5(NAMESPACE_URL, "different")))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
    db_session.add(record(id=uuid5(NAMESPACE_URL, "FQ|https://example.in/a"), family_key="FQ"))
    db_session.commit()
    assert db_session.query(FundNewsItem).count() == 2


def test_matched_by_check(db_session):
    db_session.add(record(matched_by="manager_alone"))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_migration_round_trip():
    migration = migration_module()
    assert migration.down_revision == "0081"
    engine = create_engine("sqlite:///:memory:")
    Scheme.__table__.create(engine)
    with engine.begin() as conn, Operations.context(MigrationContext.configure(conn)):
        migration.upgrade()
        assert "fund_news_items" in inspect(conn).get_table_names()
        assert [i["name"] for i in inspect(conn).get_indexes("fund_news_items")] == ["ix_fund_news_items_family_published"]
        row = record()
        conn.execute(FundNewsItem.__table__.insert().values(**{
            c.name: getattr(row, c.name) for c in FundNewsItem.__table__.columns}))
        assert conn.execute(select(FundNewsItem.title)).scalar_one() == "Fund news"
        migration.downgrade()
        assert inspect(conn).get_table_names() == ["schemes"]
    engine.dispose()


def test_migration_matches_model():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn, Operations.context(MigrationContext.configure(conn)):
        migration_module().upgrade()
        inspector = inspect(conn)
        actual = {c["name"]: (str(c["type"]), c["nullable"]) for c in inspector.get_columns("fund_news_items")}
        assert actual == {c.name: (str(c.type.compile(engine.dialect)), c.nullable) for c in FundNewsItem.__table__.columns}
        assert inspector.get_foreign_keys("fund_news_items") == []
        assert inspector.get_pk_constraint("fund_news_items")["constrained_columns"] == ["id"]
        assert [u["column_names"] for u in inspector.get_unique_constraints("fund_news_items")] == [["family_key", "url"]]
        assert [c["sqltext"] for c in inspector.get_check_constraints("fund_news_items")] == ["matched_by IN ('fund_name', 'house_and_manager')"]
    engine.dispose()
