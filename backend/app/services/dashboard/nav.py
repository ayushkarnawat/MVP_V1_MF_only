"""On-demand NAV fetch-and-cache — a separate client from Import Service's
MfApiClient (import_/enrich.py), which explicitly scopes itself to scheme
metadata, not valuation history (see its module docstring). This phase's
real production plan is a daily EventBridge-scheduled refresh job
(TDD-Unifolio.md Background Jobs), but that's deployment-phase
infrastructure — this module is the local-dev-first stand-in: fetch a
scheme's NAV the first time it's needed, cache it in `nav_history`, reuse
the cache after that.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
import uuid
from collections.abc import Iterable
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime

import httpx

from app.services.source_watch.hooks import client_hooks
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.session import commit_off_loop
from app.models.reference import NavHistory, Scheme
from app.services.settings import get_setting

MFAPI_BASE = "https://api.mfapi.in"

logger = logging.getLogger(__name__)

# `warm_nav_history` is now called only from recompute.py's
# recompute_household_analytics, run as a short-lived ECS Fargate RunTask —
# a fresh process per invocation, sometimes several times a day for the same
# household. A process-local "already warmed" cache doesn't survive across
# those invocations, so the freshness check instead queries nav_history
# itself: any scheme with a row dated within this window is treated as
# fresh regardless of which process fetched it. The window (rather than
# requiring exactly today's row) tolerates weekends/holidays when NSE/AMFI
# simply hasn't published a new NAV yet.
#
# Known, accepted limitation (mirrors holdings.py's posture): if mfapi.in is
# down for an entire daily-backstop run, every household in that run will
# retry the fetch and fail again rather than backing off after the first
# failure — bounded to at most one wasted retry per household per day, not
# worth a dedicated attempts-tracking table at this call frequency.
_NAV_FRESHNESS_WINDOW_DAYS = 3
DEFAULT_BACKFILL_MIN_DEPTH = 60
_NAV_HISTORY_CONCURRENCY = 8
_NAV_HISTORY_RETRY_DELAY_SECONDS = 1
# Fix round 2 (9 Dec 2026): a Retry-After longer than this is not waited out in full; the fund is retried after
# this pause and, if refused again, counted as failed (one fund must not hold the morning run for an hour).
_NAV_HISTORY_MAX_RETRY_SECONDS = 60
# Answers that mean the price service has no history for this code at all (a closed or merged fund, a code it
# never had). Retrying cannot help, and they are not a sign of the service refusing us: counted as 'missing'.
_NAV_HISTORY_MISSING_STATUSES = frozenset({404, 410})


class NavWarmCounts(tuple):
    """(attempted, failed) as before, so existing callers and comparisons keep working, plus `missing`: funds the
    price service has no history for (HTTP 404/410 or an empty history). `failed` excludes them."""

    missing: int

    def __new__(cls, attempted: int, failed: int, missing: int = 0):
        counts = super().__new__(cls, (attempted, failed))
        counts.missing = missing
        return counts


class NavPayloadError(httpx.HTTPError):
    """HTTP 200 from the price service whose body is an error, not a history (see _fetch_nav_history_uncached)."""


def _is_transient(exc: Exception) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return code == 429 or code >= 500
    return isinstance(exc, httpx.TransportError)  # timeouts, refused or dropped connections

_NAV_UPSERT_INSERT_BUILDERS = {"sqlite": sqlite_insert, "postgresql": postgresql_insert}

_nav_http_client: httpx.AsyncClient | None = None
_nav_http_client_lock = threading.Lock()
_nav_fetches_in_flight: dict[str, asyncio.Task[list[tuple[date, Decimal]]]] = {}
_nav_fetches_in_flight_lock = threading.Lock()


def _get_nav_http_client() -> httpx.AsyncClient:
    global _nav_http_client

    if _nav_http_client is None:
        with _nav_http_client_lock:
            if _nav_http_client is None:
                _nav_http_client = httpx.AsyncClient(event_hooks=client_hooks("mfapi"),
                    timeout=30,
                    limits=httpx.Limits(max_connections=100, max_keepalive_connections=100),
                )
    return _nav_http_client


async def _fetch_nav_history_uncached(amfi_code: str) -> list[tuple[date, Decimal]]:
    client = _get_nav_http_client()
    resp = await client.get(f"{MFAPI_BASE}/mf/{amfi_code}")
    resp.raise_for_status()
    payload = resp.json()
    # Review M5 (10 Dec 2026): an empty list means "this code has no history" (a closed or merged fund) only
    # when the service also says status SUCCESS. An error body (status other than SUCCESS, or no data list at
    # all) is a degraded service, not a missing fund: raised as an HTTPError so every caller already treats it
    # as a failed fetch (interactive callers fall back to the stored price), and the peer warm-up counts it as
    # failed instead of hiding it among the 'missing'.
    status = payload.get("status") if isinstance(payload, dict) else None
    data = payload.get("data") if isinstance(payload, dict) else None
    if (status is not None and status != "SUCCESS") or not isinstance(data, list) or (not data and status != "SUCCESS"):
        raise NavPayloadError(f"mfapi answer for {amfi_code} was not a usable history (status={status!r})")

    rows: list[tuple[date, Decimal]] = []
    for entry in data:
        # mfapi.in dates are DD-MM-YYYY.
        parsed_date = datetime.strptime(entry["date"], "%d-%m-%Y").date()
        rows.append((parsed_date, Decimal(entry["nav"])))
    return rows


def _remove_completed_nav_fetch(
    amfi_code: str, fetch: asyncio.Task[list[tuple[date, Decimal]]]
) -> None:
    with _nav_fetches_in_flight_lock:
        if _nav_fetches_in_flight.get(amfi_code) is fetch:
            del _nav_fetches_in_flight[amfi_code]


async def _fetch_nav_history(amfi_code: str) -> list[tuple[date, Decimal]]:
    with _nav_fetches_in_flight_lock:
        fetch = _nav_fetches_in_flight.get(amfi_code)
        if fetch is None:
            fetch = asyncio.create_task(_fetch_nav_history_uncached(amfi_code))
            _nav_fetches_in_flight[amfi_code] = fetch
            fetch.add_done_callback(
                lambda completed, code=amfi_code: _remove_completed_nav_fetch(code, completed)
            )

    return await asyncio.shield(fetch)


async def _upsert_nav_history(
    db: Session, scheme_id: uuid.UUID, rows: list[tuple[date, Decimal]], *, commit: bool = True
) -> None:
    if not rows:
        return
    values = [{"scheme_id": scheme_id, "date": row_date, "nav": nav} for row_date, nav in rows]
    dialect_name = db.get_bind().dialect.name
    insert_builder = _NAV_UPSERT_INSERT_BUILDERS.get(dialect_name)
    if insert_builder is None:
        raise RuntimeError(f"Unsupported database dialect for NAV upsert: {dialect_name}")
    statement = insert_builder(NavHistory).values(values).on_conflict_do_nothing(
        index_elements=[NavHistory.scheme_id, NavHistory.date]
    )
    db.execute(statement)
    if commit:
        await commit_off_loop(db)


def _latest_cached_on_or_before(db: Session, scheme_id: uuid.UUID, on_date: date) -> NavHistory | None:
    return (
        db.query(NavHistory)
        .filter(NavHistory.scheme_id == scheme_id, NavHistory.date <= on_date)
        .order_by(NavHistory.date.desc())
        .first()
    )


async def get_nav_on_or_before(
    db: Session, scheme: Scheme, on_date: date, *, allow_stale_today: bool = False,
    stored_only: bool = False,
) -> tuple[Decimal, date] | None:
    """Most recent NAV on or before `on_date`. Returns `(nav, actual_date)`,
    or `None` if nothing is available even after attempting a fetch.

    A cached row exactly on a past `on_date` is trusted without fetching —
    there's no reason to expect a fresher fetch to change history. A cached
    row on `on_date == date.today()` is NOT trusted without at least
    attempting a fetch, since today's NAV may not have been published yet
    when it was last cached (FR-3's "not yet published" case is normal, not
    an error, but this function should still try to get the freshest data
    available) — unless `allow_stale_today=True`, for callers that only
    need "latest available NAV as of roughly now" (e.g. category-ranking/
    scorer's CAGR calc, where same-day vs. prior-business-day NAV is
    immaterial) and have already warmed the cache via `warm_nav_history`,
    where forcing a live re-fetch would just re-download data fetched
    moments ago.

    `stored_only=True` never fetches and never writes: the stored row, or `None`.
    Read-only callers (the Home API's GET routes) use it so that a request can
    neither wait on the live feed nor insert prices."""
    if scheme.amfi_code is None or stored_only:
        # A CAS-only fund has no feed: its prices are the ones its statements
        # printed (confirm_people._store_statement_prices).
        cached = _latest_cached_on_or_before(db, scheme.id, on_date)
        return (cached.nav, cached.date) if cached else None
    cached = _latest_cached_on_or_before(db, scheme.id, on_date)
    have_trustworthy_cache = cached is not None and (
        allow_stale_today or cached.date == on_date or on_date != date.today()
    )
    if have_trustworthy_cache:
        return cached.nav, cached.date

    try:
        rows = await _fetch_nav_history(scheme.amfi_code)
    except httpx.HTTPError:
        return (cached.nav, cached.date) if cached else None

    await _upsert_nav_history(db, scheme.id, rows)
    refreshed = _latest_cached_on_or_before(db, scheme.id, on_date)
    return (refreshed.nav, refreshed.date) if refreshed else None


def _fresh_scheme_ids(db: Session, scheme_ids: Iterable[uuid.UUID]) -> set[uuid.UUID]:
    scheme_ids = list(scheme_ids)
    if not scheme_ids:
        return set()
    cutoff = date.today() - timedelta(days=_NAV_FRESHNESS_WINDOW_DAYS)
    rows = (
        db.query(NavHistory.scheme_id)
        .filter(NavHistory.scheme_id.in_(scheme_ids), NavHistory.date >= cutoff)
        .distinct()
        .all()
    )
    return {row[0] for row in rows}


def history_deep_scheme_ids(
    db: Session, scheme_ids: Iterable[uuid.UUID], *, min_depth: int | None = None,
    today: date | None = None,
) -> set[uuid.UUID]:
    ids = list(scheme_ids)
    if not ids:
        return set()
    depth = min_depth if min_depth is not None else get_setting(
        db, "explore.backfill_min_depth", DEFAULT_BACKFILL_MIN_DEPTH, on=today)
    rows = (db.query(NavHistory.scheme_id).filter(NavHistory.scheme_id.in_(ids))
            .group_by(NavHistory.scheme_id)
            .having(func.count(NavHistory.date) >= depth).all())
    return {row[0] for row in rows}


async def warm_nav_history(
    db: Session, schemes: Iterable[Scheme], *, fresh_ids: set[uuid.UUID] | None = None,
    today: date | None = None, min_depth: int | None = None,
    retries: int = 1, backoff_seconds: float = _NAV_HISTORY_RETRY_DELAY_SECONDS,
    pace_seconds: float = 0, concurrency: int | None = None, retry_errors: bool = False,
    deadline_seconds: float | None = None, max_consecutive_failures: int | None = None,
) -> NavWarmCounts:
    """Concurrently fetch and cache full NAV history for a batch of
    schemes, deduplicated by scheme id. Lets a subsequent sequential
    per-scheme, per-window lookup loop (category-ranking/scorer's 3yr+5yr
    CAGR calc across an entire SEBI-category peer universe, which can be
    30-150+ schemes) resolve from the local cache instead of one live
    network round-trip per scheme per window — the difference between a
    single concurrent batch and a multi-minute sequential hang. Best-
    effort: a scheme whose fetch fails is simply left unwarmed, same
    degrade-gracefully posture as `get_nav_on_or_before`.

    By default skips schemes with a row within `_NAV_FRESHNESS_WINDOW_DAYS` of today.
    `min_depth` opts into skipping by history length instead of recency (backfill
    callers pass their configured depth and concurrency=20).
    Pass `fresh_ids` from before a latest-price update so the new row does
    not mask a stale history. Returns NavWarmCounts: (schemes attempted,
    failed fetches) plus `.missing`.

    Fix round 2 (9 Dec 2026): a refused (429), server-error (5xx) or timed-out
    fetch is retried up to `retries` times, waiting Retry-After when given
    (capped) or `backoff_seconds` doubled each time; after a 429 every worker
    waits, not just the refused one, when pacing is on. `pace_seconds` spaces
    request starts and `concurrency` overrides the module limit. The defaults
    (one quick retry, no pacing) keep interactive callers fast; the 06:00
    peer warm-up passes gentler settings.

    Review M4 (10 Dec 2026): by default only a 429 is retried, as before fix
    round 2; `retry_errors=True` also retries timeouts and 5xx answers.
    `deadline_seconds` bounds the whole warm-up and `max_consecutive_failures`
    stops it after that many refused/timed-out/5xx answers in a row (any
    answer that is not one of those resets the count). Funds not fetched
    when either trips count as failed, so the caller's failure rate shows
    it. Both default to None (no limit) for interactive callers."""
    unique = {scheme.id: scheme for scheme in schemes if scheme.amfi_code is not None}

    if fresh_ids is None:
        fresh_ids = (_fresh_scheme_ids(db, unique) if min_depth is None else
                     history_deep_scheme_ids(db, unique, min_depth=min_depth, today=today))
    to_fetch = {scheme_id: scheme for scheme_id, scheme in unique.items() if scheme_id not in fresh_ids}
    slots = asyncio.Semaphore(concurrency or _NAV_HISTORY_CONCURRENCY)
    pace_lock = asyncio.Lock()
    next_start = 0.0

    def retry_delay(retry_after: str | None, attempt: int) -> float:
        fallback = backoff_seconds * (2 ** attempt)
        if retry_after:
            try:
                wait = max(0, int(retry_after))
            except ValueError:
                try:
                    retry_at = parsedate_to_datetime(retry_after)
                except ValueError:
                    return fallback
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                wait = max(0, (retry_at - datetime.now(timezone.utc)).total_seconds())
            return min(wait, _NAV_HISTORY_MAX_RETRY_SECONDS)
        return fallback

    async def paced() -> None:
        nonlocal next_start
        if not pace_seconds:
            return
        async with pace_lock:
            wait = next_start - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            next_start = max(time.monotonic(), next_start) + pace_seconds

    deadline = None if deadline_seconds is None else time.monotonic() + deadline_seconds
    consecutive_failures = 0
    stopped: dict[str, int] = {}  # why the run stopped early -> funds given up on for that reason

    def stop_reason() -> str | None:
        if max_consecutive_failures is not None and consecutive_failures >= max_consecutive_failures:
            return "breaker"
        if deadline is not None and time.monotonic() >= deadline:
            return "deadline"
        return None

    def give_up(scheme: Scheme, reason: str) -> tuple[Scheme, None]:
        stopped[reason] = stopped.get(reason, 0) + 1
        return scheme, None

    def may_retry(exc: Exception) -> bool:
        # Review M4 (10 Dec 2026): interactive callers keep the pre-fix-round-2 behaviour (only a 429 is
        # retried); timeouts and server errors are retried only when the caller asks (the 06:00 peer job).
        if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429:
            return True
        return retry_errors and _is_transient(exc)

    async def fetch(scheme: Scheme) -> tuple[Scheme, list[tuple[date, Decimal]] | None | str]:
        nonlocal next_start, consecutive_failures
        # Release the slot while backing off (explore line behaviour): unrelated funds progress meanwhile.
        attempt = 0
        while True:
            async with slots:
                if (reason := stop_reason()) is not None:
                    return give_up(scheme, reason)
                await paced()
                if (reason := stop_reason()) is not None:
                    return give_up(scheme, reason)
                try:
                    rows = await _fetch_nav_history(scheme.amfi_code)
                    consecutive_failures = 0
                    # Empty only for an answer with status SUCCESS and no prices: an unknown code
                    # (checked live 9 Dec 2026). Error bodies raise NavPayloadError (a failure).
                    return scheme, rows if rows else "missing"
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code in _NAV_HISTORY_MISSING_STATUSES:
                        consecutive_failures = 0
                        return scheme, "missing"
                    if _is_transient(exc):
                        consecutive_failures += 1
                    if not may_retry(exc) or attempt >= retries:
                        return scheme, None
                    delay = retry_delay(exc.response.headers.get("Retry-After"), attempt)
                    if pace_seconds and exc.response.status_code == 429:
                        next_start = max(next_start, time.monotonic() + delay)  # everyone backs off
                except (httpx.HTTPError, ValueError, KeyError, ArithmeticError, TypeError, AttributeError) as exc:
                    # A failed request or unreadable payload leaves this scheme unwarmed.
                    if _is_transient(exc):
                        consecutive_failures += 1
                    if not may_retry(exc) or attempt >= retries:
                        return scheme, None
                    delay = retry_delay(None, attempt)
            if deadline is not None and time.monotonic() + delay >= deadline:
                return give_up(scheme, "deadline")
            await asyncio.sleep(delay)
            attempt += 1

    # Instrumented 2026-08-20 to root-cause a reported regression (Category
    # Ranking/Scorer got slower, not faster, after the commit-batching and
    # bulk-query fixes) — logs which phase (network fetch vs DB write)
    # actually dominates a given run instead of guessing from wall-clock
    # alone. Cheap enough (a handful of time.perf_counter calls) to leave in
    # permanently rather than strip out once this is root-caused.
    fetch_start = time.perf_counter()
    fetched = await asyncio.gather(*(fetch(scheme) for scheme in to_fetch.values()))
    fetch_elapsed = time.perf_counter() - fetch_start
    for reason, count in stopped.items():
        logger.warning("warm_nav_history: stopped early reason=%s funds_not_fetched=%d of %d",
                       reason, count, len(to_fetch))

    commit_start = time.perf_counter()
    any_rows = False
    for scheme, rows in fetched:
        if isinstance(rows, list) and rows:
            any_rows = True
            await _upsert_nav_history(db, scheme.id, rows, commit=False)
    # One commit for the whole batch, not one per scheme — a category
    # universe can be 1000+ schemes, and a per-scheme commit means
    # 1000+ fsync-bound round trips (57x slower measured on a WSL
    # DrvFs-mounted dev DB than a native filesystem, live 2026-08-19).
    if any_rows:
        await commit_off_loop(db)
    commit_elapsed = time.perf_counter() - commit_start

    logger.info(
        "warm_nav_history: %d schemes total, %d fetched over network, "
        "fetch=%.2fs commit=%.2fs",
        len(unique), len(to_fetch), fetch_elapsed, commit_elapsed,
    )
    return NavWarmCounts(len(to_fetch), sum(rows is None for _, rows in fetched),
                         sum(rows == "missing" for _, rows in fetched))


async def get_navs_on_or_before(
    db: Session,
    scheme_date_pairs: list[tuple[Scheme, date]],
    *,
    allow_stale_today: bool = False,
    stored_only: bool = False,
) -> dict[uuid.UUID, tuple[Decimal, date] | None]:
    """Batch NAV lookup with concurrency confined to the pure HTTP leg.
    `stored_only=True` reads the stored rows only: no fetch, no write."""
    results: dict[uuid.UUID, tuple[Decimal, date] | None] = {}
    pending: list[tuple[Scheme, date, NavHistory | None]] = []

    # A synchronous SQLAlchemy Session is not coroutine-safe: all reads stay
    # outside gather and execute in this sequential loop.
    for scheme, on_date in scheme_date_pairs:
        if scheme.amfi_code is None or stored_only:
            # CAS-only fund: only the prices its statements printed.
            cached = _latest_cached_on_or_before(db, scheme.id, on_date)
            results[scheme.id] = (cached.nav, cached.date) if cached else None
            continue
        cached = _latest_cached_on_or_before(db, scheme.id, on_date)
        trustworthy = cached is not None and (
            allow_stale_today or cached.date == on_date or on_date != date.today()
        )
        if trustworthy:
            results[scheme.id] = (cached.nav, cached.date)
        else:
            pending.append((scheme, on_date, cached))

    async def fetch(scheme: Scheme):
        try:
            return await _fetch_nav_history(scheme.amfi_code)
        except httpx.HTTPError:
            return None

    fetched = await asyncio.gather(*(fetch(scheme) for scheme, _, _ in pending))

    # Writes and final reads likewise remain strictly sequential.
    for (scheme, on_date, cached), rows in zip(pending, fetched, strict=True):
        if rows is None:
            results[scheme.id] = (cached.nav, cached.date) if cached else None
            continue
        await _upsert_nav_history(db, scheme.id, rows)
        refreshed = _latest_cached_on_or_before(db, scheme.id, on_date)
        results[scheme.id] = (refreshed.nav, refreshed.date) if refreshed else None

    return results


def get_previous_nav_from_cache(db: Session, scheme_id: uuid.UUID, before_date: date) -> tuple[Decimal, date] | None:
    row = (
        db.query(NavHistory)
        .filter(NavHistory.scheme_id == scheme_id, NavHistory.date < before_date)
        .order_by(NavHistory.date.desc())
        .first()
    )
    return (row.nav, row.date) if row else None
