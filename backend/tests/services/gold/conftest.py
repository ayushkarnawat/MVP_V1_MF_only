from datetime import datetime, timezone

import pytest

import app.models  # noqa: F401
from app.models.user import HouseholdMember, User


@pytest.fixture()
def family(db_session):
    user = User(phone_number='test-g6b-household', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name='Test Member', created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    return db_session, user.id, member.id
