"""For Claude: use the migrated test database, never a live service."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier, Event
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.models.mira import MiraPreference, MiraWatch
from app.models.user import User
from app.services.mira.status import set_preferences

pytestmark = pytest.mark.postgres


def test_two_tabs_create_one_preference_and_preserve_both_settings():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL is required')
    binding = create_engine(url)
    user_id = uuid4()
    with Session(binding) as db:
        db.add(User(id=user_id, phone_number='+919000009703', created_at=datetime.now(timezone.utc)))
        db.commit()
    barrier = Barrier(2)
    def save(values):
        with Session(binding) as db:
            owner = db.get(User, user_id)
            original = db.get
            first = True
            def get(cls, key, **kwargs):
                nonlocal first
                row = original(cls, key, **kwargs)
                if cls is MiraPreference and first:
                    first = False
                    assert row is None
                    barrier.wait(timeout=10)
                return row
            db.get = get
            set_preferences(db, owner, **values)
            db.commit()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(save, values) for values in ({'language': 'hi'}, {'popup': False})]
            for future in futures:
                future.result(timeout=20)
        with Session(binding) as db:
            pref, = db.scalars(select(MiraPreference).where(MiraPreference.user_id == user_id))
            assert (pref.language, pref.show_popup) == ('hi', False)
    finally:
        with Session(binding) as db:
            db.execute(delete(User).where(User.id == user_id)); db.commit()
        binding.dispose()


def test_finished_watch_is_unlocked_while_next_watch_is_running(monkeypatch):
    from app.services.mira import watches
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL is required')
    binding = create_engine(url)
    user_id = uuid4()
    with Session(binding) as db:
        db.add(User(id=user_id, phone_number='+919000009704', created_at=datetime.now(timezone.utc)))
        db.flush()
        rows = [MiraWatch(user_id=user_id, skill_key='portfolio.total_value') for _ in range(2)]
        db.add_all(rows); db.commit()
        keys = sorted(row.id for row in rows)
    entered, release = Event(), Event()
    def evaluate(db, row, now):
        if row.id == keys[1]:
            entered.set()
            assert release.wait(10)
        return False
    monkeypatch.setattr(watches, 'evaluate_watch', evaluate)
    def run():
        with Session(binding) as db:
            watches.run_due_watches(db, datetime.now(timezone.utc))
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(run)
            try:
                assert entered.wait(10)
                with Session(binding) as db:
                    assert db.scalar(select(MiraWatch).where(MiraWatch.id == keys[0]).with_for_update(nowait=True))
            finally:
                release.set()
            future.result(timeout=10)
    finally:
        with Session(binding) as db:
            db.execute(delete(User).where(User.id == user_id)); db.commit()
        binding.dispose()
