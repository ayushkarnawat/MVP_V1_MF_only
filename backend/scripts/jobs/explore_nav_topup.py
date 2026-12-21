#!/usr/bin/env python3
"""Download the public AMFI latest-NAV file once, then top up live series."""
import argparse
import asyncio
import logging
import sys
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.reference import NavHistory, Scheme
from app.services.analytics.scheme_master import MIN_ROWS
from app.services.dashboard.nav import DEFAULT_BACKFILL_MIN_DEPTH, warm_nav_history
from app.services.settings import get_setting
from app.services.analytics.scheme_universe import SchemeUniverseClient, _parse_nav_all
from app.services.explore.nav_topup import TopupReport, topup_prices


def run(
    db: Session, *, today: date, cache_path: Path | None = None,
    downloader: Callable[[], str] | None = None,
) -> TopupReport:
    if cache_path is not None:
        text = cache_path.read_text(encoding="utf-8-sig")
    elif downloader is not None:
        text = downloader()
    else:
        text = asyncio.run(SchemeUniverseClient()._fetch_nav_all_text())
    rows = _parse_nav_all(text.lstrip("\ufeff"))
    if len({row.amfi_code for row in rows}) < MIN_ROWS:
        raise ValueError("AMFI latest-NAV file is truncated")
    latest_stored = db.query(func.max(NavHistory.date)).scalar()
    usable_dates = [row.nav_date for row in rows if row.nav_date is not None and row.nav_date <= today
                    and row.nav is not None and row.nav.is_finite() and row.nav > 0]
    if not usable_dates or (latest_stored is not None and max(usable_dates) < latest_stored - timedelta(days=5)):
        raise ValueError("AMFI latest-NAV file is stale or has no usable dates")
    # Validate the entire snapshot before either daily-price or history writes.
    report = topup_prices(db, rows, today)
    min_depth = get_setting(db, "explore.backfill_min_depth", DEFAULT_BACKFILL_MIN_DEPTH, on=today)
    schemes = db.query(Scheme).filter(Scheme.is_active.is_(True),
                                     Scheme.amfi_code.isnot(None), Scheme.amfi_code != "").all()
    attempted, failed = asyncio.run(warm_nav_history(db, schemes, today=today, min_depth=min_depth, concurrency=20, retry_errors=True))
    # Every active fund under the depth is retried daily (new launches, dead series), so a few failures
    # are normal; they are logged, not fatal.
    logging.info("explore-nav-topup: history fetches attempted=%s failed=%s", attempted, failed)
    return report


def main(
    argv: list[str] | None = None, *, today: date | None = None,
    cache_path: Path | None = None, downloader: Callable[[], str] | None = None,
) -> int:
    parser = argparse.ArgumentParser(description="Top up NAV prices from AMFI.")
    parser.add_argument("--file", type=Path, help="Use a saved AMFI NAVAll file instead of downloading.")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    try:
        with SessionLocal() as db:
            report = run(db, today=today if today is not None else datetime.now(ZoneInfo("Asia/Kolkata")).date(),
                         cache_path=args.file if args.file is not None else cache_path, downloader=downloader)
    except Exception:
        # Prices may already be stored (the top-up commits before the history step), so do not claim otherwise.
        logging.exception("explore-nav-topup failed; AMFI prices may already be stored")
        return 1
    logging.info("explore-nav-topup: inserted=%d skipped=%d unknown_scheme=%d",
                 report.inserted, report.skipped, report.unknown_scheme)
    return 0


if __name__ == "__main__":
    sys.exit(main())
