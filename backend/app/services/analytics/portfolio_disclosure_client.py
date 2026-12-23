"""Batch-only Locate/Fetch/Parse/Normalize/Write orchestration.

The synchronous Session queries/flushes inside async functions are intentional for
the scheduled job; commits use commit_off_loop. Never call this from an API route.
Each AMC commits separately, so a later failure cannot undo an earlier success.
Discovery keeps lightweight references; the refresh iterator downloads, parses and
writes one file at a time. Lateness alerts are gated; file errors remain isolated.
"""
from __future__ import annotations

import html
import ast
import json
import logging
import os
import re
import time
import urllib.parse
import zipfile
import io
import uuid
import asyncio
import calendar
from contextvars import ContextVar
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import PureWindowsPath
from typing import Literal

import httpx

from app.services.source_watch.hooks import client_hooks
import openpyxl
import xlrd
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.db.session import commit_off_loop
from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.portfolio_disclosure_matching import (
    disclosure_families, live_scheme_ids, match_scheme_name,
)
from app.services.analytics.portfolio_disclosure_parsing import (
    check_unpacked_size, parse_workbook, sniff_workbook_format, read_index_sheet,
)
from app.services.analytics.portfolio_disclosure_resolvers import (
    AMC_DISCLOSURE_RESOLVERS, DisclosureFileShape, DisclosureResolverEntry, DisclosureResolverKind,
)
from app.services.analytics.portfolio_disclosure_writer import batch_failed, write_disclosure_batch
from app.services.analytics.debt_file_alerts import debt_house_alerts
from app.services.analytics.portfolio_disclosure_retention import archive_failed_file
from app.services.import_.file_storage import build_s3_client

logger = logging.getLogger(__name__)
_HTTP_TIMEOUT = 90.0
_DISCOVERY_ONLY = ContextVar('portfolio_disclosure_discovery_only', default=False)
_RUN_TODAY = ContextVar('portfolio_disclosure_run_today', default=None)
_UNDATED_LISTING = ContextVar('portfolio_disclosure_undated_listing', default=False)
_RAW_ARCHIVE_DISABLED = False
_ALERT_DAYS = (10, 20)
_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
_MAX_WORKBOOK_BYTES = 60 * 1024 * 1024
_ANCHOR_LINK_RE = re.compile(r'<a\b[^>]*\bhref=["\']([^"\']+\.(?:xlsx?|zip)(?:[?#][^"\']*)?)\s*["\'][^>]*>(.*?)</a>', re.I | re.S)
_BARE_LINK_RE = re.compile(r'["\']([^"\'<>\r\n]+\.(?:xlsx?|zip)(?:[?#][^"\'<>\r\n]*)?)\s*["\']', re.I)
_MONTH_PATTERN = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
_SEPARATOR = r"[\s_.–-]+"
_DAY_DATE_RE = re.compile(rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th)?{_SEPARATOR}({_MONTH_PATTERN}|\d{{2}}){_SEPARATOR}(20\d{{2}}|\d{{4}}(?!\d)|\d{{2}}(?!\d))", re.I)
_COMPACT_DATE_RE = re.compile(r"(?<!\d)(\d{2})(\d{2})(\d{4})(?!\d)")
_MONTH_YEAR_RE = re.compile(rf"(?<![A-Za-z])({_MONTH_PATTERN})[\s_.–-]*(20\d{{2}}|\d{{2}})(?!\d)", re.I)


@dataclass(frozen=True)
class LocatedFile:
    data: bytes | None  # None is a lightweight discovery reference, never parsed.
    source_url: str
    as_of_date: date
    scheme_hint: str | None = None
    alternatives: tuple[str, ...] = ()
    failure: str | None = None  # _plain_cause of a failed download (data is None)
    fill_gaps_only: bool = False
    listed_urls: frozenset[str] = frozenset()  # every address listed this run; set with fill_gaps_only


@dataclass(frozen=True)
class PortfolioDisclosureRefreshResult:
    success: bool
    amcs_processed: int = 0
    amcs_failed: int = 0
    amcs_not_onboarded: int = 0
    schemes_written: int = 0
    seconds: float = 0.0  # elapsed time only; never a financial value
    # Houses whose target-month file is not out yet but still within SEBI's 10 days.
    amcs_waiting: int = 0
    by_hand: int = 0


def save_raw_disclosure(amc_key: str, month: date, filename: str, content: bytes) -> bool:
    return _save_archive('portfolio-disclosures', amc_key, month, filename, content)


def save_scheme_document(
    amc_key: str, kind: Literal["factsheet"], month: date, filename: str, content: bytes,
) -> bool:
    return _save_archive('scheme-docs', amc_key, month, filename, content, kind=kind)


def _save_archive(
    prefix: str, amc_key: str, month: date, filename: str, content: bytes,
    *, kind: Literal["factsheet"] | None = None,
) -> bool:
    global _RAW_ARCHIVE_DISABLED
    if _RAW_ARCHIVE_DISABLED:
        return False
    try:
        bucket = os.environ.get('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET')
        if not bucket:
            _RAW_ARCHIVE_DISABLED = True
            return False
        slug = re.sub(r'[^a-z0-9]+', '-', amc_key.lower()).strip('-') or 'unknown'
        name = PureWindowsPath(filename).name
        if name in {'', '.', '..'}:
            name = 'disclosure.bin'
        if len(name) > 200:
            suffix = PureWindowsPath(name).suffix
            name = name[:200 - len(suffix)] + suffix if len(suffix) < 200 else name[:200]
        folder = f'{prefix}/{slug}' + (f'/{kind}' if kind else '')
        key = f'{folder}/{month:%Y-%m}/{name}'
        build_s3_client().put_object(Bucket=bucket, Key=key, Body=content)
        return True
    except Exception as exc:
        _RAW_ARCHIVE_DISABLED = True
        logger.warning('%s archive failed: %s', kind or 'raw disclosure', exc)
        return False


def _filename_as_of_date(url: str) -> date | None:
    filename = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1])
    month_first = re.search(rf'(?<![A-Za-z])({_MONTH_PATTERN})(?:\s*|[-_])(\d{{1,2}})(?:st|nd|rd|th)?(?:\s*,\s*|\s+|[-_])(\d{{4}})(?!\d)', filename, re.I)
    if month_first:
        month, day, year = month_first.groups()
        try:
            return date(int(year), _MONTHS[month[:3].lower()], int(day))
        except ValueError:
            return None
    match = _DAY_DATE_RE.search(filename) or _COMPACT_DATE_RE.search(filename)
    if match:
        day, month, year = match.groups()
        month_number = int(month) if month.isdigit() else _MONTHS[month[:3].lower()]
        year_number = int(year) + (2000 if len(year) == 2 else 0)
        try:
            return date(year_number, month_number, int(day))
        except ValueError:
            return None
    match = _MONTH_YEAR_RE.search(filename)
    if match:
        month, year = match.groups()
        year_number = int(year) + (2000 if len(year) == 2 else 0)
        try:
            next_month = date(year_number, _MONTHS[month[:3].lower()], 28) + timedelta(days=4)
            return next_month - timedelta(days=next_month.day)
        except ValueError:
            return None
    return None


def _extract_links(html_text: str) -> list[tuple[str, str]]:
    # Decode only JSON URL/quote escapes, preserving percent-encoded paths and text.
    text = re.sub(r"\\+u0026", "&", html_text, flags=re.I)
    text = re.sub(r"\\+([/\"'])", r"\1", text)
    text = html.unescape(text)
    found = {}
    for href, label in _ANCHOR_LINK_RE.findall(text):
        found[href.strip()] = " ".join(re.sub(r"<[^>]+>", " ", label).split())
    for href in _BARE_LINK_RE.findall(text):
        found.setdefault(href.strip(), "")
    return list(found.items())


def _clean_label(label: str) -> str:
    label = html.unescape(" ".join(label.split())).strip()
    # Canara prefix discovery has no anchor text or Index sheet. Its captured
    # filename explicitly names the scheme between the leading code and date.
    decoded = urllib.parse.unquote(label)
    canara = re.fullmatch(
        r"[A-Za-z]{1,4}[-_\s–]+(Canara-Robeco-.*?-Fund)[-_\s–]+.*\.xlsx?",
        decoded, re.I,
    )
    if canara:
        return canara.group(1).replace("-", " ")
    # The captured per-scheme anchor text includes a document descriptor.
    return re.sub(r"\s*[-–:]\s*Monthly Portfolio(?:\s.*)?$", "", label, flags=re.I).strip()


_WORKBOOK_URL = re.compile(r"\.(?:xlsx?|zip)(?:$|[?#])", re.I)
_WORKBOOK_MAGICS = (b"PK\x03\x04", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")


def _usable_hint(value: str | None) -> str | None:
    hint = _clean_label(value or '').strip()
    if (not re.search(r'[A-Za-z]', hint)
            or re.fullmatch(r'(?:download|view)(?:\s+(?:file|portfolio|document))?', hint, re.I)
            or re.fullmatch(rf'{_MONTH_PATTERN}(?:\s+\d{{2,4}})?', hint, re.I)
            or re.fullmatch(rf'{_MONTH_PATTERN}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:\s*,\s*|\s+)\d{{4}}', hint, re.I)
            or re.fullmatch(rf'\d{{1,2}}(?:st|nd|rd|th)?[\s.-]+{_MONTH_PATTERN}[\s,.-]+\d{{2,4}}', hint, re.I)):
        return None
    return hint


def _match_sheet(sheet, file, member, index_map, families, amc_name, *, file_shape=None):
    """Shared match-key policy: trusted names first; raw codes and prefixes EXACT only."""
    title_keys = {key for key in (sheet.scheme_title, *sheet.title_candidates) if key}

    def candidate_match(key, exact_only=False):
        match = match_scheme_name(key, families, full_title=key in title_keys)
        if match and (exact_only or re.search(r'\binterval\b.*\bseries\b', key, re.I)) and match[1] != 'EXACT':
            return None
        return match

    entry = AMC_DISCLOSURE_RESOLVERS.get(amc_name)
    shape = file_shape if file_shape is not None else (entry.file_shape if entry else None)
    keys = [index_map.get(sheet.sheet_name), sheet.scheme_title, *sheet.title_candidates]
    if member != file.source_url:
        stem = urllib.parse.unquote(member.replace('\\', '/').rsplit('/', 1)[-1]).rsplit('.', 1)[0]
        keys.append(_usable_hint(stem))
    elif shape is DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME:
        keys.extend((_usable_hint(file.scheme_hint), _filename_hint(file.source_url)))
    short_amc = re.sub(r'\s+Mutual Fund$', '', amc_name, flags=re.I)
    keys = list(dict.fromkeys(key for key in keys if key and not re.fullmatch(
        re.escape(short_amc) + r'(?:\s+Mutual)?\s+Fund', key, re.I)))
    # A house short form ("BBP ...") is the full house name; try the expanded name right after it.
    for short, full in (entry.name_abbreviations if entry else ()):
        keys = list(dict.fromkeys(k for key in keys for k in (key, re.sub(r'^' + re.escape(short) + r'\b', full, key))))
    prefixes = entry.name_prefixes if entry and entry.name_prefixes else (short_amc,)
    for key in keys:
        match = candidate_match(key)
        if match is not None:
            return match
        for prefix in prefixes:
            if re.match(re.escape(prefix) + r'\b', key, re.I):
                continue
            candidate = re.sub(r'^TRUSTMF\b', prefix, key, flags=re.I) if key.upper().startswith('TRUSTMF') else f'{prefix} {key}'
            match = candidate_match(candidate, exact_only=True)
            if match is not None:
                return match
    return candidate_match(sheet.sheet_name, exact_only=True)


def _plan_matches(file, amc_name, families, members, *, file_shape=None):
    """Only matching metadata survives planning; reject every duplicate family before Write."""
    matches = {}
    assigned = {}
    for member, sheets, index_map in members:
        for sheet in sheets:
            if not sheet.holdings:
                continue
            key = (member, sheet.sheet_name)
            match = _match_sheet(sheet, file, member, index_map, families, amc_name, file_shape=file_shape)
            matches[key] = match
            if match:
                assigned.setdefault(match[0].base_name, []).append(key)
    duplicates = {family: keys for family, keys in assigned.items() if len(keys) > 1}
    for keys in duplicates.values():
        for key in keys:
            matches[key] = None
    if duplicates:
        _alert(amc_name, 'duplicate_match', ' | '.join(sorted(duplicates)))
    return matches


def _filename_hint(url):
    name = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit('/', 1)[-1])
    name = _DAY_DATE_RE.sub(' ', name)
    name = _COMPACT_DATE_RE.sub(' ', name)
    name = re.sub(rf'{_MONTH_PATTERN}\s+\d{{1,2}}(?:\s*,\s*|\s+)\d{{4}}', ' ', name, flags=re.I)
    name = _MONTH_YEAR_RE.sub(' ', name)
    name = re.sub(r'\.xlsx?$|\.zip$', '', name, flags=re.I).replace('_', ' ').replace('-', ' ')
    name = re.sub(r'\bmonthly portfolio(?: report|disclosure|statement)?(?: as on)?\b', ' ', name, flags=re.I)
    name = ' '.join(name.split()).strip()
    return name if re.search(r'\b(?:fund|ETF|FOF)\b', name, re.I) else None


def _looks_like_workbook(data: bytes) -> bool:
    return data.startswith(_WORKBOOK_MAGICS)


def _candidate_allowed(entry, url, label=""):
    text = urllib.parse.unquote(f"{url} {label}")
    return (
        (not entry.link_pattern or re.search(entry.link_pattern, text, re.I) is not None)
        and (not entry.exclude_pattern or re.search(entry.exclude_pattern, text, re.I) is None)
    )


async def _static_regex_candidates(client: httpx.AsyncClient, entry: DisclosureResolverEntry) -> list[tuple[str, str]]:
    resp = await client.get(entry.landing_url)
    resp.raise_for_status()
    return [(urllib.parse.urljoin(str(resp.url), href), label)
            for href, label in _extract_links(resp.text) if _candidate_allowed(entry, href, label)]


def _is_missing_object(exc: Exception) -> bool:
    """True when the server says "no such file", not "you may not have it".

    S3 buckets without public listing answer 403 AccessDenied for a key that does not
    exist (Kotak's month-end path before it is published, HDFC's invented paths), so a
    403 carrying that S3 body means "missing", like a 404. Any other 403 is a refusal.
    """
    if not isinstance(exc, httpx.HTTPStatusError):
        return False
    response = exc.response
    if response.status_code == 404:
        return True
    try:
        body = response.content[:2048]
    except httpx.ResponseNotRead:
        return False
    return response.status_code == 403 and b"<Code>AccessDenied</Code>" in body


# S3 sends the same AccessDenied body for a missing key and for a bucket-policy or IP block, so "not found"
# can never be proven; every alert that says so carries this note (a reader must not rule out a block).
_MISSING_OR_REFUSED_NOTE = "(file missing, or the host refused access: S3 answers both the same way)"


def _plain_cause(exc: Exception | None) -> str:
    """One short, stable word for an alert reader: why this AMC or file failed."""
    if exc is None:
        return "not_a_workbook"
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if _is_missing_object(exc):
            return "file_not_found"
        if status in {401, 403, 406, 429}:
            # The site refused this server (seen 7 Dec 2026 from the VM; the same requests
            # answer 200 from an Indian home connection): not a parser problem.
            return f"refused_http_{status}"
        if status >= 500:
            return f"site_error_http_{status}"
        return f"http_{status}"
    if isinstance(exc, httpx.TimeoutException):
        return "timeout"
    if isinstance(exc, httpx.HTTPError):
        return "network_error"
    return "parse_or_code_error"


_MAX_ERROR_BODY_BYTES = 4096  # enough for an S3 <Error> document; an error page is never read in full


async def _download_workbook(client: httpx.AsyncClient, url: str) -> bytes | None:
    async with client.stream("GET", url) as resp:
        if resp.status_code >= 400:
            # Read only the head of the error page: enough for _is_missing_object to tell an S3
            # "no such key" 403 from a real refusal, without trusting the server to send a small body.
            head = bytearray()
            async for chunk in resp.aiter_bytes():
                head.extend(chunk)
                if len(head) >= _MAX_ERROR_BODY_BYTES:
                    break
            capped = httpx.Response(resp.status_code, headers=resp.headers,
                                    content=bytes(head[:_MAX_ERROR_BODY_BYTES]), request=resp.request)
            capped.raise_for_status()
        resp.raise_for_status()
        body = bytearray()
        async for chunk in resp.aiter_bytes():
            body.extend(chunk)
            if len(body) > _MAX_WORKBOOK_BYTES:
                return None
    # HTTP 200 is not proof of a file (Mirae-style HTML under a .xlsx name): check the magic bytes.
    return bytes(body) if _looks_like_workbook(bytes(body[:8])) else None


async def _fetch_candidates(client: httpx.AsyncClient, candidates: list[tuple[str, str]], *, keep_all: bool) -> list[LocatedFile]:
    if candidates and all(_filename_as_of_date(url) is None for url, _ in candidates):
        _UNDATED_LISTING.set(True)
    dated = sorted(((url, label, as_of) for url, label in candidates
                    if (as_of := _filename_as_of_date(url)) is not None and _date_allowed(as_of)),
                   key=lambda item: item[2], reverse=True)
    if keep_all and dated:
        # Prefer the target month; otherwise the newest available non-future month.
        # Keep every date in that month so a stray later date cannot drop its peers.
        target = _locate_month_end()
        eligible = [item for item in dated if item[2] <= target]
        month = (target.year, target.month)
        if not any((item[2].year, item[2].month) == month for item in eligible) and eligible:
            month = (eligible[0][2].year, eligible[0][2].month)
        dated = [item for item in eligible if (item[2].year, item[2].month) == month]
    results = []
    seen = set()
    for url, label, as_of in dated:
        if url in seen:
            continue
        seen.add(url)
        if _DISCOVERY_ONLY.get():
            results.append(LocatedFile(None, url, as_of, _clean_label(label) or None if keep_all else None))
            continue
        try:
            data = await _download_workbook(client, url)
        except httpx.HTTPError:
            continue
        if data:
            results.append(LocatedFile(data, url, as_of, _clean_label(label) or None if keep_all else None))
            if not keep_all:
                break
    return results


def _slugify_scheme_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _latest_month_end(today: date | None = None) -> date:
    return (today or date.today()).replace(day=1) - timedelta(days=1)


def _locate_month_end() -> date:
    today = _RUN_TODAY.get()
    return _latest_month_end(today) if today is not None else _latest_month_end()


def _date_allowed(disclosed: date) -> bool:
    target = _locate_month_end()
    month = target.year * 12 + target.month - 1 - 18
    year, month_index = divmod(month, 12)
    earliest = date(year, month_index + 1, min(target.day, calendar.monthrange(year, month_index + 1)[1]))
    return earliest <= disclosed <= target


async def _locate_deterministic_template(client: httpx.AsyncClient, entry: DisclosureResolverEntry, scheme_names: list[str]) -> list[LocatedFile]:
    as_of = _locate_month_end()
    results = []
    seen = set()
    for name in scheme_names:
        url = entry.url_template.format(
            scheme_slug=_slugify_scheme_name(name), dd=f"{as_of.day:02d}", mm=f"{as_of.month:02d}",
            yyyy=as_of.year, month_name_lower=as_of.strftime("%B").lower(),
            month_name=as_of.strftime("%B"), yy=f"{as_of.year % 100:02d}",
            yy_plus_1=f"{(as_of.year + 1) % 100:02d}",
        )
        if url in seen:
            continue
        seen.add(url)
        if _DISCOVERY_ONLY.get():
            results.append(LocatedFile(None, url, as_of, name if '{scheme_slug}' in entry.url_template else None))
            continue
        try:
            data = await _download_workbook(client, url)
        except httpx.HTTPError:
            continue
        if data:
            hint = name if "{scheme_slug}" in entry.url_template else None
            results.append(LocatedFile(data, url, as_of, hint))
    return results


def _is_locate_implemented(entry: DisclosureResolverEntry) -> bool:
    if entry.kind is DisclosureResolverKind.MANUAL:
        return False
    if entry.custom_locator:
        return entry.custom_locator in _CUSTOM_LOCATORS
    if entry.kind is DisclosureResolverKind.JSON_API:
        # Unconfigured page-payload rows must remain counted as not onboarded.
        return bool(entry.endpoint_url and entry.response_json_path is not None and entry.documents is not None)
    return (entry.kind in {DisclosureResolverKind.STATIC_REGEX, DisclosureResolverKind.WAYBACK_LOCATE}
            or entry.file_shape is DisclosureFileShape.DETERMINISTIC_TEMPLATE)


async def _locate_and_fetch(client: httpx.AsyncClient, entry: DisclosureResolverEntry, scheme_rows: list[Scheme]) -> list[LocatedFile]:
    if entry.custom_locator:
        return await _CUSTOM_LOCATORS[entry.custom_locator](client, entry, scheme_rows)
    if entry.kind is DisclosureResolverKind.JSON_API and _is_locate_implemented(entry):
        return await _locate_json_api(client, entry, _locate_month_end())
    if entry.kind is DisclosureResolverKind.WAYBACK_LOCATE:
        return await _locate_wayback(client, entry)  # implemented in Task 7
    if entry.file_shape is DisclosureFileShape.DETERMINISTIC_TEMPLATE:
        return await _locate_deterministic_template(client, entry, [s.base_name or s.name for s in scheme_rows])
    if entry.kind is not DisclosureResolverKind.STATIC_REGEX:
        raise NotImplementedError(f"{entry.kind} Locate requires its own onboarding task")
    return await _fetch_candidates(client, await _static_regex_candidates(client, entry),
                                   keep_all=entry.file_shape is DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME)


def _request_values(value, as_of: date):
    """Fill only named placeholders; regex quantifier braces remain literal."""
    fy = as_of.year if as_of.month >= 4 else as_of.year - 1
    fields = {'yyyy': str(as_of.year), 'year': str(as_of.year), 'yy': f'{as_of.year % 100:02d}',
              'yy_plus_1': f'{(as_of.year + 1) % 100:02d}', 'mm': f'{as_of.month:02d}',
              'month': str(as_of.month), 'month_name': as_of.strftime('%B'),
              'financial_year': f'{fy}-{fy + 1}'}
    if isinstance(value, str):
        for key, replacement in fields.items():
            value = value.replace('{' + key + '}', replacement)
    elif isinstance(value, dict):
        return {key: _request_values(item, as_of) for key, item in value.items()}
    elif isinstance(value, (list, tuple)):
        return [_request_values(item, as_of) for item in value]
    return value


def _response_json(response):
    response.raise_for_status()
    if response.status_code == 204 or not response.content:
        return {}  # "no documents" (Franklin answers 204 for funds with none), not an error
    if not response.headers.get('Content-Type', '').lower().startswith('application/json'):
        raise ValueError('BLOCKED: expected JSON response, received non-JSON content type')
    return response.json()


async def _json_request(client, entry, as_of, *, headers=None, body=None, params=None):
    # Say what a browser's fetch() says. Trust answered 406 Not Acceptable to the VM on
    # 7 Dec 2026; from a home connection it answers 200 with or without this header, so the
    # 406 is most likely a firewall rule for the server's network, but a JSON Accept removes
    # the one header-side reason a server could have for a 406.
    kwargs = {'params': _request_values(entry.request_params if params is None else params, as_of),
              'headers': {**_HEADERS, 'Accept': 'application/json, text/plain, */*', **(headers or {})}}
    if entry.http_method.upper() == 'POST':
        kwargs['json'] = _request_values(entry.request_body if body is None else body, as_of)
    response = await client.request(entry.http_method, entry.endpoint_url, **kwargs)
    return _response_json(response)


def _disclosed_date(text: str | None) -> date | None:
    """Parse a disclosure title, never an upload/reference/published timestamp."""
    text = html.unescape(str(text or '')).strip()
    text = re.split(r'\(?\bUploaded on\b', text, maxsplit=1, flags=re.I)[0].strip()
    # Franklin's month-first title precedes its parenthetical upload date.
    month_first = re.search(rf'({_MONTH_PATTERN})\s+(\d{{1,2}})(?:st|nd|rd|th)?\s*,\s*(\d{{4}})', text, re.I)
    if month_first:
        month, day, year = month_first.groups()
        try:
            return date(int(year), _MONTHS[month[:3].lower()], int(day))
        except ValueError:
            return None
    # WhiteOak writes "30th September2026" without a space before the year.
    text = re.sub(rf'({_MONTH_PATTERN})(?=\d{{4}})', r'\1 ', text, flags=re.I)
    text = text.replace(',', ' ')
    return _filename_as_of_date('https://disclosure.invalid/' + urllib.parse.quote(text, safe=''))


def _file_url(url: str, base: str, rewrite_host=None):
    joined = urllib.parse.urljoin(base, html.unescape(url).strip())
    parsed = urllib.parse.urlsplit(joined)
    if parsed.scheme not in {'http', 'https'}:
        return None
    if rewrite_host and parsed.netloc.lower() == rewrite_host[0].lower():
        joined = parsed._replace(netloc=rewrite_host[1]).geturl()
    return str(httpx.URL(joined))


def _last_business_day(month_end: date) -> date:
    """The month-end, or the Friday before it when it falls on a weekend (holidays are not modelled)."""
    day = month_end
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def _month_end_disclosure(disclosed: date | None, as_of: date) -> date | None:
    """A portfolio "as on" the month's last business day is that month-end's portfolio.

    Franklin titled October 2026 "As on October 30, 2026" (31 October was a Saturday), so an
    exact-day comparison silently dropped every Franklin file. Only the weekend days back to the
    last business day count: a flat window would re-date a genuine mid-period file ("as on 26th")
    or a fortnightly 15th to the month-end; those stay as they are and are still rejected.
    A month-end holiday on a weekday is not covered (no holiday calendar here).
    """
    if (disclosed is not None and (disclosed.year, disclosed.month) == (as_of.year, as_of.month)
            and _last_business_day(as_of) <= disclosed < as_of):
        return as_of
    return disclosed


def _sheet_disclosure_date(day: date) -> date:
    return _month_end_disclosure(day, date(day.year, day.month, calendar.monthrange(day.year, day.month)[1]))


def _date_free_identity(text: str | None, as_of: date | None = None) -> str | None:
    if text is None:
        return None
    # Only whole dates go. "Nifty 50" and "Nifty 500", or "Gilt Apr 2028" and "Gilt Jun 2028", are different funds.
    sep = r'[\s._,/-]*'
    day = r'(?<!\d)\d{1,2}(?:st|nd|rd|th)?'
    for pattern in (rf'{day}{sep}{_MONTH_PATTERN}{sep}(?:\d{{4}}|\d{{2}})(?!\d)',
                    rf'(?<![a-z]){_MONTH_PATTERN}{sep}{day}{sep}\d{{4}}(?!\d)',
                    r'(?<!\d)\d{4}[._/-]\d{1,2}[._/-]\d{1,2}(?!\d)', r'(?<!\d)\d{1,2}[._/-]\d{1,2}[._/-]\d{2,4}(?!\d)',
                    r'(?<!\d)\d{8}(?!\d)'):
        text = re.sub(pattern, '', text, flags=re.I)
    if as_of is not None:  # "January 2027" without a day: only the file's own month, never a maturity month
        text = re.sub(rf'(?<![a-z]){as_of:%b}[a-z]*{sep}{as_of.year}(?!\d)', '', text, flags=re.I)
    return re.sub(r'[\W_]+', '', text).lower()


def _file_identity(url: str, hint: str | None, as_of: date) -> str:
    return _date_free_identity(hint or urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit('/', 1)[-1]), as_of)


async def _fetch_dated_records(client, records, as_of, *, keep_all=True):
    """Source metadata can date opaque URLs; an undated source never gets a default."""
    records = list(records)
    # Only a file we can use may replace the last-working-day one.
    exact = {_file_identity(url, hint, as_of) for url, disclosed, hint in records
             if disclosed == as_of and url and _WORKBOOK_URL.search(url)}
    undated = sum(disclosed is None for _, disclosed, _ in records)
    if records and undated == len(records):
        _UNDATED_LISTING.set(True)
    results, seen = [], set()
    for url, disclosed, hint in records:
        if url and disclosed != as_of and _month_end_disclosure(disclosed, as_of) == as_of and _file_identity(url, hint, as_of) in exact:
            continue
        disclosed = _month_end_disclosure(disclosed, as_of)
        if not url or disclosed != as_of or not _date_allowed(disclosed) or url in seen or not _WORKBOOK_URL.search(url):
            continue
        seen.add(url)
        if _DISCOVERY_ONLY.get():
            results.append(LocatedFile(None, url, disclosed, hint))
            continue
        try:
            data = await _download_workbook(client, url)
        except httpx.HTTPError:
            continue
        if data:
            results.append(LocatedFile(data, url, disclosed, hint))
            if not keep_all:
                break
    return results


async def _locate_json_api(client, entry, as_of) -> list[LocatedFile]:
    rows = await _json_request(client, entry, as_of)
    for key in (entry.response_json_path or '').split('.'):
        if key:
            rows = rows.get(key, []) if isinstance(rows, dict) else []
    records = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, str):
            url, label = row, ''
        elif isinstance(row, dict):
            url = row.get('doc') or row.get('pdfUrl') or row.get('url')
            label = row.get('ResourceLink') or row.get('name') or ''
        else:
            continue
        if not isinstance(url, str):
            continue
        if entry.documents and not any(re.search(_request_values(pattern, as_of), f'{label} {url}', re.I)
                                       for pattern in entry.documents):
            continue
        url = _file_url(url, entry.endpoint_url, entry.rewrite_host)
        disclosed = _disclosed_date(label) or (_filename_as_of_date(url) if url else None)
        records.append((url, disclosed, None))
    return await _fetch_dated_records(client, records, as_of,
                                    keep_all=entry.file_shape is DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME)


async def _locate_franklin(client, entry, scheme_rows):
    as_of = _locate_month_end()
    sitemap = await client.get(entry.landing_url)
    sitemap.raise_for_status()
    ids = dict.fromkeys(re.findall(r'/fund-details/fund-overview/(\d+)', sitemap.text))
    records = []
    for fund_id in ids:
        params = {**(entry.request_params or {}), 'frkOneTISNumber': fund_id}
        payload = await _json_request(client, entry, as_of, params=params)
        for row in payload.get('document', []):
            if row.get('contentGrouping') != 'Dis-Portfolio-Monthly':
                continue
            url = _file_url(row.get('downloadUrl', ''), entry.endpoint_url)
            filename = urllib.parse.unquote(urllib.parse.urlsplit(url or '').path.rsplit('/', 1)[-1])
            hint = re.sub(rf'_{_MONTH_PATTERN}_\d{{2,4}}_Monthly_Portfolio\.xlsx?$', '', filename, flags=re.I)
            records.append((url, _disclosed_date(row.get('dctermsTitle')), hint.replace('_', ' ')))
    return await _fetch_dated_records(client, records, as_of)


async def _locate_axis(client, entry, scheme_rows):
    as_of = _locate_month_end()
    payload = await _json_request(client, entry, as_of)
    token_data = payload.get('data', {})
    if isinstance(token_data, str):
        token_data = ast.literal_eval(token_data)
    token = token_data.get('token', '').strip()
    if not token:
        raise ValueError('Axis token missing')
    authorization = token if token.lower().startswith('bearer ') else 'Bearer ' + token
    response = await client.post(urllib.parse.urljoin(entry.endpoint_url, '/cms/get-scheme-documents'),
                                 headers={'Authorization': authorization}, json={
                                     'sdType': 'yearMonthSchemeDocs', 'sdID': 'sdMonthSchemePortfolio',
                                     'year': str(as_of.year), 'month': as_of.strftime('%B'), 'schemeCode': 'Consolidated'})
    rows = _response_json(response).get('data', {}).get('documentList', [])
    records = [(_file_url(r.get('docuementURL', ''), entry.endpoint_url), _disclosed_date(r.get('documentName')), None)
               for r in rows if str(r.get('documentName', '')).lower().startswith('monthly portfolio')]
    return await _fetch_dated_records(client, records, as_of, keep_all=False)


def _html_records(text, base, *, hints=False):
    return [(_file_url(url, base), _disclosed_date(label) or _filename_as_of_date(url.strip()),
             _clean_label(label) if hints else None) for url, label in _extract_links(text)]


def _options(text, select_name=None):
    if select_name:
        found = re.search(r'<select\b[^>]*name=["\']' + re.escape(select_name) + r'["\'][^>]*>(.*?)</select>', text, re.I | re.S)
        text = found.group(1) if found else ''
    return [(value.strip(), ' '.join(re.sub(r'<[^>]+>', '', html.unescape(label)).split()))
            for value, label in re.findall(r'<option\b[^>]*value=["\']([^"\']*)["\'][^>]*>(.*?)</option>', text, re.I | re.S)]


async def _locate_lic(client, entry, scheme_rows):
    as_of = _locate_month_end()
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    year = await client.post(entry.endpoint_url, data=entry.request_body, headers=headers)
    year.raise_for_status()
    if str(as_of.year) not in {v for v, label in _options(year.text)}:
        return []
    month = await client.post(entry.endpoint_url, data={'year': str(as_of.year), 'id': '639', 'filter': 'month'}, headers=headers)
    month.raise_for_status()
    values = {v for v, label in _options(month.text)}
    month_value = next((v for v in values if v.isdigit() and int(v) == as_of.month), None)
    if month_value is None:
        return []
    response = await client.post(urllib.parse.urljoin(entry.endpoint_url, '/downloads/consolidated-portfolio-files'),
                                 data={'id': '639', 'month': month_value, 'year': str(as_of.year)}, headers=headers)
    response.raise_for_status()
    # Both consolidated workbooks cover different schemes; neither is a scheme hint.
    return await _fetch_dated_records(client, _html_records(response.text, str(response.url)), as_of)


async def _locate_sbi(client, entry, scheme_rows):
    as_of = _locate_month_end()
    response = await client.post(entry.endpoint_url, json=_request_values(entry.request_body, as_of),
                                 headers={'X-Requested-With': 'XMLHttpRequest', 'Content-Type': 'application/json;charset=UTF-8'})
    response.raise_for_status()
    records = [r for r in _html_records(response.text, str(response.url)) if r[0] and 'all-schemes-monthly-portfolio' in r[0].lower()]
    return await _fetch_dated_records(client, records, as_of, keep_all=False)


async def _locate_trust(client, entry, scheme_rows):
    as_of = _locate_month_end()
    payload = await _json_request(client, entry, as_of)
    records = [(_file_url(r.get('fileurl', ''), entry.endpoint_url), _disclosed_date(r.get('title')), None)
               for r in payload.get('resultSetArray', [])]
    return await _fetch_dated_records(client, records, as_of, keep_all=False)


async def _locate_mirae(client, entry, scheme_rows):
    as_of = _locate_month_end()
    records, page = [], 1
    while True:
        body = _request_values(entry.request_body, as_of)
        body['request']['pgno'] = page
        payload = await _json_request(client, entry, as_of, body=body, headers={'X-Requested-With': 'XMLHttpRequest'})
        rows = payload.get('Data', [])
        for row in rows:
            title = row.get('Title', '')
            hint = title.split(' for ', 1)[1].strip() if ' for ' in title else None
            records.append((_file_url(row.get('URL', ''), entry.endpoint_url), _disclosed_date(title), hint))
        if not rows or page * body['request']['pgsize'] >= int(payload.get('DataCount', len(rows))):
            break
        page += 1
    return await _fetch_dated_records(client, records, as_of)


async def _locate_boi(client, entry, scheme_rows):
    as_of = _locate_month_end()
    payload = await _json_request(client, entry, as_of)
    data = payload.get('d', {})
    if isinstance(data, str):
        data = json.loads(data)
    records = [(_file_url(r.get('FolderUrl', ''), entry.endpoint_url), _disclosed_date(r.get('DocName')), None)
               for r in data.get('Documents', [])]
    return await _fetch_dated_records(client, records, as_of, keep_all=False)


async def _locate_taurus(client, entry, scheme_rows):
    completed = _latest_month_end()
    year, month = completed.year, 9 if completed.month >= 9 else 3
    if completed.month < 3:
        year, month = year - 1, 9
    as_of = date(year, month + 1, 1) - timedelta(days=1)
    response = await client.get(entry.endpoint_url)
    response.raise_for_status()
    year_id = next((v for v, label in _options(response.text, 'field_hy_portfolio_year_target_id') if label == str(year)), None)
    month_id = next((v for v, label in _options(response.text, 'field_hy_portfolio_month_target_id') if label.lower() == as_of.strftime('%B').lower()), None)
    if year_id is None or month_id is None:
        return []
    response = await client.get(entry.endpoint_url, params={'field_hy_portfolio_year_target_id': year_id,
                                                            'field_hy_portfolio_month_target_id': month_id})
    response.raise_for_status()
    records = []
    for url, label in _extract_links(response.text):
        url = _file_url(url, str(response.url))
        filename = urllib.parse.unquote(urllib.parse.urlsplit(url or '').path.rsplit('/', 1)[-1])
        hint = re.sub(r'_Half_Yearly_Portfolio.*$', '', filename, flags=re.I).replace('_', ' ')
        records.append((url, _filename_as_of_date(url) if url else None, hint))
    return await _fetch_dated_records(client, records, as_of)


async def _locate_absl(client, entry, scheme_rows):
    return await _locate_json_api(client, entry, _locate_month_end())


async def _locate_navi(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url)
    page.raise_for_status()
    nonce = re.search(r'"rest_url"\s*:\s*"[^"]*"\s*,\s*"nonce"\s*:\s*"([a-z0-9]+)"', page.text)
    if nonce is None:
        raise ValueError('Navi WP nonce missing')
    response = await client.post(entry.endpoint_url, data=_request_values(entry.request_body, as_of), headers={'WP-NONCE': nonce.group(1)})
    rows = _response_json(response).get('data', [])
    records = []
    for row in rows:
        title = html.unescape(row.get('title', ''))
        hint = re.split(r'\s+\d{1,2}(?:st|nd|rd|th)\b', title, maxsplit=1, flags=re.I)[0].strip()
        records.append((_file_url(row.get('url', ''), entry.endpoint_url), _disclosed_date(title), hint))
    return await _fetch_dated_records(client, records, as_of)


async def _locate_pgim(client, entry, scheme_rows):
    as_of = _locate_month_end()
    payload = await _json_request(client, entry, as_of)
    records = []
    for tab in payload.get('data', []):
        for row in tab.get('content', []):
            title = row.get('title', '')
            hint = re.sub(rf'\s+{_MONTH_PATTERN}\s+\d{{4}}$', '', title, flags=re.I).strip()
            records.append((_file_url(row.get('pdfPath', ''), entry.endpoint_url), _disclosed_date(row.get('dateMonthYear')), hint))
    return await _fetch_dated_records(client, records, as_of)


async def _locate_whiteoak(client, entry, scheme_rows):
    as_of = _locate_month_end()
    records, page = [], 1
    while True:
        params = {**entry.request_params, 'pagination[page]': page}
        payload = await _json_request(client, entry, as_of, params=params)
        for row in payload.get('data', []):
            attrs = row.get('attributes', {})
            if attrs.get('period') != 'Monthly':
                continue
            file = (attrs.get('doc_file') or {}).get('data') or {}
            records.append((_file_url(file.get('attributes', {}).get('url', ''), entry.endpoint_url),
                            _disclosed_date(attrs.get('doc_name')), attrs.get('scheme_name')))
        if page >= int(payload.get('meta', {}).get('pagination', {}).get('pageCount', 1)):
            break
        page += 1
    return await _fetch_dated_records(client, records, as_of)


async def _locate_icici(client, entry, scheme_rows):
    as_of = _locate_month_end()
    headers = {'requestapiid': str(uuid.uuid4()), 'sourceurl': 'DOWNLOADS', 'env': 'api',
               'Origin': 'https://www.icicipruamc.com', 'Referer': entry.landing_url,
               'Accept': 'application/json'}
    payload = await _json_request(client, entry, as_of, headers=headers)
    rows = payload.get('success', {}).get('data', {}).get('files', [])
    records = []
    for row in rows:
        path = row.get('url', '')
        if not path.startswith('/downloads/'):
            continue
        url = _file_url('/blob' + path, 'https://www.icicipruamc.com')
        records.append((url, _disclosed_date(row.get('title', {}).get('text')), None))
    return await _fetch_dated_records(client, records, as_of, keep_all=False)


async def _locate_uti(client, entry, scheme_rows):
    # No blanket scheme hint: EXPOSURE:<code> is not a tested scheme name.
    return await _locate_json_api(client, entry, _locate_month_end())


def _walk_dicts(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_dicts(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_dicts(child)


def _json_fragments(text):
    """Decode complete JSON values in script/flight text without executing JS."""
    decoder, offset = json.JSONDecoder(), 0
    while found := re.search(r'[\[{]', text[offset:]):
        start = offset + found.start()
        try:
            value, end = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            offset = start + 1
        else:
            yield value
            offset = end


def _page_objects(text):
    def visit(value):
        if isinstance(value, dict):
            yield value
            for child in value.values():
                yield from visit(child)
        elif isinstance(value, list):
            for child in value:
                yield from visit(child)
        elif isinstance(value, str):
            for decoded in _json_fragments(value):
                yield from visit(decoded)
    for source in (text, re.sub(r'\\+([/"\'])', r'\1', text)):
        for value in _json_fragments(source):
            yield from visit(value)


def _workbook_title_rows(data, count=12):
    """Read disclosed title cells only; never infer a scheme from its short code."""
    try:
        fmt = sniff_workbook_format(data)
    except (ValueError, zipfile.BadZipFile):
        return []
    if fmt == 'xlsx':
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            return list(wb.worksheets[0].iter_rows(max_row=count, values_only=True))
        finally:
            wb.close()
    wb = xlrd.open_workbook(file_contents=data)
    try:
        ws = wb.sheet_by_index(0)
        return [ws.row_values(i) for i in range(min(count, ws.nrows))]
    finally:
        wb.release_resources()


async def _locate_jio(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', page.text)
    action = None
    for script in scripts:
        if 'statutory-disclosure/' not in script or '/page-' not in script:
            continue
        code = await client.get(urllib.parse.urljoin(str(page.url), html.unescape(script)))
        code.raise_for_status()
        action = re.search(r'createServerReference\)\("([^"\s]+)"[^;()]+?"getDisclosureL3Data"', code.text)
        if action:
            break
    if not action:
        return []
    fy = as_of.year if as_of.month >= 4 else as_of.year - 1
    response = await client.post(entry.endpoint_url, headers={'Next-Action':action.group(1),
        'Content-Type':'text/plain;charset=UTF-8','Accept':'text/x-component'}, content=json.dumps([
            'monthly-portfolio-disclosure', {'year':f'FI{fy}-{fy+1}','month':as_of.strftime('%B'),'date':'$undefined'}, 'MF']))
    response.raise_for_status()
    payload = next((json.loads(line[2:]) for line in response.text.splitlines() if line.startswith('1:')), {})
    rows = payload.get('data', []) if isinstance(payload, dict) else []
    all_schemes = [r for r in rows if re.match(r'Jio\s*BlackRock Mutual Fund\b', r.get('title',''), re.I)]
    records = []
    for row in all_schemes or rows:
        title = row.get('title','')
        hint = None if all_schemes else re.split(r'-Monthly-Portfolio', title, flags=re.I)[0].strip()
        records.append((_file_url((row.get('file') or {}).get('url',''), entry.endpoint_url), _disclosed_date(title), hint))
    return await _fetch_dated_records(client, records, as_of, keep_all=not bool(all_schemes))


async def _locate_quant(client, entry, scheme_rows):
    as_of = _locate_month_end()
    base = entry.endpoint_url.rsplit('/',1)[0] + '/'
    async def call(method, body):
        response = await client.post(base+method, content=body, headers={'Content-Type':'application/json; charset=utf-8'})
        return _response_json(response).get('d','')
    combined = await call('displaydisclouser', f"{{id:'{as_of.year}',cat:'MONTHLY PORTFOLIO'}}")
    records = _html_records(combined, entry.endpoint_url)
    months = await call('displaydisclouser1', f"{{id:'{as_of.year}',cat:'MONTHLY PORTFOLIO - FUND - WISE'}}")
    ids = re.findall(r'(?:\bid\s*=\s*["\']?|submit_event2\(\s*["\']?)(\d{1,2})\b', months)
    if str(as_of.month) in ids:
        per_fund = await call('displaydisclouser2', f"{{id:'{as_of.month}',cat:'MONTHLY PORTFOLIO - FUND - WISE',tab:'{as_of.year}'}}")
        records.extend(_html_records(per_fund, entry.endpoint_url, hints=True))
    return await _fetch_dated_records(client, records, as_of)


async def _locate_abakkus(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    script = re.search(r'<script\b(?=[^>]*\bid=["\']verticals-data["\'])[^>]*>(.*?)</script>', page.text, re.I|re.S)
    if not script:
        return []
    records = []
    for vertical in json.loads(script.group(1)):
        if vertical.get('title') != 'Monthly Portfolio Disclosures':
            continue
        for item in _walk_dicts(vertical):
            media = item.get('downloadMedia') or {}
            url = item.get('downloadUrl') or media.get('url')
            if url:
                records.append((_file_url(url, entry.landing_url), _disclosed_date(item.get('title')), None))
    return await _fetch_dated_records(client, records, as_of, keep_all=False)


async def _locate_zerodha(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    records = [(_file_url(url, str(page.url)), _filename_as_of_date(url), None)
               for url, label in _extract_links(page.text) if _candidate_allowed(entry, url, label)]
    files = await _fetch_dated_records(client, records, as_of)
    result = []
    for file in files:
        if file.data is None:
            result.append(file)
            continue
        text = ' '.join(str(c or '') for row in _workbook_title_rows(file.data, 4) for c in row)
        title = re.search(r'MONTHLY PORTFOLIO STATEMENT OF\s+(.+?)\s+FOR\s+', text, re.I)
        result.append(LocatedFile(file.data,file.source_url,file.as_of_date,title.group(1).strip() if title else None))
    return result


async def _locate_unifi(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    records = []
    for url, label in _extract_links(page.text):
        if not _candidate_allowed(entry,url,label):
            continue
        filename = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit('/',1)[-1])
        name = re.fullmatch(r'MP-(Unifi-.*)-\d{8}\.xlsx?', filename, re.I)
        if name:
            records.append((_file_url(url,str(page.url)),_filename_as_of_date(url),name.group(1).replace('-',' ')))
    return await _fetch_dated_records(client,records,as_of)


async def _locate_tata(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    records = []
    for row in _page_objects(page.text):
        url = row.get('field_media_document')
        if isinstance(url,str) and 'monthly portfolio' in urllib.parse.unquote(url).lower():
            records.append((_file_url(url,str(page.url)),_disclosed_date(row.get('field_document_title')),None))
    return await _fetch_dated_records(client,records,as_of,keep_all=False)


async def _locate_sundaram(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    script = re.search(r'<script[^>]+src=["\']([^"\']*Modules_Disclosure_Monthly_Fortnightly_Adhoc_Portfolios,App_Web_[^"\']+\.ashx)["\']',page.text,re.I)
    if not script:
        return []
    response = await client.post(urllib.parse.urljoin(str(page.url),script.group(1)),params={'_method':'GetCategory','_session':'no'},
                                 content='Catid=Monthly',headers={'Content-Type':'text/plain'})
    response.raise_for_status()
    return await _fetch_dated_records(client,_html_records(response.text,str(response.url)),as_of)


async def _locate_bajaj(client, entry, scheme_rows):
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    nonce = re.search(r'bajajDownloads\s*=\s*\{[^}]*?["\']nonce["\']\s*:\s*["\']([0-9a-f]+)',page.text)
    if not nonce:
        return []
    fy = as_of.year if as_of.month>=4 else as_of.year-1
    year = f'{fy}-{(fy+1)%100:02d}'
    common = {'nonce':nonce.group(1),'section_id':'757'}
    async def call(fields):
        response = await client.post(entry.endpoint_url,data={**common,**fields})
        return _response_json(response).get('data',{})
    years = await call({'action':'bajaj_get_filter_options','filter_for':'years'})
    if not any(str(r.get('value'))==year for r in years.get('options',[])):
        return []
    months = await call({'action':'bajaj_get_filter_options','filter_for':'months','year':year})
    month = as_of.strftime('%B')
    if not any(month.lower() in {str(r.get('value','')).lower(),str(r.get('label','')).lower()} for r in months.get('options',[])):
        return []
    data = await call({'action':'bajaj_get_downloads','year':year,'month':month})
    markup = data.get('html','')
    titles = re.findall(r'<span[^>]*class=["\'][^"\']*bd-download-title[^"\']*["\'][^>]*>(.*?)</span>',markup,re.I|re.S)
    links = _extract_links(markup)
    records = [(_file_url(url,entry.endpoint_url),_disclosed_date(re.sub(r'<[^>]+>',' ',titles[i])) if i<len(titles) else _filename_as_of_date(url),None)
               for i,(url,label) in enumerate(links)]
    return await _fetch_dated_records(client,records,as_of,keep_all=False)


def _monthly_manifest_schemes(value, period=None, identity=None):
    if isinstance(value, list):
        for child in value:
            yield from _monthly_manifest_schemes(child, period, identity)
    elif isinstance(value, dict):
        identity = {**(identity or {}), **{k:value[k] for k in ('schemeName','folderName') if k in value}}
        declared = str(value.get('period') or value.get('category') or '').lower()
        if declared in {'monthly','halfyearly','fortnightly'}:
            period = declared
        if period == 'monthly' and 'financialYears' in value and len(identity)==2:
            yield {**identity,'financialYears':value['financialYears']}
        for key, child in value.items():
            token = re.sub(r'[^a-z]', '', key.lower())
            child_period = token if token in {'monthly','halfyearly','fortnightly'} else period
            yield from _monthly_manifest_schemes(child, child_period, identity)


async def _locate_alphagrep(client, entry, scheme_rows):
    as_of = _locate_month_end()
    payload = await _json_request(client,entry,as_of)
    records = []
    for scheme in _monthly_manifest_schemes(payload):
        for year in scheme['financialYears']:
            for doc in year.get('documents',[]):
                filename = doc.get('fileName','')
                disclosed = _disclosed_date(filename)
                if not disclosed:
                    continue
                ext = '' if re.search(r'\.xlsx?$',filename,re.I) else '.xls'
                path = '/assets/documents/'+scheme['folderName']+'/monthly/'+year['yearFolder']+'/'+filename+ext
                records.append((_file_url(path,entry.endpoint_url),disclosed,scheme['schemeName']))
    return await _fetch_dated_records(client,records,as_of)


async def _locate_wealth(client, entry, scheme_rows):
    as_of = _locate_month_end()
    records, page = [], 1
    while True:
        response = await client.get(entry.landing_url,params={'page':page} if page>1 else None)
        response.raise_for_status()
        page_count = 1
        for row in _page_objects(response.text):
            if 'pageCount' in row:
                page_count=max(page_count,int(row['pageCount']))
            if not all(k in row for k in ('uploadDate','name','attachment')):
                continue
            name=html.unescape(row['name']).strip()
            disclosed=_disclosed_date(name)
            if disclosed is None:
                try:
                    disclosed=date.fromisoformat(row['uploadDate'])
                except (ValueError,TypeError):
                    continue
            hint=re.sub(r'^Monthly\s*-\s*','',name,flags=re.I)
            hint=re.sub(rf'\s*-\s*{_MONTH_PATTERN}\s+\d{{1,2}},?\s+\d{{4}}\s*$','',hint,flags=re.I).strip()
            url=(row.get('attachment') or {}).get('url')
            if isinstance(url,str) and _candidate_allowed(entry,url):
                records.append((_file_url(url,entry.landing_url),disclosed,hint))
        if page>=page_count:
            break
        page+=1
    return await _fetch_dated_records(client,records,as_of)


async def _locate_360(client, entry, scheme_rows):
    as_of = _locate_month_end()
    candidates=await _static_regex_candidates(client,entry)
    records=[(_file_url(url,entry.landing_url),_filename_as_of_date(url),None) for url,label in candidates]
    return await _fetch_dated_records(client,records,as_of,keep_all=False)


async def _locate_motilal(client, entry, scheme_rows):
    as_of=_locate_month_end()
    sitemap=await client.get(entry.landing_url);sitemap.raise_for_status()
    pages=dict.fromkeys(re.findall(r'<loc>\s*(https?://[^<]+/mutual-funds/[^<]+)\s*</loc>',sitemap.text))
    records=[]
    for url in pages:
        response=await client.get(html.unescape(url));response.raise_for_status()
        text=html.unescape(re.sub(r'<[^>]+>',' ',response.text))
        path=re.search(r'portfolioUrl\s*:\s*(/\S+\.xlsx?)',text,re.I)
        dated=re.search(r'Date As On\s*:\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})',text,re.I)
        if path and dated:
            records.append((_file_url(path.group(1),str(response.url)),_disclosed_date(dated.group(1)),None))
    files=await _fetch_dated_records(client,records,as_of)
    result=[]
    for file in files:
        if file.data is None:
            result.append(file)
            continue
        rows=_workbook_title_rows(file.data)
        title=next((str(c).strip() for c in rows[7] if c and 'motilal' in str(c).lower()),None) if len(rows)>7 else None
        result.append(LocatedFile(file.data,file.source_url,file.as_of_date,title))
    return result


async def _locate_choice(client, entry, scheme_rows):
    as_of=_locate_month_end()
    payload=await _json_request(client,entry,as_of)
    records=[]
    for root in payload.get('body',[]):
        if root.get('slug')!='regulatory-compliance':
            continue
        for child in root.get('children',[]):
            if child.get('slug') not in {'monthly-portfolio','fortnight-portfolio'}:
                continue
            for node in _walk_dicts(child):
                url=node.get('open_file_url')
                if isinstance(url,str):
                    records.append((_file_url(url,entry.endpoint_url),_filename_as_of_date(url),node.get('scheme_name')))
    return await _fetch_dated_records(client,records,as_of)


async def _locate_quantum(client, entry, scheme_rows):
    as_of = _locate_month_end()
    candidates = await _static_regex_candidates(client, entry)
    records = [(_file_url(url,entry.landing_url),_disclosed_date(label),None)
               for url,label in candidates if re.search(r'\bAll Funds\b',label,re.I)]
    return await _fetch_dated_records(client,records,as_of,keep_all=False)


async def _locate_nj(client, entry, scheme_rows):
    as_of = _locate_month_end()
    records = []
    for url,label in await _static_regex_candidates(client,entry):
        filename = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get('file',[''])[0]
        records.append((_file_url(url,entry.landing_url),_filename_as_of_date('https://filename.invalid/'+urllib.parse.quote(filename)),None))
    files = await _fetch_dated_records(client,records,as_of)
    result = []
    for file in files:
        if file.data is None:
            result.append(file)
            continue
        rows = _workbook_title_rows(file.data,2)
        title = next((str(c).strip().splitlines()[0] for c in rows[1] if c and re.match(r'^NJ\s',str(c).strip())),None) if len(rows)>1 else None
        result.append(LocatedFile(file.data,file.source_url,file.as_of_date,title))
    return result


async def _locate_baroda(client, entry, scheme_rows):
    """Baroda BNP Paribas renamed its all-funds file (by 9 Dec 2026) to
    Monthly_Portfolio_BOBBNPMF_30th_Nov_<id>.xls: no year in the name, so the date comes from
    the listing's own title ("Monthly Portfolio - all funds as on 30th November 2026"), which
    sits in a <p class="file-name"> just before the Download link."""
    as_of = _locate_month_end()
    page = await client.get(entry.landing_url); page.raise_for_status()
    records = []
    # The tempered gap never crosses into the next item's title.
    for title, href in re.findall(r'<p[^>]*class=["\'][^"\']*file-name[^"\']*["\'][^>]*>(.*?)</p>'
                                  r'(?:(?!file-name).)*?<a\b[^>]*href=["\']([^"\']+)["\']',
                                  page.text, re.I | re.S):
        title = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', title)).split())
        if re.search(entry.link_pattern or '', title, re.I):
            records.append((_file_url(href, str(page.url)), _disclosed_date(title), None))
    return await _fetch_dated_records(client, records, as_of, keep_all=False)


_CUSTOM_LOCATORS = {
    'franklin': _locate_franklin, 'axis': _locate_axis, 'lic': _locate_lic,
    'sbi': _locate_sbi, 'trust': _locate_trust, 'mirae': _locate_mirae,
    'boi': _locate_boi, 'taurus': _locate_taurus, 'absl': _locate_absl,
    'navi': _locate_navi, 'pgim': _locate_pgim, 'whiteoak': _locate_whiteoak,
    'icici': _locate_icici, 'uti': _locate_uti,
    'jio': _locate_jio, 'quant': _locate_quant, 'abakkus': _locate_abakkus,
    'zerodha': _locate_zerodha, 'unifi': _locate_unifi, 'tata': _locate_tata,
    'sundaram': _locate_sundaram, 'bajaj': _locate_bajaj, 'alphagrep': _locate_alphagrep,
    'wealth': _locate_wealth, '360': _locate_360, 'motilal': _locate_motilal, 'choice': _locate_choice,
    'quantum': _locate_quantum, 'nj': _locate_nj, 'baroda': _locate_baroda,
}


async def _cdx_query(client: httpx.AsyncClient, url: str, *, match_type: str = "exact") -> list[str]:
    """Return captured originals, not archive download URLs.

    limit=-50 selects the last 50 index rows, not the latest 50 disclosures;
    older months and some schemes may be absent. Dates are ranked separately.
    """
    resp = await _wayback_get(client, "https://web.archive.org/cdx/search/cdx", params={
        "url": url, "output": "json", "matchType": match_type,
        "filter": "statuscode:200", "collapse": "urlkey", "limit": "-50",
    })
    resp.raise_for_status()
    rows = resp.json()
    if len(rows) <= 1:
        return []
    header, *data_rows = rows
    original_idx = header.index("original")
    return [row[original_idx] for row in data_rows]


async def _wayback_get(client, url, **kwargs):
    for attempt in range(3):
        response = await client.get(url, **kwargs)
        if response.status_code not in {429, 503}:
            response.raise_for_status()
            return response
        if attempt < 2:
            await asyncio.sleep(2 ** attempt)
    raise ValueError(f'BLOCKED: web.archive.org HTTP {response.status_code} after 3 tries')


async def _locate_wayback_cached_page(client: httpx.AsyncClient, entry: DisclosureResolverEntry) -> list[LocatedFile]:
    if not await _cdx_query(client, entry.landing_url, match_type="exact"):
        return []
    cached = await _wayback_get(client, f"https://web.archive.org/web/2id_/{entry.landing_url}")
    cached.raise_for_status()
    candidates = []
    links = [(href, label) for href, label in _extract_links(cached.text) if _candidate_allowed(entry, href, label)]
    # HDFC's embedded JSON carries each file three times: "title" and "filename" (a bare
    # name) and "url" (the real files.hdfcfund.com/s3fs-public/... link). A bare name joined
    # to the landing page invents a path that does not exist (111 false 403 errors, first
    # run 7 Dec 2026), so it is used only when no real link names the same file.
    def _name(href):
        return urllib.parse.unquote(urllib.parse.urlsplit(href).path.rsplit("/", 1)[-1])
    linked_names = {_name(href) for href, _ in links if "/" in href}
    for href, label in links:
        if "/" not in href and _name(href) in linked_names:
            continue
        absolute = urllib.parse.urljoin(entry.landing_url, href)
        parsed = urllib.parse.urlsplit(absolute)
        live_url = parsed._replace(netloc=entry.cdn_domain, scheme="https").geturl()
        candidates.append((live_url, label))
    return await _fetch_candidates(client, candidates, keep_all=True)


async def _locate_wayback_prefix_search(client: httpx.AsyncClient, entry: DisclosureResolverEntry) -> list[LocatedFile]:
    originals = await _cdx_query(client, entry.landing_url, match_type="prefix")
    # CDX rows include PDFs, images and pages under the prefix: only workbook/zip paths are candidates.
    candidates = [(url, url.rsplit("/", 1)[-1]) for url in originals
                  if _WORKBOOK_URL.search(urllib.parse.unquote(url)) and _candidate_allowed(entry, url)]
    return await _fetch_candidates(client, candidates, keep_all=True)


async def _locate_wayback(client: httpx.AsyncClient, entry: DisclosureResolverEntry) -> list[LocatedFile]:
    if entry.cdn_domain:
        return await _locate_wayback_cached_page(client, entry)
    return await _locate_wayback_prefix_search(client, entry)


def _alert(amc_name: str, reason: str, detail: str) -> None:
    logger.warning("PORTFOLIO_DISCLOSURE_ALERT amc=%s reason=%s detail=%s",
                   " ".join(amc_name.split()), " ".join(reason.split()), " ".join(detail.split()))


def _outcome(amc_name: str, outcome: str, reason: str, target: date, written: int) -> None:
    """One INFO line per fund house per run, so the log always says which house ended how
    and why (the 7 Dec 2026 run counted 33 failures, most with no line naming them)."""
    logger.info("PORTFOLIO_DISCLOSURE_OUTCOME amc=%s outcome=%s reason=%s target=%s schemes_written=%d",
                " ".join(amc_name.split()), outcome, reason, target, written)


def _summarise_causes(causes: list[str]) -> str:
    """Most common cause first, with its count: e.g. refused_http_403x3+not_a_workbookx1."""
    if not causes:
        return 'file_errors'
    counts = {}
    for cause in causes:
        counts[cause] = counts.get(cause, 0) + 1
    return '+'.join(f'{cause}x{n}' for cause, n in sorted(counts.items(), key=lambda item: (-item[1], item[0])))


_PUBLICATION_DAYS = 10  # SEBI: monthly and half-yearly portfolios within 10 days of the period end


def _publication_due(entry: DisclosureResolverEntry, target: date) -> date:
    """Last day on which a missing target-period file is still "not published yet".

    Day 10 itself already counts as late, as before: it is the day the existing
    no_file_found alert fires (_ALERT_DAYS), so waiting ends on day 9."""
    period_end = target
    if entry.cadence == 'half_yearly':
        # Same half-year rule as _locate_taurus: the newest completed March or September.
        year, month = target.year, 9 if target.month >= 9 else 3
        if target.month < 3:
            year, month = year - 1, 9
        period_end = date(year, month, calendar.monthrange(year, month)[1])
    return period_end + timedelta(days=_PUBLICATION_DAYS - 1)


def _already_written(db: Session, amc_name: str, as_of_date: date) -> bool:
    return db.query(DisclosureBatch).filter_by(
        amc_name=amc_name, as_of_date=as_of_date, status=DisclosureBatchStatus.WRITTEN).first() is not None


def _written_source_urls(db: Session, amc_name: str, as_of: date) -> set[str]:
    """Any WRITTEN batch marks its URL done for this month.

    Same-URL revisions, newly added schemes and unreadable ZIP members are not
    retried that month; retrying those requires explicit operational re-import.
    """
    return {url for (url,) in db.query(DisclosureBatch.source_url).filter_by(
        amc_name=amc_name, as_of_date=as_of, status=DisclosureBatchStatus.WRITTEN) if url}


def _by_hand_scheme_ids(db: Session, amc_name: str, as_of: date) -> set:
    """Schemes whose saved month came from a person (`manual:` source). The daily job never replaces those:
    the load is often the correction of the very file the house still lists."""
    return {sid for (sid,) in db.query(DisclosureBatch.scheme_id).filter(
        DisclosureBatch.amc_name == amc_name, DisclosureBatch.as_of_date == as_of,
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN, DisclosureBatch.source_url.like('manual:%'))}


def _written_prior_months(db: Session, amc_name: str, target: date) -> set[tuple[str, date]]:
    """(url, as_of) of WRITTEN batches from months before the target month.

    Before an AMC publishes the new month the newest file it lists is last
    month's. Re-downloading and re-writing it every day wastes a download (ICICI's
    ZIP is 25 MB), raises a stale alert daily, and lets one transient failure turn
    a good batch into FAILED. Keyed by (url, as_of), not url alone: an AMC that
    reuses one fixed URL and overwrites it monthly must still be fetched again.
    """
    return {(url, as_of) for url, as_of in db.query(
        DisclosureBatch.source_url, DisclosureBatch.as_of_date).filter(
        DisclosureBatch.amc_name == amc_name, DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.as_of_date < target) if url}


def _alert_due(today: date) -> bool:
    return today.day in _ALERT_DAYS


def monthly_zero_batch_summary(db: Session, today: date) -> list[str]:
    represented = {amc for (amc,) in db.query(Scheme.amc_name).distinct()}
    written = {amc for (amc,) in db.query(DisclosureBatch.amc_name).filter_by(
        as_of_date=_latest_month_end(today), status=DisclosureBatchStatus.WRITTEN).distinct()}
    return sorted(set(AMC_DISCLOSURE_RESOLVERS).intersection(represented) - written)


def _downloaded_hint(data: bytes, entry: DisclosureResolverEntry, hint: str | None) -> str | None:
    # Exact title readers moved mechanically from discovery's three workbook readers.
    if entry.custom_locator == 'zerodha':
        text = ' '.join(str(c or '') for row in _workbook_title_rows(data, 4) for c in row)
        title = re.search(r'MONTHLY PORTFOLIO STATEMENT OF\s+(.+?)\s+FOR\s+', text, re.I)
        return title.group(1).strip() if title else None
    if entry.custom_locator == 'motilal':
        rows = _workbook_title_rows(data)
        return next((str(c).strip() for c in rows[7] if c and 'motilal' in str(c).lower()), None) if len(rows) > 7 else None
    if entry.custom_locator == 'nj':
        rows = _workbook_title_rows(data, 2)
        return next((str(c).strip().splitlines()[0] for c in rows[1] if c and re.match(r'^NJ\s', str(c).strip())), None) if len(rows) > 1 else None
    return hint


def _newest_group_first(references: list[LocatedFile]) -> list[LocatedFile]:
    """References of the newest as-of date only; older dates follow as a lazy fallback via the
    caller's `newest_only` check. Returned as one list ordered newest date first."""
    return sorted(references, key=lambda ref: ref.as_of_date, reverse=True)


async def _iter_located_files(client, entry, scheme_rows, skip_urls: set[str], skip_prior=None, prior_hits=None,
                              needs_more: Callable[[date], bool] | None = None) -> AsyncIterator[LocatedFile]:
    """Discover metadata first, then hold one downloaded body until the caller finishes.

    Failure references (data=None) let the caller record failures without hiding peers.
    No WRITTEN URL is requested. Discovery context is task-local and always reset.
    """
    token = _DISCOVERY_ONLY.set(True)
    try:
        references = await _locate_and_fetch(client, entry, scheme_rows)
    finally:
        _DISCOVERY_ONLY.reset(token)
    def reference_identity(ref):
        return _file_identity(ref.source_url, None, ref.as_of_date)
    exact = {(ref.as_of_date, reference_identity(ref)) for ref in references
             if ref.as_of_date == _sheet_disclosure_date(ref.as_of_date)}
    references = [ref for ref in references
                  if ref.as_of_date == _sheet_disclosure_date(ref.as_of_date)
                  or (_sheet_disclosure_date(ref.as_of_date), reference_identity(ref)) not in exact]
    # A file dated the last working day (29 January 2027, a Friday) is that month-end's portfolio for every
    # house, not only for the locators that go through _fetch_dated_records.
    references = [replace(ref, as_of_date=_sheet_disclosure_date(ref.as_of_date)) for ref in references]
    if entry.prefer_site_variants:
        groups = {}
        host = urllib.parse.urlsplit(entry.landing_url).netloc
        for ref in references:
            key = urllib.parse.unquote(urllib.parse.urlsplit(ref.source_url).path.rsplit('/', 1)[-1])
            groups.setdefault(key, []).append(ref)
        references = []
        for variants in groups.values():
            variants.sort(key=lambda ref: urllib.parse.urlsplit(ref.source_url).netloc != host)
            references.append(replace(variants[0], alternatives=tuple(dict.fromkeys(ref.source_url for ref in variants[1:]))))
    single = entry.file_shape is DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET
    # One run never writes more than one disclosure month: a landing page lists years of
    # history (DSP lists 53 zips), and writing all of them would store old data under old
    # dates for every scheme. Take the newest as-of group; fall back to an older group only
    # when the newest produced no file (the caller raises the stale-fallback alert).
    references = _newest_group_first([ref for ref in references if _date_allowed(ref.as_of_date)])
    listed_urls = frozenset(u for ref in references for u in (ref.source_url, *ref.alternatives))
    seen = set()
    yielded_month = None
    for reference in references:
        if reference.source_url in seen:
            continue
        seen.add(reference.source_url)
        if yielded_month is not None and (reference.as_of_date.year, reference.as_of_date.month) != yielded_month:
            continue  # an older month is only a fallback while the newest produced nothing
        if single and yielded_month is not None:
            # One file normally holds every scheme. A further file of the month is opened only while a live
            # fund is still missing, and then only fills gaps: it may be an older version of the first.
            if needs_more is None or not needs_more(reference.as_of_date):
                break
            reference = replace(reference, fill_gaps_only=True, listed_urls=listed_urls)
        if skip_prior and any((u, reference.as_of_date) in skip_prior for u in (reference.source_url, *reference.alternatives)):
            # Already written for that exact month: nothing to do, and an older month
            # must not be tried while the newest listed file is this one.
            yielded_month = (reference.as_of_date.year, reference.as_of_date.month)
            if prior_hits is not None:
                prior_hits.append(reference.source_url)
            continue
        if skip_urls.intersection((reference.source_url, *reference.alternatives)):
            yielded_month = (reference.as_of_date.year, reference.as_of_date.month)
            continue
        error = error_exc = None
        data = None
        quiet_miss = False
        urls = (reference.source_url, *reference.alternatives)
        for index, url in enumerate(urls):
            error = error_exc = None
            try:
                data = await _download_workbook(client, url)
            except (httpx.HTTPError, httpx.InvalidURL, httpx.StreamError) as exc:
                status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
                error, error_exc = f'{type(exc).__name__}: {exc}', exc
                if index + 1 < len(urls):
                    # Another listed copy of the same file exists (Samco: the site's download
                    # route answered 500 on 7 Dec 2026 while media.samcomf.com served the file).
                    continue
                if entry.file_shape is DisclosureFileShape.DETERMINISTIC_TEMPLATE and (
                        status == 500 or _is_missing_object(exc)):
                    quiet_miss = True
                break
            if data is None and index + 1 < len(urls):
                continue  # an HTML page under a workbook name: try the other copy
            break
        if quiet_miss:
            continue
        if data is None:
            cause = _plain_cause(error_exc)
            note = f' {_MISSING_OR_REFUSED_NOTE}' if cause == 'file_not_found' else ''
            _alert(scheme_rows[0].amc_name, 'error',
                   f'cause={cause}{note} file={reference.source_url} {error or "unavailable or invalid workbook"}')
            yield replace(reference, failure=cause)
            continue
        try:
            hint = _downloaded_hint(data, entry, reference.scheme_hint)
        except Exception as exc:
            # Retain the bytes for Parse/archive and continue to later files.
            _alert(scheme_rows[0].amc_name, 'parse_error', f'file={reference.source_url} title: {exc}')
            hint = reference.scheme_hint
        yield LocatedFile(data, url, reference.as_of_date, hint, fill_gaps_only=reference.fill_gaps_only,
                          listed_urls=reference.listed_urls)
        yielded_month = (reference.as_of_date.year, reference.as_of_date.month)
        del data


def _zip_members(data: bytes, amc_name: str):
    # Never materialize every decompressed member (ICICI has 151 workbooks).
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(('.xls', '.xlsx')) or name.endswith('/'):
                continue
            try:
                member_data = archive.read(name)
            except Exception as exc:
                _alert(amc_name, 'parse_error', f'member={name} {type(exc).__name__}: {exc}')
                yield name, None
                continue
            yield name, member_data
            del member_data


def _parse_file(file: LocatedFile, amc_name: str):
    """Yield member name and parsed sheets; an invalid ZIP member cannot stop peers."""
    check_unpacked_size(file.data)
    try:
        sniff_workbook_format(file.data)
    except ValueError:
        if not zipfile.is_zipfile(io.BytesIO(file.data)):
            raise
        parsed_member = False
        for name, data in _zip_members(file.data, amc_name):
            if data is None:
                yield name, [], {'__parse_error__': 'unreadable ZIP member'}
                continue
            try:
                check_unpacked_size(data)
                sheets = parse_workbook(data)
                index_map = read_index_sheet(data)
            except Exception as exc:
                _alert(amc_name, "parse_error", f"member={name} {type(exc).__name__}: {exc}")
                yield name, [], {'__parse_error__': str(exc)}
                continue
            parsed_member = True
            yield name, sheets, index_map
            del data, sheets, index_map
        if not parsed_member:
            raise ValueError("ZIP contains no readable workbook members")
    else:
        # A broken standalone workbook is an AMC error, not an isolated ZIP peer.
        yield file.source_url, parse_workbook(file.data), read_index_sheet(file.data)


async def refresh_portfolio_disclosures(db: Session, today: date | None = None) -> PortfolioDisclosureRefreshResult:
    from app.config import settings
    from app.services.analytics.house_lock import lock_house
    from app.services.analytics import house_alerts
    from app.services.admin import degraded
    from app.models.degraded import DegradedPart
    from sqlalchemy import delete

    global _RAW_ARCHIVE_DISABLED
    _RAW_ARCHIVE_DISABLED = False
    started = time.perf_counter()
    run_started = datetime.now(timezone.utc)  # debt footer e-mails: once per house per disclosure month
    effective_today = today or date.today()
    target = _latest_month_end(today) if today is not None else _latest_month_end()
    token = _RUN_TODAY.set(today)
    amcs_processed = amcs_failed = amcs_not_onboarded = amcs_waiting = schemes_written = 0
    by_hand = 0
    try:
        users = house_alerts.held_by_users(db)
    except Exception:
        db.rollback()
        logger.exception('held_by_users failed')
        degraded.record_degraded('AMC holdings', 'alert_helper_failed', 'All fund houses', 'Could not count users holding funds')
        users = {}

    def report(amc_name: str, cause: str) -> None:
        try:
            house_alerts.report_house('holdings', amc_name, house_alerts.alert_kind(cause),
                house_alerts.house_detail(cause, users.get(amc_name, 0)), today=effective_today)
        except Exception:
            logger.exception('report_house failed')
            degraded.record_degraded('AMC holdings', 'alert_helper_failed', amc_name, 'Could not report the fund house')

    def close(amc_name: str) -> None:
        try:
            lock_house(db, amc_name)
            with db.begin_nested():
                house_alerts.close_house(db, 'holdings', amc_name)
        except Exception:
            logger.exception('close_house failed')
            degraded.record_degraded('AMC holdings', 'alert_helper_failed', amc_name, 'Could not clear the fund house alert')

    def browser_month_missing(amc_name: str, has_month: bool) -> bool:
        if amc_name != 'Bandhan Mutual Fund':
            return not has_month
        schemes = db.query(Scheme).filter_by(amc_name=amc_name, is_active=True).all()
        families = build_families(schemes)
        live_ids = live_scheme_ids(db, families, target)
        written = {sid for (sid,) in db.query(DisclosureBatch.scheme_id).filter_by(
            amc_name=amc_name, as_of_date=target, status=DisclosureBatchStatus.WRITTEN)}
        return any(any(s.id in live_ids and (s.sebi_category or '').startswith('Debt Scheme') for s in f.schemes)
                   and not any(s.id in written for s in f.schemes) for f in families)

    try:
        async with httpx.AsyncClient(event_hooks=client_hooks("portfolio_disclosures"), timeout=_HTTP_TIMEOUT, headers=_HEADERS, follow_redirects=True) as http_client:
            for amc_name, entry in AMC_DISCLOSURE_RESOLVERS.items():
                if entry.kind is DisclosureResolverKind.MANUAL:
                    waiting = db.query(DisclosureBatch).filter_by(amc_name=amc_name, as_of_date=target,
                        status=DisclosureBatchStatus.AWAITING_MANUAL_UPLOAD).count()
                    # Rows of closed funds wait for ever (21 Dec 2026: 54 for HSBC with all its files loaded), so a
                    # house is late only while nothing of the month is saved: the same rule as the due list.
                    has_month = db.query(DisclosureBatch.id).filter_by(amc_name=amc_name, as_of_date=target,
                        status=DisclosureBatchStatus.WRITTEN).first() is not None
                    part = by_person = False
                    if entry.server_browser and has_month:
                        files = dict(db.query(DisclosureBatch.as_of_date, func.count(func.distinct(DisclosureBatch.source_url)))
                                     .filter(DisclosureBatch.amc_name == amc_name, DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
                                             DisclosureBatch.as_of_date.in_([target, target.replace(day=1) - timedelta(days=1)]))
                                     .group_by(DisclosureBatch.as_of_date).all())
                        part = house_alerts.only_part_loaded(files.get(target, 0), files.get(target.replace(day=1) - timedelta(days=1), 0))
                    if settings.server_browser_enabled and entry.server_browser and browser_month_missing(amc_name, has_month):
                        from app.services.analytics.server_browser import BrowserOutcome, visit_house
                        visit = await visit_house(db, amc_name, 'holdings', entry.server_browser, target, effective_today)
                        # Not listed long after the month end usually means the house renamed its file: a person looks.
                        overdue = (visit is not None and visit.outcome is BrowserOutcome.NOT_OUT_YET
                                   and (effective_today - target).days > house_alerts.BROWSER_WAIT_DAYS)
                        by_person = overdue
                        if visit is not None and not overdue:
                            try:
                                if visit.outcome is BrowserOutcome.FILES:
                                    written = 0
                                    from app.services.analytics.portfolio_disclosure_manual import import_manual_files
                                    lock_house(db, amc_name)
                                    db.expire_all()
                                    saved = db.query(DisclosureBatch).filter_by(amc_name=amc_name, as_of_date=target,
                                        status=DisclosureBatchStatus.WRITTEN).all()
                                    if browser_month_missing(amc_name, bool(saved)):
                                        # The Bandhan file may fill debt gaps beside an equity upload;
                                        # an upload of debt while the browser ran keeps priority.
                                        protected_debt = any((batch.source_url or '').startswith('manual:i') and
                                            (db.get(Scheme, batch.scheme_id).sebi_category or '').startswith('Debt Scheme')
                                            for batch in saved)
                                        # Funds the upload left out are for a person: reported below.
                                        by_person = protected_debt
                                        has_month = bool(saved)
                                        imported = (None if protected_debt else
                                            import_manual_files(db, amc_name, visit.files, as_of=target, today=effective_today))
                                        if imported is not None:
                                            written = imported['schemes_written']
                                            if not written:
                                                raise ValueError('No funds loaded')
                                    await commit_off_loop(db)
                                    if not by_person:
                                        schemes_written += written
                                        close(amc_name)
                                        await commit_off_loop(db)
                                        amcs_processed += 1
                                elif visit.outcome is BrowserOutcome.REFUSED:
                                    amcs_failed += 1
                                    report(amc_name, 'http_403')
                                elif visit.outcome is BrowserOutcome.CHANGED:
                                    amcs_failed += 1
                                    report(amc_name, 'no_file_found')
                                else:
                                    amcs_waiting += 1
                            except Exception:
                                db.rollback()
                                amcs_failed += 1
                                report(amc_name, 'unreadable_file')
                                continue
                            if not by_person:
                                continue
                    if part or by_person or (waiting and not has_month):
                        by_hand += 1
                        report(amc_name, 'manual_upload_pending')
                    else:
                        close(amc_name)
                    await commit_off_loop(db)
                    if _alert_due(effective_today):
                        waiting = db.query(DisclosureBatch).filter_by(amc_name=amc_name, as_of_date=target,
                            status=DisclosureBatchStatus.AWAITING_MANUAL_UPLOAD).count()
                        if waiting:
                            _alert(amc_name, 'manual_upload_pending', f'waiting={waiting}')
                    continue
                if not _is_locate_implemented(entry):
                    amcs_not_onboarded += 1
                    continue
                try:
                    scheme_rows = db.query(Scheme).filter_by(amc_name=amc_name, is_active=True).all()
                    if not scheme_rows:
                        _alert(amc_name, 'zero_schemes_matched',
                               'registry key has no scheme_master rows (has AMFI renamed this fund house?)')
                        amcs_failed += 1
                        _outcome(amc_name, 'failed', 'name_not_in_scheme_master', target, 0)
                        report(amc_name, 'name_not_in_scheme_master')
                        continue
                    families = build_families(scheme_rows)
                    live_ids = live_scheme_ids(db, families, target)
                    families = disclosure_families(families, live_ids)
                    def needs_more(listed_for: date) -> bool:
                        # Only for the month-end being collected. Last month's list would answer "yes" every day
                        # until the new month is out, and a mid-month file would be saved as a second portfolio.
                        if listed_for != target:
                            return False
                        written_ids = {sid for (sid,) in db.query(DisclosureBatch.scheme_id).filter_by(
                            amc_name=amc_name, as_of_date=target, status=DisclosureBatchStatus.WRITTEN)}
                        return any(any(s.id in live_ids for s in f.schemes)
                                   and not any(s.id in written_ids for s in f.schemes) for f in families)
                    if _by_hand_scheme_ids(db, amc_name, target) and not needs_more(target):
                        amcs_processed += 1  # a person loaded the whole month: no request to the house
                        _outcome(amc_name, 'up_to_date', 'nothing_new', target, 0)
                        close(amc_name)
                        await commit_off_loop(db)
                        continue
                    skip_urls = _written_source_urls(db, amc_name, target)
                    files_seen = written_this_amc = 0
                    failed = False
                    newest = None
                    failed_newest = None
                    unmatched_names = []
                    skip_prior = _written_prior_months(db, amc_name, target)
                    prior_hits: list[str] = []
                    failure_causes: list[str] = []
                    _UNDATED_LISTING.set(False)
                    async for file in _iter_located_files(http_client, entry, scheme_rows, skip_urls, skip_prior, prior_hits, needs_more):
                        files_seen += 1
                        newest = max(newest or file.as_of_date, file.as_of_date)
                        if file.data is None:
                            failed = True
                            failure_causes.append(file.failure or 'download_failed')
                            failed_newest = max(failed_newest or file.as_of_date, file.as_of_date)
                            del file
                            continue
                        await asyncio.to_thread(
                            save_raw_disclosure,
                            re.sub(r'[^a-z0-9]+', '-', amc_name.lower()).strip('-'),
                            file.as_of_date,
                            urllib.parse.unquote(urllib.parse.urlsplit(file.source_url).path.rsplit('/', 1)[-1]),
                            file.data,
                        )
                        if file.as_of_date < target and _alert_due(effective_today):
                            _alert(amc_name, 'stale_fallback', f'target={target} used={file.as_of_date}')
                        file_failed = False
                        failed_batches = []
                        good_batches = 0
                        written_this_file = 0
                        lock_house(db, amc_name)
                        db.expire_all()
                        by_hand_ids = _by_hand_scheme_ids(db, amc_name, file.as_of_date)
                        sheet_date_alerted = False
                        try:
                            match_plan = _plan_matches(file, amc_name, families, _parse_file(file, amc_name), file_shape=entry.file_shape)
                            with db.begin_nested():
                                for member, sheets, index_map in _parse_file(file, amc_name):
                                    if '__parse_error__' in index_map:
                                        file_failed = True
                                    for sheet in sheets:
                                        if sheet.error:
                                            file_failed = True
                                            _alert(amc_name, 'parse_error', f'file={member} sheet={sheet.sheet_name} {sheet.error}')
                                        if not sheet.holdings:
                                            continue
                                        if sheet.as_on is not None and not sheet_date_alerted:
                                            first = _sheet_disclosure_date(sheet.as_on)
                                            if first != file.as_of_date:
                                                _alert(amc_name, 'sheet_date_differs', f'file={file.source_url} sheet={first} file_date={file.as_of_date}')
                                                sheet_date_alerted = True
                                        parse_errors = ([{'file': member, 'sheet': sheet.sheet_name, 'error': sheet.error}]
                                                        if sheet.error else None)
                                        match_key = sheet.scheme_title or file.scheme_hint or index_map.get(sheet.sheet_name, sheet.sheet_name)
                                        match = match_plan.get((member, sheet.sheet_name))
                                        if match is None:
                                            if match_key not in unmatched_names and len(unmatched_names) < 5:
                                                unmatched_names.append(match_key)
                                            continue
                                        family, method, confidence = match
                                        if any(s.id in by_hand_ids for s in family.schemes):
                                            continue
                                        # FAILED too, while the file that failed is still listed: an older version must not
                                        # stand in for it. This same file, a replaced one or a by-hand load does not block,
                                        # or a fund that failed once could never recover this month.
                                        if file.fill_gaps_only and (
                                                not any(s.id in live_ids for s in family.schemes) or db.query(DisclosureBatch).filter(
                                                DisclosureBatch.scheme_id.in_([s.id for s in family.schemes]),
                                                DisclosureBatch.as_of_date == file.as_of_date,
                                                or_(DisclosureBatch.status == DisclosureBatchStatus.WRITTEN, and_(
                                                    DisclosureBatch.status == DisclosureBatchStatus.FAILED,
                                                    DisclosureBatch.source_url.in_(file.listed_urls - {file.source_url})))).first()):
                                            continue
                                        written_this_file += write_disclosure_batch(db, family, file.as_of_date,
                                            amc_name, file.source_url, sheet.holdings, method, confidence,
                                            parse_errors=parse_errors, declared_total=sheet.declared_total,
                                            footer=sheet.footer)
                                        batches = db.query(DisclosureBatch).filter(
                                            DisclosureBatch.scheme_id.in_([scheme.id for scheme in family.schemes]),
                                            DisclosureBatch.as_of_date == file.as_of_date).all()
                                        for batch in batches:
                                            if batch_failed(batch):
                                                file_failed = True
                                                failed_batches.append(batch)
                                            else:
                                                good_batches += 1
                                        if any(batch_failed(batch) for batch in batches):
                                            _alert(amc_name, 'failed_sum_check', f'file={file.source_url} sheet={sheet.sheet_name}')
                        except Exception as exc:
                            file_failed = True
                            written_this_file = 0
                            failed_batches = []
                            failed = True
                            failure_causes.append('unreadable_file')
                            _alert(amc_name, 'error', f'cause=unreadable_file file={file.source_url} {type(exc).__name__}: {exc}'[:300])
                        if failed_batches:
                            location = archive_failed_file(file.data, amc_name, file.as_of_date,
                                urllib.parse.unquote(urllib.parse.urlsplit(file.source_url).path.rsplit('/', 1)[-1]))
                            for batch in failed_batches:
                                batch.raw_file_reference = location
                        if failed_batches and not good_batches:
                            # Nothing in the file could be used; without this the log says "nothing new".
                            failed = True
                            failure_causes.append('failed_sum_check')
                        # Per file: keeps the link to a failed file, and frees the house while the next file downloads.
                        await commit_off_loop(db)
                        written_this_amc += written_this_file
                        del file
                    if unmatched_names:
                        _alert(amc_name, 'unmatched_scheme', ' | '.join(unmatched_names))
                    waiting = False
                    # A by-hand load of part of the month must not hide that the house's own file is missing.
                    if not files_seen and all(url.startswith('manual:') for url in skip_urls):
                        if prior_hits:
                            # Last month's file is already stored and the new month is not out yet:
                            # a quiet no-op, with the late-file alert only on days 10 and 20.
                            if _alert_due(effective_today):
                                _alert(amc_name, 'target_month_not_published', f'target={target}')
                        elif effective_today <= _publication_due(entry, target):
                            # SEBI gives fund houses 10 days after month-end. Before that, "no
                            # file for the month yet" is normal, not a failure (most of the 33
                            # "failed" houses of the 7 Dec 2026 run were this).
                            waiting = True
                        else:
                            failed = True
                            cause = 'date_not_readable' if _UNDATED_LISTING.get() else 'no_file_found_after_deadline'
                            failure_causes.append(cause)
                            if cause == 'date_not_readable':
                                _alert(amc_name, 'error', 'cause=date_not_readable')
                            if _alert_due(effective_today):
                                _alert(amc_name, 'no_file_found',
                                       f"{entry.landing_url or entry.url_template or ''} {_MISSING_OR_REFUSED_NOTE}")
                    if (entry.kind is DisclosureResolverKind.WAYBACK_LOCATE and newest
                            and newest < target and _alert_due(effective_today)):
                        _alert(amc_name, 'stale_wayback_capture', f'newest={newest}')
                    if not failed and not waiting:
                        if db.query(DisclosureBatch).filter_by(amc_name=amc_name, as_of_date=target,
                                status=DisclosureBatchStatus.WRITTEN).first():
                            close(amc_name)
                        else:
                            report(amc_name, 'target_month_not_published')
                    await commit_off_loop(db)
                    if written_this_amc and newest:
                        for line in debt_house_alerts(db, amc_name, newest, since=run_started):
                            _alert("ALL", "debt_columns", line)
                    schemes_written += written_this_amc
                    if failed:
                        amcs_failed += 1
                        _outcome(amc_name, 'failed', _summarise_causes(failure_causes), target, written_this_amc)
                        cause = min(set(failure_causes), key=lambda c: (-failure_causes.count(c), c)) if failure_causes else 'parse_or_code_error'
                        report(amc_name, cause)
                    elif waiting:
                        amcs_waiting += 1
                        _outcome(amc_name, 'waiting', 'target_month_not_published_yet', target, 0)
                    else:
                        amcs_processed += 1
                        _outcome(amc_name, 'written' if written_this_amc else 'up_to_date',
                                 'ok' if written_this_amc else 'nothing_new', target, written_this_amc)
                except Exception as exc:
                    db.rollback()
                    cause = _plain_cause(exc)
                    _alert(amc_name, 'error', f'cause={cause} {type(exc).__name__}: {exc}'[:300])
                    amcs_failed += 1
                    _outcome(amc_name, 'failed', cause, target, 0)
                    report(amc_name, cause)
    finally:
        _RUN_TODAY.reset(token)
    if _RAW_ARCHIVE_DISABLED:
        degraded.record_degraded('AMC holdings', 'storage_failed', 'All fund houses', 'The original files could not be kept')
    else:
        db.execute(delete(DegradedPart).where(DegradedPart.feature == 'AMC holdings',
            DegradedPart.kind == 'storage_failed', DegradedPart.scope_key == 'All fund houses'))
        degraded._last_written.pop(('AMC holdings', 'storage_failed', 'All fund houses'), None)
    await commit_off_loop(db)
    return PortfolioDisclosureRefreshResult(
        success=not (amcs_failed and not (amcs_processed or amcs_waiting)), amcs_processed=amcs_processed, amcs_failed=amcs_failed,
        amcs_not_onboarded=amcs_not_onboarded, schemes_written=schemes_written,
        seconds=round(time.perf_counter() - started, 1), amcs_waiting=amcs_waiting, by_hand=by_hand,
    )
