"""AMFI TER (Total Expense Ratio) bulk ingestion — PRD-04 FR-10/FR-11.

AMFI republishes TER daily for the current reference month, one row per
scheme covering both Direct and Regular plans (`R_TER`/`D_TER`). Each row
has a `Scheme_Name` and SEBI's scheme code (`NSDLSchemeCode`) but no AMFI
code or ISIN. A scheme is linked once to that code by an exact cleaned name
(`schemes.ter_scheme_code`), then joined by code every month, never fuzzy
(8 Oct). Fuzzy matching assigned
Kotak Business Cycle Fund Tata's TER when Kotak hadn't filed that month.
The stored link also survives a renamed fund in the TER feed.

Unlike `dashboard/nav.py`'s per-scheme on-demand fetch, this is a bulk
endpoint — one month's data covers every scheme at once — so
`refresh_ter_data` pulls the whole month once and matches it against every
locally-known scheme with a resolved Direct/Regular plan in a single pass,
rather than one HTTP round-trip per scheme.

Live-verified 2026-08-14: `populate-te-rdata-revised` actually wraps each
page's rows in `{"data": [...], "meta": {"page", "pageSize", "total",
"pageCount"}}`, not a bare list as originally assumed — treating the
envelope itself as the row list silently iterated over its two string dict
keys ("data", "meta") instead of any real row. That was the true root cause
of the "stray non-dict row" `AttributeError` this module was first patched
around (the `isinstance` guard now in `_rows_by_code`); the guard made the
symptom stop crashing, but until `_fetch_ter_rows` was fixed to unwrap the
envelope, every scheme's TER silently stayed unmatched (0 real rows, only
2 bogus "rows" per page). `TER_Date` is also an ISO-8601 datetime with a
"Z" suffix on this live endpoint (e.g. "2026-08-01T00:00:00.000Z"), not the
"DD-Mon-YYYY"/"YYYY-MM-DD" formats `_parse_amfi_date` originally targeted.
"""

from __future__ import annotations

import asyncio
import io
import logging
import re
import uuid
import time
import zipfile
import zlib
from dataclasses import dataclass
from functools import lru_cache
from datetime import date, datetime, timezone
from decimal import Decimal

import httpx
import openpyxl
from openpyxl.utils.exceptions import InvalidFileException
from app.services.admin import degraded

from app.services.source_watch.hooks import client_hooks
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from app.db.session import commit_off_loop
from app.models.enums import PlanNameVariant, SchemePlanType
from app.models.reference import Scheme, SchemeTer

logger = logging.getLogger(__name__)

AMFI_TER_MONTH_URL = "https://www.amfiindia.com/api/populate-ter-month"
AMFI_TER_DATA_URL = "https://www.amfiindia.com/api/populate-te-rdata-revised"
AMFI_TER_REFERER = "https://www.amfiindia.com/ter-of-mf-schemes"

_ATTEMPTS = 4
_RESOLVED_PLAN_VARIANTS = (PlanNameVariant.DIRECT, PlanNameVariant.REGULAR)

# Waits out a 429, at most five minutes at a time.
_sleep = asyncio.sleep


def _current_financial_year(today: date) -> str:
    """AMFI's financial year runs April-March, e.g. "2025-2026" covers
    2025-04-01 through 2026-03-31."""
    start_year = today.year if today.month >= 4 else today.year - 1
    return f"{start_year}-{start_year + 1}"


@lru_cache(maxsize=65536)
def _normalize_scheme_name(name: str) -> str:
    s = name.upper()
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _parse_amfi_date(raw: str) -> date:
    # AMFI's own site uses "DD-Mon-YYYY" elsewhere (e.g. NAVAll.txt's
    # "07-Aug-2026") but this specific JSON API's TER_Date is actually an
    # ISO-8601 datetime with milliseconds and a "Z" suffix (live-verified
    # 2026-08-14, e.g. "2026-08-01T00:00:00.000Z") — try that first, with
    # the two originally-assumed formats kept as fallbacks in case AMFI
    # changes shape again rather than assume and silently misorder.
    if raw.endswith("Z"):
        raw_iso = raw[:-1] + "+00:00"
        try:
            return datetime.fromisoformat(raw_iso).date()
        except ValueError:
            pass
    for fmt in ("%d-%b-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized AMFI TER_Date format: {raw!r}")


# Live-verified 2026-08-25: a colleague's `ReadTimeout` here wasn't AMFI
# being slow -- it was this process's OWN event loop stalling. Sync
# SQLAlchemy `db.commit()` calls elsewhere (e.g. `nav.py`'s
# `warm_nav_history`) run directly inside `async def`s with no thread
# offload, so a slow-disk commit (measured 63-66s live on that machine,
# see `nav.py`'s "57x slower on WSL DrvFs" note) freezes the whole loop --
# including an in-flight AMFI page request already waiting on its socket,
# which then blows a 30s client-side timeout even though AMFI answered
# fine. One page timing out fails the *entire* refresh_ter_data batch
# (unlike nav.py's per-scheme degrade), so this
# client gets real margin against an observed stall rather than matching
# nav.py's 30s.
_TER_HTTP_TIMEOUT = 90.0


async def _fetch_latest_ter_month(financial_year: str) -> str | None:
    async with httpx.AsyncClient(event_hooks=client_hooks("amfi_ter"), timeout=_TER_HTTP_TIMEOUT) as client:
        resp = await client.get(
            AMFI_TER_MONTH_URL, params={"year": financial_year}, headers={"Referer": AMFI_TER_REFERER}
        )
        resp.raise_for_status()
        months = resp.json()

    if not months:
        return None
    # MonthNumber is "MM-YYYY" — lexicographic sort orders month before
    # year, so parse before taking the max.
    parsed = [(datetime.strptime(m["MonthNumber"], "%m-%Y"), m["MonthNumber"]) for m in months]
    return max(parsed, key=lambda t: t[0])[1]


# The workbook's column titles (checked 29 Dec 2026, equal to the JSON feed's
# values on 336 rows), under the key names the JSON feed uses.
_COLUMNS = {
    'NSDLSchemeCode': 'NSDL Scheme Code', 'Scheme_Name': 'Scheme Name', 'TER_Date': 'TER Date',
    'R_TER': 'Regular Plan - Total TER (%)', 'D_TER': 'Direct Plan - Total TER (%)',
}


def _read_workbook(content: bytes) -> list[dict]:
    """The rows of AMFI's Excel download. ValueError for anything else: a block
    page, a truncated file or a renamed column must not look like "no ratios"."""
    try:
        book = openpyxl.load_workbook(io.BytesIO(content), read_only=True)
        return _read_rows(book)
    # Rows are read lazily, so damage can show up there too (SyntaxError covers the XML parser's).
    except (zipfile.BadZipFile, InvalidFileException, KeyError, OSError, SyntaxError, zlib.error) as exc:
        raise ValueError('The TER download is not a readable Excel file') from exc


def _read_rows(book) -> list[dict]:
    try:
        sheet = book.worksheets[0]
        sheet.reset_dimensions()  # AMFI's file understates its own size
        lines = sheet.iter_rows(values_only=True)
        header = list(next(lines, ()))
        where = {key: header.index(title) for key, title in _COLUMNS.items()}  # ValueError if renamed
        rows = []
        for line in lines:
            row = {key: line[at] if at < len(line) else None for key, at in where.items()}
            if not row['NSDLSchemeCode'] or not row['Scheme_Name']:
                continue  # blank and disclaimer lines under the table
            if isinstance(row['TER_Date'], datetime):
                row['TER_Date'] = row['TER_Date'].date().isoformat()
            rows.append(row)
        return rows
    finally:
        book.close()


async def _fetch_ter_rows(month: str) -> list[dict]:
    """The whole month in one request, the site's own "download Excel".

    The paged JSON feed was used until 29 Dec 2026. AMFI caps its pages at 100
    rows (one row per scheme per day, so about 590 pages late in a month) and
    rate-limits them, so a run could not read them all."""
    async with httpx.AsyncClient(event_hooks=client_hooks("amfi_ter"), timeout=_TER_HTTP_TIMEOUT) as client:
        for attempt in range(_ATTEMPTS):
            last = attempt == _ATTEMPTS - 1
            try:
                response = await client.get(
                    AMFI_TER_DATA_URL,
                    params={'MF_ID': 'All', 'Month': month, 'strCat': -1, 'strType': -1, 'excel': 'true'},
                    headers={'Referer': AMFI_TER_REFERER},
                )
            except httpx.TransportError:  # a slow or dropped reply, not a refusal
                if last:
                    raise
                await _sleep(60)
                continue
            if response.status_code != 429 or last:
                break
            try:
                delay = int(response.headers.get('Retry-After', '60'))
            except ValueError:
                delay = 60
            await _sleep(min(max(delay, 1), 300))
        response.raise_for_status()
    return await asyncio.to_thread(_read_workbook, response.content)


# How a scheme got its TER code: by an exact cleaned name (the job) or by hand.
# The job never replaces a manual entry (8 Oct).
TER_LINK_EXACT = "exact_name"
TER_LINK_MANUAL = "manual"


def _compact_key(name: str) -> str:
    """Upper-cased name with spaces and punctuation removed, so "Navi NiftyIT"
    and "Navi Nifty IT" agree. Parenthesised text is kept: "(Segregated -
    06032020)" is a different fund from the main one (8 Oct review)."""
    return re.sub(r"[^A-Z0-9]", "", name.upper())


def _rows_by_code(rows: list[dict]) -> dict[str, dict]:
    """Latest-dated row per SEBI scheme code. A row without a code is never
    used: it can't be linked or joined (8 Oct review)."""
    latest: dict[str, tuple[date, dict]] = {}
    for row in rows:
        if not isinstance(row, dict) or not row.get("NSDLSchemeCode") or not row.get("Scheme_Name"):
            continue
        try:
            row_date = _parse_amfi_date(row["TER_Date"])
        except (KeyError, ValueError, TypeError):
            continue  # a malformed row is skipped, never fatal (8 Oct re-review)
        code = row["NSDLSchemeCode"]
        if code not in latest or row_date > latest[code][0]:
            latest[code] = (row_date, row)
    return {code: row for code, (_, row) in latest.items()}


def _ter_value(scheme: Scheme, row: dict | None) -> Decimal | None:
    """The scheme's TER from its linked row, or None for "checked, no usable TER"."""
    if row is None:
        return None
    plan = scheme.plan_type or scheme.plan_name_variant
    raw_value = row["R_TER"] if plan.value == "regular" else row["D_TER"]
    if raw_value in (None, ""):
        return None
    ter_value = Decimal(str(raw_value))
    # AMFI uses a literal 0 for "no plan of this type", never a real 0.00% TER.
    return None if ter_value == 0 else ter_value


def _upsert_scheme_ter(db: Session, existing: dict[uuid.UUID, SchemeTer], scheme_id: uuid.UUID,
                       reference_period: date, ter_value: Decimal) -> None:
    row = existing.get(scheme_id)
    if row is not None:
        row.ter_value = ter_value
    else:
        existing[scheme_id] = row = SchemeTer(scheme_id=scheme_id, reference_period=reference_period, ter_value=ter_value)
        db.add(row)


def _mark_checked_no_match(db: Session, existing: dict[uuid.UUID, SchemeTer], scheme_id: uuid.UUID,
                           reference_period: date) -> None:
    """"Checked this month, no usable TER": a NULL row, never a stale value.
    Clears any value saved earlier this month, including the wrong fuzzy
    matches the 7 Oct staging run saved (8 Oct)."""
    row = existing.get(scheme_id)
    if row is None:
        existing[scheme_id] = row = SchemeTer(scheme_id=scheme_id, reference_period=reference_period, ter_value=None)
        db.add(row)
    else:
        row.ter_value = None


@dataclass(frozen=True)
class TerRefreshResult:
    success: bool
    month: str | None = None
    schemes: int = 0
    matched: int = 0
    no_match: int = 0
    new_links: int = 0
    seconds: float = 0.0
    reason: str | None = None


async def refresh_ter(db: Session, month: str | None = None) -> TerRefreshResult:
    """Fetch a TER month (the latest published one, or `month`) and upsert `scheme_ter` for
    every locally-known scheme linked to a code by exact cleaned name, with a
    resolved Direct/Regular plan (`R_TER` for REGULAR, `D_TER` for
    DIRECT — `Scheme_Name` is plan-generic, one row covers both plans;
    UNRESOLVED-plan schemes are skipped, since which column applies can't
    be known). Never fuzzy: a missing link or code clears this month's TER.
    `month` ("MM-YYYY") processes that month instead of the latest one; the
    deploy rebuilds last month first, whose feed is complete (8 Oct).
    Returns success=False on any fetch failure or empty result — same
    degrade-gracefully posture as `nav.py`/`arn_lookup.py`: a transient
    AMFI outage must never crash a request, callers fall back to whatever
    is already cached."""
    started = time.perf_counter()
    financial_year = _current_financial_year(date.today())
    try:
        if month is None:
            month = await _fetch_latest_ter_month(financial_year)
        if month is None:
            return TerRefreshResult(success=False, reason="no months returned")
        rows = await _fetch_ter_rows(month)
    except (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError) as exc:
        logger.warning("refresh_ter_data: fetch failed: %r", exc)
        return TerRefreshResult(success=False, month=month, reason="could not read expense ratios")
    if not rows:
        logger.warning("refresh_ter_data: AMFI returned no rows for month %s", month)
        return TerRefreshResult(success=False, month=month, reason="no expense ratio rows returned")

    by_code = _rows_by_code(rows)
    if not by_code:
        # No usable SEBI code in the whole feed (a format change): writing
        # would clear every scheme's TER for the month (final review, 8 Oct).
        logger.warning("refresh_ter_data: no rows with a SEBI scheme code for month %s", month)
        return TerRefreshResult(success=False, month=month, reason="no rows with a scheme code")
    codes_by_key: dict[str, set[str]] = {}
    for code, row in by_code.items():
        codes_by_key.setdefault(_compact_key(row["Scheme_Name"]), set()).add(code)
    month_num, year_num = month.split("-")
    reference_period = date(int(year_num), int(month_num), 1)

    schemes = db.query(Scheme).filter(or_(
        Scheme.plan_type.in_((SchemePlanType.DIRECT, SchemePlanType.REGULAR)),
        and_(Scheme.plan_type.is_(None), Scheme.plan_name_variant.in_(_RESOLVED_PLAN_VARIANTS)),
    )).all()
    existing = {row.scheme_id: row for row in
                db.query(SchemeTer).filter(SchemeTer.reference_period == reference_period).all()}
    planned: list[tuple[Scheme, str | None, Decimal | None]] = []
    projected = {key: row.ter_value for key, row in existing.items()}
    for scheme in schemes:
        code = scheme.ter_scheme_code
        key = _compact_key(scheme.base_name) if scheme.base_name else ""
        if code is None and scheme.ter_link_source != TER_LINK_MANUAL and key:
            codes = codes_by_key.get(key, set())
            if len(codes) == 1:
                code = next(iter(codes))
        value = _ter_value(scheme, by_code.get(code)) if code else None
        planned.append((scheme, code, value))
        projected[scheme.id] = value
    # Direct and Regular come from two columns, so each is counted by itself: one emptied column
    # must not hide behind the other, still good one.
    plan_of = {scheme.id: (scheme.plan_type or scheme.plan_name_variant).value for scheme in schemes}
    reason = None
    for plan in set(plan_of.values()):
        saved = sum(bool(row.ter_value) for key, row in existing.items() if plan_of.get(key) == plan)
        remaining = sum(value is not None for key, value in projected.items() if plan_of.get(key) == plan)
        if remaining * 2 < saved:
            reason = f"would leave {remaining} of {saved} saved ratios for {reference_period:%Y-%m}; kept the old ones"
            break
    if reason is None and any(code in by_code for _, code, _ in planned) and not any(
            value is not None for value in projected.values()):
        reason = f"no ratio could be read for {reference_period:%Y-%m}"  # e.g. both columns empty in a new month
    if reason:
        degraded.record_degraded("Expense ratios", "incomplete", month, reason)
        return TerRefreshResult(success=False, month=month, reason=reason)
    now = datetime.now(timezone.utc)
    matched = no_match = new_links = 0
    for scheme, code, ter_value in planned:
        # A manual entry (even "deliberately no code") is never touched.
        if scheme.ter_scheme_code is None and code is not None:
            scheme.ter_scheme_code = code
            scheme.ter_link_source = TER_LINK_EXACT
            scheme.ter_linked_at = now
            new_links += 1
        if ter_value is None:
            _mark_checked_no_match(db, existing, scheme.id, reference_period)
            no_match += 1
        else:
            _upsert_scheme_ter(db, existing, scheme.id, reference_period, ter_value)
            matched += 1

    await commit_off_loop(db)
    return TerRefreshResult(success=True, month=month, schemes=len(schemes), matched=matched,
                            no_match=no_match, new_links=new_links, seconds=round(time.perf_counter() - started, 1))


async def refresh_ter_data(db: Session) -> bool:
    return (await refresh_ter(db)).success
