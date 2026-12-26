import asyncio
import logging
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.analytics.amfi_aaum_client import AaumResult, refresh_aaum_data
from scripts.job_summary import emit_summary

logger = logging.getLogger(__name__)


async def main_async(db: Session) -> AaumResult:
    result = await refresh_aaum_data(db)
    logger.info("refresh_aaum_quarterly: success=%s", result.reason is None)
    return result


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        result = asyncio.run(main_async(db))
    reason = result.reason
    if not result.saved:
        reason = reason or "no fund sizes saved"
    elif result.quarter_end is None:
        reason = reason or "no quarter end returned"
    elif (date.today() - result.quarter_end).days > 200:
        reason = f"quarter ended {result.quarter_end}, more than 200 days ago"
    emit_summary(saved=result.saved, quarter_end=str(result.quarter_end) if result.quarter_end else None)
    if reason:
        print(f"ALERT aaum-quarterly: {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
