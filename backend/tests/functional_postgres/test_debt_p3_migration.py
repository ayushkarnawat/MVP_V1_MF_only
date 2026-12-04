"""P3 migration against an isolated Postgres schema with no assumed seed rows."""
import importlib.util
import os
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Column, MetaData, Table, Uuid, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError


def test_debt_p3_migration_constraints_and_old_rows():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    from app.models.reference import DebtPeerStats, FundClassLog

    spec = importlib.util.spec_from_file_location(
        "debt_p3_migration", Path(__file__).resolve().parents[2] /
        "alembic/versions/0071_debt_p3_peer_stats_class_log.py",
    )
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = "debt_p3_" + uuid.uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
                schemes = Table("schemes", MetaData(), Column("id", Uuid, primary_key=True))
                schemes.create(connection)
                scheme_id = uuid.uuid4()
                connection.execute(schemes.insert().values(id=scheme_id))
                with Operations.context(MigrationContext.configure(connection)):
                    migration.upgrade()
                assert set(inspect(connection).get_table_names()) == {
                    "schemes", "debt_peer_stats", "fund_class_log",
                }
                peer = DebtPeerStats.__table__
                row = dict(debt_type="GILT", plan_type="direct", metric="volatility",
                           p33=Decimal("1.123456"), p67=Decimal("2.654321"),
                           funds=6, as_of=date(2026, 11, 30))
                connection.execute(peer.insert().values(**row))
                assert connection.execute(peer.select()).one().p33 == row["p33"]
                with pytest.raises(IntegrityError), connection.begin_nested():
                    connection.execute(peer.insert().values(**row))
                log = FundClassLog.__table__
                row = dict(asset_class="DEBT", debt_type=None, tax_class="specified_mf",
                           source="category", seen_on=date(2026, 11, 30),
                           seen_at=datetime(2026, 11, 30, 7, tzinfo=timezone.utc))
                for missing in (None, uuid.uuid4()):
                    with pytest.raises(IntegrityError), connection.begin_nested():
                        connection.execute(log.insert().values(scheme_id=missing, **row))
                connection.execute(log.insert().values(scheme_id=scheme_id, **row))
                assert connection.execute(log.select()).one().scheme_id == scheme_id
                assert connection.execute(log.select()).one().seen_at == row["seen_at"]
                with Operations.context(MigrationContext.configure(connection)):
                    migration.downgrade()
                    assert inspect(connection).get_table_names() == ["schemes"]
                    assert connection.execute(schemes.select()).scalar_one() == scheme_id
                    migration.upgrade()
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
