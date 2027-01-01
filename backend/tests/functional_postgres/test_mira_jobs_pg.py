import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetOwner
from app.models.mira import MiraJob, MiraJobStep
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError
from tests.services.mira.test_jobs import setup

pytestmark = pytest.mark.postgres


@pytest.fixture
def db_session():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL is required')
    connection = create_engine(url)
    with Session(connection) as db:
        try:
            yield db
        finally:
            db.rollback()
            ids = select(User.id).where(User.phone_number == '9000000101')
            jobs = select(MiraJob.id).where(MiraJob.user_id.in_(ids))
            assets = select(Asset.id).where(Asset.user_id.in_(ids))
            db.execute(delete(MiraJobStep).where(MiraJobStep.job_id.in_(jobs)))
            db.execute(delete(MiraJob).where(MiraJob.user_id.in_(ids)))
            db.execute(delete(AssetOwner).where(AssetOwner.asset_id.in_(assets)))
            db.execute(delete(Asset).where(Asset.user_id.in_(ids)))
            db.execute(delete(HouseholdMember).where(HouseholdMember.user_id.in_(ids)))
            db.execute(delete(User).where(User.id.in_(ids)))
            db.commit()
    connection.dispose()


def test_two_tabs_at_once(setup, monkeypatch):
    db, user, _, engine, recipe, example = setup
    job = engine.start(db, user, recipe.Source(kind='gold'))
    entered, release, second_entered = Event(), Event(), Event()
    original = example.do

    def slow(ctx, preview):
        entered.set()
        assert release.wait(10)
        return original(ctx, preview)

    monkeypatch.setattr(example, 'do', slow)
    user_id, binding = user.id, db.get_bind()

    def confirm(second=False):
        if second:
            second_entered.set()
        with Session(binding) as other:
            return engine.confirm(other, other.get(User, user_id), job.id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(confirm)
        assert entered.wait(10)
        second = pool.submit(confirm, True)
        assert second_entered.wait(10)
        release.set()
        result = first.result(timeout=10)
        assert second.result(timeout=10) == result
    assert result.status == 'done'
    assert confirm() == result
    assert db.query(Asset).filter_by(user_id=user_id).count() == 1


def test_second_tab_starts_during_preview_and_get_never_waits(setup, monkeypatch):
    db, user, _, engine, recipe, example = setup
    job = engine.start(db, user, recipe.Source(kind='gold'))
    entered, release = Event(), Event()
    original = example.preview
    from threading import Lock
    guard = Lock()
    first_preview = True

    def slow(ctx, draft):
        nonlocal first_preview
        with guard:
            first = first_preview
            first_preview = False
        if first:
            entered.set()
            assert release.wait(10)
        return original(ctx, draft)

    monkeypatch.setattr(example, 'preview', slow)
    user_id, binding = user.id, db.get_bind()

    def operation(name):
        with Session(binding) as other:
            return getattr(engine, name)(other, other.get(User, user_id), job.id)

    with ThreadPoolExecutor(max_workers=3) as pool:
        first = pool.submit(operation, 'confirm')
        assert entered.wait(10)
        read = pool.submit(operation, 'get')
        assert read.result(timeout=2).status == 'ready'
        second = pool.submit(operation, 'confirm')
        second_result = second.result(timeout=10)
        release.set()
        assert first.result(timeout=10) == second_result
    assert second_result.status == 'done'
    assert db.query(Asset).filter_by(user_id=user_id).count() == 1


def test_get_does_not_wait_for_slow_do(setup, monkeypatch):
    db, user, _, engine, recipe, example = setup
    job = engine.start(db, user, recipe.Source(kind='gold'))
    entered, release = Event(), Event()
    original = example.do

    def slow(ctx, preview):
        entered.set()
        assert release.wait(10)
        return original(ctx, preview)

    monkeypatch.setattr(example, 'do', slow)
    user_id, binding = user.id, db.get_bind()
    def operation(name):
        with Session(binding) as other:
            return getattr(engine, name)(other, other.get(User, user_id), job.id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(operation, 'confirm')
        assert entered.wait(10)
        try:
            assert pool.submit(operation, 'get').result(timeout=2).status == 'ready'
        finally:
            release.set()
        assert first.result(timeout=10).status == 'done'


def test_get_does_not_wait_for_password_read(setup, monkeypatch):
    db, user, _, engine, recipe, example = setup
    job = engine.start(db, user, recipe.Source(kind='gold'))
    entered, release = Event(), Event()
    def unlock(ctx, draft, source, password, paper_id):
        entered.set()
        assert release.wait(10)
        return draft
    monkeypatch.setattr(example, 'unlock', unlock, raising=False)
    user_id, binding = user.id, db.get_bind()
    def change():
        with Session(binding) as other:
            return engine.change(other, other.get(User, user_id), job.id, {'password': 'invented'})
    def get():
        with Session(binding) as other:
            return engine.get(other, other.get(User, user_id), job.id)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(change)
        assert entered.wait(10)
        try:
            assert pool.submit(get).result(timeout=2).status == 'ready'
        finally:
            release.set()
        assert first.result(timeout=10).status == 'ready'


def test_only_five_waiting_jobs_even_with_two_tabs(setup):
    db, user, _, engine, recipe, _ = setup
    for _ in range(4):
        engine.start(db, user, recipe.Source('gold'))
    user_id, binding = user.id, db.get_bind()
    from threading import Barrier
    gate = Barrier(2)
    def start():
        with Session(binding) as other:
            actor = other.get(User, user_id)
            gate.wait(timeout=10)
            try:
                return engine.start(other, actor, recipe.Source('gold')).status
            except MiraError as error:
                return error.code
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [future.result(timeout=10) for future in [pool.submit(start), pool.submit(start)]]
    assert sorted(results) == ['busy', 'ready']
    assert db.query(MiraJob).filter_by(user_id=user_id).count() == 5
