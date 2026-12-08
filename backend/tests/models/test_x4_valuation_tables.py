import importlib.util
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Numeric, create_engine, inspect, select
from sqlalchemy.exc import IntegrityError

from app.models.reference import FundPeMonthly, IndexPeMonthly, Scheme, StockValuationMonthly

MODELS = (StockValuationMonthly, FundPeMonthly, IndexPeMonthly)
MONTH = date(2026, 11, 1)
SID = UUID(int=1)
STAMP = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)


def migration_module():
    path = Path(__file__).resolve().parents[2] / "alembic/versions/0081_x4_valuation_tables.py"
    spec = importlib.util.spec_from_file_location("x4_valuation_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def record(model, **changes):
    values = dict(month=MONTH, pe=Decimal("12.345678"), computed_at=STAMP)
    if model is FundPeMonthly:
        values.update(scheme_id=SID, coverage_pct=Decimal("65.123456"))
    else:
        values.update(source="NSE", as_of_date=date(2026, 11, 30))
        if model is StockValuationMonthly:
            values.update(isin="INE000000001")
        else:
            values.update(index_key="nifty_500")
    values.update(changes)
    return model(**values)


@pytest.fixture
def db(db_session):
    db_session.add(Scheme(id=SID, name="Meadow Growth", amc_name="Meadow", sebi_category="Flexi Cap Fund"))
    db_session.commit()
    return db_session


def test_round_trip(db):
    db.add_all([record(model) for model in MODELS])
    db.commit()
    db.expire_all()
    for model in MODELS:
        row = db.scalars(select(model)).one()
        assert row.pe == Decimal("12.345678")
        assert row.month == MONTH and row.computed_at.replace(tzinfo=timezone.utc) == STAMP
        if model is FundPeMonthly:
            assert row.coverage_pct == Decimal("65.123456") and row.basis == "computed"
        else:
            assert row.as_of_date == date(2026, 11, 30) and row.source == "NSE"


@pytest.mark.parametrize("model", MODELS)
def test_unique_keys(db, model):
    db.add(record(model))
    db.commit()
    db.add(record(model))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    db.add(record(model, month=date(2026, 10, 1)))
    db.commit()
    assert len(db.scalars(select(model)).all()) == 2


def test_migration_round_trip():
    migration = migration_module()
    assert migration.down_revision == "0080"
    engine = create_engine("sqlite:///:memory:")
    Scheme.__table__.create(engine)
    with engine.begin() as connection, Operations.context(MigrationContext.configure(connection)):
        migration.upgrade()
        for model in MODELS:
            table = model.__table__
            assert table.name in inspect(connection).get_table_names()
            assert {index["name"] for index in inspect(connection).get_indexes(table.name)} == {f"ix_{table.name}_month"}
        connection.execute(StockValuationMonthly.__table__.insert().values(
            isin="INE000000001", month=MONTH, pe=Decimal("12.345678"), source="NSE"))
        assert connection.execute(select(StockValuationMonthly.pe)).scalar_one() == Decimal("12.345678")
        migration.downgrade()
        assert inspect(connection).get_table_names() == ["schemes"]
    engine.dispose()


def test_migration_matches_models():
    engine = create_engine("sqlite:///:memory:")
    Scheme.__table__.create(engine)
    with engine.begin() as connection, Operations.context(MigrationContext.configure(connection)):
        migration_module().upgrade()
        for model in MODELS:
            actual = {c["name"]: c["nullable"] for c in inspect(connection).get_columns(model.__tablename__)}
            assert actual == {c.name: c.nullable for c in model.__table__.columns}
    engine.dispose()


@pytest.mark.parametrize("model", MODELS)
@pytest.mark.parametrize("pe", [Decimal("0"), Decimal("-1"), None])
def test_non_positive_pe_rejected_null_allowed(db, model, pe):
    db.add(record(model, pe=pe))
    if pe is None:
        db.commit()
        assert db.scalars(select(model)).one().pe is None
    else:
        with pytest.raises(IntegrityError):
            db.commit()


def test_fund_pe_basis_only_computed(db):
    db.add(record(FundPeMonthly, basis="factsheet"))
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.parametrize("coverage", ["-0.000001", "100.000001", "0", "100"])
def test_fund_pe_coverage_range(db, coverage):
    db.add(record(FundPeMonthly, coverage_pct=Decimal(coverage)))
    if Decimal(coverage) in (0, 100):
        db.commit()
    else:
        with pytest.raises(IntegrityError):
            db.commit()


def test_fund_pe_requires_existing_scheme(db):
    db.add(record(FundPeMonthly, scheme_id=UUID(int=2)))
    with pytest.raises(IntegrityError):
        db.commit()


def test_pe_columns_are_decimal():
    for model in MODELS:
        for name in ("pe", "coverage_pct") if model is FundPeMonthly else ("pe",):
            column = model.__table__.c[name]
            assert isinstance(column.type, Numeric) and column.type.asdecimal
            assert (column.type.precision, column.type.scale) == ((10, 6) if name == "coverage_pct" else (18, 6))
