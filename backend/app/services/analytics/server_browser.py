"""Conservative, opt-in browser visits to the three approved public download pages."""
from __future__ import annotations

import re
import asyncio
import threading
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Callable, TypeAlias
from urllib.parse import unquote, urljoin, urlsplit
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.degraded import DegradedPart
from app.db.session import SessionLocal
from app.services.admin.degraded import BOOKKEEPING_FEATURE
from app.services.analytics.house_lock import lock_house

if TYPE_CHECKING:
    from playwright.sync_api import Browser, Locator, Route


@dataclass(frozen=True)
class Click:
    text: str


@dataclass(frozen=True)
class Choose:
    label: str
    value_template: str


@dataclass(frozen=True)
class Agree:
    exact_text: str


Step: TypeAlias = Click | Choose | Agree


@dataclass(frozen=True)
class ServerBrowserSpec:
    page_url: str
    steps: tuple[Step, ...]
    file_pattern: str
    expected_files: int


# Not used by any job: robots.txt disallows /downloads. For the day Mahindra Manulife agrees in writing.
MAHINDRA_HOLDINGS = ServerBrowserSpec("https://www.mahindramanulife.com/downloads", (
    Agree("I AM NOT A US PERSON/RESIDENT OF CANADA"), Click("Mandatory Disclosures"),
    Click("Portfolio Disclosure"), Click("Monthly Portfolio Disclosure"),
    Choose("Year", "{yyyy}"), Choose("Month", "{month_name}")),
    r"portfolio.*{month_name}.*{yyyy}.*\.xlsx?", 1)


class BrowserOutcome(StrEnum):
    FILES = "files"
    NOT_OUT_YET = "not_out_yet"
    REFUSED = "refused"
    CHANGED = "changed"


@dataclass(frozen=True)
class BrowserResult:
    outcome: BrowserOutcome
    files: list[tuple[str, bytes]]
    detail: str


MAX_FILE_BYTES = 60 * 1024 * 1024
VISIT_SECONDS = 120
_VISIT_LOCK = threading.Lock()
_REFUSED_STATUS = {401, 403, 406, 429}
_WALL = re.compile(r"captcha|verify (?:that )?you are human|just a moment|access denied|"
                   r"request blocked|could not be satisfied|human verification", re.I)
_LOGIN = re.compile(r"<input\b[^>]*type\s*=\s*['\"]?password|"
                    r"<title[^>]*>\s*(?:sign[ -]?in|log[ -]?in)", re.I)


def robots_allow(text: str, url: str) -> bool:
    """RFC 9309 for the group "*": the longest matching rule decides, and Allow wins a tie.

    Python's own reader takes the first match, so "Allow: /" above "Disallow: /downloads" let a forbidden page through.
    """
    parsed = urlsplit(url)
    target = unquote(parsed.path or "/") + ("?" + parsed.query if parsed.query else "")
    ours = in_names = False
    best = (0, True)
    for raw in text.splitlines():
        name, colon, value = raw.split("#", 1)[0].partition(":")
        name, value = name.strip().casefold(), value.strip()
        if not colon:
            continue
        if name == "user-agent":
            ours = (ours and in_names) or value == "*"
            in_names = True
        elif name in {"allow", "disallow"}:
            in_names = False
            if ours and value:
                rule = re.escape(unquote(value)).replace(r"\*", ".*")
                if rule.endswith(r"\$"):
                    rule = rule[:-2] + "$"
                if re.match(rule, target):
                    best = max(best, (len(value), name == "allow"))
    return best[1]


def _india_now() -> datetime:
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def may_visit(db: Session, amc_name: str, kind: str, target: date, today: date) -> bool:
    if not settings.server_browser_enabled or _india_now().hour >= 7:
        return False
    house = amc_name.strip().casefold()
    if house in {name.strip().casefold() for name in settings.server_browser_blocked_houses.split(",")}:
        return False
    refused_days: set[str] = set()
    for row in db.scalars(select(DegradedPart).where(DegradedPart.feature == BOOKKEEPING_FEATURE)):
        if not row.scope_key.startswith(house + "|"):
            continue
        days = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", row.last_detail))
        if row.kind == "visited" and today.isoformat() in days:
            return False
        if row.kind == "refused" and row.scope_key.endswith(f"|{target:%Y-%m}"):
            refused_days.update(days)
    return len(refused_days) < 3


def record_day(amc_name: str, kind: str, target: date, today: date, event: str) -> bool:
    house = amc_name.strip().casefold()
    scope = f"{house}|{kind}|{target:%Y-%m}"
    with SessionLocal() as db:
        lock_house(db, house)
        if event == "visited" and not may_visit(db, house, kind, target, today):
            return False
        row = db.scalar(select(DegradedPart).where(DegradedPart.feature == BOOKKEEPING_FEATURE,
            DegradedPart.kind == event, DegradedPart.scope_key == scope))
        now = datetime.now(timezone.utc)
        if row is None:
            row = DegradedPart(feature=BOOKKEEPING_FEATURE, kind=event, scope_key=scope,
                               first_seen=now, count=0, last_detail="")
            db.add(row)
        days = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", row.last_detail))
        days.add(today.isoformat())
        row.last_detail = ",".join(sorted(days)[-10:])
        row.last_seen = now
        row.count += 1
        db.commit()
    return True


async def visit_house(db: Session, amc_name: str, kind: str, spec: ServerBrowserSpec,
                      target: date, today: date) -> BrowserResult | None:
    # A UTC job can still be on yesterday during India's permitted visit hours.
    today = _india_now().date()
    if not may_visit(db, amc_name, kind, target, today):
        return None
    try:
        if not record_day(amc_name, kind, target, today, "visited"):
            return None
    except Exception:
        return BrowserResult(BrowserOutcome.CHANGED, [], "Could not save the visit record")
    try:
        result = await asyncio.to_thread(fetch_with_browser, spec, target)
        if result.outcome is BrowserOutcome.REFUSED:
            record_day(amc_name, kind, target, today, "refused")
        return result
    except Exception:
        return BrowserResult(BrowserOutcome.CHANGED, [], "Could not finish the visit")


class _Stop(Exception):
    def __init__(self, outcome: BrowserOutcome, detail: str):
        self.outcome, self.detail = outcome, detail


def _values(target: date) -> dict[str, str]:
    return {"month_name": target.strftime("%B"), "yyyy": f"{target.year:04d}", "dd": f"{target.day:02d}",
            "mm": f"{target.month:02d}"}


def fetch_with_browser(spec: ServerBrowserSpec, target: date, *,
                       launch: Callable[..., Browser] | None = None) -> BrowserResult:
    if not settings.server_browser_enabled:
        return BrowserResult(BrowserOutcome.NOT_OUT_YET, [], "Server browser is off")
    # Daily jobs visit serially; also prevent overlapping threads in this process.
    with _VISIT_LOCK:
        if launch is None:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as playwright:
                return _fetch(spec, target, playwright.chromium.launch)
        return _fetch(spec, target, launch)


def _fetch(spec: ServerBrowserSpec, target: date, launch: Callable[..., Browser]) -> BrowserResult:
    deadline = time.monotonic() + VISIT_SECONDS
    browser = None
    stopped: _Stop | None = None
    rules: dict[str, str] = {}
    robots_url = urljoin(spec.page_url, "/robots.txt")
    values = _values(target)
    pattern = re.compile(spec.file_pattern.format(**values), re.I)

    def origin(url: str) -> str:
        parsed = urlsplit(url)
        return f"{parsed.scheme}://{parsed.netloc}"

    # The approved specs all use a www host with a single-label public suffix.
    site = (urlsplit(spec.page_url).hostname or "").removeprefix("www.")

    def same_site(url: str) -> bool:
        host = urlsplit(url).hostname or ""
        return host == site or host.endswith("." + site)

    def file_url(url: str) -> bool:
        return bool(re.search(r"\.(?:pdf|xlsx?|zip)(?:[?#]|$)", url, re.I))

    def status_check(status: int, *, required: bool, data: bool, robots: bool = False) -> None:
        if status in _REFUSED_STATUS and (required or data):
            raise _Stop(BrowserOutcome.REFUSED, f"Site refused: HTTP {status}")
        if required and status >= 400 and not (robots and status == 404):
            raise _Stop(BrowserOutcome.CHANGED, f"Site returned HTTP {status}")

    def parse_robots(url: str, response) -> None:
        if same_site(url) and urlsplit(url).hostname == urlsplit(spec.page_url).hostname:
            status_check(response.status, required=True, data=False, robots=True)
        elif response.status >= 500:
            raise _Stop(BrowserOutcome.CHANGED, f"Site returned HTTP {response.status}")
        # A separate file host without a robots.txt often answers 403 (S3 does): RFC 9309 reads any 4xx as
        # "no rules". The file request itself still stops at 401, 403, 406 and 429.
        text = response.text() if response.status == 200 else ""
        if _WALL.search(text) or _LOGIN.search(text):
            raise _Stop(BrowserOutcome.REFUSED, "Human check or sign-in page")
        rules[origin(url)] = text

    def allowed(fetch: Callable, url: str) -> None:
        root = origin(url)
        if root not in rules:
            robots_address = root + "/robots.txt"
            response = fetch(url=robots_address, max_redirects=0, timeout=remaining())
            # A robots redirect cannot silently take us past a site's policy.
            for _ in range(20):
                if response.status not in {301, 302, 303, 307, 308}:
                    break
                robots_address = urljoin(robots_address, response.headers.get("location", ""))
                response = fetch(url=robots_address, max_redirects=0, timeout=remaining())
            else:
                raise _Stop(BrowserOutcome.CHANGED, "Too many redirects")
            parse_robots(root + "/robots.txt", response)
        if not robots_allow(rules[root], url):
            raise _Stop(BrowserOutcome.REFUSED, "robots.txt disallows the request")

    def remaining() -> int:
        if stopped:
            raise stopped
        milliseconds = int((deadline - time.monotonic()) * 1000)
        if milliseconds <= 0:
            raise _Stop(BrowserOutcome.CHANGED, "Visit exceeded 2 minutes")
        return milliseconds

    def guard(route: Route) -> None:
        nonlocal stopped, rules
        if stopped:
            route.abort()
            return
        required = False
        try:
            url = route.request.url
            main = (route.request.resource_type == "document"
                    and getattr(route.request, "frame", None) == getattr(page, "main_frame", None))
            is_robots = url == robots_url
            required = main or is_robots or file_url(url)
            # Playwright routes only the first hop: fetch redirects ourselves and
            # check robots BEFORE sending each page/file hop, including CDN hosts.
            for hop in range(21):
                if required and not is_robots:
                    allowed(route.fetch, url)
                response = route.fetch(**({"url": url} if hop else {}), max_redirects=0, timeout=remaining())
                status_check(response.status, required=required,
                             data=same_site(url) and route.request.resource_type in {"fetch", "xhr"}, robots=is_robots)
                if response.status not in {301, 302, 303, 307, 308}:
                    break
                url = urljoin(url, response.headers.get("location", ""))
            else:
                raise _Stop(BrowserOutcome.CHANGED, "Too many redirects")
            if is_robots:
                parse_robots(robots_url, response)
                if not robots_allow(rules[origin(robots_url)], spec.page_url):
                    raise _Stop(BrowserOutcome.REFUSED, "robots.txt disallows the page")
            elif "attachment" in response.headers.get("content-disposition", "") or file_url(url):
                length = response.headers.get("content-length", "0")
                if int(length) > MAX_FILE_BYTES or len(response.body()) > MAX_FILE_BYTES:
                    raise _Stop(BrowserOutcome.CHANGED, "File exceeds 60 MB")
            remaining()
            route.fulfill(response=response)
        except _Stop as exc:
            stopped = exc
            route.abort()
        except Exception:
            # Never copy a URL, body, site key or browser exception into a result or log.
            if required:
                stopped = _Stop(BrowserOutcome.CHANGED, "Could not read the page")
            route.abort()

    def visible_check() -> None:
        remaining()
        text = page.locator("body").inner_text(timeout=remaining())
        passwords = page.locator("input[type=password]")
        headings = page.get_by_role("heading", name=re.compile(r"^(?:sign[ -]?in|log[ -]?in)$", re.I))
        if (_WALL.search(text) or any(passwords.nth(i).is_visible() for i in range(passwords.count()))
                or any(headings.nth(i).is_visible() for i in range(headings.count()))):
            raise _Stop(BrowserOutcome.REFUSED, "Human check or sign-in page")

    def click(locator: Locator) -> None:
        if not locator.count():
            raise _Stop(BrowserOutcome.CHANGED, "Page layout changed")
        locator.first.evaluate("e => (e.closest('button,a,[role=tab],li') || e).click()", timeout=remaining())
        remaining()

    def download(locator: Locator) -> tuple[str, bytes]:
        with page.expect_download(timeout=remaining()) as waiting:
            click(locator)
            while not waiting.is_done():  # a refused file never becomes a download: stop now, not at the deadline
                remaining()
                page.wait_for_timeout(100)
        remaining()
        got = waiting.value
        try:
            name = Path(got.suggested_filename).name
            if not pattern.search(name):
                raise _Stop(BrowserOutcome.CHANGED, "Downloaded file name does not match the target month")
            path = Path(got.path())
            remaining()
            if path.stat().st_size > MAX_FILE_BYTES:
                raise _Stop(BrowserOutcome.CHANGED, "File exceeds 60 MB")
            return name, path.read_bytes()
        finally:
            got.delete()

    def fetch_file(url: str, name: str) -> tuple[str, bytes]:
        """A listed file link. It may open in a new tab, where no download event reaches this page."""
        for _ in range(21):
            allowed(page.request.get, url)
            response = page.request.get(url=url, max_redirects=0, timeout=remaining())
            status_check(response.status, required=True, data=False)
            if response.status not in {301, 302, 303, 307, 308}:
                break
            url = urljoin(url, response.headers.get("location", ""))
        else:
            raise _Stop(BrowserOutcome.CHANGED, "Too many redirects")
        if int(response.headers.get("content-length", "0")) > MAX_FILE_BYTES or len(response.body()) > MAX_FILE_BYTES:
            raise _Stop(BrowserOutcome.CHANGED, "File exceeds 60 MB")
        return name, response.body()

    try:
        # Match PDF export launch options; leave Chromium's identity unchanged.
        browser = launch(timeout=VISIT_SECONDS * 1000)
        remaining()
        context = browser.new_context(accept_downloads=True, service_workers="block")
        context.set_default_timeout(remaining())
        context.route("**/*", guard)
        page = context.new_page()
        page.goto(robots_url, wait_until="domcontentloaded", timeout=remaining())
        remaining()
        page.goto(spec.page_url, wait_until="domcontentloaded", timeout=remaining())
        page.wait_for_timeout(min(6000, remaining()))
        visible_check()
        for step in spec.steps:
            context.set_default_timeout(remaining())
            if isinstance(step, Agree):
                declaration = page.get_by_role("button", name=step.exact_text, exact=True)
                if not declaration.count():
                    raise _Stop(BrowserOutcome.REFUSED, "Mahindra declaration wording changed")
                click(declaration)
            elif isinstance(step, Click):
                locator = (page.locator("button[aria-controls='disclosures-portfolio-disclosure-panel']")
                           if step.text == "Portfolio Disclosure" else page.get_by_text(step.text, exact=True))
                click(locator)
            else:
                label = step.value_template.format(**values)
                boxes = page.locator("select")
                for i in range(boxes.count()):
                    box = boxes.nth(i)
                    if label in [word.strip() for word in box.locator("option").all_text_contents()]:
                        box.select_option(label=label, force=True)
                        break
                else:
                    raise _Stop(BrowserOutcome.NOT_OUT_YET, "Target month is not listed yet")
            remaining()
            page.wait_for_timeout(min(2500, remaining()))
            visible_check()
        files = []
        if urlsplit(spec.page_url).path == "/downloads/portfolio-summary/monthly":
            row = page.locator(
                f"xpath=//*[contains(normalize-space(text()),'Portfolio as on {target:%d-%m-%Y}')]"
                "/ancestor::div[contains(@class,'border-b')][1]//*[name()='svg' or self::button or self::a]")
            if row.count():
                files.append(download(row.last))
        elif any(isinstance(step, Agree) for step in spec.steps):
            buttons = page.locator("button[aria-label^='Download']")
            wanted = [i for i in range(buttons.count())
                      if re.search(rf"portfolio.*{values['month_name']}.*{values['yyyy']}",
                                   buttons.nth(i).get_attribute("aria-label") or "", re.I)]
            if wanted:
                files.append(download(buttons.nth(wanted[0])))
        else:
            links = page.locator("a[href]")
            candidates = links.evaluate_all("els => els.map(a => ({url: a.href, name: a.textContent}))")
            seen = set()
            for candidate in candidates:
                name = unquote(urlsplit(candidate["url"]).path.rsplit("/", 1)[-1])
                if pattern.search(name) and candidate["url"] not in seen:
                    seen.add(candidate["url"])
                    files.append(fetch_file(candidate["url"], name))
                    if len(files) == spec.expected_files:
                        break
            if not candidates:
                raise _Stop(BrowserOutcome.CHANGED, "Page layout changed")
        remaining()
        if len(files) != spec.expected_files:
            return BrowserResult(BrowserOutcome.NOT_OUT_YET, [], "Target month is not listed yet")
        return BrowserResult(BrowserOutcome.FILES, files, "")
    except _Stop as exc:
        stopped = exc
        return BrowserResult(exc.outcome, [], exc.detail)
    except Exception:
        if stopped:
            return BrowserResult(stopped.outcome, [], stopped.detail)
        return BrowserResult(BrowserOutcome.CHANGED, [], "Could not read the page")
    finally:
        if browser is not None:
            browser.close()
