import argparse
import asyncio
import logging
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import distinct
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, commit_off_loop
from app.models.folio import Folio
from app.models.reference import Scenario, Scheme
from app.services.analytics.recompute import recompute_households_holding
from app.services.analytics.scenario_engine import compute_scenario_results
from app.services.analytics.scheme_universe import (
    SchemeUniverseClient,
    UniverseRow,
    _parse_nav_all,
    canonical_category,
    get_category_peers,
)
from app.services.dashboard.held_nav_refresh import (
    HeldNavResult,
    _IST,
    _stored_stats,
    alert_problems,
    refresh_held_navs,
    today_ist,
)
from app.services.dashboard.nav import _fresh_scheme_ids, _upsert_nav_history, warm_nav_history

logger = logging.getLogger(__name__)


@dataclass
class RunOutcome:
    problems: list[str]
    summary: str
    result: HeldNavResult | None


def load_held_schemes(db: Session) -> list[Scheme]:
    return (
        db.query(Scheme)
        .join(Folio, Folio.scheme_id == Scheme.id)
        .filter(Scheme.id.in_(db.query(distinct(Folio.scheme_id))))
        .all()
    )


async def fetch_amfi_rows():
    """A fresh AMFI NAVAll download every run (never the 24 h cache: the retry runs exist to pick up
    NAVs published since the last run). An empty parse is treated as a failure, not as 'nothing to do'."""
    text = await SchemeUniverseClient()._fetch_nav_all_text()
    rows = _parse_nav_all(text)
    if not rows:
        raise ValueError("AMFI NAVAll file parsed to zero rows")
    return rows


# Fix round 2 (9 Dec 2026): PEER_HISTORY failed=548 of 1563 on 8 and 9 Dec; mfapi.in refuses bursts with HTTP 429
# (measured 20 Nov). Half the old concurrency, at most four request starts a second, and up to four retries with a
# doubling pause (2, 4, 8, 16 s, or Retry-After). About 1,600 fetches then take roughly seven minutes.
# Review M4 (10 Dec 2026): timeouts and 5xx are retried too (retry_errors), but the whole step stops after
# 20 minutes or after 25 refused/timed-out/5xx answers in a row, whichever comes first; funds not reached count
# as failed in PEER_HISTORY, so the 14:10 digest turns to ATTENTION instead of the run hanging for hours.
_PEER_FETCH = {"concurrency": 4, "pace_seconds": 0.25, "retries": 4, "backoff_seconds": 2, "retry_errors": True,
               "deadline_seconds": 20 * 60, "max_consecutive_failures": 25}


async def refresh_peers(
    db: Session, schemes: list[Scheme], amfi_rows: Sequence[UniverseRow] = (),
) -> None:
    """Save AMFI's latest peer prices, then warm history for previously stale peers."""
    # Fix D (7 Oct): also every peer in the held funds' SEBI categories, so
    # category ranking and the quality score find them fresh at 06:30 and the
    # Analytics run downloads nothing. Its own warm-up stays as a safety net
    # for a category nobody held at 06:00. Peers are one series per fund of the
    # holding's plan type (9 Oct) -- the set all three ranking sections read --
    # not every plan row, which is ~4x the downloads in the merged categories.
    held_ids = {scheme.id for scheme in schemes}
    groups: dict[tuple, Scheme] = {}
    for scheme in schemes:
        if scheme.amfi_code and scheme.sebi_category:
            groups.setdefault((canonical_category(scheme.sebi_category), scheme.plan_type), scheme)
    peers: dict = {}
    for held in groups.values():
        category = held.sebi_category
        try:
            universe = (await get_category_peers(db, category, held.plan_type)).schemes
        except Exception:  # one bad category must not stop the others (8 Oct review)
            logger.exception("refresh_nav_daily: peers for category %r skipped", category)
            db.rollback()  # e.g. a failed commit of new peer rows; keep the session usable
            continue
        for peer in universe:
            if peer.id not in held_ids:
                peers[peer.id] = peer

    today = today_ist()
    amfi_prices = {
        row.amfi_code: (row.nav_date, row.nav)
        for row in amfi_rows
        if row.nav is not None and row.nav.is_finite() and row.nav > 0
        and row.nav_date is not None and row.nav_date <= today
    }
    fresh_ids = None
    if amfi_prices and peers:
        stored = _stored_stats(db, peers)
        updates = []
        for peer_id, peer in peers.items():
            price = amfi_prices.get(peer.amfi_code)
            latest, _ = stored.get(peer_id, (None, 0))
            if price is not None and (latest is None or price[0] > latest):
                updates.append((peer_id, price))
        if updates:
            # A new AMFI row must not make an originally stale history look fresh this run.
            fresh_ids = _fresh_scheme_ids(db, peers)
            for peer_id, price in updates:
                await _upsert_nav_history(db, peer_id, [price], commit=False)
            await commit_off_loop(db)

    counts = await warm_nav_history(db, peers.values(), fresh_ids=fresh_ids, **_PEER_FETCH)
    attempted, failed = counts
    missing = getattr(counts, "missing", 0)
    # Funds the price service has no history for (closed or merged) are reported apart and left out of the
    # 'of' total, so the digest's 10 percent limit measures only refusals and timeouts (fix round 2, 9 Dec 2026).
    print(f"PEER_HISTORY failed={failed} of {attempted - missing}" + (f" missing={missing}" if missing else ""), flush=True)
    logger.info(
        "refresh_nav_daily: held_schemes=%d categories=%d peer_schemes=%d success=True",
        len(schemes), len(groups), len(peers),
    )


async def main_async(db: Session, *, held_only: bool = False) -> RunOutcome:
    mode = "held-only" if held_only else "full"
    stamp = datetime.now(_IST).isoformat(timespec="seconds")
    held = load_held_schemes(db)
    result: HeldNavResult | None = None
    try:
        rows = await fetch_amfi_rows()
    except Exception as exc:  # download, HTTP or parse failure: fall back to the old refresh, and say so
        logger.exception("refresh_nav_daily: AMFI NAVAll could not be read")
        rows = []
        problems = [f"AMFI file could not be read ({type(exc).__name__}); held-fund prices were refreshed the old way and may be behind"]
        summary = f"NAV_SUMMARY ts={stamp} mode={mode} amfi=FAILED held={len(held)}"
        await warm_nav_history(db, held)
    else:
        try:
            result = await refresh_held_navs(db, held, rows)
        except Exception as exc:  # e.g. a database error: say so loudly, but still let peers and scenarios run
            logger.exception("refresh_nav_daily: held-fund refresh from AMFI failed")
            db.rollback()
            problems = [f"held-fund refresh from AMFI failed ({type(exc).__name__}); see the log for the traceback"]
            summary = f"NAV_SUMMARY ts={stamp} mode={mode} held_refresh=FAILED held={len(held)}"
        else:
            problems = alert_problems(result, today=today_ist())
            summary = result.summary_line(mode=mode, stamp=stamp)
            if result.missing_schemes:
                # Not in AMFI's file (or no usable NAV there): keep the old mfapi.in refresh for them.
                await warm_nav_history(db, result.missing_schemes)
    # Printed straight away so the log has the outcome even if a later step crashes.
    print(summary, flush=True)
    for problem in problems:
        print(f"NAV_PROBLEM {problem}", flush=True)
    for name in (result.missing_from_amfi if result else []):
        print(f"NAV_NOTE not in AMFI file: {name}", flush=True)

    if not held_only:
        await refresh_peers(db, held, rows)
        recompute_ongoing_scenarios(db)
    elif result is not None and result.filled_scheme_ids:
        households = completed = 0
        try:
            households, completed = await recompute_households_holding(db, result.filled_scheme_ids)
        except Exception:
            logger.exception("refresh_nav_daily: could not recompute households after NAV refresh")
        print(f"NAV_RECOMPUTE households={households} ok={completed}", flush=True)
    return RunOutcome(problems=problems, summary=summary, result=result)


def recompute_ongoing_scenarios(db: Session) -> None:
    ongoing = db.query(Scenario).filter_by(is_ongoing=True).all()
    for scenario in ongoing:
        try:
            compute_scenario_results(db, scenario)
        except Exception:
            logger.exception("refresh_nav_daily: scenario recompute failed for %s", scenario.name)
            db.rollback()
    logger.info("refresh_nav_daily: recomputed %d is_ongoing scenarios", len(ongoing))


def exit_code(outcome: RunOutcome, *, alert_if_behind: bool) -> int:
    """Nonzero only when asked to alert AND something is wrong: run-job.sh then emails the run's output."""
    return 1 if (alert_if_behind and outcome.problems) else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Daily NAV refresh (held funds from AMFI, then peers and scenarios).")
    parser.add_argument("--held-only", action="store_true", help="held funds only: no peers, no scenario recompute")
    parser.add_argument("--alert-if-behind", action="store_true", help="exit nonzero when a NAV_PROBLEM exists, so run-job.sh emails it")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # one INFO line per request would bury the summary
    with SessionLocal() as db:
        outcome = asyncio.run(main_async(db, held_only=args.held_only))
    return exit_code(outcome, alert_if_behind=args.alert_if_behind)


if __name__ == "__main__":
    sys.exit(main())
