from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock
import uuid

import pytest
from sqlalchemy import event

from app.models.enums import Relationship
from app.models.user import HouseholdMember, User
from app.services.analytics import fund_xray as service
from app.services.analytics.fund_xray_schemas import FundXrayResponse
from app.services.auth.session import get_active_user
from app.services.dashboard import nav as nav_module


NOW = datetime(2026, 12, 1, 10, tzinfo=timezone(timedelta(hours=5, minutes=30)))


def payload(*, member_id=None, member_name=None, empty=False):
    row = dict(key="INE002A01018", isin="INE002A01018", name="Example Stock", sector="IT",
               previous=Decimal("1"), current=Decimal("2"), delta=Decimal("1"), kind="increased",
               highlighted=True, was_name=None, demerger_from=None, demerger_to=[], effective=None)
    exposure = dict(name="Example Stock", isin=row["isin"], sector="IT", before=Decimal("0.4"),
                    after=Decimal("0.8"), delta=Decimal("0.4"),
                    caused_by=[dict(fund_name="Alpha", flag=None)])
    funds = [dict(
        rank=i, scheme_id=uuid.uuid5(uuid.NAMESPACE_URL, f"xray-{name}"), name=name, category="Equity", amc_name="Example Mutual Fund",
        value=Decimal("400000"), share_pct=Decimal("40"), state="ready", reason=None,
        published_on=date(2026, 11, 10), current_month=date(2026, 11, 1), previous_month=date(2026, 10, 1),
        next_month_label=None, counts=dict(new=0, exited=0, moved=1),
        sector_strip=[dict(sector="IT", delta=Decimal("1"))],
        summary=dict(added=0, exited=0, biggest_increase=dict(name="Example Stock", delta=Decimal("1")),
                     same_count=0, small_moves=[]), rows=[row], unchanged_count=0, total_holdings=1,
        bars=[row], sector_table=dict(months=[date(2026, m, 1) for m in (8, 9, 10, 11)], rows=[dict(
            sector="IT", weight_now=Decimal("2"), cells=[None, None, None, Decimal("1")],
            highlighted=[False, False, False, False], behind_move=[dict(name="Example Stock", delta=Decimal("1"))])]),
        trends=dict(steady=dict(sector="IT", months=3, direction="rose", from_weight=Decimal("0.1"),
                                to_weight=Decimal("2")), newest=None),
        exposure_banner=dict(stock="Example Stock", direction="rose", before=Decimal("0.4"),
                             after=Decimal("0.8"), value=Decimal("400000"), fund_name=name, weight=Decimal("2")),
    ) for i, name in enumerate(("Alpha", "Beacon", "Crest"), 1)]
    return dict(
        scope="member" if member_id else "aggregate", member_id=member_id, member_name=member_name,
        computed_at=NOW, data_as_of=None if empty else date(2026, 10, 31),
        pair=None if empty else dict(previous_month=date(2026, 10, 1), current_month=date(2026, 11, 1)),
        funds=[] if empty else funds, skipped_debt=None,
        hero=dict(changes_total=0 if empty else 3, funds_ready=0 if empty else 3,
                  sector_up=None if empty else dict(sector="IT", delta=Decimal("1.2")), sector_down=None,
                  chips=[] if empty else [exposure]),
        exposure=dict(rows=[] if empty else [exposure], count=0 if empty else 1, threshold=Decimal("0.1")),
        thresholds=dict(change_pct=Decimal("0.25"), highlight_pct=Decimal("1"),
                        highlight_sector_pct=Decimal("2"), exposure_pct=Decimal("0.1")),
        by_fund=[] if empty else [dict(scheme_id=f["scheme_id"], name=f["name"], value=f["value"],
            top_three=[dict(name="Example Stock", weight=Decimal("2"))], holdings_count=1,
            this_month="changes:1") for f in funds],
    )


def test_schema_preserves_nested_shape_dates_and_decimal_strings():
    data = FundXrayResponse.model_validate(payload())
    assert data.data_as_of == date(2026, 10, 31)
    body = data.model_dump(mode="json")
    assert set(body) == {"scope", "member_id", "member_name", "computed_at", "data_as_of", "pair",
                         "funds", "skipped_debt", "hero", "exposure", "by_fund", "thresholds"}
    fund = body["funds"][0]
    assert fund["value"] == "400000" and fund["share_pct"] == "40"
    assert fund["rows"][0]["current"] == "2" and fund["bars"][0]["delta"] == "1"
    assert fund["sector_table"]["rows"][0]["cells"] == [None, None, None, "1"]
    assert fund["trends"]["steady"]["from_weight"] == "0.1"
    assert fund["exposure_banner"]["after"] == "0.8"
    assert body["exposure"]["rows"][0]["delta"] == "0.4"
    assert body["exposure"]["threshold"] == "0.1"
    assert body["thresholds"] == {"change_pct": "0.25", "highlight_pct": "1",
                                  "highlight_sector_pct": "2", "exposure_pct": "0.1"}
    assert body["by_fund"][0]["top_three"][0]["weight"] == "2"
    assert body["pair"]["current_month"] == "2026-11-01"
    assert FundXrayResponse.model_validate_json(data.model_dump_json()) == data


@pytest.fixture
def runtime():
    from tests.api.home_fixture import build_home_fixture

    result = build_home_fixture(variant="earlier", now=NOW)
    try:
        yield result
    finally:
        result.close()


def stub_builder(monkeypatch, data):
    builder = AsyncMock(return_value=data)
    # Task 3 supplies this function after the settings reader merges.
    monkeypatch.setattr(service, "build_fund_xray", builder, raising=False)
    return builder


def test_aggregate_route_returns_the_three_funds_and_the_shape(runtime, monkeypatch):
    builder = stub_builder(monkeypatch, payload())
    response = runtime.client.get("/household/aggregate/fund-xray")
    assert response.status_code == 200, response.text
    assert response.json() == FundXrayResponse.model_validate(payload()).model_dump(mode="json")
    assert len(response.json()["funds"]) == 3
    args = builder.await_args.kwargs
    assert set(args["member_ids"]) == {runtime.household.asha_id, runtime.household.dev_id}
    assert args["member_name"] is None and args["now"] == NOW


def test_member_route_uses_the_members_own_funds_and_name(runtime, monkeypatch):
    member_id = runtime.household.asha_id
    builder = stub_builder(monkeypatch, payload(member_id=member_id, member_name="ASHA RAO"))
    response = runtime.client.get(f"/household-members/{member_id}/fund-xray")
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["scope"], body["member_id"], body["member_name"]) == ("member", str(member_id), "ASHA RAO")
    assert tuple(builder.await_args.kwargs["member_ids"]) == (member_id,)
    assert builder.await_args.kwargs["member_name"] == "ASHA RAO"


def test_another_users_member_is_404_or_403_like_the_other_portfolio_routes(runtime, monkeypatch):
    from tests.api.test_home_review_fixes import _edit

    member_id = uuid.uuid4()

    def add_foreign_member(db):
        other = User(id=uuid.uuid4(), phone_number="+919000000092", created_at=NOW)
        db.add(other)
        db.flush()
        db.add(HouseholdMember(id=member_id, user_id=other.id, name="Other Member",
                               relationship=Relationship.SELF, created_at=NOW))

    _edit(runtime, add_foreign_member)
    builder = stub_builder(monkeypatch, payload())
    response = runtime.client.get(f"/household-members/{member_id}/fund-xray")
    assert response.status_code in (403, 404), response.text
    builder.assert_not_awaited()


def test_unauthenticated_is_401(runtime, monkeypatch):
    runtime.client.app.dependency_overrides.pop(get_active_user)
    builder = stub_builder(monkeypatch, payload())
    for root in ("/household/aggregate", f"/household-members/{runtime.household.asha_id}"):
        assert runtime.client.get(f"{root}/fund-xray").status_code == 401
    builder.assert_not_awaited()


def test_route_writes_nothing_and_fetches_nothing(runtime, monkeypatch):
    scope = AsyncMock(wraps=service.schemes_in_scope)
    monkeypatch.setattr(service, "schemes_in_scope", scope)
    fetched, writes = [], []

    async def fetch(code):
        fetched.append(code)
        raise AssertionError("Fund X-Ray must use stored data")

    def listener(_conn, _cursor, statement, _params, _context, _many):
        if statement.lstrip().split()[0].upper() not in ("SELECT", "PRAGMA"):
            writes.append(statement)

    monkeypatch.setattr(nav_module, "_fetch_nav_history", fetch)
    event.listen(runtime.engine, "before_cursor_execute", listener)
    try:
        for root in ("/household/aggregate", f"/household-members/{runtime.household.asha_id}"):
            response = runtime.client.get(f"{root}/fund-xray")
            assert response.status_code == 200, response.text
            assert response.json()["funds"] and response.json()["by_fund"]
            assert any(f["state"] == "ready" for f in response.json()["funds"])
        assert fetched == [] and writes == []
        assert scope.await_count == 2
    finally:
        event.remove(runtime.engine, "before_cursor_execute", listener)


def test_account_with_no_holdings_returns_empty_funds_and_no_error(runtime, monkeypatch):
    from types import SimpleNamespace
    from tests.api.test_home_review_fixes import _edit

    user_id, member_id = uuid.uuid4(), uuid.uuid4()

    def seed_empty_account(db):
        db.add(User(id=user_id, phone_number="+919000000093", created_at=NOW))
        db.flush()
        db.add(HouseholdMember(id=member_id, user_id=user_id, name="New Member",
                               relationship=Relationship.CHILD, created_at=NOW))

    _edit(runtime, seed_empty_account)
    runtime.client.app.dependency_overrides[get_active_user] = lambda: SimpleNamespace(id=user_id)
    fetched = AsyncMock(side_effect=AssertionError("Fund X-Ray must use stored data"))
    monkeypatch.setattr(nav_module, "_fetch_nav_history", fetched)
    writes = []

    def listener(_conn, _cursor, statement, _params, _context, _many):
        if statement.lstrip().split()[0].upper() not in ("SELECT", "PRAGMA"):
            writes.append(statement)

    scope = AsyncMock(wraps=service.schemes_in_scope)
    monkeypatch.setattr(service, "schemes_in_scope", scope)
    event.listen(runtime.engine, "before_cursor_execute", listener)
    try:
        response = runtime.client.get("/household/aggregate/fund-xray")
    finally:
        event.remove(runtime.engine, "before_cursor_execute", listener)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["funds"] == [] and body["by_fund"] == [] and body["hero"]["changes_total"] == 0
    scope.assert_awaited_once()
    assert writes == []
    fetched.assert_not_awaited()
