"""Export a review-only sector mapping CSV. Never writes to the database."""
import argparse
import csv
import os
import sys
from pathlib import Path
from typing import TextIO

from sqlalchemy import Connection, create_engine, inspect, select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models.reference import SchemeHolding


def write_proposal(db: Connection, output: TextIO) -> int:
    raw_sectors = db.scalars(select(SchemeHolding.sector_raw).distinct()
                             .where(SchemeHolding.sector_raw.is_not(None))
                             .order_by(SchemeHolding.sector_raw))
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["raw_sector", "canonical_sector", "status"])
    count = 0
    seen: set[str] = set()
    for raw in raw_sectors:
        cleaned = " ".join(raw.split())
        if not cleaned or cleaned.lower() in seen:
            continue
        seen.add(cleaned.lower())
        proposed = "Banks" if cleaned.casefold() in {
            "bank", "banks", "banking", "banking services", "commercial banks",
        } else cleaned
        writer.writerow([cleaned, proposed, "unmapped"])
        count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=os.environ.get("DATABASE_URL"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.database_url:
        parser.error("set DATABASE_URL or provide --database-url")
    engine = create_engine(args.database_url)
    try:
        with engine.connect() as db:
            if not inspect(db).has_table("scheme_holdings"):
                raise SystemExit("scheme_holdings table does not exist; run database migrations first.")
            with args.output.open("w", encoding="utf-8", newline="") as output:
                count = write_proposal(db, output)
        print(f"Proposed {count} sector mappings for review; no database changes.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
