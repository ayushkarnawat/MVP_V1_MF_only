"""Shared admin module fixtures; source mixes require the P1-0b merge."""

from datetime import date, datetime, timedelta, timezone

import pytest

from app.models.enums import ImportStatus, Relationship, SourceCasType
from app.models.imports import Import
from app.models.user import HouseholdMember, User


NOW = datetime(2026, 11, 30, 9, 12, tzinfo=timezone(timedelta(hours=5, minutes=30)))


@pytest.fixture
def family_sharma(db_session):
    try:
        mfcentral = SourceCasType("mfcentral")
    except ValueError:
        pytest.skip("family_sharma source mix requires P1-0b SourceCasType.MFCENTRAL")
    account = User(phone_number="+919000000002", email="rahul.sharma@example.test", created_at=NOW)
    db_session.add(account)
    db_session.flush()
    members = {}
    for key, name, relationship in (("rahul", "Rahul Sharma", Relationship.SELF),
                                    ("asha", "Asha Sharma", Relationship.SPOUSE),
                                    ("priya", "Priya Sharma", Relationship.CHILD)):
        member = HouseholdMember(user_id=account.id, name=name, relationship=relationship, created_at=NOW)
        db_session.add(member)
        members[key] = member
    db_session.flush()
    for key, routes in (("rahul", (mfcentral,)), ("asha", (SourceCasType.CAMS,)),
                        ("priya", (SourceCasType.CAMS, mfcentral))):
        for route in routes:
            db_session.add(Import(household_member_id=members[key].id, status=ImportStatus.CONFIRMED,
                                  source_cas_type=route, uploaded_at=NOW, confirmed_at=NOW,
                                  statement_from_date=date(2026, 11, 1), statement_to_date=date(2026, 11, 30)))
    db_session.flush()
    return {"account": account, **members}
