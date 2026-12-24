"""NSE Indices benchmark history — PRD-04 FR-8/FR-9. On-demand per-index
fetch-and-cache, mirroring `dashboard/nav.py`'s split between an async
fetch-and-cache step and a sync, cache-only lookup — the lookup side gets
called many times per XIRR computation (once per transaction date), the
fetch side only once per (index, date range).

**Correction to `TDD-Unifolio.md`:** the TDD documents this endpoint as
`POST .../Backpage.aspx/getHistoricaldatatabletoString`. That path is
stale (returns a generic ASP.NET error page). The working path below, the
`Trading_Index_Name` mapping, and the `HistoricalDate` response format
(`"10 Aug 2026"`, i.e. `%d %b %Y`) were all confirmed with live requests
this session — not assumed. `liveindexsa.niftyindices.com` must not be
used for this POST (confirmed HTTP 405 there).
"""

from __future__ import annotations

import asyncio
import json
import logging
from bisect import bisect_right
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

import httpx

from app.services.source_watch.hooks import client_hooks
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.session import commit_off_loop
from app.models.enums import BenchmarkIndex, BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics.benchmark_registry import get_index, registered_index

logger = logging.getLogger(__name__)

_index_level_memory: ContextVar[dict[tuple[str, BenchmarkReturnType], tuple[list[date], list[Decimal]]] | None] = ContextVar(
    "index_level_memory", default=None,
)


@contextmanager
def index_level_memory() -> Iterator[None]:
    token = _index_level_memory.set({})
    try:
        yield
    finally:
        _index_level_memory.reset(token)

NSE_INDICES_URL = "https://www.niftyindices.com/BackPage/getHistoricaldatatabletoString"
NSE_TRI_URL = "https://www.niftyindices.com/BackPage/getTotalReturnIndexString"
# The site drops requests with no User-Agent at all — any normal browser UA works.
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# Static — only eight members, no need to fetch IndexMapping.json at runtime.
_TRADING_INDEX_NAME: dict[BenchmarkIndex, str] = {
    BenchmarkIndex.NIFTY_50: "Nifty 50",
    BenchmarkIndex.NIFTY_500: "Nifty 500",
    BenchmarkIndex.NIFTY_LARGEMIDCAP_250: "NIFTY LARGEMID250",
    BenchmarkIndex.NIFTY_MIDCAP_150: "Nifty Midcap 150",
    BenchmarkIndex.NIFTY_NEXT_50: "Nifty Next 50",
    BenchmarkIndex.NIFTY_SMALLCAP_250: "Nifty Smallcap 250",
    BenchmarkIndex.NIFTY_100: "Nifty 100",
    BenchmarkIndex.NIFTY_200: "Nifty 200",
}


# The name NSE echoes back when it differs from the name the request must carry (seen on the VM, 3 Nov 2026).
_ECHO_ALIASES: dict[BenchmarkIndex, tuple[str, ...]] = {
    BenchmarkIndex.NIFTY_LARGEMIDCAP_250: ("NIFTY LargeMidcap 250",),
}


def _validate_echo(index: str, entry: dict, field: str, expected_name: str) -> None:
    echo = entry.get(field)
    # Older saved responses for the legacy eight had no identity column.
    # Validate it whenever supplied; for new keys it is mandatory.
    if echo is None and index in _TRADING_INDEX_NAME:
        return
    accepted = {expected_name.casefold(), *(a.casefold() for a in _ECHO_ALIASES.get(index, ()))}
    if not isinstance(echo, str) or echo.strip().casefold() not in accepted:
        raise ValueError(f"NSE response index name does not match {expected_name}")


def _positive_level(value: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("NSE response level must be a decimal string")
    level = Decimal(value)
    if not level.is_finite() or level <= 0:
        raise ValueError("NSE response level must be positive and finite")
    return level


async def _fetch_index_history(index: str, start_date: date, end_date: date, *, nse_name: str | None = None) -> list[tuple[date, Decimal]]:
    trading_name = nse_name if nse_name is not None else get_index(index).nse_name
    cinfo = json.dumps(
        {
            "name": trading_name,
            "startDate": start_date.strftime("%d-%b-%Y"),
            "endDate": end_date.strftime("%d-%b-%Y"),
            "indexName": trading_name,
        }
    )
    # Deliberately NOT following redirects here. A live curl confirmed the
    # only redirect this endpoint issues is http-to-https (301, same host
    # and path) -- moot since NSE_INDICES_URL is already hardcoded https.
    # If NSE ever *does* redirect this POST, httpx's browser-compatible
    # redirect handling converts it to a bodyless GET, dropping the
    # `cinfo` payload that selects the index/date range -- following it
    # could silently cache the wrong index's data under the requested
    # `BenchmarkIndex` key, which is worse than the current graceful
    # degrade-to-stale-cache behavior on any unexpected response shape.
    async with httpx.AsyncClient(event_hooks=client_hooks("nse_indices"), timeout=30.0) as client:
        resp = await client.post(NSE_INDICES_URL, json={"cinfo": cinfo}, headers={"User-Agent": _USER_AGENT})
        resp.raise_for_status()
        payload = resp.json()

    rows: list[tuple[date, Decimal]] = []
    if not isinstance(payload, list):
        raise ValueError("NSE response is not a list")
    for entry in payload:
        if not isinstance(entry, dict):
            raise ValueError("NSE response row is not an object")
        _validate_echo(index, entry, "INDEX_NAME", trading_name)
        parsed_date = datetime.strptime(entry["HistoricalDate"], "%d %b %Y").date()
        if not (start_date <= parsed_date <= end_date):
            raise ValueError(
                f"NSE response date {parsed_date} outside requested range {start_date}..{end_date}"
            )
        rows.append((parsed_date, _positive_level(entry["CLOSE"])))
    return rows


async def _fetch_tri_history(index: str, start_date: date, end_date: date, *, nse_name: str | None = None) -> list[tuple[date, Decimal]]:
    """Mirrors _fetch_index_history exactly (same cinfo request shape, same
    host, same date-range validation) -- confirmed live 2026-10-08 that
    applying this codebase's own /BackPage/ casing fix (already proven for
    the price-return endpoint) to the TRI path works on the first try.
    Reads TotalReturnsIndex (the gross TRI value, universally present) and
    deliberately ignores NTR_Value (the net-of-withholding-tax variant,
    confirmed blank "-" for sector/style indices -- not needed for this
    attribute's dividend-reinvestment comparison use case)."""
    trading_name = nse_name if nse_name is not None else get_index(index).nse_name
    cinfo = json.dumps(
        {
            "name": trading_name,
            "startDate": start_date.strftime("%d-%b-%Y"),
            "endDate": end_date.strftime("%d-%b-%Y"),
            "indexName": trading_name,
        }
    )
    async with httpx.AsyncClient(event_hooks=client_hooks("nse_indices"), timeout=30.0) as client:
        resp = await client.post(NSE_TRI_URL, json={"cinfo": cinfo}, headers={"User-Agent": _USER_AGENT})
        resp.raise_for_status()
        payload = resp.json()

    rows: list[tuple[date, Decimal]] = []
    if not isinstance(payload, list):
        raise ValueError("NSE TRI response is not a list")
    for entry in payload:
        if not isinstance(entry, dict):
            raise ValueError("NSE TRI response row is not an object")
        _validate_echo(index, entry, "Index Name", trading_name)
        parsed_date = datetime.strptime(entry["Date"], "%d %b %Y").date()
        if not (start_date <= parsed_date <= end_date):
            raise ValueError(
                f"NSE TRI response date {parsed_date} outside requested range {start_date}..{end_date}"
            )
        rows.append((parsed_date, _positive_level(entry["TotalReturnsIndex"])))
    return rows


async def _upsert_index_history(
    db: Session, index: str, return_type: BenchmarkReturnType, rows: list[tuple[date, Decimal]]
) -> None:
    existing_dates = {
        d for (d,) in db.query(BenchmarkIndexHistory.date)
        .filter_by(index_name=index, return_type=return_type)
        .all()
    }
    for row_date, value in rows:
        if row_date not in existing_dates:
            db.add(BenchmarkIndexHistory(index_name=index, date=row_date, return_type=return_type, value=value))
    await commit_off_loop(db)
    memory = _index_level_memory.get()
    if memory is not None:
        memory.pop((index, return_type), None)


def _cached_date_bounds(
    db: Session, index: str, return_type: BenchmarkReturnType
) -> tuple[date, date] | None:
    earliest, latest = (
        db.query(func.min(BenchmarkIndexHistory.date), func.max(BenchmarkIndexHistory.date))
        .filter(BenchmarkIndexHistory.index_name == index, BenchmarkIndexHistory.return_type == return_type)
        .one()
    )
    return (earliest, latest) if earliest is not None else None


# Saved history ending within this many days of the requested end counts as
# up to date: in the morning today's close isn't published yet, so a literal
# "covers today" check made every Analytics call download again (32 calls,
# 127 s on 8 Oct). 4 days covers a weekend plus a holiday.
_FRESH_WITHIN = timedelta(days=4)
# Earliest start already downloaded in this process, per (index, return_type). NSE has no
# history before an index began, so a start older than that can never be
# covered by the saved range; asking once per process is enough.
_fetched_from: dict[tuple[str, BenchmarkReturnType], date] = {}


async def ensure_index_history_fresh(
    db: Session, index: str, start_date: date, end_date: date, *,
    return_type: BenchmarkReturnType = BenchmarkReturnType.PRICE, fresh_within: timedelta = _FRESH_WITHIN,
    retry_delays: tuple[float, ...] = (), alert: bool = True,
) -> bool:
    """One bulk fetch of `[start_date, end_date]` per call, keyed by
    (index, return_type) throughout -- a PRICE row existing for a date must
    never count as covering a TRI fetch for that same date, or vice versa
    (the bug this attribute exists to fix; see Review Focus #1).
    Skipped entirely if the cache's existing bounds already cover the
    requested range. A fetch failure (network error, or a malformed/empty
    response from an undocumented endpoint) leaves whatever's cached in
    place and returns False, same degrade-gracefully posture as
    `nav.py`/`arn_lookup.py`/`amfi_ter_client.py`.
    Saved history ending within `fresh_within` of `end_date` counts as
    covering it (8 Oct). Analytics uses the 4-day default; the 06:00
    benchmark-daily job passes 0 so it still downloads every morning.
    `retry_delays` (fix round 2, 9 Dec 2026): seconds to wait before each extra attempt after a failed or empty
    fetch. Empty for Analytics (a user is waiting); the daily job passes a short backoff because one transient
    niftyindices.com failure otherwise marked the whole run 'attention'. `alert=False` logs the final failure as
    BENCHMARK_FETCH_FAILED (no *_ALERT token) so the job can alert only on a second consecutive miss."""
    if return_type not in (BenchmarkReturnType.PRICE, BenchmarkReturnType.TRI):
        return False  # Valuation series belong to the independent fundamentals job.
    cache_key = (index, return_type)
    bounds = _cached_date_bounds(db, index, return_type)
    start_covered = bounds is not None and (
        bounds[0] <= start_date or _fetched_from.get(cache_key, date.max) <= start_date)
    end_covered = bounds is not None and bounds[1] >= end_date - fresh_within
    if start_covered and end_covered:
        return True

    label = index.value if isinstance(index, BenchmarkIndex) else index
    rows: list[tuple[date, Decimal]] = []
    reason, error = "empty_response", ""
    for attempt, delay in enumerate((*retry_delays, None)):
        try:
            # Keep the eight existing fetch calls unchanged. New indices take both
            # endpoint and exact name from the master, including rows added later.
            spec = get_index(index) if index in _TRADING_INDEX_NAME else registered_index(db, index)
            kwargs = {} if index in _TRADING_INDEX_NAME else {"nse_name": spec.nse_name}
            if return_type == BenchmarkReturnType.TRI and spec.source == "tri_endpoint":
                rows = await _fetch_tri_history(index, start_date, end_date, **kwargs)
            else:
                rows = await _fetch_index_history(index, start_date, end_date, **kwargs)
        except (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError, InvalidOperation, StopIteration) as exc:
            rows, reason, error = [], "fetch_failed", f" error={type(exc).__name__}"
        else:
            if rows:
                break
            reason, error = "empty_response", ""
        if delay is None:
            break
        logger.info("BENCHMARK_RETRY index=%s attempt=%d reason=%s%s wait=%ss", label, attempt + 1, reason, error, delay)
        await asyncio.sleep(delay)
    if not rows:
        logger.warning("%s index=%s reason=%s%s", "BENCHMARK_ALERT" if alert else "BENCHMARK_FETCH_FAILED", label, reason, error)
        return False

    await _upsert_index_history(db, index, return_type, rows)
    _fetched_from[cache_key] = min(_fetched_from.get(cache_key, date.max), start_date)
    return True


def get_index_level_on_or_before(
    db: Session, index: str, on_date: date, *, return_type: BenchmarkReturnType = BenchmarkReturnType.PRICE
) -> tuple[Decimal, date] | None:
    """Most recent trading-day index level on or before `on_date` for the
    given return type -- trading holidays/weekends mean the exact date is
    often not present, same on-or-before convention as nav.py's
    get_nav_on_or_before."""
    memory = _index_level_memory.get()
    if memory is not None:
        key = (index, return_type)
        if key not in memory:
            rows = (db.query(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value)
                .filter_by(index_name=index, return_type=return_type)
                .order_by(BenchmarkIndexHistory.date).all())
            memory[key] = ([row.date for row in rows], [row.value for row in rows])
        dates, values = memory[key]
        position = bisect_right(dates, on_date) - 1
        return (values[position], dates[position]) if position >= 0 else None
    row = (
        db.query(BenchmarkIndexHistory)
        .filter(
            BenchmarkIndexHistory.index_name == index,
            BenchmarkIndexHistory.return_type == return_type,
            BenchmarkIndexHistory.date <= on_date,
        )
        .order_by(BenchmarkIndexHistory.date.desc())
        .first()
    )
    return (row.value, row.date) if row else None
