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
from sqlalchemy.orm import Session

from app.models.reference import FundScoreV2, Scheme

MONTH = date(2026, 11, 30)
NUMBERS = "median hit capture ir sortino relpe ter p_median p_hit p_capture p_ir p_sortino s_pe p_ter score".split()
FIELDS = set(NUMBERS + "scheme_id amfi_code plan_type sebi_category as_of tier band rank peer_count flags display_only status methodology_version computed_at".split())
HOLD_FIELDS = {'held_reason', 'published_at'}


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Scheme.__table__.create(engine)
    FundScoreV2.__table__.create(engine)
    with Session(engine) as session:
        session.add(Scheme(id=UUID(int=1), name="Cedar Growth", amc_name="Cedar",
                           sebi_category="Large Cap Fund"))
        session.commit()
        yield session
    engine.dispose()


def record(**changes):
    values = dict(scheme_id=UUID(int=1), amfi_code="100001", plan_type="direct",
                  sebi_category="Large Cap Fund", as_of=MONTH, tier="FULL",
                  methodology_version="2.0", computed_at=datetime(2026, 12, 1, tzinfo=timezone.utc))
    values.update(changes)
    return FundScoreV2(**values)


def test_table_exists_and_is_empty(db):
    assert "fund_score_v2" in inspect(db.get_bind()).get_table_names()
    assert db.scalars(select(FundScoreV2)).all() == []
    assert set(FundScoreV2.__table__.columns.keys()) == FIELDS | HOLD_FIELDS


@pytest.mark.parametrize("status", ["DRAFT", "PUBLISHED", "HELD"])
def test_round_trip(db, status):
    db.add(record(status=status, **{name: Decimal("1.234567") for name in NUMBERS},
                  rank=1, peer_count=10, flags=["small_peer_group"],
                  display_only={"max_drawdown": "-12.345678", "style_tag": "value"}))
    db.commit()
    db.expire_all()
    saved = db.get(FundScoreV2, (UUID(int=1), MONTH))
    assert saved.status == status and saved.rank == 1 and saved.peer_count == 10
    assert saved.flags == ["small_peer_group"]
    assert saved.display_only == {"max_drawdown": "-12.345678", "style_tag": "value"}
    for name in NUMBERS:
        assert getattr(saved, name) == Decimal("1.234567")
        column = FundScoreV2.__table__.c[name]
        assert isinstance(column.type, Numeric) and column.type.asdecimal
        assert (column.type.precision, column.type.scale) == (14, 6)


def test_defaults_and_unique_scheme_month(db):
    db.add(record())
    db.commit()
    saved = db.get(FundScoreV2, (UUID(int=1), MONTH))
    assert saved.status == "DRAFT" and saved.flags == [] and saved.display_only == {}
    db.add(record())
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    db.add(record(as_of=date(2026, 10, 31)))
    db.commit()
    assert len(db.scalars(select(FundScoreV2)).all()) == 2


def test_status_values_constrained(db):
    db.add(record(status="INVALID"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_new_columns_nullable_and_default_none(db):
    db.add(record())
    db.commit()
    row = db.get(FundScoreV2, (UUID(int=1), MONTH))
    assert row.held_reason is None and row.published_at is None
    assert all(FundScoreV2.__table__.c[key].nullable for key in HOLD_FIELDS)


def test_downgrade_drops_only_the_two_columns():
    root = Path(__file__).resolve().parents[2] / 'alembic/versions'
    def load(name):
        spec = importlib.util.spec_from_file_location(name, root / name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    base = load('0079_x2_fund_score_v2.py')
    hold = load('pipeline_sv2_score_hold_columns.py')
    assert hold.down_revision == '0083'
    engine = create_engine('sqlite:///:memory:')
    Scheme.__table__.create(engine)
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            base.upgrade()
            def columns():
                return [{**column, 'type': str(column['type'])}
                        for column in inspect(connection).get_columns('fund_score_v2')]
            before = columns()
            hold.upgrade()
            assert {c['name'] for c in inspect(connection).get_columns('fund_score_v2')} == FIELDS | HOLD_FIELDS
            hold.downgrade()
            assert columns() == before
            assert 'schemes' in inspect(connection).get_table_names()
    engine.dispose()


def test_migration_round_trip():
    path = Path(__file__).resolve().parents[2] / "alembic/versions/0079_x2_fund_score_v2.py"
    spec = importlib.util.spec_from_file_location("score_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0078"
    engine = create_engine("sqlite:///:memory:")
    Scheme.__table__.create(engine)
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            table = FundScoreV2.__table__
            assert {c["name"] for c in inspect(connection).get_columns(table.name)} == FIELDS
            connection.execute(table.insert().values(scheme_id=UUID(int=1), amfi_code="100001",
                               plan_type="direct", sebi_category="Large Cap Fund", as_of=MONTH,
                               tier="FULL", methodology_version="2.0"))
            assert connection.execute(select(table.c.status)).scalar_one() == "DRAFT"
            with pytest.raises(IntegrityError):
                connection.execute(table.update().values(status="INVALID"))
            migration.downgrade()
            assert table.name not in inspect(connection).get_table_names()
            assert "schemes" in inspect(connection).get_table_names()
    engine.dispose()
