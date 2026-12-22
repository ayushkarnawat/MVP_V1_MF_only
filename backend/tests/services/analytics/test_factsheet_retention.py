import asyncio
import threading
from datetime import date
from unittest.mock import AsyncMock, Mock

import httpx
import pytest

from app.services.analytics import amfi_factsheet_client as client
from app.services.analytics import portfolio_disclosure_client as storage
from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind


@pytest.mark.parametrize("save_result", [True, False, RuntimeError("offline")])
def test_save_failure_does_not_change_parse_result(monkeypatch, save_result):
    entry = ResolverEntry(ResolverKind.STATIC_LINK, "Aurora AMC", landing_url="https://example.test")
    monkeypatch.setattr(client, "AMC_RESOLVERS", {"Aurora Mutual Fund": entry})
    pdf = b"%PDF fixture"
    monkeypatch.setattr(client, "extract_page_text", lambda data: ["parsed"] if data == pdf else [])
    monkeypatch.setattr(client, "looks_like_current_factsheet", lambda *a, **k: (True, "ok"))
    main_thread = threading.get_ident()
    calls = []

    def save(*args):
        assert threading.get_ident() != main_thread
        calls.append(args)
        if isinstance(save_result, Exception):
            raise save_result
        return save_result

    monkeypatch.setattr(storage, "save_scheme_document", save)
    # The archive switch is process-wide: any earlier test that archived without a bucket turned it off for the
    # rest of the run, so this test saw no save call when it ran after one (order leak). Start each run fresh.
    monkeypatch.setattr(storage, "_RAW_ARCHIVE_DISABLED", False)
    async def candidates(*args):
        return ["https://example.test/factsheet-September-2026.pdf?token=fake"]
    monkeypatch.setattr(client, "_static_link_candidates", candidates)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda request: httpx.Response(200, content=pdf))) as http:
            return await client._resolve_and_read(http, entry, {}, lambda _: [], date(2026, 10, 10))

    pages, reason = asyncio.run(run())
    assert (pages, reason) == (["parsed"], "ok")
    assert calls == [("Aurora Mutual Fund", "factsheet", date(2026, 9, 1),
                      "factsheet-September-2026.pdf", pdf)]


@pytest.mark.parametrize("body,limit", [(b"not PDF", 100), (b"%PDF too large", 4)])
def test_invalid_pdf_is_not_archived(monkeypatch, body, limit):
    monkeypatch.setattr(client, "_MAX_PDF_BYTES", limit)
    save = Mock()
    monkeypatch.setattr(storage, "save_scheme_document", save, raising=False)
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda request: httpx.Response(200, content=body))) as http:
            return await client._download_pdf(http, "https://example.test/a.pdf")
    assert asyncio.run(run()) is None
    save.assert_not_called()


def test_refresh_resets_archive_failure_flag(db_session, monkeypatch):
    monkeypatch.setattr(storage, "_RAW_ARCHIVE_DISABLED", True)
    monkeypatch.setattr(client, "_fetch_amfi_directory", AsyncMock(return_value={}))
    asyncio.run(client.refresh_fund_managers(db_session))
    assert storage._RAW_ARCHIVE_DISABLED is False


@pytest.mark.parametrize("timeout", [False, True])
def test_only_accepted_candidate_archived_with_timeout(monkeypatch, caplog, timeout):
    entry = ResolverEntry(ResolverKind.STATIC_LINK, "Aurora AMC", landing_url="https://example.test")
    urls = ["https://example.test/undated.pdf", "https://example.test/wrong.pdf",
            "https://example.test/accepted.pdf"]
    monkeypatch.setattr(client, "_static_link_candidates", AsyncMock(return_value=urls))
    monkeypatch.setattr(client, "_download_pdf", AsyncMock(side_effect=[b"stale", b"wrong", b"accepted"]))
    monkeypatch.setattr(client, "extract_page_text", lambda pdf: [pdf.decode()])
    monkeypatch.setattr(client, "looks_like_current_factsheet",
                        lambda pages, *a, **k: (pages == ["accepted"], "ok" if pages == ["accepted"] else "rejected"))
    monkeypatch.setattr(storage, "_RAW_ARCHIVE_DISABLED", False)
    upload = Mock()
    monkeypatch.setattr(client, "_save_factsheet_pdf", upload)
    real_wait_for = asyncio.wait_for
    waits = []

    async def wait_for(awaitable, timeout):
        waits.append(timeout)
        if timeout_case:
            awaitable.close()
            raise TimeoutError
        return await real_wait_for(awaitable, timeout=timeout)

    timeout_case = timeout
    monkeypatch.setattr(asyncio, "wait_for", wait_for)
    pages, reason = asyncio.run(client._resolve_and_read(None, entry, {}, lambda _: [], date(2026, 10, 10)))
    assert (pages, reason) == (["accepted"], "ok")
    assert waits == [60]
    if timeout:
        upload.assert_not_called()
        assert storage._RAW_ARCHIVE_DISABLED is True
        assert "timeout" in caplog.text.lower()
        monkeypatch.setattr(client, "_download_pdf", AsyncMock(return_value=b"accepted"))
        pages, reason = asyncio.run(client._resolve_and_read(None, entry, {}, lambda _: [], date(2026, 10, 10)))
        assert (pages, reason) == (["accepted"], "ok")
        assert waits == [60]
        upload.assert_not_called()
    else:
        upload.assert_called_once_with(entry, urls[-1], date(2026, 10, 10), b"accepted")
