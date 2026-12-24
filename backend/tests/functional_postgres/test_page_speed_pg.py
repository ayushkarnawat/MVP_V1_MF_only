"""For the manager: real PostgreSQL conflict handling under simultaneous saves."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.models.page_speed import PageSpeed
from app.services.admin import page_speed


def test_two_savers_at_once(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url, pool_size=2, max_overflow=0)
    schema = "speed_test_" + uuid4().hex
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        PageSpeed.__table__.create(connection)
    def factory():
        db = Session(engine)
        db.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        return db
    monkeypatch.setattr(page_speed, "SessionLocal", factory)
    barrier = Barrier(2)
    day = date(2026, 12, 23)
    monkeypatch.setattr(page_speed, "today_ist", lambda: day)
    def save(times):
        counter = page_speed.SpeedCounter()
        for ms in times:
            counter.add("GET /x", ms, day)
        barrier.wait(timeout=20)
        return counter.save()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert list(pool.map(save, ((2500, 500), (400, 400, 500)))) == [1, 1]
        with factory() as db:
            row = db.scalar(select(PageSpeed))
            assert (row.count, row.slow_count, row.total_ms, row.max_ms) == (5, 1, 4300, 2500)
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()
