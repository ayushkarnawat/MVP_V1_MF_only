import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from app.models.enums import ImportStatus, PlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import PortfolioEvent
from app.models.reference import NavHistory, Scheme, SchemeTer
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.explore import watchlist

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
UID, OTHER, SID = UUID(int=301), UUID(int=302), UUID(int=303)
GOLDEN = Path(__file__).resolve().parents[2] / "golden/explore"


@pytest.fixture
def watch_db(db_session):
    db_session.add_all([User(id=UID, phone_number="synthetic-watch-301", created_at=NOW),
        User(id=OTHER, phone_number="synthetic-watch-302", created_at=NOW),
        Scheme(id=SID, name="Cedar Growth", amc_name="Cedar AMC", sebi_category="Flexi Cap Fund")])
    db_session.flush()
    db_session.add_all([NavHistory(scheme_id=SID, date=date.fromisoformat(day), nav=Decimal(nav))
        for day, nav in [("2023-11-30", "10"), ("2025-11-30", "12"), ("2026-11-30", "20"), ("2026-12-01", "999")]])
    db_session.add_all([SchemeTer(scheme_id=SID, reference_period=date(2026, 9, 1), ter_value=Decimal("1")),
        SchemeTer(scheme_id=SID, reference_period=date(2026, 10, 1), ter_value=Decimal("0.65")),
        PortfolioEvent(user_id=UID, kind="manager_changed", subject=str(SID), occurred_on=NOW.date(),
            facts={"fund": "Cedar Growth", "managers": "Example Manager"}, dedupe_key="synthetic-watch-change", created_at=NOW)])
    db_session.flush()
    watchlist.put_watchlist(db_session, UID, SID, alerts=False, now=NOW)
    return db_session


def purchase(db, user=UID):
    members = [HouseholdMember(id=uuid4(), user_id=user, name=f"Example Member {n}", created_at=NOW) for n in (1, 2)]
    db.add_all(members)
    db.flush()
    imp = Import(id=uuid4(), household_member_id=members[0].id, status=ImportStatus.CONFIRMED, uploaded_at=NOW)
    db.add(imp)
    db.flush()
    folio = Folio(id=uuid4(), household_member_id=members[0].id, scheme_id=SID, folio_number="SYN-WATCH", plan_type=PlanType.DIRECT)
    db.add(folio)
    db.flush()
    db.add(Transaction(id=uuid4(), folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
        date=NOW.date(), units=Decimal("1"), amount=Decimal("10"), nav=Decimal("10")))
    db.flush()
    return members


def payload(db, **kwargs):
    return watchlist.get_watchlist(db, UID, now=NOW, **kwargs).model_dump(mode="json")


def test_held_false_by_default_then_purchase(watch_db):
    assert payload(watch_db) == json.loads((GOLDEN / "watchlist.json").read_text())
    purchase(watch_db)
    assert payload(watch_db) == json.loads((GOLDEN / "watchlist_held.json").read_text())


def test_member_scope_on_and_off(watch_db):
    members = purchase(watch_db)
    assert payload(watch_db, scope=str(members[0].id))["rows"][0]["held"]
    assert not payload(watch_db, scope=str(members[1].id))["rows"][0]["held"]


def test_scope_validation_and_account_isolation(watch_db):
    other_members = purchase(watch_db, OTHER)
    assert not payload(watch_db)["rows"][0]["held"]
    for scope, status in [("malformed", 400), (str(uuid4()), 404), (str(other_members[0].id), 404)]:
        with pytest.raises(HTTPException) as error:
            payload(watch_db, scope=scope)
        assert error.value.status_code == status


def test_watchlist_held_set_read_once(watch_db, monkeypatch):
    calls = []
    monkeypatch.setattr(watchlist, "held_scheme_ids", lambda db, uid: calls.append(uid) or frozenset())
    payload(watch_db)
    assert calls == [UID]


def test_sync_watchlist_route_passes_scope(watch_db):
    from app.api.explore_watchlist import read_watchlist
    members = purchase(watch_db)
    assert not read_watchlist(watch_db.get(User, UID), watch_db, NOW, str(members[1].id)).rows[0].held
