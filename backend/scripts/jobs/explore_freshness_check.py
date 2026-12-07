"""Alert through the existing ops alarm path when Explore data is stale."""
import argparse
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.reference import ExploreFundMetrics, NavHistory
from app.services.analytics.amfi_factsheet_client import _alert


def check_freshness(db: Session, now: datetime) -> list[str]:
    newest = db.scalar(select(func.max(ExploreFundMetrics.computed_at)))
    if newest is None:
        return ["no_metrics"]
    if newest.tzinfo is None:
        newest = newest.replace(tzinfo=timezone.utc)
    reasons = []
    if now - newest > timedelta(hours=36):
        reasons.append("stale_metrics")
    price_date = db.scalar(select(func.max(NavHistory.date)))
    if price_date is None:
        reasons.append("no_prices")
    elif (now.astimezone(ZoneInfo("Asia/Kolkata")).date() - price_date).days > 4:
        reasons.append("stale_prices")
    return reasons


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Check Explore metrics and price freshness.")
    parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        reasons = check_freshness(db, now)
    for reason in reasons:
        _alert("Explore", reason, now.isoformat())
    sys.exit(1 if reasons else 0)


if __name__ == "__main__":
    main()
