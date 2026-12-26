import importlib.util
import os
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def test_reg_item_constraints_and_defaults():
    from app.models.reg_items import RegItem
    from app.db.base import Base
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(RegItem(source='sebi_circulars', address='https://www.sebi.gov.in/a', title='Title'))
        db.commit()
        item = db.query(RegItem).one()
        assert item.status == 'new' and item.words == [] and item.areas == [] and item.dates_found == []
        assert not item.baseline and item.first_seen and item.emailed_at is None
        db.add(RegItem(source='other', address=item.address, title='Duplicate'))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        item.status = 'invalid'
        with pytest.raises(IntegrityError):
            db.commit()


def test_migration_table_seed_and_downgrade():
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    path = Path(__file__).parents[3] / 'alembic/versions/0104_reg_items.py'
    assert path.exists(), 'migration 0104 is missing'
    spec = importlib.util.spec_from_file_location('reg_migration', path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine('sqlite://')
    with engine.begin() as conn:
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()
        row = conn.exec_driver_sql('SELECT source,address,baseline,status,note FROM reg_items').one()
        assert tuple(row) == ('package', 'pypi:casparser==1.5.0', 1, 'noted', 'Tested on 26 Dec 2026: stay on 1.3.0')
        indexes = inspect(conn).get_indexes('reg_items')
        assert any(i['column_names'] == ['address'] and i['unique'] for i in indexes)
        assert any(i['column_names'] == ['status', 'published'] for i in indexes)
        migration.downgrade()
        assert not inspect(conn).has_table('reg_items')
        migration.upgrade()


@pytest.mark.postgres
def test_postgres_migration_up_down_up():
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import text
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL is required')
    spec = importlib.util.spec_from_file_location('reg_migration_pg', Path(__file__).parents[3] / 'alembic/versions/0104_reg_items.py')
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine(url)
    schema = 'reg_watch_test_' + uuid.uuid4().hex
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            conn.execute(text(f'CREATE SCHEMA {schema}'))
            conn.execute(text(f'SET LOCAL search_path TO {schema}'))
            conn.execute(text('CREATE TABLE admin_users (id UUID PRIMARY KEY)'))
            migration.op = Operations(MigrationContext.configure(conn))
            for _ in range(2):
                migration.upgrade()
                assert conn.execute(text("SELECT address FROM reg_items")).scalar_one() == 'pypi:casparser==1.5.0'
                migration.downgrade()
                assert not inspect(conn).has_table('reg_items')
            migration.upgrade()
        finally:
            transaction.rollback()
    engine.dispose()
