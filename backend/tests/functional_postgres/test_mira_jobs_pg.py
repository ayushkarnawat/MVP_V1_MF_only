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
