import importlib
import asyncio
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import httpx

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics import tbill_series as tbill

ROOT = Path(__file__).resolve().parents[4]
FIXTURES = ROOT / 'backend/tests/fixtures/rbi_tbill'


def test_import_without_beautifulsoup(monkeypatch):
    monkeypatch.setitem(sys.modules, 'bs4', None)
    importlib.reload(tbill)


@pytest.mark.parametrize(('filename', 'day', 'rate'), [
    ('2016-05-11-prid36953.html', date(2016, 5, 11),
     ((Decimal(100) / Decimal('98.32') - 1) * 365 / 91 * 100).quantize(Decimal('.000001'))),
    ('2020-07-15-prid50085.html', date(2020, 7, 15), Decimal('3.200000')),
    ('2026-03-18-prid62402.html', date(2026, 3, 18), Decimal('5.317100')),
    # Trimmed real pages for the three layouts the VM backfill skipped (Dec 2026 log).
    # Oct 2019 to Jul 2020: label "Weighted Average Price", price and WAY in one cell.
    ('2019-10-23-prid48462.html', date(2019, 10, 23), Decimal('5.070300')),
    # May 2021: label ".../Yield" but price and WAY still in one cell.
    ('2021-05-05-prid51528.html', date(2021, 5, 5), Decimal('3.312900')),
    # From Jun 2026: label "Weighted Average Price (₹)/Yield", date as "Dec 02, 2026".
    ('2026-12-02-prid64103.html', date(2026, 12, 2), Decimal('6.095700')),
    # Per-tenor 91-day releases, 2016 to Oct 2019 (found by discovery only from Dec 2026).
    # Price only until 2018: the yield comes from the weighted average price, here ₹ 98.51,
    # one paisa above the cut-off (₹ 98.50, YTM 6.1081%), so a little under the cut-off yield.
    ('2017-04-19-prid40208.html', date(2017, 4, 19), Decimal('6.066768')),
    # "91-Days Treasury Bills: ..." (no space before the colon), weighted average = cut-off.
    ('2017-09-27-prid41783.html', date(2017, 9, 27), Decimal('6.108105')),
    # From Jan 2019 the per-tenor page prints the WAY next to the price: that is used as is.
    ('2019-02-06-prid46226.html', date(2019, 2, 6), Decimal('6.560700')),
])
def test_parse_rbi_auction_sample(filename, day, rate):
    assert tbill.parse_rbi_auction((FIXTURES / filename).read_text(encoding='utf-8')) == (day, rate)


def test_price_only_yield_formula_matches_rbis_own_published_cut_off_yield():
    # 27 Sep 2017: weighted average price = cut-off price = ₹ 98.50, and RBI prints the cut-off
    # yield (YTM: 6.1081%). The derived yield must agree with RBI's figure to its 4 decimals.
    html = (FIXTURES / '2017-09-27-prid41783.html').read_text(encoding='utf-8')
    assert '₹ 98.50 (YTM: 6.1081%)' in ' '.join(html.split()).replace('<br>', '')
    _, rate = tbill.parse_rbi_auction(html)
    assert abs(rate - Decimal('6.1081')) < Decimal('0.00005')


def test_2016_page_with_every_bid_rejected_is_a_no_result():
    # 27 Jan 2016: 0 competitive bids accepted, prices printed as "₹ 0.00".
    html = (FIXTURES / '2016-01-27-prid36078.html').read_text(encoding='utf-8')
    with pytest.raises(tbill.NoAuctionResult):
        tbill.parse_rbi_auction(html)


def test_no_91_day_allotment_is_a_no_result_not_a_parse_error():
    # 29 Mar 2023: RBI accepted no 91-day bids, so the row shows "-" and "(WAY: -)".
    html = (FIXTURES / '2023-03-29-prid55431.html').read_text(encoding='utf-8')
    with pytest.raises(tbill.NoAuctionResult):
        tbill.parse_rbi_auction(html)
    # 20 Feb 2025 / 25 Mar 2026 layout: bare "-" in both the price and the WAY row.
    bare = html.replace('(WAY: -)', '-')
    with pytest.raises(tbill.NoAuctionResult):
        tbill.parse_rbi_auction(bare)
    assert issubclass(tbill.NoAuctionResult, ValueError)


@pytest.mark.parametrize('title', ['182-Days Treasury Bills : Full Auction Result',
                                   '364-Days Treasury Bills: Full Auction Result',
                                   '312-Days MSS- Treasury Bills : Full Auction Result'])
def test_per_tenor_release_for_another_tenor_is_refused_not_read_as_91_day(title):
    # Before Nov 2019 each tenor had its own release in the same layout as the 91-day one.
    html = (FIXTURES / '2016-05-11-prid36953.html').read_text(encoding='utf-8')
    assert '91-Days Treasury Bills : Full Auction Result' in html
    with pytest.raises(ValueError) as exc:
        tbill.parse_rbi_auction(html.replace('91-Days Treasury Bills : Full Auction Result', title))
    assert not isinstance(exc.value, (tbill.UnreadableAuction, tbill.NoAuctionResult))


def test_new_layout_without_way_is_still_rejected():
    html = (FIXTURES / '2026-12-02-prid64103.html').read_text(encoding='utf-8')
    with pytest.raises(ValueError) as exc:
        tbill.parse_rbi_auction(html.replace('WAY:', 'YTM:'))
    assert not isinstance(exc.value, tbill.NoAuctionResult)


def test_reject_missing_way_in_multi_tenor_layout():
    html = (FIXTURES / '2026-03-18-prid62402.html').read_text(encoding='utf-8')
    with pytest.raises(ValueError):
        tbill.parse_rbi_auction(html.replace('WAY:', 'YTM:'))


def test_load_is_idempotent_and_updates_without_touching_tri(db_session):
    day = date(2026, 3, 18)
    db_session.add(BenchmarkIndexHistory(index_name='tbill_91d', date=day,
                   return_type=BenchmarkReturnType.TRI, value=Decimal('100')))
    db_session.flush()
    assert tbill.load_series(db_session, 'tbill_91d', [(day, Decimal('5.3'))]) == 1
    assert tbill.load_series(db_session, 'tbill_91d', [(day, Decimal('5.3'))]) == 0
    assert tbill.load_series(db_session, 'tbill_91d', [(day, Decimal('5.4'))]) == 1
    assert db_session.get(BenchmarkIndexHistory, ('tbill_91d', day, BenchmarkReturnType.TRI)).value == 100


def test_weekly_points_not_gap_filled(db_session):
    rows = [(date(2026, 3, 11), Decimal('5.2')), (date(2026, 3, 18), Decimal('5.3'))]
    tbill.load_series(db_session, 'tbill_91d', rows)
    assert [(r.date, r.value) for r in db_session.query(BenchmarkIndexHistory).order_by(BenchmarkIndexHistory.date)] == rows


def test_settings_registered_once_even_if_module_imported_twice():
    from app.services.admin.settings_admin import SETTING_SPECS
    importlib.reload(tbill)
    importlib.reload(tbill)
    assert SETTING_SPECS['risk_free.series'].default == 'tbill_91d'
    assert SETTING_SPECS['risk_free.max_age_days'].default == 10
    assert (SETTING_SPECS['risk_free.max_age_days'].min, SETTING_SPECS['risk_free.max_age_days'].max) == (1, 3650)


def test_settings_registered_at_app_startup():
    assert 'from app.services.analytics import tbill_series' in (ROOT / 'backend/app/main.py').read_text()


def test_registry_lists_weekly_address_only():
    from app.services.source_watch.registry import REGISTRY, SourceKind
    entry = next(r for r in REGISTRY if r.name == 'rbi_tbill_auctions')
    assert entry.url == tbill.RBI_AUCTION_URL.format(prid=62402)
    assert entry.expected_host == 'www.rbi.org.in'
    assert entry.kind == SourceKind.HTML
    assert entry.cadence == 'weekly'


def test_catalog_has_tbill_job_and_crontab_has_its_line():
    from app.services.admin.job_catalog import CATALOG
    spec = next(r for r in CATALOG if r.name == 'tbill-series-daily')
    assert spec.argv == ('scripts/jobs/tbill_series_daily.py',)
    assert spec.expected_minutes == 5
    cron = (ROOT / 'deploy/leapswitch/crontab.leapswitch').read_text()
    line = next(line for line in cron.splitlines() if '$RUN tbill-series-daily ' in line)
    assert ' '.join(line.split()[:5]) == spec.schedule
    assert line.endswith('scripts/jobs/tbill_series_daily.py')


def test_job_runs_under_run_rm_T_pattern_not_exec():
    wrapper = ROOT / 'deploy/leapswitch/scripts/run-job.sh'
    text = wrapper.read_text()
    assert 'docker compose run --rm -T backend python' in text
    assert 'compose exec' not in text
    if __import__('os').name != 'nt':
        assert wrapper.stat().st_mode & 0o111


def test_backfill_starts_2016_01_01(db_session, monkeypatch):
    from scripts import tbill_backfill
    seen = []

    class Client:
        async def fetch(self, since):
            raise AssertionError('async execution is blocked in this check')

    def fake_run(coro):
        seen.append(coro.cr_frame.f_locals['since'])
        coro.close()
        return [(date(2016, 5, 11), Decimal('6.853'))]

    monkeypatch.setattr(tbill_backfill.asyncio, 'run', fake_run)
    assert tbill_backfill.backfill(db_session, client=Client(), on=date(2026, 3, 18)) == 1
    assert seen == [date(2016, 1, 1)]


@pytest.mark.parametrize(('day', 'expected'), [(date(2026, 3, 28), False), (date(2026, 3, 29), True)])
def test_job_logs_stale_alert_after_limit_and_quiet_when_fresh(db_session, monkeypatch, caplog, day, expected):
    from scripts.jobs import tbill_series_daily as job
    tbill.load_series(db_session, 'tbill_91d', [(date(2026, 3, 18), Decimal('5.3171'))])
    monkeypatch.setattr(job, 'backfill', lambda *a, **kw: 0)
    assert job.run(db_session, today=day) == 0
    assert ('TBILL_SERIES_STALE days=11' in caplog.text) == expected
    if expected:
        assert 'BENCHMARK_ALERT' in caplog.text


def test_job_alerts_when_series_empty(db_session, monkeypatch, caplog):
    from scripts.jobs import tbill_series_daily as job
    monkeypatch.setattr(job, 'backfill', lambda *a, **kw: 0)
    assert job.run(db_session, today=date(2026, 3, 18)) == 0
    assert 'TBILL_SERIES_STALE days=missing' in caplog.text


def test_job_refuses_sqlite_before_fetch(db_session, monkeypatch):
    from scripts.jobs import tbill_series_daily as job
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr(job, 'backfill', lambda *a, **kw: pytest.fail('must reject before network'))
    assert job.main([]) == 1


LISTINGS = ROOT / 'backend/tests/fixtures/rbi'


def listing(name):
    return (LISTINGS / f'press_listing_{name}.html').read_text(encoding='utf-8')


def auction(day='March 18, 2026', rate='5.3'):
    return (f'Treasury Bills: Full Auction Result Date of Auction: {day}'
            '<table><tr><td>91 Days</td></tr><tr><td>Weighted Average Price/Yield</td></tr>'
            f'<tr><td>(WAY: {rate}%)</td></tr></table>')


@pytest.fixture
def no_pacing(monkeypatch):
    waits = []

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr(asyncio, 'sleep', sleep)
    return waits


def test_parse_listing_returns_the_four_march_releases():
    from app.services.analytics.rbi_release_discovery import parse_listing
    assert parse_listing(listing('2026_03')) == [62325, 62363, 62402, 62440]
    assert parse_listing('<a href="BS_PressReleaseDisplay.aspx?prid=7"> treasury Bills: '
                         '<b>Full</b> Auction Result </a>' * 2) == [7]


def test_parse_listing_finds_the_per_tenor_91_day_titles_used_to_oct_2019():
    # Real listing rows from 2016 to 2019. Before Nov 2019 RBI put each tenor in its own
    # release; the 91-day one must be found, the 182/364-day, MSS, CMB and cut-off ones not.
    from app.services.analytics.rbi_release_discovery import parse_listing
    assert parse_listing(listing('2016_2019_titles')) == [36078, 38898, 41783, 48507]


@pytest.mark.parametrize('status', [418, 429])
def test_discovery_pauses_and_retries_once_on_418_or_429(no_pacing, caplog, status):
    from app.services.analytics.rbi_release_discovery import TRANSIENT_PAUSE_SECONDS, discover_prids
    requests = []

    def respond(request):
        requests.append(request)
        if request.method == 'GET':
            return httpx.Response(200, text=listing('recent'))
        # The first month post is refused once, then answered.
        return httpx.Response(status) if len(requests) == 2 else httpx.Response(200, text=listing('2026_03'))

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            return await discover_prids(http, date(2026, 3, 1), date(2026, 3, 31))

    assert asyncio.run(run()) == [62325, 62363, 62402, 62440]
    assert [r.method for r in requests] == ['GET', 'POST', 'POST']
    assert no_pacing == [1, 1, TRANSIENT_PAUSE_SECONDS]
    assert f'TBILL_DISCOVERY_THROTTLED status={status}' in caplog.text


@pytest.mark.parametrize('status', [418, 429])
def test_discovery_gives_up_after_one_retry_on_418_or_429(no_pacing, status):
    from app.services.analytics.rbi_release_discovery import discover_prids
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(status)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            await discover_prids(http, date(2026, 3, 1), date(2026, 3, 31))

    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(run())
    assert len(requests) == 2


def test_daily_job_survives_a_418_on_discovery(db_session, tmp_path, no_pacing, caplog):
    # 8 Dec 2026: RBI answered the daily job's listing request with 418. The job keeps the
    # known releases, alerts, and exits 0; it does not crash.
    from scripts.jobs import tbill_series_daily as job

    def respond(request):
        if request.url.params:
            return httpx.Response(200, text=auction())
        return httpx.Response(418)

    client = tbill.RbiAuctionClient(releases=[(date(2026, 3, 18), 62402)], cache_dir=tmp_path,
                                   http=httpx.AsyncClient(transport=httpx.MockTransport(respond)))
    assert job.run(db_session, today=date(2026, 3, 20), client=client) == 0
    asyncio.run(client.http.aclose())
    assert 'TBILL_DISCOVERY_THROTTLED status=418' in caplog.text
    assert 'BENCHMARK_ALERT TBILL_DISCOVERY_FAILED reason=HTTPStatusError' in caplog.text
    assert db_session.query(BenchmarkIndexHistory).count() == 1


def test_parse_form_finds_the_three_hidden_fields():
    from app.services.analytics.rbi_release_discovery import parse_form
    fields = parse_form(listing('recent'))
    assert set(fields) == {'__VIEWSTATE', '__VIEWSTATEGENERATOR', '__EVENTVALIDATION'}
    assert all(fields.values())
    assert parse_form(''.join(f'<input type="hidden" name="{key}" value="a&amp;b">'
                              for key in fields)) == dict.fromkeys(fields, 'a&b')
    with pytest.raises(ValueError):
        parse_form('<html></html>')


def test_discover_posts_one_request_per_month_with_the_filter_fields(no_pacing):
    from urllib.parse import parse_qs
    from app.services.analytics.rbi_release_discovery import discover_prids, parse_form
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, text=listing('recent' if request.method == 'GET' else '2026_03'))

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond), follow_redirects=True) as http:
            return await discover_prids(http, date(2025, 12, 31), date(2026, 2, 1))

    assert asyncio.run(run()) == [62325, 62363, 62402, 62440]
    assert [r.method for r in requests] == ['GET', 'POST', 'POST', 'POST']
    forms = [parse_qs(r.content.decode(), keep_blank_values=True) for r in requests[1:]]
    assert [(f['hdnYear'], f['hdnMonth']) for f in forms] == [(['2025'], ['12']), (['2026'], ['1']), (['2026'], ['2'])]
    for form in forms:
        assert form['UsrFontCntr$btn'] == ['']
        for key, value in parse_form(listing('recent')).items():
            assert form[key] == [value]
    assert all(r.headers['User-Agent'].startswith('Unifolio/1.0') for r in requests)
    assert no_pacing == [1] * 4


@pytest.mark.parametrize('status', [201, 302, 503])
def test_discovery_failure_raises_not_skips(no_pacing, status):
    from app.services.analytics.rbi_release_discovery import discover_prids
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, text=listing('recent')) if request.method == 'GET' else httpx.Response(status, headers={'Location': '/elsewhere'})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond), follow_redirects=True) as http:
            await discover_prids(http, date(2026, 3, 1), date(2026, 4, 1))

    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(run())
    assert len(requests) == 2


def test_client_takes_the_date_from_the_page_when_none_is_given(tmp_path, no_pacing):
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, text=auction())

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            client = tbill.RbiAuctionClient(releases=[(date(2026, 3, 18), 62402)],
                                           prids=[62402, 7], cache_dir=tmp_path, http=http)
            rows = await client.fetch(date(2026, 3, 1))
            assert await client.fetch(date(2026, 3, 1)) == rows
            return rows

    assert asyncio.run(run()) == [(date(2026, 3, 18), Decimal('5.300000'))]
    assert len(requests) == 2
    assert no_pacing == [1, 1]


def test_unparsable_release_is_skipped_and_counted(tmp_path, no_pacing, caplog):
    pages = {1: '<html>Not an auction</html>', 2: auction().replace('WAY:', 'YTM:'), 3: auction()}

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda r: httpx.Response(200, text=pages[int(r.url.params['prid'])]))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1, 2, 3], cache_dir=tmp_path, http=http)
            assert await client.fetch(date(2026, 3, 1)) == [(date(2026, 3, 18), Decimal('5.300000'))]
            assert client.skipped_count == 2

    asyncio.run(run())
    assert caplog.text.count('TBILL_PARSE_SKIP prid=') == 2


def test_daily_job_merges_discovered_with_defaults_and_is_idempotent(db_session, tmp_path, no_pacing):
    from scripts.jobs import tbill_series_daily as job
    from urllib.parse import parse_qs
    requests = []
    pages = {36953: auction('May 11, 2016'), 50085: auction('July 15, 2020'),
             62325: auction('March 4, 2026'), 62363: auction('March 11, 2026'),
             62402: auction(), 62440: auction('March 25, 2026')}

    def respond(request):
        requests.append(request)
        if request.method == 'POST':
            return httpx.Response(200, text=listing('2026_03'))
        return httpx.Response(200, text=pages[int(request.url.params['prid'])]
                              if request.url.params else listing('recent'))

    client = tbill.RbiAuctionClient(cache_dir=tmp_path, http=httpx.AsyncClient(transport=httpx.MockTransport(respond)))
    assert job.run(db_session, today=date(2026, 3, 25), client=client) == 0
    assert job.run(db_session, today=date(2026, 3, 25), client=client) == 0
    asyncio.run(client.http.aclose())
    assert db_session.query(BenchmarkIndexHistory).count() == 6
    posts = [parse_qs(r.content.decode()) for r in requests if r.method == 'POST']
    assert [p['hdnMonth'] for p in posts] == [['2'], ['3'], ['2'], ['3']]
    assert sum(bool(r.url.params) for r in requests) == 6


def test_backfill_discover_flag(db_session, tmp_path, no_pacing, monkeypatch, caplog):
    from scripts import tbill_backfill
    import json
    import logging
    caplog.set_level(logging.INFO)
    args = tbill_backfill.arguments(['--discover', '--since', '2025-12-01', '--cache-dir', str(tmp_path)])
    assert args.discover
    months = []

    def respond(request):
        if request.method == 'POST':
            months.append(request.content.decode())
            return httpx.Response(200, text='<a href="BS_PressReleaseDisplay.aspx?prid=7">Treasury Bills: Full Auction Result</a>')
        return httpx.Response(200, text=auction() if request.url.params else listing('recent'))

    client = tbill.RbiAuctionClient(releases=[], cache_dir=tmp_path, http=httpx.AsyncClient(transport=httpx.MockTransport(respond)))
    assert tbill_backfill.backfill(db_session, args.since, client=client, on=date(2026, 3, 18), discovery_start=args.since) == 1
    asyncio.run(client.http.aclose())
    assert len(months) == 4
    assert 'year=2025' in caplog.text and 'year=2026' in caplog.text
    prids = tmp_path / 'prids.json'
    prids.write_text(json.dumps([{'date': '2026-03-18', 'prid': 7}]), encoding='utf-8')
    assert tbill_backfill.client_for(tbill_backfill.arguments(['--prids-file', str(prids)])).releases == ((date(2026, 3, 18), 7),)


def test_backfill_main_passes_discover_start(monkeypatch):
    from scripts import tbill_backfill
    seen = []

    class Database:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get_bind(self):
            from types import SimpleNamespace
            return SimpleNamespace(dialect=SimpleNamespace(name='postgresql'))

        def commit(self):
            pass

        def rollback(self):
            pytest.fail('unexpected rollback')

    monkeypatch.setattr(tbill_backfill, 'SessionLocal', Database)
    monkeypatch.setattr(tbill_backfill, 'backfill', lambda db, since, **kwargs: seen.append(kwargs) or 0)
    assert tbill_backfill.main(['--discover', '--since', '2026-01-01']) == 0
    assert seen[0]['discovery_start'] == date(2026, 1, 1)
    assert tbill_backfill.main([]) == 0
    assert seen[1]['discovery_start'] is None


def test_daily_job_alerts_when_discovery_empty(db_session, tmp_path, no_pacing, caplog):
    from scripts.jobs import tbill_series_daily as job
    client = tbill.RbiAuctionClient(releases=[], cache_dir=tmp_path, http=httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(200, text=listing('recent')
                                      if r.method == 'GET' else '<html></html>'))))
    assert job.run(db_session, today=date(2026, 1, 8), client=client) == 0
    asyncio.run(client.http.aclose())
    assert 'BENCHMARK_ALERT TBILL_DISCOVERY_EMPTY' in caplog.text
    assert 'TBILL_SERIES_STALE days=missing' in caplog.text


@pytest.mark.parametrize('dated', [False, True])
def test_client_keeps_conflict_and_dated_mismatch_errors(tmp_path, no_pacing, dated):
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda r: httpx.Response(200, text=auction(rate=r.url.params['prid'])))) as http:
            client = tbill.RbiAuctionClient(releases=[(date(2026, 3, 11), 1)] if dated else [],
                                           prids=[1, 2], http=http, cache_dir=tmp_path)
            with pytest.raises(ValueError, match='date mismatch' if dated else 'Conflicting'):
                await client.fetch(date(2026, 3, 1))

    asyncio.run(run())


def _serve(pages):
    """MockTransport: listing GET/POST plus per-prid release pages (callable or text)."""
    def respond(request):
        if request.method == 'POST':
            return httpx.Response(200, text=''.join(
                f'<a href="BS_PressReleaseDisplay.aspx?prid={prid}">Treasury Bills: Full Auction Result</a>'
                for prid in pages))
        if not request.url.params:
            return httpx.Response(200, text=listing('recent'))
        page = pages[int(request.url.params['prid'])]
        return page(request) if callable(page) else httpx.Response(200, text=page)
    return respond


def test_no_result_release_is_logged_quietly_and_cached(tmp_path, no_pacing, caplog):
    import logging
    caplog.set_level(logging.INFO)
    pages = {1: (FIXTURES / '2023-03-29-prid55431.html').read_text(encoding='utf-8'), 2: auction()}

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve(pages))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1, 2], cache_dir=tmp_path, http=http)
            assert await client.fetch(date(2023, 1, 1)) == [(date(2026, 3, 18), Decimal('5.300000'))]
            return client

    client = asyncio.run(run())
    assert (client.skipped_count, client.no_result_count) == (0, 1)
    assert 'TBILL_PARSE_SKIP' not in caplog.text
    assert [r.levelname for r in caplog.records if 'TBILL_NO_91D_RESULT prid=1' in r.getMessage()] == ['INFO']
    assert (tmp_path / '1.html').exists()


def test_unparsable_release_is_not_cached(tmp_path, no_pacing):
    pages = {1: '<html>Please enable JavaScript to view the page content.</html>'}

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve(pages))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1], cache_dir=tmp_path, http=http)
            assert await client.fetch(date(2026, 1, 1)) == []
            assert client.skipped_count == 1

    asyncio.run(run())
    assert not (tmp_path / '1.html').exists()


@pytest.mark.parametrize('failure', ['status', 'transport'])
def test_one_release_fetch_failure_is_a_logged_skip_not_a_crash(tmp_path, no_pacing, caplog, failure):
    def broken(request):
        if failure == 'transport':
            raise httpx.ConnectTimeout('timed out', request=request)
        return httpx.Response(503, text='busy')

    pages = {1: broken, 2: auction()}

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve(pages))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1, 2], cache_dir=tmp_path, http=http)
            assert await client.fetch(date(2026, 1, 1)) == [(date(2026, 3, 18), Decimal('5.300000'))]
            return client

    client = asyncio.run(run())
    assert client.fetch_failed_count == 1
    assert 'TBILL_FETCH_SKIP prid=1' in caplog.text
    assert not (tmp_path / '1.html').exists()


def test_transient_release_failure_is_retried_once(tmp_path, no_pacing):
    calls = []

    def flaky(request):
        calls.append(request)
        return httpx.Response(503) if len(calls) == 1 else httpx.Response(200, text=auction())

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve({1: flaky}))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1], cache_dir=tmp_path, http=http)
            return await client.fetch(date(2026, 1, 1)), client.fetch_failed_count

    assert asyncio.run(run()) == ([(date(2026, 3, 18), Decimal('5.300000'))], 0)
    assert len(calls) == 2


@pytest.mark.parametrize('status', [418, 429])
def test_release_page_418_or_429_gets_the_long_pause_before_its_one_retry(tmp_path, no_pacing, status):
    from app.services.analytics.rbi_release_discovery import TRANSIENT_PAUSE_SECONDS
    calls = []

    def throttled(request):
        calls.append(request)
        return httpx.Response(status) if len(calls) == 1 else httpx.Response(200, text=auction())

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve({1: throttled}))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1], cache_dir=tmp_path, http=http)
            return await client.fetch(date(2026, 1, 1)), client.fetch_failed_count

    assert asyncio.run(run()) == ([(date(2026, 3, 18), Decimal('5.300000'))], 0)
    assert len(calls) == 2
    assert no_pacing == [1, TRANSIENT_PAUSE_SECONDS]


def test_daily_job_captures_the_newest_new_layout_release_and_stays_quiet(db_session, tmp_path, no_pacing, caplog):
    from scripts.jobs import tbill_series_daily as job
    pages = {64103: (FIXTURES / '2026-12-02-prid64103.html').read_text(encoding='utf-8')}
    client = tbill.RbiAuctionClient(releases=[], cache_dir=tmp_path,
                                   http=httpx.AsyncClient(transport=httpx.MockTransport(_serve(pages))))
    assert job.run(db_session, today=date(2026, 12, 8), client=client) == 0
    asyncio.run(client.http.aclose())
    assert db_session.get(BenchmarkIndexHistory, ('tbill_91d', date(2026, 12, 2), BenchmarkReturnType.PRICE)).value \
        == Decimal('6.0957')
    assert 'BENCHMARK_ALERT' not in caplog.text and 'TBILL_PARSE_SKIP' not in caplog.text


def test_daily_job_survives_a_discovery_outage_with_an_alert(db_session, tmp_path, no_pacing, caplog):
    from scripts.jobs import tbill_series_daily as job

    def respond(request):
        if request.url.params:
            return httpx.Response(200, text=auction())
        return httpx.Response(503, text='busy')

    client = tbill.RbiAuctionClient(releases=[(date(2026, 3, 18), 62402)], cache_dir=tmp_path,
                                   http=httpx.AsyncClient(transport=httpx.MockTransport(respond)))
    assert job.run(db_session, today=date(2026, 3, 20), client=client) == 0
    asyncio.run(client.http.aclose())
    assert 'BENCHMARK_ALERT TBILL_DISCOVERY_FAILED' in caplog.text
    assert db_session.query(BenchmarkIndexHistory).count() == 1


def test_manual_backfill_still_fails_loudly_when_discovery_fails(db_session, tmp_path, no_pacing):
    from scripts import tbill_backfill
    client = tbill.RbiAuctionClient(releases=[], cache_dir=tmp_path, http=httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(503))))
    with pytest.raises(httpx.HTTPStatusError):
        tbill_backfill.backfill(db_session, date(2026, 1, 1), client=client, on=date(2026, 3, 20),
                                discovery_start=date(2026, 3, 1))
    asyncio.run(client.http.aclose())


# --- Independent review fixes, 9 Dec 2026 -------------------------------------------------------------------------

@pytest.mark.parametrize('spelling', ['(₹)', '(Rs)', '(Rs.)', '( Rs. )', '(₹ )'])
def test_weighted_label_accepts_rupee_sign_and_rs_spellings(spelling):
    html = (FIXTURES / '2026-12-02-prid64103.html').read_text(encoding='utf-8')
    assert 'Weighted Average Price (₹)/Yield' in html
    page = html.replace('Weighted Average Price (₹)/Yield', f'Weighted Average Price {spelling}/Yield')
    assert tbill.parse_rbi_auction(page) == (date(2026, 12, 2), Decimal('6.095700'))


def test_bad_page_cached_by_old_code_is_deleted_and_fetched_again(tmp_path, no_pacing, caplog):
    """The old client cached every page, so a bot-check page could sit in the cache and be read forever."""
    (tmp_path / '1.html').write_text('<html>Please enable JavaScript to view the page content.</html>', encoding='utf-8')
    requests = []

    def good(request):
        requests.append(request)
        return httpx.Response(200, text=auction())

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve({1: good}))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1], cache_dir=tmp_path, http=http)
            return await client.fetch(date(2026, 1, 1)), client.skipped_count

    assert asyncio.run(run()) == ([(date(2026, 3, 18), Decimal('5.300000'))], 0)
    assert len(requests) == 1
    assert (tmp_path / '1.html').read_text(encoding='utf-8') == auction()
    assert 'TBILL_PARSE_SKIP' not in caplog.text


def test_bad_cached_page_that_is_still_bad_live_is_not_cached_again(tmp_path, no_pacing):
    bot = '<html>Please enable JavaScript to view the page content.</html>'
    (tmp_path / '1.html').write_text(bot, encoding='utf-8')

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve({1: bot}))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1], cache_dir=tmp_path, http=http)
            return await client.fetch(date(2026, 1, 1)), client.skipped_count

    assert asyncio.run(run()) == ([], 1)
    assert not (tmp_path / '1.html').exists()


def test_genuine_release_the_parser_cannot_read_warns_once_then_stays_quiet(tmp_path, no_pacing, caplog):
    """A real full-auction release (title and date present) whose 91-day row cannot be read is a permanent
    known non-result: cached, warned on first sight, then logged at INFO on every later run."""
    import logging
    caplog.set_level(logging.INFO)
    unreadable = auction().replace('WAY:', 'YTM:')
    requests = []

    def page(request):
        requests.append(request)
        return httpx.Response(200, text=unreadable)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_serve({1: page}))) as http:
            client = tbill.RbiAuctionClient(releases=[], prids=[1], cache_dir=tmp_path, http=http)
            assert await client.fetch(date(2026, 1, 1)) == []
            first = [r.levelname for r in caplog.records if r.getMessage().startswith('TBILL') and 'prid=1' in r.getMessage()]
            caplog.clear()
            assert await client.fetch(date(2026, 1, 1)) == []
            second = [r.levelname for r in caplog.records if r.getMessage().startswith('TBILL') and 'prid=1' in r.getMessage()]
            return first, second

    first, second = asyncio.run(run())
    assert first == ['WARNING'] and second == ['INFO']
    assert len(requests) == 1
    assert (tmp_path / '1.html').exists()
