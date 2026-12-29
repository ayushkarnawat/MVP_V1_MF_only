from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira.receipts import open_receipt


def _seed_user(db_session):
    user = User(phone_number="+919000000095", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(
        user_id=user.id,
        name="Meera",
        relationship=Relationship.SELF,
        created_at=datetime.now(timezone.utc),
    )
    scheme = Scheme(name="Invented API Fund", amfi_code=900050, amc_name="Invented AMC", sebi_category="Equity")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(
        household_member_id=member.id,
        scheme_id=scheme.id,
        folio_number="F-API-1",
        last_seen_as_of=date(2026, 12, 29),
    )
    imp = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    db_session.add_all([folio, imp])
    db_session.flush()
    db_session.add(Transaction(
        folio_id=folio.id,
        import_id=imp.id,
        type=TransactionType.PURCHASE,
        date=date(2026, 12, 27),
        amount=Decimal("1000"),
        units=Decimal("100"),
        nav=Decimal("10"),
    ))
    db_session.add_all([
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 27), nav=Decimal("10")),
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 29), nav=Decimal("12")),
    ])
    db_session.flush()
    return user, member, scheme


def test_points_route_returns_turn_and_receipt(db_session):
    user, member, _ = _seed_user(db_session)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        res = TestClient(app).post(
            "/mira/points",
            json={
                "chart": "home_wealth",
                "series": "value",
                "member_id": str(member.id),
                "from": "2026-12-27",
                "to": "2026-12-29",
                "period": "1M",
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["route"] == "button"
        assert body["highlight"] is None
        assert body["thread_id"] != ""
        fig = next(b for b in body["blocks"] if b["type"] == "figure")
        assert fig["value"] == "₹200"
        next_block = next(b for b in body["blocks"] if b["type"] == "next")
        receipt_id = next_block["items"][0]["do"]["id"]
        receipt = open_receipt(db_session, user, receipt_id)
        assert receipt.figures[0].value == "₹200"
    finally:
        app.dependency_overrides.clear()


def test_points_route_requires_period_422(db_session):
    user, member, _ = _seed_user(db_session)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        res = TestClient(app).post(
            "/mira/points",
            json={
                "chart": "home_wealth",
                "series": "value",
                "member_id": str(member.id),
                "from": "2026-12-27",
                "to": "2026-12-29",
            },
        )
        assert res.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_points_route_refuses_other_member_and_unknown_chart(db_session):
    user, _, _ = _seed_user(db_session)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        bad_member = TestClient(app).post(
            "/mira/points",
            json={
                "chart": "home_wealth",
                "series": "value",
                "member_id": str(uuid4()),
                "from": "2026-12-27",
                "to": "2026-12-29",
                "period": "1M",
            },
        )
        assert bad_member.status_code == 404
        assert bad_member.json()["code"] == "not_found"

        bad_chart = TestClient(app).post(
            "/mira/points",
            json={
                "chart": "unknown_chart",
                "series": "value",
                "member_id": None,
                "from": "2026-12-27",
                "to": "2026-12-29",
                "period": "1M",
            },
        )
        assert bad_chart.status_code == 404
        assert bad_chart.json()["code"] == "not_found"
    finally:
        app.dependency_overrides.clear()
