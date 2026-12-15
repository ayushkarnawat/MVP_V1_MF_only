#!/usr/bin/env python3
"""Materialize Explore metrics after the daily price jobs."""
import argparse
from dataclasses import asdict
from datetime import date, datetime, timezone
import json
import logging
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.session import SessionLocal
from app.services.explore.metrics_job import _record_failed_night, parse_pool_label, run_explore_metrics


def main(argv: list[str] | None = None) -> int:
    """Inject IST's date at the boundary and propagate the partial-failure exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--today", type=date.fromisoformat)
    parser.add_argument("--pool", action="append", type=parse_pool_label, metavar="CATEGORY:PLAN",
                        help="Re-run only this pool (repeatable), as the failure log prints it, e.g. "
                             "'Income:none' or 'Equity Scheme - ELSS:direct'. Other pools are left as they are.")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    now = datetime.now(timezone.utc)
    today = args.today or now.astimezone(ZoneInfo("Asia/Kolkata")).date()
    try:
        with SessionLocal() as db:
            report = run_explore_metrics(db, today, now=now, only=args.pool)
    except Exception:
        logging.exception("EXPLORE_METRICS_ALERT fatal=1")
        try:
            with SessionLocal() as db:
                _record_failed_night(db, now)
        except Exception:
            logging.exception("EXPLORE_METRICS_ALERT failed_night_record_error=1")
        return 1
    print("JOB_SUMMARY " + json.dumps(asdict(report)))
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
