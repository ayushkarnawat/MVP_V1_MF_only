import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Column, MetaData, Table, UniqueConstraint, Uuid, create_engine, inspect


def test_history_model_contract():
    from app.models.reference import SchemeHolding, SchemeHoldingHistory

    table = SchemeHoldingHistory.__table__
    assert set(table.columns.keys()) == {
        "id", "scheme_id", "month", "isin", "name", "sector", "weight_pct", "shares",
        "market_value", "rating_raw", "rating_bucket", "ytm", "maturity_date", "instrument_kind", "run_id",
    }
    assert sorted(tuple(c.name for c in index.columns) for index in table.indexes) == [("run_id",), ("scheme_id", "month")]
    assert any(isinstance(c, UniqueConstraint) and tuple(c.columns.keys()) ==
               ("scheme_id", "month", "isin", "name") for c in table.constraints)
    assert {fk.target_fullname for fk in table.foreign_keys} == {"schemes.id"}
    for name in ("rating_raw", "rating_bucket", "ytm", "maturity_date", "instrument_kind"):
        assert table.c[name].nullable
        assert str(table.c[name].type) == str(SchemeHolding.__table__.c[name].type)


def test_history_migration_sqlite_round_trip():
    from app.models.reference import SchemeHoldingHistory

    path = Path(__file__).resolve().parents[2] / "alembic/versions/0073_x0_holdings_history.py"
    spec = importlib.util.spec_from_file_location("history_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0072"
    engine = create_engine("sqlite://")
    metadata = MetaData()
    Table("schemes", metadata, Column("id", Uuid, primary_key=True))
    metadata.create_all(engine)
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            inspector = inspect(connection)
            assert {c["name"] for c in inspector.get_columns("scheme_holdings_history")} == set(
                SchemeHoldingHistory.__table__.columns.keys())
            assert sorted(tuple(i["column_names"]) for i in inspector.get_indexes("scheme_holdings_history")) == [
                ("run_id",), ("scheme_id", "month")]
            assert [tuple(c["column_names"]) for c in inspector.get_unique_constraints("scheme_holdings_history")] == [
                ("scheme_id", "month", "isin", "name")]
            migration.downgrade()
            assert "scheme_holdings_history" not in inspect(connection).get_table_names()
            migration.upgrade()
            assert "scheme_holdings_history" in inspect(connection).get_table_names()
    engine.dispose()
