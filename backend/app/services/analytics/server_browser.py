"""Conservative, opt-in browser visits to the three approved public download pages."""
from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Callable, TypeAlias
from urllib.parse import unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.degraded import DegradedPart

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


def _india_now() -> datetime:
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def may_visit(db: Session, amc_name: str, kind: str, target: date, today: date) -> bool:
    if not settings.server_browser_enabled or _india_now().hour >= 7:
        return False
    house = amc_name.strip().casefold()
    if house in {name.strip().casefold() for name in settings.server_browser_blocked_houses.split(",")}:
        return False
    refused_days: set[str] = set()
    for row in db.scalars(select(DegradedPart).where(DegradedPart.feature == "Server browser")):
        if not row.scope_key.startswith(house + "|"):
            continue
        days = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", row.last_detail))
        if row.kind == "visited" and today.isoformat() in days:
            return False
        if row.kind == "refused" and row.scope_key.endswith(f"|{target:%Y-%m}"):
            refused_days.update(days)
    return len(refused_days) < 3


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
    rules: RobotFileParser | None = None
    robots_url = urljoin(spec.page_url, "/robots.txt")
    values = _values(target)
    pattern = re.compile(spec.file_pattern.format(**values), re.I)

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
        try:
            timeout = remaining()
            url = route.request.url
            if rules and url != robots_url and urlsplit(url).netloc == urlsplit(spec.page_url).netloc:
                if not rules.can_fetch("*", url):
                    raise _Stop(BrowserOutcome.REFUSED, "robots.txt disallows the request")
            if re.search(r"/(?:login|signin|sign-in)(?:[/?#]|$)", url, re.I):
                raise _Stop(BrowserOutcome.REFUSED, "Sign-in page")
            # Each redirect hop must pass this same refusal guard.
            response = route.fetch(max_redirects=0, timeout=timeout)
            if response.status in _REFUSED_STATUS:
                raise _Stop(BrowserOutcome.REFUSED, f"Site refused: HTTP {response.status}")
            if response.status >= 400 and not (url == robots_url and response.status == 404):
                raise _Stop(BrowserOutcome.CHANGED, f"Site returned HTTP {response.status}")
            content_type = response.headers.get("content-type", "").casefold()
            if url == robots_url and response.status == 200:
                if _WALL.search(response.text()) or _LOGIN.search(response.text()):
                    raise _Stop(BrowserOutcome.REFUSED, "Human check or sign-in page")
                rules = RobotFileParser()
                rules.parse(response.text().splitlines())
                if not rules.can_fetch("*", spec.page_url):
                    raise _Stop(BrowserOutcome.REFUSED, "robots.txt disallows the page")
            elif "html" in content_type:
                text = response.text()
                visible = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", text, flags=re.I | re.S)
                if _WALL.search(re.sub(r"<[^>]*>", " ", visible)) or _LOGIN.search(visible):
                    raise _Stop(BrowserOutcome.REFUSED, "Human check or sign-in page")
            elif "attachment" in response.headers.get("content-disposition", "") or re.search(r"\.(?:pdf|xlsx?|zip)(?:[?#]|$)", url, re.I):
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
            stopped = _Stop(BrowserOutcome.CHANGED, "Could not read the page")
            route.abort()

    def click(locator: Locator) -> None:
        if not locator.count():
            raise _Stop(BrowserOutcome.CHANGED, "Page layout changed")
        locator.first.evaluate("e => (e.closest('button,a,[role=tab],li') || e).click()", timeout=remaining())
        remaining()

    def download(locator: Locator) -> tuple[str, bytes]:
        with page.expect_download(timeout=remaining()) as waiting:
            click(locator)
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
        remaining()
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
            for i, candidate in enumerate(candidates):
                name = unquote(urlsplit(candidate["url"]).path.rsplit("/", 1)[-1])
                if pattern.search(name) and candidate["url"] not in seen:
                    seen.add(candidate["url"])
                    files.append(download(links.nth(i)))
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
