import asyncio
import importlib
import inspect
from datetime import date

import httpx
import pytest

from app.services.source_watch.hooks import client_hooks, log_if_moved, moved_hook


@pytest.mark.parametrize("location", [None, "/path", "https://a.example/b", "http://a.example/b", "https://["])
def test_relative_location_is_same_host(location, caplog):
    assert log_if_moved("s", "a.example", location) is False
    assert "SOURCE_MOVED" not in caplog.text


def test_log_if_moved_logs_only_hosts(caplog):
    assert log_if_moved("s", "a.example", "https://b.example/private?token=secret") is True
    assert caplog.records[-1].getMessage() == "SOURCE_MOVED source=s from=a.example to=b.example"


class ConstructionObserved(BaseException):
    pass


def _advance(coro):
    try:
        coro.send(None)
    finally:
        coro.close()


CONSTRUCTORS = [
    ("analytics.amfi_aaum_client", "_fetch_financial_years", (), {}, "amfi_aaum"),
    ("analytics.amfi_aaum_client", "_fetch_periods", (1,), {}, "amfi_aaum"),
    ("analytics.amfi_aaum_client", "_fetch_aaum_rows", (1, 1), {}, "amfi_aaum"),
    ("analytics.amfi_factsheet_client", "_fetch_amfi_directory", (), {}, "amfi_factsheet_directory"),
    ("analytics.amfi_factsheet_client", "refresh_fund_managers", (None,), {}, "amfi_factsheets"),
    ("analytics.amfi_market_cap_client", "_fetch_pdf", ("https://a.example/a.pdf",), {}, "amfi_market_cap"),
    ("analytics.amfi_ter_client", "_fetch_latest_ter_month", ("2026-2027",), {}, "amfi_ter"),
    ("analytics.amfi_ter_client", "_fetch_ter_rows", ("October 2026",), {}, "amfi_ter"),
    ("analytics.filings_book_value", "NseFilingsClient", (), {}, "nse_filings_list"),
    ("analytics.nse_indices_client", "_fetch_index_history", ("test", date(2026, 1, 1), date(2026, 1, 2)), {"nse_name": "test"}, "nse_indices"),
    ("analytics.nse_indices_client", "_fetch_tri_history", ("test", date(2026, 1, 1), date(2026, 1, 2)), {"nse_name": "test"}, "nse_indices"),
    ("analytics.nse_symbol_fill", "fill_nse_symbols", (None,), {"url": "https://a.example/a.csv"}, "nse_symbols"),
    ("analytics.portfolio_disclosure_client", "refresh_portfolio_disclosures", (None,), {}, "portfolio_disclosures"),
    ("analytics.scheme_universe", "_fetch_nav_all_text", (), {}, "amfi_nav_all"),
    ("analytics.stock_fundamentals_client", "refresh_stock_fundamentals", (None,), {}, "stock_fundamentals"),
    ("analytics.stock_fundamentals_client", "refresh_index_valuations", (None,), {}, "index_valuations"),
    ("dashboard.arn_lookup", "_fetch_arn_record", ("ARN-12345",), {}, "amfi_arn"),
    ("dashboard.nav", "_get_nav_http_client", (), {}, "mfapi"),
    ("import_.enrich", "_get_http_client", (), {}, "mfapi"),
    ("scripts.jobs.refresh_news", "main_async", (None,), {}, "gdelt"),
    ("scripts.audit_pipelines.status", "discover", (date(2026, 10, 31), {}), {}, "portfolio_disclosures"),
]


@pytest.mark.parametrize("module_name,factory,args,kwargs,source", CONSTRUCTORS)
def test_each_of_the_14_clients_is_built_with_the_hook(monkeypatch, caplog, db_session, module_name, factory, args, kwargs, source):
    module = importlib.import_module(module_name if module_name.startswith("scripts.") else f"app.services.{module_name}")
    captured = []

    def constructor(**options):
        captured.append(options)
        raise ConstructionObserved

    if factory == "refresh_fund_managers":
        async def directory():
            return {str(i): "https://a.example" for i in range(40)}
        monkeypatch.setattr(module, "_fetch_amfi_directory", directory)
    if module_name == "dashboard.nav":
        monkeypatch.setattr(module, "_nav_http_client", None)
    if module_name == "import_.enrich":
        monkeypatch.setattr(module, "_http_client", None)
    if module_name == "scripts.jobs.refresh_news":
        monkeypatch.setattr(module.settings, "news_enabled", True)
    if factory == "discover":
        monkeypatch.setattr(module.asyncio, "run", _advance)

    if factory in {"refresh_fund_managers", "refresh_portfolio_disclosures"}:
        args = (db_session,)  # both read the saved months before the first request
    monkeypatch.setattr(httpx, "AsyncClient", constructor)
    if factory == "_fetch_nav_all_text":
        call = object.__new__(module.SchemeUniverseClient)._fetch_nav_all_text
    else:
        call = getattr(module, factory)
    with pytest.raises(ConstructionObserved):
        result = call(*args, **kwargs)
        if inspect.iscoroutine(result):
            _advance(result)

    assert len(captured) == 1
    hooks = captured[0].get("event_hooks", {}).get("response", [])
    assert len(hooks) == 1
    response = httpx.Response(301, headers={"Location": "https://b.example/path"}, request=httpx.Request("GET", "https://a.example/path"))
    with pytest.raises(StopIteration):
        _advance(hooks[0](response))
    assert caplog.records[-1].getMessage() == f"SOURCE_MOVED source={source} from=a.example to=b.example"
    if source == "nse_filings_list":
        assert captured[0]["follow_redirects"] is False


def test_injected_filings_client_is_unchanged(monkeypatch):
    from app.services.analytics.filings_book_value import NseFilingsClient

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: pytest.fail("must reuse supplied client"))
    injected = object()
    assert NseFilingsClient(injected)._http is injected


def _request(handler, *, url="https://old.example/a", follow=True):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=follow, event_hooks=client_hooks("nse_test")) as client:
            return await client.get(url)
    return asyncio.run(go())


@pytest.mark.parametrize("follow", [True, False])
def test_redirect_to_another_host_logs_source_moved(caplog, follow):
    def handler(request):
        if request.url.host == "old.example":
            return httpx.Response(301, headers={"Location": "https://new.example/a"})
        return httpx.Response(200, text="ok")

    response = _request(handler, follow=follow)
    assert response.status_code == (200 if follow else 301)
    assert caplog.text.count("SOURCE_MOVED source=nse_test from=old.example to=new.example") == 1


def test_same_host_redirect_logs_nothing(caplog):
    def handler(request):
        if request.url.scheme == "http":
            return httpx.Response(301, headers={"Location": "https://old.example/a"})
        if request.url.path == "/a":
            return httpx.Response(302, headers={"Location": "/b"})
        return httpx.Response(200)

    assert _request(handler, url="http://old.example/a").status_code == 200
    assert "SOURCE_MOVED" not in caplog.text


def test_followed_redirect_ending_on_another_host_is_logged_once(caplog):
    def handler(request):
        if request.url.host == "old.example":
            return httpx.Response(301, headers={"Location": "https://new.example/a"})
        if request.url.path == "/a":
            return httpx.Response(302, headers={"Location": "/b"})
        return httpx.Response(200)

    assert _request(handler).status_code == 200
    assert caplog.text.count("SOURCE_MOVED") == 1


def test_hook_never_raises_and_never_changes_the_response():
    response = httpx.Response(302, headers={"Location": "https://["}, content=b"unchanged", request=httpx.Request("GET", "https://old.example/a"))
    with pytest.raises(StopIteration):
        _advance(moved_hook("s")(response))
    assert response.status_code == 302 and response.headers["Location"] == "https://["
    assert response.content == b"unchanged"


def test_hook_does_not_log_the_query_string_or_path(caplog):
    _request(lambda request: httpx.Response(301, headers={"Location": "https://new.example/private?token=secret"}), url="https://old.example/private?token=secret", follow=False)
    assert caplog.records[-1].getMessage() == "SOURCE_MOVED source=nse_test from=old.example to=new.example"
    assert "token" not in caplog.text and "/private" not in caplog.text


def test_final_history_fallback_does_not_repeat_a_logged_move(caplog):
    first = httpx.Response(301, headers={"Location": "https://new.example/a"}, request=httpx.Request("GET", "https://old.example/a"))
    final = httpx.Response(200, history=[first], request=httpx.Request("GET", "https://new.example/a"))
    hook = moved_hook("s")

    async def go():
        await hook(first)
        await hook(final)
        assert caplog.text.count("SOURCE_MOVED") == 1
        caplog.clear()
        await moved_hook("fallback")(final)

    asyncio.run(go())
    assert caplog.records[-1].getMessage() == "SOURCE_MOVED source=fallback from=old.example to=new.example"
