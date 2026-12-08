#!/usr/bin/env python3
"""Backfill monthly stock and index P/E. No undo: reference-history upserts are shared with the monthly job."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal
from app.services.explore.valuation import months_back, stage_index_month, stage_stock_month
from app.services.explore.valuation_archive import NseValuationArchive, ValuationArchive


def main(argv: list[str] | None = None, *, archive: ValuationArchive | None = None,
         today: date | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", type=int, default=36)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--commit", action="store_true")
    parser.add_argument("--only", choices=("stocks", "indices", "all"), default="all")
    args = parser.parse_args(argv)
    if args.months < 1:
        parser.error("--months must be positive")
    zone = ZoneInfo("Asia/Kolkata")
    now = datetime.now(zone) if today is None else datetime.combine(today, time.min, tzinfo=zone)
    today = now.date()
    report = dict(written=0, null_pe=0, unmapped_symbols=0, files_missing=0,
                  months_requested=args.months, months_without_file=0, reader_configured=True)
    with SessionLocal() as db:
        reader = archive if archive is not None else NseValuationArchive(db, today=today)
        try:
            for month in months_back(today, args.months):
                missing = False
                for selected, stage in (("stocks", stage_stock_month), ("indices", stage_index_month)):
                    if args.only not in ("all", selected):
                        continue
                    counts = stage(db, reader, month, now=now, dry_run=args.dry_run)
                    missing = missing or counts.files_missing > 0
                    for key, value in asdict(counts).items():
                        report[key] += value
                report["months_without_file"] += missing
            if args.commit:
                db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            if archive is None and hasattr(reader, "close"):
                reader.close()
    report["fund_pe"] = "not_run"
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
