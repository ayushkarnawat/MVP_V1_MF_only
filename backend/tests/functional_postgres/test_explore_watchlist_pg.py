"""Ledger: concurrent watchlist PUTs and migration up/down/up on Postgres."""
import importlib.util
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session

from app.models.notifications import NotificationKind
from app.models.reference import Scheme
from app.models.user import User, UserWatchlist
from tests.services.explore.test_watchlist import NOW, UID, SID, KINDS


def test_concurrent_put_and_migration_round_trip():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set")
    from app.services.explore.watchlist import put_watchlist
    engine = create_engine(url)
    schema = "watchlist_test_" + uuid4().hex
    spec = importlib.util.spec_from_file_location("watch_migration", Path(__file__).parents[2] / "alembic/versions/0080_x2_user_watchlist.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    barrier = Barrier(2)
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            User.__table__.create(connection)
            Scheme.__table__.create(connection)
            NotificationKind.__table__.create(connection)
            with Operations.context(MigrationContext.configure(connection)):
                module.upgrade()
            connection.execute(User.__table__.insert().values(id=UID, phone_number="+919100000301", created_at=NOW))
            connection.execute(Scheme.__table__.insert().values(id=SID, name="Cedar", amc_name="Cedar", sebi_category="Flexi Cap"))

        def save(alerts):
            with engine.connect() as connection:
                connection.execute(text(f'SET search_path TO "{schema}"'))
                connection.commit()
                with Session(connection) as db:
                    barrier.wait(timeout=15)
                    result = put_watchlist(db, UID, SID, alerts=alerts, now=NOW)
                    db.commit()
                    return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(save, (False, True)))
        assert all(result.added_at == NOW for result in results)
        with engine.begin() as connection:
            connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            assert len(connection.execute(select(UserWatchlist)).all()) == 1
            connection.execute(User.__table__.delete().where(User.id == UID))
            assert connection.execute(select(UserWatchlist)).all() == []
            with Operations.context(MigrationContext.configure(connection)):
                module.downgrade()
                assert "user_watchlist" not in inspect(connection).get_table_names()
                module.upgrade()
                assert set(connection.execute(select(NotificationKind.key)).scalars()) == KINDS
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()
