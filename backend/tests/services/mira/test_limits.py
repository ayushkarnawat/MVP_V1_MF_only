"""60 questions a day, one at a time, 500 characters."""
from datetime import datetime, timedelta, timezone

import pytest

from app.models.user import User
from app.models.mira import MiraUsageDaily
from app.services.mira.errors import MiraError


@pytest.fixture
def account(db_session):
    user = User(phone_number='+919000000071', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    return db_session, user


def test_61st_question(account):
    from app.services.mira.limits import take_turn
    db, user = account
    now = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)
    db.add(MiraUsageDaily(user_id=user.id, day=now.date(), questions=60))
    db.flush()
    with pytest.raises(MiraError, match='limit_reached'):
        take_turn(db, user, now)


def test_second_question_while_first_runs(account):
    from app.services.mira.limits import take_turn
    db, user = account
    now = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)
    take_turn(db, user, now)
    with pytest.raises(MiraError, match='busy'):
        take_turn(db, user, now + timedelta(seconds=1))


def test_501_characters():
    from app.services.mira.limits import check_length
    with pytest.raises(MiraError, match='too_long'):
        check_length('x' * 501, 'hi')


def test_lock_is_freed_after_a_crash(account):
    from app.services.mira.limits import take_turn
    db, user = account
    now = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)
    take_turn(db, user, now)
    db.commit()
    take_turn(db, user, now + timedelta(seconds=61))


def test_a_refused_question_is_not_counted_and_the_day_is_indian(account):
    from app.services.mira.limits import end_turn, take_turn
    db, user = account
    late = datetime(2026, 12, 29, 19, tzinfo=timezone.utc)      # half past midnight on the 30th in India
    until = take_turn(db, user, late)
    with pytest.raises(MiraError, match='busy'):
        take_turn(db, user, late)
    end_turn(db, user, until)
    take_turn(db, user, late + timedelta(seconds=2))
    rows = db.query(MiraUsageDaily).filter_by(user_id=user.id).all()
    assert [(row.day.isoformat(), row.questions) for row in rows] == [('2026-12-30', 2)]


def test_a_slow_old_question_does_not_free_a_newer_one(account):
    from app.services.mira.limits import end_turn, take_turn
    db, user = account
    now = datetime(2026, 12, 29, 10, tzinfo=timezone.utc)
    old = take_turn(db, user, now)
    take_turn(db, user, now + timedelta(seconds=61))
    end_turn(db, user, old)
    with pytest.raises(MiraError, match='busy'):
        take_turn(db, user, now + timedelta(seconds=62))
