from decimal import Decimal
import socket

import pytest

from tests.api.test_portfolio_routes import portfolio_client


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    connect = socket.socket.connect

    def refuse(sock, address):
        if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
            return connect(sock, address)
        raise AssertionError("Network is forbidden in this test")
    monkeypatch.setattr(socket.socket, "connect", refuse)


def test_member_totals_match_member_routes_and_json_contract(portfolio_client):
    client, household = portfolio_client
    out = client.get("/household/aggregate/portfolio-summary").json()
    assert [t["id"] for t in out["member_totals"]] == [m["id"] for m in out["members"]]
    for total in out["member_totals"]:
        single = client.get(f"/household-members/{total['id']}/portfolio-summary").json()
        assert isinstance(total["value"], str)
        assert total["value"] == single["total_value"]
        assert single["member_totals"] is None
    assert sum(Decimal(t["value"]) for t in out["member_totals"]) == Decimal(out["total_value"])
