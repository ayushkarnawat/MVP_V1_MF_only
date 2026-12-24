import asyncio
import importlib
import json

import httpx
import pytest


def script():
    return importlib.import_module("scripts.measure_pages")


def test_faster_needs_lower_middle_and_8_of_10_pairs():
    faster = script().faster
    assert faster([10]*10, [9]*10) is True
    assert faster([10]*10, [9]*7 + [11]*3) is False
    assert faster([10]*10, [10]*10) is False
    assert faster([10]*10, [9]*8 + [11]*2) is True
    assert faster([], []) is False
    assert faster([10], [9, 9]) is False


def test_same_reply_ignores_when_a_reply_was_worked_out():
    same_reply = script().same_reply
    assert same_reply({"computed_at": "10:00", "value": "1"}, {"computed_at": "10:01", "value": "1"}) == []
    assert same_reply({"computed_at": "10:00"}, {"computed_at": None}) == ["computed_at"]
    assert same_reply({"nav_date": "2026-12-22"}, {"nav_date": "2026-12-23"}) == ["nav_date"]


def test_same_reply_ignores_only_tiny_xirr_differences():
    same_reply = script().same_reply
    assert same_reply({"xirr": "0.1200000000001"}, {"xirr": "0.12"}) == []
    assert same_reply({"xirr": "0.121"}, {"xirr": "0.12"}) == ["xirr"]
    assert same_reply({"value": "1.00"}, {"value": "1.01"}) == ["value"]
    assert same_reply([1, 2], [2, 1]) == ["[0]", "[1]"]
    assert same_reply({"funds": [{"net_xirr": "1"}]}, {"funds": [{"net_xirr": "1.000000001"}]}) == ["funds[0].net_xirr"]
    assert same_reply({"xirr": None}, {"xirr": "0"}) == ["xirr"]
    assert same_reply({"xirr": "NaN"}, {"xirr": "0"}) == ["xirr"]
    assert same_reply({"a": 1}, {"b": 1}) == ["a", "b"]
    assert same_reply(True, 1) == ["$"]
    assert same_reply({"v": "1.0"}, {"v": "1.00"}) == ["v"]


def handler(request):
    if request.url.path == "/household-members":
        return httpx.Response(200, json=[{"id": "invented-member"}])
    if request.url.path == "/household/aggregate/holdings":
        return httpx.Response(200, json={"holdings": [{"scheme_id": "invented-fund"}]})
    return httpx.Response(200, json={"value": "100.00"})


def test_only_get_requests_and_token_never_printed(monkeypatch, capsys, tmp_path):
    module = script()
    token = "invented-secret-token"
    monkeypatch.setenv("MEASURE_TOKEN", token)
    requests = []

    def record(request):
        requests.append(request)
        assert request.headers["Authorization"] == "Bearer " + token
        return handler(request)

    output = tmp_path / "results.json"
    assert module.main(["--base", "https://a.invalid", "--pages", "all", "--repeat", "1", "--out", str(output)], transport=httpx.MockTransport(record)) == 0
    assert requests and {r.method for r in requests} == {"GET"}
    paths = [r.url.path for r in requests]
    assert "/analytics/combined" in paths
    assert "/household-members/invented-member/portfolio-summary" in paths
    assert "/explore/funds/invented-fund/overview" in paths
    assert token not in capsys.readouterr().out + output.read_text()
    assert set(json.loads(output.read_text())["pages"]) == set(module.PAGES)


def test_same_requires_base_b(capsys):
    with pytest.raises(SystemExit) as error:
        script().main(["--base", "https://a.invalid", "--same"])
    assert error.value.code == 2
    assert "--base-b" in capsys.readouterr().err


def test_pairs_alternate_cold_runs_and_compare_every_reply(monkeypatch, tmp_path, capsys):
    module = script()
    monkeypatch.setenv("MEASURE_TOKEN", "invented-token")
    monkeypatch.setattr(module, "PAGES", {"overview": ("/one", "/two")})
    events = []
    count = 0

    def record(request):
        nonlocal count
        if request.url.path in ("/one", "/two"):
            events.append(request.url.host)
            count += 1
            return httpx.Response(200, json={"value": "changed" if count == 2 else "100.00"})
        return handler(request)

    def cold(*args, **kwargs):
        events.append("cold")

    monkeypatch.setattr(module.subprocess, "run", cold)
    output = tmp_path / "result.json"
    assert module.main(["--base", "https://a.invalid", "--base-b", "https://b.invalid", "--pages", "overview", "--repeat", "2", "--same", "--cold-cmd", "invented-command", "--out", str(output)], transport=httpx.MockTransport(record)) == 0
    assert events == ["cold", "a.invalid", "a.invalid", "cold", "b.invalid", "b.invalid"] * 2
    row = json.loads(output.read_text())["pages"]["overview"]
    assert row["same_data"] is False
    assert row["differences"] == [{"repeat": 1, "address": "/two", "paths": ["value"]}]
    assert "| Page | A | B | Faster | Same data |" in capsys.readouterr().out


def test_requests_for_a_page_start_together(monkeypatch, tmp_path):
    module = script()
    monkeypatch.setenv("MEASURE_TOKEN", "invented-token")
    monkeypatch.setattr(module, "PAGES", {"overview": ("/one", "/two")})
    started = set()
    ready = asyncio.Event()

    async def record(request):
        if request.url.path in ("/one", "/two"):
            started.add(request.url.path)
            if len(started) == 2:
                ready.set()
            await asyncio.wait_for(ready.wait(), timeout=1)
        return handler(request)

    assert module.main(["--base", "https://a.invalid", "--pages", "overview", "--repeat", "1", "--out", str(tmp_path / "r.json")], transport=httpx.MockTransport(record)) == 0
    assert started == {"/one", "/two"}


@pytest.mark.parametrize("status", [401, 500, 302])
def test_http_errors_are_statuses_and_never_faster(status, monkeypatch, tmp_path, capsys):
    module = script()
    monkeypatch.setenv("MEASURE_TOKEN", "invented-token")
    monkeypatch.setattr(module, "PAGES", {"overview": ("/one",)})

    def record(request):
        if request.url.path == "/one":
            return httpx.Response(status, json={"error": "invented"})
        return handler(request)

    output = tmp_path / "r.json"
    module.main(["--base", "https://a.invalid", "--base-b", "https://b.invalid", "--pages", "overview", "--repeat", "1", "--same", "--out", str(output)], transport=httpx.MockTransport(record))
    row = json.loads(output.read_text())["pages"]["overview"]
    assert row["faster"] is False
    assert row["same_data"] is False
    assert f"HTTP {status}" in capsys.readouterr().out


def test_missing_token_does_not_make_requests(monkeypatch, capsys):
    module = script()
    monkeypatch.delenv("MEASURE_TOKEN", raising=False)
    assert module.main(["--base", "https://a.invalid"], transport=httpx.MockTransport(lambda _: pytest.fail("network attempted"))) == 1
    assert "MEASURE_TOKEN" in capsys.readouterr().err


def test_discovery_failure_hides_token(monkeypatch, capsys):
    module = script()
    monkeypatch.setenv("MEASURE_TOKEN", "invented-secret")

    def fail(request):
        raise httpx.ConnectError("invented-secret", request=request)

    assert module.main(["--base", "https://a.invalid"], transport=httpx.MockTransport(fail)) == 1
    assert "invented-secret" not in str(capsys.readouterr())


def test_home_uses_default_sector_movers(monkeypatch, tmp_path):
    module = script()
    monkeypatch.setenv("MEASURE_TOKEN", "invented-token")
    movers = []

    def record(request):
        if request.url.path.endswith("/movers"):
            movers.append(request.url.params.get("by"))
        return handler(request)

    module.main(["--base", "https://a.invalid", "--pages", "home", "--repeat", "1", "--out", str(tmp_path / "r.json")], transport=httpx.MockTransport(record))
    assert movers == ["sector"]


@pytest.mark.parametrize("years, asked", [(["2026-27", "2025-26"], ["2026-27"]), ([], [])])
def test_tax_page_asks_for_the_newest_year_the_app_offers(monkeypatch, tmp_path, years, asked):
    module = script()
    monkeypatch.setenv("MEASURE_TOKEN", "invented-token")
    seen = []

    def record(request):
        if request.url.path == "/tax-gains/years":
            return httpx.Response(200, json={"available_years": years})
        if request.url.path.endswith("/tax-gains"):
            seen.append(request.url.params.get("tax_year"))
        return handler(request)

    assert module.main(["--base", "https://a.invalid", "--pages", "tax", "--repeat", "1", "--out", str(tmp_path / "r.json")], transport=httpx.MockTransport(record)) == 0
    assert seen == asked
