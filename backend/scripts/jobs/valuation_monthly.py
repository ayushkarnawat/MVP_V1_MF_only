#!/usr/bin/env python3
"""Stage the previous month's NSE P/E, then compute fund P/E from that month's equities."""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import asdict
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.session import SessionLocal
from app.services.explore.valuation import (
    FundPeCounts, compute_fund_pe_month, previous_complete_month, stage_index_month, stage_stock_month,
)
from app.services.explore.valuation_archive import NseValuationArchive, ValuationArchive

logger = logging.getLogger(__name__)


def _month(value: str) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}", value):
        raise argparse.ArgumentTypeError("month must be YYYY-MM")
    try:
        return date.fromisoformat(value + "-01")
    except ValueError as error:
        raise argparse.ArgumentTypeError("month must be YYYY-MM") from error


def main(argv: list[str] | None = None, *, today: date | None = None,
         archive: ValuationArchive | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", type=_month)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    zone = ZoneInfo("Asia/Kolkata")
    now = datetime.now(zone) if today is None else datetime.combine(today, time.min, tzinfo=zone)
    month = args.month or previous_complete_month(now.date())
    with SessionLocal() as db:
        reader = archive if archive is not None else NseValuationArchive(db, today=now.date())
        try:
            stocks = stage_stock_month(db, reader, month, now=now, dry_run=args.dry_run)
            indices = stage_index_month(db, reader, month, now=now, dry_run=args.dry_run)
            # A failed download must not compute from a previous run's stored snapshot.
            funds = (FundPeCounts(stock_file_missing=True) if stocks.files_missing
                     else compute_fund_pe_month(db, month, now=now, dry_run=args.dry_run))
            if not args.dry_run:
                db.commit()
        except Exception:
            db.rollback()
            logger.exception("VALUATION_ALERT monthly_failed month=%s", month.strftime("%Y-%m"))
            return 1
        finally:
            if archive is None and hasattr(reader, "close"):
                reader.close()
    missing = bool(stocks.files_missing or funds.stock_file_missing)
    if missing:
        logger.warning("VALUATION_ALERT stock_pe_file_missing month=%s", month.strftime("%Y-%m"))
    if indices.files_missing:
        logger.warning("VALUATION_ALERT index_pe_missing month=%s count=%s",
                       month.strftime("%Y-%m"), indices.files_missing)
    if not missing and funds.funds_seen == 0:
        logger.info("valuation-monthly nothing to compute month=%s", month.strftime("%Y-%m"))
    logger.info("valuation-monthly %s", json.dumps(dict(month=month.strftime("%Y-%m"), dry_run=args.dry_run,
                                                       stocks=asdict(stocks), indices=asdict(indices), funds=asdict(funds))))
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
