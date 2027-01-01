"""Run on disposable migrated Postgres; no model or website calls."""
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.services.mira.jobs import store

pytestmark = pytest.mark.postgres


def test_two_connections_hold_job_until_owner_disconnects():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL is required')
    engine = create_engine(url)
    job_id = uuid4()
    try:
        with Session(engine) as first, Session(engine) as second:
            with store.job_lock(first, job_id) as held:
                assert held is not None
                with store.job_lock(second, job_id) as other:
                    assert other is None
                # Process loss closes its dedicated server session, with no elapsed lease.
                held.invalidate()
                with store.job_lock(second, job_id) as recovered:
                    assert recovered is not None
            with store.job_lock(first, job_id) as released:
                assert released is not None
    finally:
        engine.dispose()
