"""Check outside sources and send the aggregated operations email."""
import asyncio
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import SessionLocal
from app.services.source_watch.check import run_source_check

logger = logging.getLogger(__name__)


async def main_async(db: Session, *, now: datetime | None = None) -> int:
    if not settings.source_check_enabled:
        return 0
    try:
        outcome = await run_source_check(db, now=now or datetime.now(timezone.utc))
        for line in outcome.new_changes:
            print(f"SOURCE_CHECK_ALERT source={line.source_name} reason={line.reason}")
    except Exception as exc:
        db.rollback()
        logger.error("SOURCE_CHECK_ALERT unexpected_failure error=%s", type(exc).__name__)
        return 1
    return 0


def main() -> int:
    if not settings.source_check_enabled:
        return 0
    with SessionLocal() as db:
        return asyncio.run(main_async(db))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    sys.exit(main())
