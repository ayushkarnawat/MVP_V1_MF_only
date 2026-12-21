from decimal import Decimal

import pytest

from tests.api.debt_fixture import SCHEME_IDS, build_debt_fixture


@pytest.fixture(scope="module")
def holdings_payload():
    runtime = build_debt_fixture()
    try:
        response = runtime.client.get("/household/aggregate/holdings")
        assert response.status_code == 200, response.text
        yield response.json()
    finally:
        runtime.close()


def test_side_pocket_carries_segregation_and_preserves_cost(holdings_payload):
    rows = {row["scheme_id"]: row for row in holdings_payload["holdings"]}
    main = rows[str(SCHEME_IDS["credit"])]
    pocket = rows[str(SCHEME_IDS["pocket"])]
    assert pocket["status"] == "side_pocket"
    split = pocket["segregation"]
    assert set(split) == {
        "date", "original_cost", "main_nav", "pocket_nav", "main_cost",
        "pocket_cost", "main_share_pct", "parent_scheme_id", "approximate",
    }
    assert split["approximate"] is False
    assert split["date"] == "2020-04-24"
    assert split["parent_scheme_id"] == main["scheme_id"]
    for key in ("original_cost", "main_nav", "pocket_nav", "main_cost", "pocket_cost", "main_share_pct"):
        assert isinstance(split[key], str)
    original = Decimal(split["original_cost"])
    assert original == Decimal("10000")
    assert Decimal(main["amount_invested"]) == Decimal(split["main_cost"])
    cost = Decimal(pocket["amount_invested"])
    assert cost == Decimal(split["pocket_cost"]) > 0
    assert Decimal(main["amount_invested"]) + cost == original
    assert Decimal(split["main_nav"]) > 0
    assert Decimal(split["pocket_nav"]) > 0
    assert 0 < Decimal(split["main_share_pct"]) < 100
    gain = Decimal(pocket["unrealized_gain"])
    assert gain == Decimal(pocket["current_value"]) - cost
    assert gain / cost * Decimal("100") != Decimal("100")


def test_holdings_lifecycle_keys_are_serialized(holdings_payload):
    assert holdings_payload["holdings"]
    assert "not_counted" in holdings_payload
    assert isinstance(holdings_payload["not_counted"], list)
    for row in holdings_payload["holdings"]:
        assert "status" in row
        assert "segregation" in row
