import asyncio
import importlib
import os
import re
from contextlib import contextmanager
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace
from urllib.parse import urljoin

import pytest

from app.config import settings
from app.models.degraded import DegradedPart
from sqlalchemy.orm import sessionmaker


TARGET = date(2026, 11, 30)
FIXTURES = Path(__file__).parents[2] / "fixtures" / "server_browser"
EXPECTED_NAME = "Factsheet-November-2026.pdf"
ORIGIN = "https://saved.invalid"


def subject():
    return importlib.import_module("app.services.analytics.server_browser")


class Tags(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.nodes = []
        self.current = None
        self.select = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        if tag in {"a", "button", "option", "select", "input", "h1", "h2", "h3"}:
            self.current = {"tag": tag, "text": "", **dict(attrs)}
            if tag == "select":
                self.select = self.current
            if tag == "option":
                self.current["select"] = self.select
            self.nodes.append(self.current)

    def handle_endtag(self, tag):
        if tag == "select":
            self.select = None
        self.current = None

    def handle_data(self, data):
        if self.current is not None:
            self.current["text"] += data


class Locator:
    def __init__(self, page, nodes):
        self.page, self.nodes = page, nodes

    def count(self):
        return len(self.nodes)

    def inner_text(self, **kwargs):
        text = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", self.page.browser.html, flags=re.I | re.S)
        text = re.sub(r"<[^>]+(?:hidden|display:none)[^>]*>.*?</[^>]+>", "", text, flags=re.I | re.S)
        return re.sub(r"<[^>]*>", " ", text)

    def is_visible(self):
        return "hidden" not in self.nodes[0] and "display:none" not in self.nodes[0].get("style", "")

    @property
    def first(self):
        return self.nth(0)

    @property
    def last(self):
        return self.nth(-1)

    def nth(self, index):
        return Locator(self.page, self.nodes[index:index + 1] if index >= 0 else self.nodes[-1:])

    def all_text_contents(self):
        return [n["text"] for n in self.nodes]

    def get_attribute(self, name):
        return self.nodes[0].get(name)

    def evaluate_all(self, script):
        return [{"url": urljoin(ORIGIN, n["href"]), "name": n["text"]} for n in self.nodes]

    def locator(self, selector):
        return Locator(self.page, [n for n in self.page.nodes if n["tag"] == selector
                                   and n.get("select") is self.nodes[0]])

    def select_option(self, **kwargs):
        assert kwargs["label"] in self.locator("option").all_text_contents()

    def evaluate(self, script, **kwargs):
        self.click(**kwargs)

    def click(self, **kwargs):
        assert self.nodes
        self.page.clicks.append(self.nodes[0]["text"])
        href = self.nodes[0].get("href", "")
        if self.nodes[0].get("aria-label", "").startswith("Download") or self.nodes[0]["text"] == "Download":
            href = "/Portfolio-November-2026.xlsx"
        url = urljoin(ORIGIN, href)
        if re.search(r"\.(pdf|xlsx)$", url):
            response = self.page.browser.request(url)
            if response:
                self.page.browser.file_path.write_bytes(response.body())
                self.page.last_download = SimpleNamespace(suggested_filename=url.rsplit("/", 1)[-1],
                    path=lambda: self.page.browser.file_path, delete=lambda: None)


class Page:
    def __init__(self, browser):
        self.browser = browser
        self.nodes = []
        self.clicks = []
        self.last_download = None
        self.request = SimpleNamespace(get=browser.answer)

    def goto(self, url, **kwargs):
        result = self.browser.request(url)
        self.nodes = Tags(result.text()).nodes if result else []
        return result

    def locator(self, selector):
        if selector.startswith("xpath="):
            caption = re.search(r"Portfolio as on \d{2}-\d{2}-\d{4}", selector)[0]
            return Locator(self, [n for n in self.nodes if n["tag"] == "button"]
                           if caption in self.browser.html else [])
        tag = selector.split("[")[0]
        nodes = [n for n in self.nodes if n["tag"] == tag]
        if "aria-controls=" in selector:
            nodes = [n for n in nodes if n.get("aria-controls") == "disclosures-portfolio-disclosure-panel"]
        if "aria-label^=" in selector:
            nodes = [n for n in nodes if n.get("aria-label", "").startswith("Download")]
        if "type=password" in selector:
            nodes = [n for n in nodes if n.get("type") == "password"]
        return Locator(self, nodes)

    def get_by_role(self, role, *, name, exact=False):
        return Locator(self, [n for n in self.nodes if (n.get("role", 'heading' if n['tag'] in {'h1', 'h2', 'h3'} else n["tag"]) == role)
                              and (name.search(n['text']) if isinstance(name, re.Pattern) else n["text"] == name)])

    def get_by_text(self, text, *, exact=False):
        return Locator(self, [n for n in self.nodes if n["text"] == text])

    def wait_for_timeout(self, milliseconds):
        pass

    @contextmanager
    def expect_download(self, **kwargs):
        waiting = SimpleNamespace(value=None, is_done=lambda: True)
        yield waiting
        if self.last_download is None:
            raise TimeoutError("No download")
        waiting.value = self.last_download
        self.last_download = None


class Response:
    def __init__(self, body=b"", status=200, headers=None):
        self.status = status
        self.headers = headers or {"content-type": "text/html"}
        self.data = body

    def body(self):
        return self.data

    def text(self):
        return self.data.decode()


class Browser:
    """Only the browser transport is fake; routes, refusal guards and file checks are real."""
    file_path = None
    file_status = 200
    file_host_robots = 403

    def __init__(self, html, *, status=200, robots=b"User-agent: *\nAllow: /", data=b"%PDF-saved"):
        self.html, self.status, self.robots, self.data = html, status, robots, data
        self.requests = []
        self.closed = False
        self.launch_kwargs = {}
        self.handler = None
        self.page = Page(self)

    def launch(self, **kwargs):
        self.launch_kwargs = kwargs
        return self

    def new_context(self, **kwargs):
        assert kwargs.get("service_workers") == "block"
        return self

    def new_page(self):
        return self.page

    def set_default_timeout(self, milliseconds):
        pass

    def route(self, pattern, handler):
        self.handler = handler

    def answer(self, *, url, max_redirects, **kwargs):
        assert max_redirects == 0
        self.requests.append(url)
        if url.endswith("/robots.txt"):
            if "//files." in url:
                return Response(status=self.file_host_robots)
            return Response(self.robots, headers={"content-type": "text/plain"})
        if re.search(r"\.(pdf|xlsx)$", url):
            return Response(self.data, self.file_status, headers={"content-type": "application/pdf"})
        return Response(self.html.encode(), self.status)

    def request(self, url):
        result = []
        def fetch(**kwargs):
            return self.answer(**{"url": url, **kwargs})
        route = SimpleNamespace(request=SimpleNamespace(url=url, resource_type="document"), fetch=fetch,
                                fulfill=lambda **kw: result.append(kw.get("response")), abort=lambda: None)
        self.handler(route)
        return result[0] if result else None

    def close(self):
        self.closed = True


@pytest.fixture(autouse=True)
def download_path(tmp_path, monkeypatch, db_session):
    monkeypatch.setattr(Browser, "file_path", tmp_path / "download")
    monkeypatch.setattr(subject(), "SessionLocal", sessionmaker(bind=db_session.get_bind()), raising=False)


def run(monkeypatch, *, html=None, status=200, robots=b"User-agent: *\nAllow: /", data=b"%PDF-saved"):
    sb = subject()
    monkeypatch.setattr(settings, "server_browser_enabled", True)
    browser = Browser(html if html is not None else (FIXTURES / "hdfc.html").read_text(),
                      status=status, robots=robots, data=data)
    spec = sb.ServerBrowserSpec(ORIGIN + "/factsheets", (), r"Factsheet.*{month_name}.*{yyyy}.*\.pdf", 2)
    return sb.fetch_with_browser(spec, TARGET, launch=browser.launch), browser


def test_right_month_returns_the_file(monkeypatch):
    r, browser = run(monkeypatch)
    assert r.outcome is subject().BrowserOutcome.FILES
    assert [n for n, _ in r.files] == [EXPECTED_NAME, "Passive-Factsheet-November-2026.pdf"]
    assert browser.closed


def test_month_not_listed_yet(monkeypatch):
    r, _ = run(monkeypatch, html="<a href='/Factsheet-October-2026.pdf'>October 2026</a>")
    assert r.outcome is subject().BrowserOutcome.NOT_OUT_YET


def test_older_month_is_never_downloaded(monkeypatch):
    r, browser = run(monkeypatch, html="<a href='/Factsheet-October-2026.pdf'>October 2026</a>")
    assert r.files == []
    assert not any(url.endswith(".pdf") for url in browser.requests)


@pytest.mark.parametrize("status", [401, 403, 406, 429])
def test_refusal_stops_at_once(monkeypatch, status):
    r, browser = run(monkeypatch, status=status)
    count = len(browser.requests)
    browser.request(ORIGIN + "/after-refusal")
    assert r.outcome is subject().BrowserOutcome.REFUSED
    assert len(browser.requests) == count
    assert browser.closed


@pytest.mark.parametrize("html", ["<p>Verify you are human</p>", '<title>Sign in</title><input type="password">'])
def test_human_check_or_login_stops(monkeypatch, html):
    r, browser = run(monkeypatch, html=html)
    assert r.outcome is subject().BrowserOutcome.REFUSED
    assert len(browser.requests) == 2


def test_robots_disallow_stops_before_the_page(monkeypatch):
    r, browser = run(monkeypatch, robots=b"User-agent: *\nDisallow: /")
    assert r.outcome is subject().BrowserOutcome.REFUSED
    assert browser.requests == [ORIGIN + "/robots.txt"]


def test_robots_also_protects_the_download_path(monkeypatch):
    r, browser = run(monkeypatch, html="<a href='/private/Factsheet-November-2026.pdf'>November 2026</a>",
                     robots=b"User-agent: *\nDisallow: /private")
    assert r.outcome is subject().BrowserOutcome.REFUSED
    assert not any("/private/" in url for url in browser.requests)


ROBOTS = "User-agent: other\nDisallow: /\n\nUser-agent: *\nAllow: /\nDisallow: /downloads\nDisallow: /a/*secret\nDisallow: /end$\n"


@pytest.mark.parametrize("path,allowed", [
    ("/", True), ("/factsheets", True), ("/downloads", False), ("/downloads/x", False), ("/a/b-secret-c", False),
    ("/end", False), ("/ending", True)])
def test_longest_robots_rule_decides(path, allowed):
    # The shape of Mahindra Manulife's file, 23 Dec 2026: the general Allow stands above the Disallow.
    assert subject().robots_allow(ROBOTS, ORIGIN + path) is allowed
    assert subject().robots_allow("User-agent: *\nDisallow:", ORIGIN + path) is True


def test_no_job_visits_the_page_mahindra_disallows():
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
    assert AMC_DISCLOSURE_RESOLVERS["Mahindra Manulife Mutual Fund"].server_browser is None


@pytest.mark.parametrize("robots,file,outcome", [(403, 200, "files"), (404, 200, "files"), (403, 403, "refused"), (500, 200, "changed")])
def test_separate_file_host(monkeypatch, robots, file, outcome):
    # HDFC: the links open files.hdfcfund.com in a new tab, and that host answers 403 for a robots.txt it lacks.
    monkeypatch.setattr(Browser, "file_status", file)
    monkeypatch.setattr(Browser, "file_host_robots", robots)
    r, browser = run(monkeypatch, html="<a target='_blank' href='https://files.example.test/Factsheet-November-2026.pdf'>x</a>"
        "<a target='_blank' href='https://files.example.test/Index-Factsheet-November-2026.pdf'>y</a>")
    assert r.outcome.value == outcome
    assert browser.requests.count("https://files.example.test/Factsheet-November-2026.pdf") == (0 if robots == 500 else 1)


def test_human_check_on_robots_stops_before_page(monkeypatch):
    r, browser = run(monkeypatch, robots=b"<title>Verify you are human</title>")
    assert r.outcome is subject().BrowserOutcome.REFUSED
    assert browser.requests == [ORIGIN + "/robots.txt"]


def test_changed_wording_of_the_mahindra_statement_stops(monkeypatch):
    sb = subject()
    monkeypatch.setattr(settings, "server_browser_enabled", True)
    browser = Browser((FIXTURES / "mahindra.html").read_text().replace("NOT A US PERSON", "A NON-US PERSON"))
    spec = sb.ServerBrowserSpec(ORIGIN + "/downloads", (sb.Agree("I AM NOT A US PERSON/RESIDENT OF CANADA"),),
                                r"portfolio.*{month_name}.*{yyyy}.*\.xlsx", 1)
    r = sb.fetch_with_browser(spec, TARGET, launch=browser.launch)
    assert r.outcome is sb.BrowserOutcome.REFUSED and "declaration" in r.detail
    assert browser.page.clicks == [] and browser.closed


def test_layout_changed(monkeypatch):
    r, _ = run(monkeypatch, html="<h1>A completely different page</h1>")
    assert r.outcome is subject().BrowserOutcome.CHANGED


def test_file_over_60_mb_and_visit_over_2_minutes_stop(monkeypatch):
    sb = subject()
    r, browser = run(monkeypatch, data=b"x" * (60 * 1024 * 1024 + 1))
    assert r.outcome is sb.BrowserOutcome.CHANGED and not r.files and browser.closed
    times = iter([0, 121])
    monkeypatch.setattr(sb.time, "monotonic", lambda: next(times, 121))
    r, browser = run(monkeypatch)
    assert r.outcome is sb.BrowserOutcome.CHANGED and not r.files and browser.closed


def test_switch_off_makes_no_visit(monkeypatch):
    sb = subject()
    monkeypatch.setattr(settings, "server_browser_enabled", False)
    launches = []
    spec = sb.ServerBrowserSpec(ORIGIN, (), "{month_name}.*{yyyy}", 1)
    r = sb.fetch_with_browser(spec, TARGET, launch=lambda **kw: launches.append(kw))
    assert launches == [] and r.files == []


def record(db, kind, days, *, scope="mahindra|holdings|2026-11"):
    now = datetime(2026, 12, 22, tzinfo=timezone.utc)
    db.add(DegradedPart(feature="Server browser", kind=kind, scope_key=scope,
                        first_seen=now, last_seen=now, last_detail=",".join(days)))
    db.commit()


def clock(monkeypatch, hour=6):
    sb = subject()
    monkeypatch.setattr(settings, "server_browser_enabled", True)
    monkeypatch.setattr(sb, "_india_now", lambda: datetime(2026, 12, 22, hour))
    return sb


def test_blocked_house_and_third_refused_day_are_not_visited(db_session, monkeypatch):
    sb = clock(monkeypatch)
    monkeypatch.setattr(settings, "server_browser_blocked_houses", " Other, MAHINDRA ")
    assert not sb.may_visit(db_session, " mahindra ", "holdings", TARGET, date(2026, 12, 22))
    monkeypatch.setattr(settings, "server_browser_blocked_houses", "")
    record(db_session, "refused", ["2026-12-19", "2026-12-20", "2026-12-21"])
    assert not sb.may_visit(db_session, "Mahindra", "holdings", TARGET, date(2026, 12, 22))
    assert sb.may_visit(db_session, "Mahindra", "holdings", date(2026, 12, 31), date(2026, 12, 22))


def test_refused_days_are_shared_between_jobs(db_session, monkeypatch):
    sb = clock(monkeypatch)
    record(db_session, "refused", ["2026-12-19", "2026-12-19"], scope="mahindra|factsheet|2026-11")
    record(db_session, "refused", ["2026-12-20"], scope="mahindra|holdings|2026-11")
    assert sb.may_visit(db_session, "Mahindra", "holdings", TARGET, date(2026, 12, 22))
    row = db_session.query(DegradedPart).filter_by(kind="refused", scope_key="mahindra|factsheet|2026-11").one()
    row.last_detail += ",2026-12-21"
    db_session.commit()
    assert not sb.may_visit(db_session, "Mahindra", "holdings", TARGET, date(2026, 12, 22))


def test_refusal_after_declaration_also_blocks_pending_requests(monkeypatch):
    sb = subject()
    monkeypatch.setattr(settings, "server_browser_enabled", True)
    browser = Browser((FIXTURES / "mahindra.html").read_text().replace("NOT A US PERSON", "A NON-US PERSON"))
    spec = sb.ServerBrowserSpec(ORIGIN + "/downloads", (sb.Agree("I AM NOT A US PERSON/RESIDENT OF CANADA"),),
                                r"portfolio.*{month_name}.*{yyyy}.*\.xlsx", 1)
    sb.fetch_with_browser(spec, TARGET, launch=browser.launch)
    before = len(browser.requests)
    browser.request(ORIGIN + "/pending-api")
    assert len(browser.requests) == before


def test_one_visit_a_day_and_none_after_07_00(db_session, monkeypatch):
    sb = clock(monkeypatch)
    assert sb.may_visit(db_session, "Mahindra", "holdings", TARGET, date(2026, 12, 22))
    record(db_session, "visited", ["2026-12-22"], scope="mahindra|factsheet|2026-11")
    assert not sb.may_visit(db_session, "Mahindra", "holdings", TARGET, date(2026, 12, 22))
    clock(monkeypatch, 7)
    assert not sb.may_visit(db_session, "Other", "holdings", TARGET, date(2026, 12, 22))


def test_bandhan_key_is_never_in_logs_or_result(monkeypatch, caplog):
    key = "SYNTHETIC-KEY-DO-NOT-EMIT"
    r, _ = run(monkeypatch, html=f"<script>const apiKey='{key}'</script><p>Access denied</p>")
    assert r.outcome is subject().BrowserOutcome.REFUSED
    assert key not in repr(r) + caplog.text


def test_browser_name_is_not_changed(monkeypatch):
    _, browser = run(monkeypatch)
    assert browser.launch_kwargs.get("user_agent") is None


@pytest.mark.parametrize("house,fixture", [
    ("Mahindra Manulife Mutual Fund", "mahindra.html"), ("Bandhan Mutual Fund", "bandhan.html")])
def test_approved_holdings_specs_follow_saved_steps(monkeypatch, house, fixture):
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
    sb = subject()
    monkeypatch.setattr(settings, "server_browser_enabled", True)
    browser = Browser((FIXTURES / fixture).read_text())
    spec = AMC_DISCLOSURE_RESOLVERS[house].server_browser or sb.MAHINDRA_HOLDINGS
    result = sb.fetch_with_browser(spec, TARGET, launch=browser.launch)
    assert result.outcome is sb.BrowserOutcome.FILES
    assert result.files == [("Portfolio-November-2026.xlsx", b"%PDF-saved")]
    if house.startswith("Mahindra"):
        assert browser.page.clicks == ["I AM NOT A US PERSON/RESIDENT OF CANADA", "Mandatory Disclosures",
                                      "Portfolio Disclosure", "Monthly Portfolio Disclosure", "Download"]
    assert browser.closed


def test_real_chromium_reads_only_saved_local_pages(monkeypatch):
    cache = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or (
        str(Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright") if os.name == "nt" else
        str(Path.home() / ".cache" / "ms-playwright")))
    if not any(p.is_file() and p.name in {"chrome.exe", "chrome", "headless_shell", "chrome-headless-shell"}
               for p in cache.glob("chromium*/**/*")):
        pytest.skip("Chromium is not installed")
    from playwright.sync_api import sync_playwright
    sb = subject()
    monkeypatch.setattr(settings, "server_browser_enabled", True)
    with sync_playwright() as playwright:
        if not Path(playwright.chromium.executable_path).exists():
            pytest.skip("Chromium is not installed")
        requests = []

        class SavedPages(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                body = ((FIXTURES / "hdfc.html").read_bytes() if self.path == "/factsheets" else
                        b"User-agent: *\nAllow: /" if self.path == "/robots.txt" else b"%PDF-saved")
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Content-Type", "text/html" if self.path == "/factsheets" else "text/plain")
                if self.path.endswith(".pdf"):
                    self.send_header("Content-Disposition", 'attachment; filename="' + self.path[1:] + '"')
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), SavedPages)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            spec = sb.ServerBrowserSpec(f"http://127.0.0.1:{server.server_port}/factsheets", (),
                                        r"Factsheet.*{month_name}.*{yyyy}.*\.pdf", 2)
            r = sb.fetch_with_browser(spec, TARGET, launch=playwright.chromium.launch)
            assert r.outcome is sb.BrowserOutcome.FILES
            assert [name for name, _ in r.files] == [EXPECTED_NAME, "Passive-Factsheet-November-2026.pdf"]
            assert requests[0] == "/robots.txt"
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


def test_files_go_through_import_manual_files(db_session, monkeypatch):
    from app.services.analytics import portfolio_disclosure_client as client
    from app.services.analytics import portfolio_disclosure_manual as manual
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    sb = clock(monkeypatch)
    spec = sb.ServerBrowserSpec(ORIGIN, (), "{month_name}.*{yyyy}", 1)
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {
        "Mahindra": DisclosureResolverEntry(DisclosureResolverKind.MANUAL, server_browser=spec)})
    monkeypatch.setattr(sb, "fetch_with_browser", lambda *a, **kw: sb.BrowserResult(
        sb.BrowserOutcome.FILES, [("Portfolio-November-2026.xlsx", b"saved workbook")], ""))
    imported = []
    monkeypatch.setattr(manual, "import_manual_files", lambda db, amc, files, **kw: imported.append((amc, files, kw)))
    asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 12, 22)))
    assert imported == [("Mahindra", [("Portfolio-November-2026.xlsx", b"saved workbook")],
                         {"as_of": TARGET, "today": date(2026, 12, 22)})]


def test_visit_records_are_not_failures_or_emails(db_session):
    from app.services.admin import degraded
    now = datetime.now(timezone.utc)
    db_session.add(DegradedPart(feature="Server browser", kind="visited", scope_key="example|holdings|2026-11",
                                first_seen=now, last_seen=now, last_detail="2026-12-22"))
    db_session.commit()
    assert degraded.due_for_email(db_session, now) == []
    assert degraded.open_groups(db_session, now) == []
