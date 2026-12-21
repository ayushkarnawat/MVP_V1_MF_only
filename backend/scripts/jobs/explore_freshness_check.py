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
    oldest_live = db.scalar(select(func.min(ExploreFundMetrics.computed_at)).where(ExploreFundMetrics.is_live.is_(True)))
    if oldest_live is not None:
        if oldest_live.tzinfo is None:
            oldest_live = oldest_live.replace(tzinfo=timezone.utc)
        # The newest row alone hides pools that failed and kept an old snapshot.
        if now - oldest_live > timedelta(hours=36):
            reasons.append("stale_live_metrics")
    today = now.astimezone(ZoneInfo("Asia/Kolkata")).date()
    # A future-dated NAV row must not mask staleness (R1-16).
    price_date = db.scalar(select(func.max(NavHistory.date)).where(NavHistory.date <= today))
    if price_date is None:
        reasons.append("no_prices")
    elif (today - price_date).days > 4:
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
