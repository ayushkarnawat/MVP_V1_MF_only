"""Run 7 regressions: all HTTP is fake or loopback-only."""
import asyncio
import os
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models.degraded import DegradedPart
from app.services.analytics import server_browser as sb
from tests.services.analytics.test_server_browser import Browser, Response, ORIGIN, TARGET, clock, run


@pytest.fixture(autouse=True)
def isolated(db_session, monkeypatch, tmp_path):
    monkeypatch.setattr(sb, 'SessionLocal', sessionmaker(bind=db_session.get_bind()), raising=False)
    monkeypatch.setattr(Browser, 'file_path', tmp_path / 'download')
    real = httpx.AsyncClient
    def no_network(request):
        raise AssertionError('External HTTP forbidden: ' + str(request.url))
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kw: real(**{**kw, 'transport': httpx.MockTransport(no_network)}))


def test_bookkeeping_excluded_from_digest_and_today(db_session):
    from app.services.admin import degraded
    now = datetime.now(timezone.utc)
    db_session.add(DegradedPart(feature='Server browser', kind='refused', scope_key='house|holdings|2026-11'))
    db_session.commit()
    assert degraded.due_for_email(db_session, now) == []
    assert degraded.open_groups(db_session, now) == []
    assert degraded.send_digest(db_session, now) == 0
    assert degraded.contribution(db_session, now).tile.value == '0'


def test_visit_saved_before_transport_and_refusal_keeps_ten_days(db_session, monkeypatch):
    clock(monkeypatch)
    monkeypatch.setattr(sb, '_india_now', lambda: datetime(2026, 12, 11, 6))
    spec = sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1)
    def fetch(*args):
        with sb.SessionLocal() as other:
            assert other.scalar(select(DegradedPart).where(DegradedPart.kind == 'visited')) is not None
        return sb.BrowserResult(sb.BrowserOutcome.REFUSED, [], '')
    monkeypatch.setattr(sb, 'fetch_with_browser', fetch)
    result = asyncio.run(sb.visit_house(db_session, ' House ', 'holdings', spec, TARGET, date(2026, 12, 11)))
    assert result.outcome is sb.BrowserOutcome.REFUSED
    for day in range(12, 23):
        sb.record_day(' House ', 'holdings', TARGET, date(2026, 12, day), 'refused')
    rows = db_session.scalars(select(DegradedPart)).all()
    assert {r.scope_key for r in rows} == {'house|holdings|2026-11'}
    assert next(r for r in rows if r.kind == 'refused').last_detail.split(',') == [f'2026-12-{d:02}' for d in range(13, 23)]
    assert next(r for r in rows if r.kind == 'visited').last_detail == '2026-12-11'


def test_failed_visit_record_prevents_transport(db_session, monkeypatch):
    clock(monkeypatch)
    def broken():
        raise RuntimeError('database unavailable')
    monkeypatch.setattr(sb, 'SessionLocal', broken)
    calls = []
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: calls.append(a))
    spec = sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1)
    result = asyncio.run(sb.visit_house(db_session, 'House', 'holdings', spec, TARGET, date(2026, 12, 22)))
    assert result.outcome is sb.BrowserOutcome.CHANGED and calls == []


def test_visit_in_one_kind_prevents_second_job(db_session, monkeypatch):
    clock(monkeypatch)
    calls = []
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: calls.append(a) or sb.BrowserResult(sb.BrowserOutcome.REFUSED, [], ''))
    spec = sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1)
    asyncio.run(sb.visit_house(db_session, 'House', 'holdings', spec, TARGET, date(2026, 12, 22)))
    assert asyncio.run(sb.visit_house(db_session, 'House', 'factsheet', spec, TARGET, date(2026, 12, 22))) is None
    assert len(calls) == 1


@pytest.mark.parametrize('url,resource,status,expected', [
    (ORIGIN + '/picture.png', 'image', 403, 'files'),
    (ORIGIN + '/data', 'xhr', 404, 'files'),
    ('https://tracker.invalid/data', 'xhr', 403, 'files'),
    ('https://sub.saved.invalid/data', 'fetch', 429, 'refused'),
    (ORIGIN + '/data', 'xhr', 403, 'refused'),
])
def test_only_same_site_data_refusals_stop(monkeypatch, url, resource, status, expected):
    original = Browser.new_page
    def new_page(browser):
        page = original(browser)
        goto = page.goto
        def navigate(address, **kw):
            result = goto(address, **kw)
            if not address.endswith('robots.txt'):
                def fetch(**kwargs):
                    browser.requests.append(url)
                    return Response(b'', status)
                browser.handler(SimpleNamespace(request=SimpleNamespace(url=url, resource_type=resource),
                    fetch=fetch, abort=lambda: None, fulfill=lambda **kw: None))
            return result
        page.goto = navigate
        return page
    monkeypatch.setattr(Browser, 'new_page', new_page)
    result, browser = run(monkeypatch)
    assert result.outcome.value == expected
    if expected == 'refused':
        assert not any(u.endswith('.pdf') for u in browser.requests)


@pytest.mark.parametrize('html', [
    '<script>const captcha = true</script><div hidden>Verify you are human</div>',
    '<input type="password" hidden>',
])
def test_hidden_human_check_is_not_refusal(monkeypatch, html):
    links = '<a href="/Factsheet-November-2026.pdf">file</a><a href="/Passive-Factsheet-November-2026.pdf">file</a>'
    result, _ = run(monkeypatch, html=html + links)
    assert result.outcome is sb.BrowserOutcome.FILES


def test_robots_does_not_block_page_data(monkeypatch):
    original = Browser.new_page
    def new_page(browser):
        page = original(browser)
        goto = page.goto
        def navigate(url, **kw):
            response = goto(url, **kw)
            if not url.endswith('robots.txt'):
                browser.handler(SimpleNamespace(request=SimpleNamespace(url=ORIGIN + '/private/data', resource_type='xhr'),
                    fetch=lambda **kw: Response(b'{}'), fulfill=lambda **kw: None, abort=lambda: None))
            return response
        page.goto = navigate
        return page
    monkeypatch.setattr(Browser, 'new_page', new_page)
    result, _ = run(monkeypatch, robots=b'User-agent: *\nDisallow: /private')
    assert result.outcome is sb.BrowserOutcome.FILES


@pytest.mark.parametrize('kind', ['page', 'file'])
@pytest.mark.parametrize('refusal', ['403', 'robots'])
def test_redirect_hops_are_guarded_on_loopback(monkeypatch, kind, refusal):
    cache = Path(os.environ.get('PLAYWRIGHT_BROWSERS_PATH') or str(Path(os.environ.get('LOCALAPPDATA', '')) / 'ms-playwright'))
    if not any(p.is_file() and p.name in {'chrome.exe', 'chrome', 'headless_shell', 'chrome-headless-shell'}
               for p in cache.glob('chromium*/**/*')):
        pytest.skip('Chromium is not installed')
    from playwright.sync_api import sync_playwright
    monkeypatch.setattr(settings, 'server_browser_enabled', True)
    requests = []
    class Pages(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            status, body, headers = 200, b'', {}
            if self.path == '/robots.txt':
                body = b'User-agent: *\nDisallow: /denied'
            elif (kind == 'page' and self.path == '/page') or self.path == '/Factsheet-November-2026.pdf':
                status, headers = 302, {'Location': '/denied'}
            elif self.path == '/denied':
                status, body = 403, b'Forbidden'
            else:
                body = b'<a href="/Factsheet-November-2026.pdf">file</a>'
            if refusal == '403' and self.path == '/robots.txt':
                body = b'User-agent: *\nAllow: /'
            self.send_response(status)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Content-Type', 'text/html')
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *args):
            pass
    with sync_playwright() as pw:
        if not Path(pw.chromium.executable_path).exists():
            pytest.skip('Chromium is not installed')
        server = ThreadingHTTPServer(('127.0.0.1', 0), Pages)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            spec = sb.ServerBrowserSpec(f'http://127.0.0.1:{server.server_port}/page', (), r'Factsheet.*{month_name}.*{yyyy}.*\.pdf', 1)
            result = sb.fetch_with_browser(spec, TARGET, launch=pw.chromium.launch)
            assert result.outcome is sb.BrowserOutcome.REFUSED
            assert requests.count('/denied') == (1 if refusal == '403' else 0)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


@pytest.mark.parametrize('outcome,day,expected', [('refused', 22, 'refused'), ('changed', 22, 'no_file_found'), ('not_out_yet', 10, None),
                                                  ('not_out_yet', 11, 'due_by_hand'), ('files', 22, 'could_not_read')])
def test_holdings_browser_alert_outcomes(db_session, monkeypatch, outcome, day, expected):
    from app.services.analytics import portfolio_disclosure_client as pc, portfolio_disclosure_manual as manual, house_alerts
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    clock(monkeypatch)
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {'House': DisclosureResolverEntry(
        DisclosureResolverKind.MANUAL, server_browser=sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1))})
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: sb.BrowserResult(sb.BrowserOutcome(outcome), [('x.xlsx', b'x')], ''))
    def unreadable(*a, **kw):
        raise ValueError('bad workbook')
    monkeypatch.setattr(manual, 'import_manual_files', unreadable)
    alerts = []
    monkeypatch.setattr(house_alerts, 'report_house', lambda kind, amc, reason, detail, **kw: alerts.append(reason))
    asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, day)))
    assert alerts == ([expected] if expected else [])


def test_factsheet_browser_uses_reader_and_commits_before_close(db_session, monkeypatch):
    from app.services.analytics import amfi_factsheet_client as fc, house_alerts, house_lock
    from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
    clock(monkeypatch)
    monkeypatch.setattr(fc, 'AMC_RESOLVERS', {'HDFC Mutual Fund': ResolverEntry(ResolverKind.MANUAL, 'HDFC', layout='hdfc',
        server_browser=sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 2))})
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: sb.BrowserResult(sb.BrowserOutcome.FILES, [('one.pdf', b'one'), ('two.pdf', b'two')], ''))
    monkeypatch.setattr(fc, 'extract_page_text', lambda data: ['saved ' + data.decode()])
    monkeypatch.setattr(fc, 'extract_page_words', lambda data: [[]])
    monkeypatch.setattr(fc, 'looks_like_current_factsheet', lambda pages, reader, today, **kw: (kw['required_month'] == TARGET, 'ok'))
    events = []
    monkeypatch.setattr(house_lock, 'lock_house', lambda db, name: events.append('lock'))
    def load(db, name, pages, reader, period):
        assert list(pages) == ['saved one', 'saved two'] and period == date(2026, 12, 1)
        assert events[-1] == 'lock'
        events.append('load')
        return 1, 0
    monkeypatch.setattr(fc, 'import_pages', load)
    monkeypatch.setattr(fc, 'read_valuation', lambda *a: [])
    monkeypatch.setattr(fc, 'read_debt_numbers', lambda *a: [])
    monkeypatch.setattr(fc, 'read_benchmarks', lambda *a: [])
    monkeypatch.setattr(fc, 'import_reported_valuation', lambda *a, **kw: None)
    monkeypatch.setattr(fc, 'import_benchmarks', lambda *a: None)
    monkeypatch.setattr(house_alerts, 'close_house', lambda *a: events.append('close'))
    real_commit = db_session.commit
    def commit():
        events.append('commit')
        real_commit()
    monkeypatch.setattr(db_session, 'commit', commit)
    result = asyncio.run(fc.refresh_fund_managers(db_session, date(2026, 12, 22)))
    assert result.amcs_processed == 1 and result.by_hand == 0
    assert events.index('load') < events.index('commit', events.index('load')) < events.index('close')


def test_switch_off_does_not_import_browser_or_record(db_session, monkeypatch):
    import builtins
    from app.services.analytics import portfolio_disclosure_client as pc, amfi_factsheet_client as fc
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
    monkeypatch.setattr(settings, 'server_browser_enabled', False)
    spec = sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1)
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {'House': DisclosureResolverEntry(DisclosureResolverKind.MANUAL, server_browser=spec)})
    monkeypatch.setattr(fc, 'AMC_RESOLVERS', {'House': ResolverEntry(ResolverKind.MANUAL, 'House', layout='hdfc', server_browser=spec)})
    real_import = builtins.__import__
    def guarded(name, *args, **kw):
        assert 'server_browser' not in name and 'playwright' not in name
        assert 'server_browser' not in (args[2] if len(args) > 2 and args[2] else ())
        return real_import(name, *args, **kw)
    monkeypatch.setattr(builtins, '__import__', guarded)
    holdings = asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, 22)))
    factsheets = asyncio.run(fc.refresh_fund_managers(db_session, date(2026, 12, 22)))
    assert (holdings.by_hand, holdings.schemes_written, factsheets.by_hand, factsheets.amcs_processed) == (0, 0, 1, 0)
    assert db_session.query(DegradedPart).count() == 0


def test_upload_saved_during_download_wins_after_house_lock(db_session, monkeypatch):
    from app.models.reference import DisclosureBatch
    from app.models.enums import DisclosureBatchStatus
    from app.services.analytics import portfolio_disclosure_client as pc, house_lock
    from tests.services.analytics.test_portfolio_disclosure_client import seed, workbook, static_entry
    scheme = seed(db_session)[0]
    monkeypatch.setattr(settings, 'server_browser_enabled', False)
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {scheme.amc_name: static_entry()})
    events = []
    async def files(*a):
        events.append('download')
        yield pc.LocatedFile(workbook(), 'https://example.test/portfolio-30-Nov-26.xlsx', TARGET)
    monkeypatch.setattr(pc, '_iter_located_files', files)
    monkeypatch.setattr(pc, 'save_raw_disclosure', lambda *a: True)
    def lock(db, amc):
        events.append('lock')
        if db.query(DisclosureBatch).filter_by(scheme_id=scheme.id).first() is None:
            db.add(DisclosureBatch(scheme_id=scheme.id, amc_name=amc, as_of_date=TARGET,
                status=DisclosureBatchStatus.WRITTEN, source_url='manual:i123:upload.xlsx'))
            db.flush()
    monkeypatch.setattr(house_lock, 'lock_house', lock)
    result = asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, 22)))
    assert events[:2] == ['download', 'lock']
    assert result.schemes_written == 0
    assert db_session.query(DisclosureBatch).one().source_url == 'manual:i123:upload.xlsx'


def test_holdings_cli_takes_house_lock(db_session, monkeypatch):
    from app.services.analytics import portfolio_disclosure_manual as manual, house_lock
    from tests.services.analytics.test_portfolio_disclosure_client import seed, workbook, static_entry
    scheme = seed(db_session)[0]
    monkeypatch.setattr(manual, 'AMC_DISCLOSURE_RESOLVERS', {scheme.amc_name: static_entry()})
    events = []
    monkeypatch.setattr(house_lock, 'lock_house', lambda db, name: events.append(name))
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    result = manual.import_manual_files(db_session, scheme.amc_name, [('portfolio.xlsx', workbook())], TARGET, date(2026, 12, 22))
    assert result['schemes_written'] == 1 and events == [scheme.amc_name]


def test_factsheet_cli_locks_before_write(db_session, monkeypatch, tmp_path):
    from app.services.analytics import house_lock
    from scripts.jobs import import_manual_fund_managers as cli
    path = tmp_path / 'saved.pdf'
    path.write_bytes(b'%PDF-saved')
    events = []
    monkeypatch.setattr(cli, 'extract_page_text', lambda data: ['As on November 30, 2026'])
    monkeypatch.setattr(cli, 'extract_page_words', lambda data: [[]])
    monkeypatch.setattr(cli, 'looks_like_current_factsheet', lambda *a, **kw: (True, 'ok'))
    monkeypatch.setattr(house_lock, 'lock_house', lambda db, name: events.append('lock'))
    def load(*a, **kw):
        events.append('write')
        return 1, 0
    monkeypatch.setattr(cli, 'import_pages', load)
    monkeypatch.setattr(cli, 'read_valuation', lambda *a: [])
    monkeypatch.setattr(cli, 'read_debt_numbers', lambda *a: [])
    monkeypatch.setattr(cli, 'read_benchmarks', lambda *a: [])
    cli.run(db_session, 'HDFC Mutual Fund', [path], date(2026, 12, 22))
    assert events == ['lock', 'write']


def test_automatic_factsheet_rechecks_saved_upload_after_lock(db_session, monkeypatch):
    from app.models.reference import Scheme, SchemeFundManager
    from app.services.analytics import amfi_factsheet_client as fc, house_lock
    from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
    monkeypatch.setattr(settings, 'server_browser_enabled', False)
    scheme = Scheme(name='Synthetic Fund', base_name='Synthetic Fund', amc_name='House', sebi_category='Equity')
    db_session.add(scheme)
    db_session.commit()
    monkeypatch.setattr(fc, 'AMC_RESOLVERS', {'House': ResolverEntry(ResolverKind.STATIC_LINK, 'House', layout='hdfc')})
    monkeypatch.setattr(fc, '_fetch_amfi_directory', AsyncMock(return_value={str(i): str(i) for i in range(40)}))
    events = []
    async def read(*a, **kw):
        events.append('download')
        return fc.FactsheetPages(['saved'], [[]]), 'ok'
    monkeypatch.setattr(fc, '_resolve_and_read', read)
    def lock(db, name):
        events.append('lock')
        db.add(SchemeFundManager(scheme_id=scheme.id, manager_name='Uploaded Manager',
            reference_period=date(2026, 12, 1), match_method='MANUAL'))
        db.flush()
    monkeypatch.setattr(house_lock, 'lock_house', lock)
    monkeypatch.setattr(fc, 'import_pages', lambda *a: pytest.fail('Saved upload must not be replaced'))
    result = asyncio.run(fc.refresh_fund_managers(db_session, date(2026, 12, 22)))
    assert events == ['download', 'lock'] and result.amcs_failed == 0
    assert db_session.query(SchemeFundManager).one().manager_name == 'Uploaded Manager'


def test_bandhan_missing_debt_is_visited_after_equity_upload(db_session, monkeypatch):
    from app.models.reference import DisclosureBatch, NavHistory
    from decimal import Decimal
    from app.models.enums import DisclosureBatchStatus
    from app.services.analytics import portfolio_disclosure_client as pc, portfolio_disclosure_manual as manual
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
    from tests.services.analytics.test_portfolio_disclosure_client import seed, workbook
    clock(monkeypatch)
    house = 'Bandhan Mutual Fund'
    equity = seed(db_session, amc=house, base='Bandhan Equity Fund')[0]
    debt = seed(db_session, amc=house, base='Bandhan Liquid Fund')[0]
    debt.sebi_category = 'Debt Scheme - Liquid Fund'
    db_session.add(NavHistory(scheme_id=debt.id, date=TARGET, nav=Decimal('10')))
    db_session.add(DisclosureBatch(scheme_id=equity.id, amc_name=house, as_of_date=TARGET,
        source_url='manual:i123:equity.xlsx', status=DisclosureBatchStatus.WRITTEN))
    db_session.commit()
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {house: AMC_DISCLOSURE_RESOLVERS[house]})
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: sb.BrowserResult(sb.BrowserOutcome.FILES,
        [('Portfolio-November-2026.xlsx', workbook([('Bandhan Liquid Fund', 100, 100)]))], ''))
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    result = asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, 22)))
    assert result.schemes_written == 1 and result.amcs_processed == 1
    assert db_session.query(DisclosureBatch).filter_by(scheme_id=debt.id).one().status is DisclosureBatchStatus.WRITTEN
    assert db_session.query(DisclosureBatch).filter_by(scheme_id=equity.id).one().source_url == 'manual:i123:equity.xlsx'


@pytest.mark.parametrize('outcome,day,expected', [('refused', 22, 'refused'), ('changed', 22, 'no_file_found'), ('not_out_yet', 10, None),
                                                  ('not_out_yet', 11, 'due_by_hand'), ('files', 22, 'could_not_read')])
def test_factsheet_browser_alert_outcomes(db_session, monkeypatch, outcome, day, expected):
    from app.services.analytics import amfi_factsheet_client as fc, house_alerts
    from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
    clock(monkeypatch)
    monkeypatch.setattr(fc, 'AMC_RESOLVERS', {'House': ResolverEntry(ResolverKind.MANUAL, 'House', layout='hdfc',
        server_browser=sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1))})
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: sb.BrowserResult(sb.BrowserOutcome(outcome), [('bad.pdf', b'broken')], ''))
    monkeypatch.setattr(fc, 'extract_page_text', lambda *a: (_ for _ in ()).throw(ValueError('broken')))
    reports, closes = [], []
    monkeypatch.setattr(house_alerts, 'report_house', lambda kind, amc, cause, detail, **kw: reports.append(cause))
    monkeypatch.setattr(house_alerts, 'close_house', lambda *a: closes.append(a))
    asyncio.run(fc.refresh_fund_managers(db_session, date(2026, 12, day)))
    assert reports == ([expected] if expected else []) and closes == []


def test_browser_success_is_counted_and_never_runs_with_house_lock(db_session, monkeypatch):
    from app.services.analytics import portfolio_disclosure_client as pc, portfolio_disclosure_manual as manual, house_lock
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    clock(monkeypatch)
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {'House': DisclosureResolverEntry(DisclosureResolverKind.MANUAL,
        server_browser=sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1))})
    events = []
    monkeypatch.setattr(house_lock, 'lock_house', lambda *a: events.append('lock'))
    def fetch(*a):
        assert events == []
        events.append('browser')
        return sb.BrowserResult(sb.BrowserOutcome.FILES, [('saved.xlsx', b'x')], '')
    monkeypatch.setattr(sb, 'fetch_with_browser', fetch)
    monkeypatch.setattr(manual, 'import_manual_files', lambda *a, **kw: {'schemes_written': 1})
    result = asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, 22)))
    assert result.amcs_processed == 1 and result.schemes_written == 1
    assert events[0] == 'browser' and events[1] == 'lock'


def test_visit_uses_india_day_when_job_day_is_still_utc_yesterday(db_session, monkeypatch):
    clock(monkeypatch, 1)
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: sb.BrowserResult(sb.BrowserOutcome.NOT_OUT_YET, [], ''))
    spec = sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1)
    asyncio.run(sb.visit_house(db_session, 'House', 'holdings', spec, TARGET, date(2026, 12, 21)))
    assert db_session.query(DegradedPart).one().last_detail == '2026-12-22'


@pytest.mark.parametrize('url', [ORIGIN + '/picture.png', 'https://tracker.invalid/script.js'])
def test_auxiliary_network_errors_are_left_to_the_page(monkeypatch, url):
    original = Browser.new_page
    def new_page(browser):
        page = original(browser)
        goto = page.goto
        def navigate(address, **kw):
            result = goto(address, **kw)
            if not address.endswith('robots.txt'):
                def failed(**kw):
                    raise OSError('asset unavailable')
                browser.handler(SimpleNamespace(request=SimpleNamespace(url=url, resource_type='image'),
                    fetch=failed, abort=lambda: None, fulfill=lambda **kw: None))
            return result
        page.goto = navigate
        return page
    monkeypatch.setattr(Browser, 'new_page', new_page)
    result, _ = run(monkeypatch)
    assert result.outcome is sb.BrowserOutcome.FILES


@pytest.mark.parametrize('hidden,expected', [('', 'refused'), (' hidden', 'files')])
def test_visible_signin_heading_requires_no_password(monkeypatch, hidden, expected):
    links = '<a href="/Factsheet-November-2026.pdf">file</a><a href="/Passive-Factsheet-November-2026.pdf">file</a>'
    result, _ = run(monkeypatch, html=f'<h1{hidden}>Sign in</h1>' + links)
    assert result.outcome.value == expected


def test_failed_holdings_commit_does_not_count_rolled_back_files(db_session, monkeypatch):
    from app.services.analytics import portfolio_disclosure_client as pc, portfolio_disclosure_manual as manual
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    clock(monkeypatch)
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {'House': DisclosureResolverEntry(DisclosureResolverKind.MANUAL,
        server_browser=sb.ServerBrowserSpec(ORIGIN, (), 'November.*2026', 1))})
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: sb.BrowserResult(sb.BrowserOutcome.FILES, [('saved.xlsx', b'x')], ''))
    monkeypatch.setattr(manual, 'import_manual_files', lambda *a, **kw: {'schemes_written': 1})
    real_commit = db_session.commit
    failed = []
    def commit():
        if not failed:
            failed.append(True)
            raise RuntimeError('commit failed')
        real_commit()
    monkeypatch.setattr(db_session, 'commit', commit)
    result = asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, 22)))
    assert result.amcs_failed == 1 and result.schemes_written == 0


@pytest.mark.parametrize('files_now,by_hand', [(1, 1), (4, 0)])
def test_job_still_reports_bandhan_when_only_its_debt_file_is_in(db_session, monkeypatch, files_now, by_hand):
    from app.models.enums import DisclosureBatchStatus
    from app.models.reference import DisclosureBatch
    from app.services.analytics import portfolio_disclosure_client as pc
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
    from tests.services.analytics.test_portfolio_disclosure_client import seed
    monkeypatch.setattr(settings, 'server_browser_enabled', False)
    house = 'Bandhan Mutual Fund'
    funds = [seed(db_session, amc=house, base=f'Bandhan Fund {n}')[0] for n in range(5)]
    for month, count in ((date(2026, 10, 31), 5), (TARGET, files_now)):
        for n, fund in enumerate(funds[:count]):
            db_session.add(DisclosureBatch(scheme_id=fund.id, amc_name=house, as_of_date=month,
                source_url=f'manual:{n}.xlsx', status=DisclosureBatchStatus.WRITTEN))
    db_session.commit()
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {house: AMC_DISCLOSURE_RESOLVERS[house]})
    assert asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, 22))).by_hand == by_hand


def test_debt_funds_an_upload_left_out_are_reported_while_the_browser_file_is_dropped(db_session, monkeypatch):
    from decimal import Decimal
    from app.models.enums import DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, NavHistory
    from app.services.analytics import house_alerts, portfolio_disclosure_client as pc
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
    from tests.services.analytics.test_portfolio_disclosure_client import seed
    clock(monkeypatch)
    house = 'Bandhan Mutual Fund'
    loaded, missing = (seed(db_session, amc=house, base=f'Bandhan {name} Fund')[0] for name in ('Liquid', 'Gilt'))
    for fund in (loaded, missing):
        fund.sebi_category = 'Debt Scheme - Liquid Fund'
        db_session.add(NavHistory(scheme_id=fund.id, date=TARGET, nav=Decimal('10')))
    db_session.add(DisclosureBatch(scheme_id=loaded.id, amc_name=house, as_of_date=TARGET,
        source_url='manual:i9/debt.xlsx', status=DisclosureBatchStatus.WRITTEN))
    db_session.commit()
    monkeypatch.setattr(pc, 'AMC_DISCLOSURE_RESOLVERS', {house: AMC_DISCLOSURE_RESOLVERS[house]})
    monkeypatch.setattr(sb, 'fetch_with_browser', lambda *a: sb.BrowserResult(sb.BrowserOutcome.FILES, [('x.xlsx', b'x')], ''))
    reports = []
    monkeypatch.setattr(house_alerts, 'report_house', lambda kind, amc, cause, detail, **kw: reports.append(cause))
    result = asyncio.run(pc.refresh_portfolio_disclosures(db_session, date(2026, 12, 22)))
    assert (reports, result.by_hand, result.amcs_processed) == (['due_by_hand'], 1, 0)


@pytest.mark.parametrize('by_hand,by_job,last,done', [(1, 0, 4, False), (2, 0, 4, True), (1, 1, 6, True), (1, 0, 0, True), (0, 0, 4, False)])
def test_a_few_funds_loaded_by_hand_do_not_end_an_automatic_houses_month(db_session, by_hand, by_job, last, done):
    from app.models.reference import Scheme, SchemeFundManager
    from app.services.analytics import amfi_factsheet_client as fc
    funds = [Scheme(name=f'Fund {n}', base_name=f'Fund {n}', amc_name='House', sebi_category='Equity') for n in range(6)]
    db_session.add_all(funds)
    db_session.flush()
    def add(rows, month, method):
        db_session.add_all([SchemeFundManager(scheme_id=f.id, manager_name='A', reference_period=month, match_method=method) for f in rows])
    add(funds[:last], date(2026, 11, 1), 'EXACT')
    add(funds[:by_hand], date(2026, 12, 1), 'MANUAL')
    add(funds[by_hand:by_hand + by_job], date(2026, 12, 1), 'EXACT')
    db_session.commit()
    assert fc.automatic_house_done(db_session, 'House', date(2026, 12, 1)) is done
