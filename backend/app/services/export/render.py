import asyncio
import base64
import json
import logging
import re
import time
import uuid
from datetime import datetime, timezone
from contextlib import suppress
from typing import TYPE_CHECKING, Awaitable, Callable, Literal, TypedDict, cast
from urllib.parse import quote, urlsplit

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.config import settings
from app.models.enums import Relationship
from app.models.user import HouseholdMember, User
from app.services.export import jobs
from app.services.export.browser_pool import ExportBusyError, _finish_task, acquire_browser
from app.services.export.pass_token import issue_export_pass
from app.services.export.pdf_pages import extract_page_texts, section_pages
from app.services.export.timing import ExportTimings
from app.services.admin import page_speed

if TYPE_CHECKING:
    from playwright.async_api import Page, Route

MAX_PDF_BYTES = 40 * 1024 * 1024
READY_WAIT_SECONDS = 90
SECOND_PASS_TIMEOUT_SECONDS = 10
_logger = logging.getLogger(__name__)
_clock: Callable[[], float] = time.monotonic
_timing_clock: Callable[[], float] = time.monotonic


class PrintMember(TypedDict):
    id: str
    name: str


class PrintMeta(TypedDict):
    holderName: str | None
    scopeName: str
    memberCount: int


class ExportOptions(BaseModel):
    scope: str
    section_ids: list[str] = Field(min_length=1, max_length=40)
    cover: bool = True
    data_dates: bool = True
    show_folios: Literal["full", "masked", "none"] = "full"

    @field_validator("section_ids")
    @classmethod
    def valid_sections(cls, ids: list[str]) -> list[str]:
        import re
        if any(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", section) is None for section in ids):
            raise ValueError("Invalid section ids.")
        return list(dict.fromkeys(ids))


def build_print_meta(db: Session, user: User, scope: str) -> tuple[list[PrintMember], PrintMeta]:
    rows = db.query(HouseholdMember).filter(HouseholdMember.user_id == user.id).order_by(HouseholdMember.created_at, HouseholdMember.id).all()
    holder = next((row.name for row in rows if row.relationship == Relationship.SELF), None)
    selected = rows if scope == "family" else [row for row in rows if str(row.id) == scope]
    if scope != "family" and not selected:
        raise ValueError("Not allowed.")
    # A name must not be able to forge the invisible [[sec:...]] markers the page-number pass searches for.
    def clean(name: str) -> str:
        return name.replace("[[", "[").replace("]]", "]")

    holder = clean(holder) if holder else holder
    members: list[PrintMember] = [{"id": str(row.id), "name": clean(row.name)} for row in selected]
    # scopeName is never empty (the print page rejects an empty one): a family report with no known holder says "Your family",
    # the cover's own rule for a missing name; with a holder the front end writes "<holder> and family" from holderName.
    meta: PrintMeta = {"holderName": holder, "scopeName": (holder or "Your family") if scope == "family" else clean(selected[0].name),
                       "memberCount": len(selected)}
    return members, meta


def origin(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
        raise ValueError("Invalid export origin.")
    port = parts.port
    host = parts.hostname.lower()
    if ":" in host:
        host = "[" + host + "]"
    suffix = "" if port is None or (parts.scheme, port) in (("http", 80), ("https", 443)) else ":" + str(port)
    return parts.scheme + "://" + host + suffix


def print_url(frontend_base_url: str, path: str, token: str, encoded_options: str, job_id: str) -> str:
    """Address the print browser opens. The report page reads everything from `opts`; the document page
    (`/print/document`) reads the job id from its own `job` parameter and ignores `opts`, so without `job`
    it flags a print error at once (found in the 17 Dec 2026 review of failing staging exports)."""
    url = frontend_base_url.rstrip("/") + path + "#pass=" + quote(token, safe="") + "&opts=" + encoded_options
    if path == "/print/document":
        url += "&job=" + quote(job_id, safe="")
    return url


_ID_PARTS = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|[0-9a-f]{32}")
_DIAG_LIMIT = 20


def diag_path(url: str) -> str:
    """Request path for the failure log: no host, query or fragment, ids replaced, so it holds nothing private."""
    return _ID_PARTS.sub("{id}", urlsplit(url).path)[:120]


def note(diag: list[str] | None, text: str) -> None:
    if diag is not None and len(diag) < _DIAG_LIMIT:
        diag.append(text)


def network_guard(frontend: str, api: str, proof: str, diag: list[str] | None = None) -> tuple[Callable[["Route"], Awaitable[None]], list[int]]:
    blocked = [0]

    async def handler(route: "Route") -> None:
        request = route.request
        headers = {name.lower(): value for name, value in request.headers.items() if name.lower() != "x-export-proof"}
        parts = urlsplit(request.url)
        if parts.scheme in ("data", "blob"):
            await route.continue_(headers=headers)
            return
        try:
            target = origin(request.url)
        except ValueError:
            target = ""
        if target not in (frontend, api):
            blocked[0] += 1
            note(diag, "blocked " + diag_path(request.url))
            await route.abort()
            return
        # A permitted API fetch must not turn into a top-level navigation.
        if hasattr(request, "is_navigation_request") and request.is_navigation_request():
            if request.frame.parent_frame is None and target != frontend:
                blocked[0] += 1
                await route.abort()
                return
        if target == api:
            headers["x-export-proof"] = proof
        # Route.continue_ can forward custom headers through HTTP redirects.
        # Fetch without following redirects so neither proof nor network policy escapes.
        try:
            response = await route.fetch(headers=headers, max_redirects=0)
            if 300 <= response.status < 400:
                blocked[0] += 1
                note(diag, "redirect-blocked " + diag_path(request.url))
                await route.abort()
                return
            if response.status >= 400:
                note(diag, "%d %s" % (response.status, diag_path(request.url)))
            await route.fulfill(response=response)
        except Exception:
            # Playwright request exceptions can include headers; never let them escape.
            blocked[0] += 1
            note(diag, "request-error " + diag_path(request.url))
            with suppress(Exception):
                await route.abort()

    return handler, blocked


class _PrintError(Exception):
    pass


class _Cancelled(Exception):
    pass


def _check(job_id: str, navigated: asyncio.Event) -> None:
    job = jobs.read_job(job_id)
    if job is None or job["cancel"] or job["status"] == "cancelled":
        raise _Cancelled()
    if job["status"] != "preparing":
        raise _PrintError()
    if navigated.is_set():
        raise _PrintError()


async def _second_pdf(page: "Page", first_pdf: bytes, section_ids: list[str],
                      job_id: str, navigated: asyncio.Event) -> bytes | None:
    # pypdf is CPU-heavy and synchronous: parse off the event loop so one long report cannot freeze the whole worker.
    texts = await asyncio.to_thread(extract_page_texts, first_pdf)
    pages = section_pages(texts)
    if not (set(section_ids) | {"notes"}).issubset(pages):
        return None
    if not await page.evaluate("typeof window.__unifolioSetPrintPages === 'function'"):
        return None
    _check(job_id, navigated)
    await page.evaluate("pages => window.__unifolioSetPrintPages(pages)", pages)
    _check(job_id, navigated)
    second_pdf = await page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
    if len(await asyncio.to_thread(extract_page_texts, second_pdf)) != len(texts):
        return None
    return second_pdf


async def _print_pdf(job_id: str, user_id: uuid.UUID, *, path: str, fragment: dict,
                     options: ExportOptions | None = None, timings: ExportTimings | None = None,
                     stats: list[int] | None = None) -> bytes:
    options = options or ExportOptions(scope='family', section_ids=['document'], cover=False)
    timings = timings or ExportTimings()
    page = context = None
    blocked = [0]
    diag: list[str] = []
    slot_started = _timing_clock()
    async with acquire_browser(user_id) as browser:
        timings.slot_wait_ms = int((_timing_clock() - slot_started) * 1000)
        try:
            frontend = origin(settings.frontend_base_url)
            api = origin(settings.export_api_origin)
            if frontend == api:
                raise _PrintError()
            issued = issue_export_pass(user_id, "family" if path == "/print/document" else options.scope, job_id, datetime.now(timezone.utc))
            # Playwright Browser.new_page creates a fresh context with these options.
            page = cast("Page", await browser.new_page(
                viewport={"width": 680, "height": 1000}, color_scheme="light", reduced_motion="reduce",
                java_script_enabled=True, accept_downloads=False, locale="en-IN", service_workers="block",
            ))
            context = page.context
            handler, blocked = network_guard(frontend, api, issued.proof, diag)
            await context.route("**/*", handler)
            navigated = asyncio.Event()

            def on_navigation(frame) -> None:
                if frame.url == "about:blank":
                    return
                try:
                    if origin(frame.url) != frontend:
                        navigated.set()
                except ValueError:
                    navigated.set()

            page.on("console", lambda m: note(diag, "console " + _ID_PARTS.sub("{id}", m.text.split("?")[0])[:120]) if m.type == "error" else None)
            page.on("pageerror", lambda e: note(diag, "pageerror " + _ID_PARTS.sub("{id}", str(e).split("?")[0])[:120]))
            page.on("framenavigated", on_navigation)
            _check(job_id, navigated)
            encoded = base64.urlsafe_b64encode(json.dumps(fragment, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).rstrip(b"=").decode("ascii")
            url = print_url(settings.frontend_base_url, path, issued.token, encoded, job_id)
            jobs.update_job(job_id, stage="collecting")
            goto_started = _timing_clock()
            try:
                await page.goto(url, timeout=30000)
            finally:
                timings.goto_ms = int((_timing_clock() - goto_started) * 1000)
            _check(job_id, navigated)
            jobs.update_job(job_id, stage="building")
            build_started = _timing_clock()
            wait = asyncio.create_task(page.wait_for_function(
                "() => document.documentElement.dataset.printError === 'true' ? 'error' : (document.documentElement.dataset.printReady === 'true' ? 'ready' : false)",
                timeout=READY_WAIT_SECONDS * 1000,
            ))
            try:
                deadline = _clock() + READY_WAIT_SECONDS
                while not wait.done():
                    _check(job_id, navigated)
                    remaining = deadline - _clock()
                    if remaining <= 0:
                        raise TimeoutError()
                    await asyncio.wait({wait}, timeout=min(1, remaining))
                marker = await wait
                if await marker.json_value() != "ready":
                    raise _PrintError()
            except Exception:
                with suppress(Exception):
                    pending = await page.evaluate("() => document.documentElement.dataset.printPending")
                    if isinstance(pending, str):
                        ids = [section for section in pending.split(',')
                               if re.fullmatch(r'[a-z0-9_-]{1,40}', section)
                               and not re.search(r'\d{13,}', section)][:30]
                        if ids:
                            note(diag, 'pending ' + ','.join(ids))
                raise
            finally:
                if not wait.done():
                    wait.cancel()
                await asyncio.gather(wait, return_exceptions=True)
                timings.build_wait_ms = int((_timing_clock() - build_started) * 1000)
            _check(job_id, navigated)
            jobs.update_job(job_id, stage="finishing")
            await page.emulate_media(media="print")
            pdf1_started = _timing_clock()
            try:
                data = await page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
            finally:
                timings.pdf1_ms = int((_timing_clock() - pdf1_started) * 1000)
            _check(job_id, navigated)
            if options.cover and path == "/print/report":
                contents_started = _timing_clock()
                try:
                    candidate = await asyncio.wait_for(
                        _second_pdf(page, data, options.section_ids, job_id, navigated),
                        timeout=SECOND_PASS_TIMEOUT_SECONDS,
                    )
                except TimeoutError:
                    timings.contents_outcome = "timeout"
                    candidate = None
                except Exception:
                    # Contents are optional: never expose parser or browser diagnostics.
                    timings.contents_outcome = "error"
                    candidate = None
                else:
                    if candidate is None:
                        timings.contents_outcome = "mismatch"
                finally:
                    timings.contents_ms = int((_timing_clock() - contents_started) * 1000)
                _check(job_id, navigated)
                if candidate is not None:
                    data = candidate
                    two_pass = True
                    timings.contents_outcome = "done"
            return data
        finally:
            async def cleanup() -> None:
                try:
                    if page is not None:
                        await page.close()
                finally:
                    if context is not None:
                        await context.close()
            await _finish_task(asyncio.create_task(cleanup()))
            if diag:
                _logger.warning("export diag: %s", " | ".join(diag))
            if stats is not None:
                stats[0] = blocked[0]


async def run_export(job_id: str, user_id: uuid.UUID, options: ExportOptions,
                     members: list[PrintMember], meta: PrintMeta, fund_scores: dict | None = None) -> None:
    from playwright.async_api import TimeoutError as PlaywrightTimeoutError

    started = _clock()
    timings = ExportTimings()
    blocked = [0]
    size = 0
    two_pass = False
    scope_kind = "family" if options.scope == "family" else "member"
    try:
        fragment = {"scope": options.scope, "sectionIds": options.section_ids, "cover": options.cover,
                    "dataDates": options.data_dates, "showFolios": options.show_folios, "jobId": job_id,
                    "members": members, "meta": meta}
        if fund_scores is not None:
            fragment["fund_scores"] = fund_scores
        data = await _print_pdf(job_id, user_id, path='/print/report', fragment=fragment,
                                options=options, timings=timings, stats=blocked)
        two_pass = timings.contents_outcome == 'done'
        size = len(data)
        if size > MAX_PDF_BYTES:
            jobs.update_job(job_id, status="failed", error_code="too_large")
        else:
            store_started = _timing_clock()
            try:
                jobs.store_pdf(job_id, data)
            finally:
                timings.store_ms = int((_timing_clock() - store_started) * 1000)
            jobs.update_job(job_id, status="ready", pdf_bytes=size)
    except ExportBusyError:
        jobs.update_job(job_id, status="failed", error_code="busy")
    except (TimeoutError, PlaywrightTimeoutError):
        jobs.update_job(job_id, status="failed", error_code="timeout")
    except _Cancelled:
        jobs.request_cancel(job_id)
    except asyncio.CancelledError:
        jobs.request_cancel(job_id)
        raise
    except _PrintError:
        jobs.update_job(job_id, status="failed", error_code="print_error")
    except Exception:
        jobs.update_job(job_id, status="failed", error_code="internal")
    finally:
        job = jobs.read_job(job_id)
        status = job["status"] if job else "failed"
        duration_ms = int((_clock() - started) * 1000)
        if status == "ready" and settings.page_speed_enabled:
            part = "job:pdf_full" if len(options.section_ids) == 24 else "job:pdf_sections"
            await asyncio.to_thread(page_speed.record_job, part, duration_ms)
        # busy and too_large are caused by what the user asked for, not by a fault in the export.
        if status == "failed" and ((job or {}).get("error_code") or "failed") not in ("busy", "too_large"):
            from app.services.admin import degraded
            degraded.record_degraded("PDF export", (job or {}).get("error_code") or "failed", scope_kind,
                                     f"sections={len(options.section_ids)} blocked_requests={blocked[0]}")
        _logger.info("export finished: status=%s scope_kind=%s sections=%d duration_ms=%d pdf_bytes=%d blocked_requests=%d two_pass=%s",
                     status, scope_kind, len(options.section_ids), duration_ms, size, blocked[0], "yes" if two_pass else "no")
        _logger.info("export timing: %s pdf_bytes=%d", timings.log_fields(), size)
