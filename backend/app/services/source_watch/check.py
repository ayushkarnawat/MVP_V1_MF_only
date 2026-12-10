import asyncio
import json
import logging
import os
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from fnmatch import fnmatchcase
from time import monotonic
from typing import TYPE_CHECKING, Protocol
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.source_checks import SourceCheck
from app.services.analytics.nse_indices_client import _USER_AGENT
from app.services.source_watch.registry import REGISTRY, SourceEntry, SourceKind, resolved_url

if TYPE_CHECKING:
    from app.services.source_watch.state import CheckOutcome

logger = logging.getLogger(__name__)
_clock = monotonic
_sleep = asyncio.sleep
_MAX_BYTES = 64 * 1024
_IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class ProbeResult:
    status: int | None
    host: str | None
    kind: SourceKind | None
    missing_keys: tuple[str, ...]
    error: str | None


class EmailSender(Protocol):
    def send_email(self, *, to: str, subject: str, body: str) -> None: ...


def _kind(content_type: str, body: bytes) -> SourceKind | None:
    media = content_type.partition(";")[0].strip().lower()
    prefix = body.lstrip()
    text = body.decode("utf-8-sig", errors="replace").lstrip()
    if prefix.startswith(b"%PDF"):
        return SourceKind.PDF
    if prefix.startswith(b"PK\x03\x04"):
        return SourceKind.EXCEL if "spreadsheet" in media or "excel" in media else SourceKind.ZIP
    if prefix.startswith(b"\xd0\xcf\x11\xe0"):
        return SourceKind.EXCEL
    if text.lower().startswith(("<!doctype", "<html")):
        return SourceKind.HTML
    if text.startswith(("{", "[")):
        return SourceKind.JSON
    if "json" in media:
        return SourceKind.JSON
    if media == "application/pdf":
        return SourceKind.PDF
    if "spreadsheet" in media or "excel" in media:
        return SourceKind.EXCEL
    if "zip" in media:
        return SourceKind.ZIP
    return {"text/html": SourceKind.HTML, "text/csv": SourceKind.CSV, "application/csv": SourceKind.CSV, "text/plain": SourceKind.TEXT}.get(media)


def _missing_keys(body: bytes, expected: tuple[str, ...]) -> tuple[str, ...]:
    if not expected:
        return ()
    text = body.decode("utf-8-sig", errors="replace").lstrip()
    decoder = json.JSONDecoder(parse_float=Decimal)
    try:
        payload = decoder.decode(text)
    except ValueError:
        # A bounded prefix of a large JSON array can still contain a full row.
        try:
            payload = [decoder.raw_decode(text[1:].lstrip())[0]] if text.startswith("[") else None
        except ValueError:
            payload = None

    def keys(value: object) -> set[str]:
        if isinstance(value, dict):
            found = set(value)
            if set(expected) <= found:
                return found
            for wrapper in ("data", "results", "records", "d"):
                nested = value.get(wrapper)
                if isinstance(nested, str) and wrapper == "d":
                    try:
                        nested = decoder.decode(nested)
                    except ValueError:
                        continue
                if isinstance(nested, (dict, list)):
                    found |= keys(nested)
            return found
        if isinstance(value, list) and value:
            return set.intersection(*(keys(row) for row in value))
        return set()

    present = keys(payload)
    return tuple(key for key in expected if key not in present)


async def probe(entry: SourceEntry, client: httpx.AsyncClient) -> ProbeResult:
    try:
        request: dict = {"follow_redirects": False}
        if entry.body is not None:
            request["content"] = entry.body.encode("utf-8")
            request["headers"] = {"Content-Type": "application/json"}
        async with client.stream(entry.method, resolved_url(entry), **request) as response:
            host = response.request.url.host
            if 300 <= response.status_code < 400 and response.headers.get("Location"):
                try:
                    host = urlsplit(urljoin(str(response.request.url), response.headers["Location"])).hostname or host
                except ValueError:
                    pass
            body = bytearray()
            async for chunk in response.aiter_bytes(chunk_size=_MAX_BYTES):
                body.extend(chunk[:_MAX_BYTES - len(body)])
                if len(body) == _MAX_BYTES:
                    break
            data = bytes(body)
            kind = _kind(response.headers.get("Content-Type", ""), data)
            missing = _missing_keys(data, entry.json_keys) if kind == SourceKind.JSON else entry.json_keys
            return ProbeResult(response.status_code, host, kind, missing, None)
    except httpx.HTTPError:
        return ProbeResult(None, None, None, (), "unreachable")


def diff(entry: SourceEntry, result: ProbeResult) -> str | None:
    if result.error:
        return "unreachable"
    if result.host and not fnmatchcase(result.host.lower(), entry.expected_host.lower()):
        return f"moved_to:{result.host}"
    if result.status != entry.expected_status:
        return f"status_{result.status}"
    if entry.kind is not None and result.kind != entry.kind:
        return f"kind_changed:{result.kind.value if result.kind else 'unknown'}"
    if result.missing_keys:
        return "keys_missing:" + ",".join(result.missing_keys)
    return None


async def run_source_check(db: Session, *, now: datetime, client: httpx.AsyncClient | None = None,
                           sender: EmailSender | None = None, entries: Iterable[SourceEntry] = REGISTRY) -> "CheckOutcome":
    from app.services.source_watch.mail import build_email
    from app.services.source_watch.state import CheckOutcome, apply_results

    if not settings.source_check_enabled:
        return CheckOutcome([], [], [], 0)
    entries = tuple(entries)
    if client is None:
        async with httpx.AsyncClient(timeout=30, follow_redirects=False, headers={"User-Agent": _USER_AGENT, "Accept": "application/json,text/html,*/*", "Accept-Language": "en-US,en;q=0.9"}) as owned:
            return await run_source_check(db, now=now, client=owned, sender=sender, entries=entries)
    last_finished: dict[str | None, float] = {}
    results = {}
    for entry in entries:
        if entry.cadence == "weekly" and now.astimezone(_IST).weekday() != 6:
            continue
        host = urlsplit(resolved_url(entry)).hostname
        if host in last_finished:
            wait = 1 - (_clock() - last_finished[host])
            if wait > 0:
                await _sleep(wait)
        results[entry.name] = await probe(entry, client)
        last_finished[host] = _clock()
    outcome = apply_results(db, results, now=now, entries=entries)
    db.commit()
    message = build_email(outcome, now=now)
    if message:
        try:
            address = os.environ.get("OPS_ALERT_EMAIL", "")
            if not address:
                raise RuntimeError("OPS_ALERT_EMAIL is not configured")
            if sender is None:
                from app.services.auth.email_provider import SesEmailProvider
                sender = SesEmailProvider()
            subject, body = message
            sender.send_email(to=address, subject=subject, body=body)
        except Exception as exc:
            logger.warning("SOURCE_CHECK_ALERT mail_failed error=%s", type(exc).__name__)
        else:
            names = [line.source_name for line in outcome.new_changes + outcome.resolved + outcome.reminders
                     + outcome.unblocked + outcome.registry_resolved]
            for row in db.scalars(select(SourceCheck).where(SourceCheck.source_name.in_(names))):
                row.last_emailed_at = now
            db.commit()
    return outcome
