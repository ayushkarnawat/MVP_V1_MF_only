"""Claude only: isolated-schema checks on TEST_DATABASE_URL."""
import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text

pytestmark = pytest.mark.postgres


@pytest.fixture
def migrated_connection():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL required; Claude runs Postgres checks')
    engine = create_engine(url)
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0086_gre_metals.py'
    spec = importlib.util.spec_from_file_location('gre_metals_pg_migration', path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    with engine.connect() as connection:
        transaction = connection.begin()
        schema = 'gre_test_' + uuid4().hex
        try:
            connection.execute(text('CREATE SCHEMA ' + schema))
            connection.execute(text('SET LOCAL search_path TO ' + schema))
            connection.execute(text('CREATE TABLE schemes (id UUID PRIMARY KEY)'))
            connection.execute(text('CREATE TABLE disclosure_batches (id UUID PRIMARY KEY)'))
            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
                yield connection, migration
        finally:
            transaction.rollback()
    engine.dispose()


def test_postgres_migration_round_trip(migrated_connection):
    connection, migration = migrated_connection
    assert inspect(connection).get_columns('metal_rate_calibrations')[-1]['type'].__class__.__name__ == 'JSONB'
    migration.downgrade()
    assert set(inspect(connection).get_table_names()) == {'schemes', 'disclosure_batches'}


def test_postgres_disclosure_batch_fk_set_null(migrated_connection):
    connection, _ = migrated_connection
    sid, batch = uuid4(), uuid4()
    connection.execute(text('INSERT INTO schemes (id) VALUES (:id)'), {'id': sid})
    connection.execute(text('INSERT INTO disclosure_batches (id) VALUES (:id)'), {'id': batch})
    connection.execute(text("""INSERT INTO gold_etf_backing
        (scheme_id,as_of_date,kind,grams_held,fineness,gold_value,nav_on_date,ratio,disclosure_batch_id)
        VALUES (:sid,'2026-12-09','disclosure_check',485000,995,6781755000,100,140.39,:batch)"""),
        {'sid': sid, 'batch': batch})
    connection.execute(text('DELETE FROM disclosure_batches WHERE id=:id'), {'id': batch})
    row = connection.execute(text('SELECT disclosure_batch_id,grams_held,fineness,gold_value FROM gold_etf_backing')).one()
    assert row[0] is None
    assert tuple(str(n) for n in row[1:]) == ('485000.0000', '995.0000', '6781755000.0000')


@pytest.fixture
def pg_session():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL required; Claude runs Postgres checks')
    from sqlalchemy.orm import Session

    from app.db.base import Base
    import app.models  # noqa: F401  (registers every table on Base.metadata)

    engine = create_engine(url)
    schema = 'gold_gap_' + uuid4().hex
    names = ('schemes', 'nav_history', 'app_settings', 'metal_rates', 'metal_rate_anchors',
             'gold_etf_backing', 'metal_rate_calibrations', 'disclosure_batches')
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(text('CREATE SCHEMA ' + schema))
            connection.execute(text('SET LOCAL search_path TO ' + schema))
            tables = [Base.metadata.tables[name] for name in names if name in Base.metadata.tables]
            Base.metadata.create_all(connection, tables=tables)
            yield Session(bind=connection, autoflush=False)
        finally:
            transaction.rollback()
    engine.dispose()


def test_postgres_recalibration_of_the_staging_nav_gap(pg_session):
    """Same end-to-end path as test_nav_gap_calibration on Postgres: row deletes, JSONB block updates."""
    from datetime import date
    from decimal import Decimal as D

    from sqlalchemy import select

    from app.models.metals import MetalRate, MetalRateCalibration
    from app.services.metals.rate_engine import daily_rate
    from scripts.jobs.recalibrate_gold import recalibrate
    from tests.services.metals.test_nav_gap_calibration import RBI_11_DEC, load_staging

    load_staging(pg_session)
    pg_session.add(MetalRate(rate_date=date(2026, 12, 15), metal='gold', purity_code='24k',
        method='etf_nav_derived', price_per_g=D('10903.5053'), inputs_count=23, spread_pct=D('0.404710')))
    pg_session.flush()
    summary = recalibrate(pg_session, start=date(2026, 9, 1), end=date(2026, 12, 15))
    assert summary['rows_removed'] == 94 and summary['blocks_cleared'] == 6
    latest = pg_session.scalars(select(MetalRateCalibration).order_by(MetalRateCalibration.as_of.desc())).first()
    assert not any(state['blocked'] for state in latest.fit_inputs['tracking_blocks'].values())
    quote = daily_rate(pg_session, date(2026, 12, 15))
    assert quote.price_per_g > RBI_11_DEC * D('0.97') and quote.low_confidence and not quote.label_blocked
