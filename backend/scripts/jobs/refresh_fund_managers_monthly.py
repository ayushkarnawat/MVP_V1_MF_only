# backend/scripts/jobs/refresh_fund_managers_monthly.py
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.db.session import SessionLocal
from app.services.analytics.amfi_factsheet_client import FundManagerRefreshResult, refresh_fund_managers
from scripts.job_summary import emit_summary
from app.services.intake.arrivals import arrived, newest_months

logger = logging.getLogger(__name__)


async def main_async(db) -> FundManagerRefreshResult:
    result = await refresh_fund_managers(db)
    logger.info(
        "refresh_fund_managers_monthly: success=%s amcs_processed=%d amcs_failed=%d "
        "schemes_matched=%d schemes_unmatched=%d amcs_waiting=%d seconds=%.1f",
        result.success, result.amcs_processed, result.amcs_failed,
        result.schemes_matched, result.schemes_unmatched, result.amcs_waiting, result.seconds,
    )
    return result


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        before = newest_months(db, 'factsheet')
        result = asyncio.run(main_async(db))
        new_houses = arrived(before, newest_months(db, 'factsheet'))
    emit_summary(done=result.amcs_processed, waiting=result.amcs_waiting, failed=result.amcs_failed,
                 by_hand=result.by_hand, schemes_saved=result.schemes_matched, arrived=new_houses)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
