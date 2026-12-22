"""Two real connections: daily and manual writers share the AMC transaction lock."""
import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.services.analytics.house_lock import lock_house


def test_daily_and_save_cannot_write_one_house_at_the_same_time():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL unset')
    engine = create_engine(url)
    try:
        with Session(engine) as daily, Session(engine) as saving:
            lock_house(daily, 'Synthetic House Mutual Fund')
            saving.execute(text("SET LOCAL lock_timeout = '50ms'"))
            with pytest.raises(DBAPIError):
                lock_house(saving, 'Synthetic House Mutual Fund')
            saving.rollback()
            daily.rollback()
            lock_house(saving, 'Synthetic House Mutual Fund')
    finally:
        engine.dispose()


def test_check_does_not_block_another_house():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL unset')
    engine = create_engine(url)
    try:
        with Session(engine) as first, Session(engine) as other:
            lock_house(first, 'Synthetic House Mutual Fund')
            other.execute(text("SET LOCAL lock_timeout = '50ms'"))
            lock_house(other, 'Other Synthetic Mutual Fund')
    finally:
        engine.dispose()
