"""December guard for next year's NAV and transaction partitions."""
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.ops.partition_guard import missing_partitions

logger = logging.getLogger(__name__)


def run(db: Session, *, today: date) -> int:
    try:
        missing = missing_partitions(db, today)
        if missing:
            # run-job.sh emails BENCHMARK_ALERT lines even on successful runs.
            logger.warning("BENCHMARK_ALERT PARTITIONS_MISSING %s", ", ".join(missing))
        return 0
    except Exception:
        db.rollback()
        logger.exception("BENCHMARK_ALERT partition_guard_failed")
        return 1


def main() -> int:
    with SessionLocal() as db:
        return run(db, today=datetime.now(ZoneInfo("Asia/Kolkata")).date())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sys.exit(main())
