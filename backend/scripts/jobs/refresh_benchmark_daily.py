import asyncio
import logging
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.enums import BenchmarkIndex, BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory, BenchmarkIndexMaster
from app.services.analytics.benchmark_registry import INDICES
from app.services.analytics.nse_indices_client import _cached_date_bounds, ensure_index_history_fresh
from app.services.analytics.risk_metrics import years_ago

logger = logging.getLogger(__name__)


# TRI from 1990 (decided 9 Oct): one request per index returns its full history
# (~1 MB, ~0.3 s), and NSE starts each index at its own base date (1995-2005).
# Old scenario windows need it; price stays at 10 years since nothing compares
# against price any more.
_TRI_START = date(1990, 1, 1)

# Who reads what (PR #12 review L-f): TRI of all eight indices is read by the Analytics windows
# (benchmark_windows.load_index_levels), and the Individual Fund chart will read the TRI of the four legacy
# indices (its plan, Task 4, goes through _benchmark_index_for_category). PRICE rows of the four newer indices
# (Next 50, Smallcap 250, 100, 200) are read by nothing and no planned page reads them. They are fetched only
# because this loop covers every enum member and test_refresh_benchmark_daily_* pins 16 fetches. To stop,
# set this to LEGACY_BENCHMARK_INDICES and change that test to expect 12.
_PRICE_INDICES = tuple(BenchmarkIndex)

# The registry indices beyond the legacy enum (71 of them) are fetched one after another. Each is topped up from a
# month before its newest stored day (a full history only the first time), and the loop waits between requests so
# one morning's run is never a burst of dozens of ~1 MB downloads from the same address (Run 7 backend review).
_TOP_UP_DAYS = 30
_PACE_SECONDS = 1.0

# Fix round 2 (9 Dec 2026): on 9 Dec one niftyindices.com answer for nifty50_equal_weight failed and the run
# e-mailed; the same request re-run later returned the full clean series. A failed or empty fetch is now retried
# after these pauses, and BENCHMARK_ALERT (which marks the run 'attention') is raised only when the index also
# missed the previous run (see _alert_on_failure).
_RETRY_DELAYS = (10.0, 30.0)


def _today() -> date:
    return date.today()


def _weekday_before(day: date) -> date:
    day -= timedelta(days=1)
    while day.weekday() >= 5:  # Saturday, Sunday
        day -= timedelta(days=1)
    return day


def _expected_floor(today: date) -> date:
    """Oldest newest-saved day an index may have before this run and still count as current (review B1, 10 Dec).
    The 06:00 run fetches the last weekday's close; the previous run fetched the weekday before that; one more
    weekday back tolerates one market holiday. Older than this, the index (and, in an outage, every index) is
    behind no matter what the other indices have."""
    return _weekday_before(_weekday_before(_weekday_before(today)))


def _alert_on_failure(db: Session, today: date | None = None) -> dict[BenchmarkReturnType, tuple[set[str], object]]:
    """Before any fetch: per return type, the newest saved day of each index and the newest day most indices
    share. An index behind that shared day missed the previous run's data, so a failure today is its second in a
    row and alerts. The most common day (not the maximum) is used so one index that publishes a day early (or a
    stray row) does not make every other index look behind. Weekends and holidays bring no new day, so a miss on
    those days and on the next trading morning only alerts once real data was lost.
    Review B1 (10 Dec 2026): an outage that stops every index leaves them all on the same old day, which the
    most-common rule alone read as current. An index must also be no older than _expected_floor(today)."""
    floor = _expected_floor(today or _today())
    out: dict[BenchmarkReturnType, tuple[set[str], object]] = {}
    for return_type in (BenchmarkReturnType.PRICE, BenchmarkReturnType.TRI):
        latest = dict(
            db.query(BenchmarkIndexHistory.index_name, func.max(BenchmarkIndexHistory.date))
            .filter(BenchmarkIndexHistory.return_type == return_type)
            .group_by(BenchmarkIndexHistory.index_name)
            .all()
        )
        latest = {getattr(k, "value", k): v for k, v in latest.items()}
        shared = Counter(latest.values()).most_common(1)[0][0] if latest else None
        current = {k for k, v in latest.items() if shared is not None and v >= shared and v >= floor}
        out[return_type] = (current, shared)
    return out


def _should_alert(current: dict, index, return_type: BenchmarkReturnType) -> bool:
    return getattr(index, "value", index) not in current[return_type][0]


async def main_async(db: Session) -> None:
    end_date = _today()
    starts = {BenchmarkReturnType.PRICE: years_ago(end_date, 10), BenchmarkReturnType.TRI: _TRI_START}
    current = _alert_on_failure(db, end_date)
    results = [
        # fresh_within=0: the job tops up every morning; only Analytics treats
        # history up to 4 days old as fresh (8 Oct).
        await ensure_index_history_fresh(
            db, index, starts[return_type], end_date, return_type=return_type, fresh_within=timedelta(0),
            retry_delays=_RETRY_DELAYS, alert=_should_alert(current, index, return_type),
        )
        for index in BenchmarkIndex
        for return_type in starts
        if return_type is BenchmarkReturnType.TRI or index in _PRICE_INDICES
    ]
    # Seed new registry rows without overwriting activation decisions. Existing
    # installations gain a verified name by adding one IndexSpec row, not a migration.
    present = {row.key for row in db.query(BenchmarkIndexMaster).all()}
    for spec in INDICES:
        if spec.key not in present:
            db.add(BenchmarkIndexMaster(**spec.__dict__))
    db.commit()
    for spec in db.query(BenchmarkIndexMaster).order_by(BenchmarkIndexMaster.key):
        if spec.key in set(BenchmarkIndex):
            continue
        # Inactive price series are collected for the read-only printed-return
        # check, but selection must not expose them until that check passes.
        bounds = _cached_date_bounds(db, spec.key, BenchmarkReturnType.TRI)
        start = _TRI_START if bounds is None else bounds[1] - timedelta(days=_TOP_UP_DAYS)
        results.append(await ensure_index_history_fresh(
            db, spec.key, start, end_date,
            return_type=BenchmarkReturnType.TRI, fresh_within=timedelta(0),
            retry_delays=_RETRY_DELAYS, alert=_should_alert(current, spec.key, BenchmarkReturnType.TRI),
        ))
        await asyncio.sleep(_PACE_SECONDS)
    succeeded = sum(results)
    logger.info(
        "refresh_benchmark_daily: fetches=%d succeeded=%d success=%s",
        len(results),
        succeeded,
        succeeded == len(results),
    )
    failed = len(results) - succeeded
    # Review B1 (10 Dec 2026): per-index failures on a first miss log BENCHMARK_FETCH_FAILED, which e-mails
    # nobody, so an outage that hits every index on the same morning used to pass in silence. When nothing
    # succeeded or most fetches failed, the run says so once with BENCHMARK_ALERT (matched by run-job.sh).
    # A single one-off failure stays a log line only.
    if results and (succeeded == 0 or failed * 2 > len(results)):
        logger.warning("BENCHMARK_ALERT reason=most_fetches_failed failed=%d of %d", failed, len(results))


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        asyncio.run(main_async(db))


if __name__ == "__main__":
    main()
