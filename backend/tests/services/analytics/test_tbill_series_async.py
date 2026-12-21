"""Async tests: written for the orchestrator; do not run in the Codex sandbox."""
import asyncio
from datetime import date
from pathlib import Path

import httpx

from app.services.analytics.tbill_series import RbiAuctionClient, TbillClient

FIXTURES = Path(__file__).resolve().parents[2] / 'fixtures/rbi_tbill'


def test_fetch_by_stored_prid_paced_cached_and_filtered(tmp_path, monkeypatch):
    calls, waits = [], []

    async def sleep(seconds):
        waits.append(seconds)

    def respond(request):
        assert 'Unifolio' in request.headers['User-Agent']
        assert 'RBI' in request.headers['User-Agent']
        assert request.method == 'GET'
        prid = request.url.params['prid']
        calls.append(prid)
        fixture = next(FIXTURES.glob(f'*-prid{prid}.html'))
        return httpx.Response(200, text=fixture.read_text(encoding='utf-8'), headers={'content-type': 'text/html'})

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            client = RbiAuctionClient(http=http, cache_dir=tmp_path)
            rows = await client.fetch(date(2016, 1, 1))
            assert [d.isoformat() for d, _ in rows] == ['2016-05-11', '2020-07-15', '2026-03-18']
            assert await client.fetch(date(2020, 1, 1)) == rows[1:]
            assert issubclass(TbillClient, RbiAuctionClient)

    monkeypatch.setattr('app.services.analytics.tbill_series.asyncio.sleep', sleep)
    asyncio.run(exercise())
    assert calls == ['36953', '50085', '62402']
    assert waits == [1, 1, 1]


def test_mismatched_release_date_is_not_cached(tmp_path):
    html = (FIXTURES / '2026-03-18-prid62402.html').read_text(encoding='utf-8')

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, text=html))) as http:
            client = RbiAuctionClient(http=http, cache_dir=tmp_path, releases=[(date(2026, 3, 19), 62402)])
            import pytest
            with pytest.raises(ValueError, match='date'):
                await client.fetch(date(2016, 1, 1))
    asyncio.run(exercise())
    assert not list(tmp_path.glob('*.html'))


def test_default_http_client_uses_source_watch_hooks(tmp_path, monkeypatch):
    from app.services.analytics import tbill_series
    original = httpx.AsyncClient
    html = (FIXTURES / '2026-03-18-prid62402.html').read_text(encoding='utf-8')

    def client(**kwargs):
        assert kwargs['event_hooks']['response']
        return original(transport=httpx.MockTransport(lambda r: httpx.Response(200, text=html)), **kwargs)

    monkeypatch.setattr(tbill_series.httpx, 'AsyncClient', client)
    rows = asyncio.run(RbiAuctionClient(cache_dir=tmp_path, releases=[(date(2026, 3, 18), 62402)]).fetch(date(2026, 1, 1)))
    assert rows[0][0] == date(2026, 3, 18)
