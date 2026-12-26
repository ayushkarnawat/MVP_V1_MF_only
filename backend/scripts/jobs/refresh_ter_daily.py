import argparse
import asyncio
from datetime import datetime
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.analytics.amfi_ter_client import TerRefreshResult, refresh_ter

logger = logging.getLogger(__name__)


async def main_async(db: Session, month: str | None = None) -> TerRefreshResult:
    # Daily at 09:00 IST, fetching sequentially and resuming stored pages.
    # --month MM-YYYY processes that month instead (the deploy rebuilds last
    # month first, whose feed is complete; 8 Oct).
    result = await refresh_ter(db, month=month)
    logger.info(
        "refresh_ter_daily: success=%s month=%s schemes=%d matched=%d no_match=%d new_links=%d seconds=%.1f",
        result.success, result.month, result.schemes, result.matched, result.no_match, result.new_links, result.seconds,
    )
    return result


def _month(value: str) -> str:
    """AMFI's month format, "MM-YYYY"; rejected before anything is fetched."""
    try:
        datetime.strptime(value, "%m-%Y")
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f'expected MM-YYYY, e.g. 09-2026, got {value!r}') from exc
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Refresh AMFI TER into scheme_ter.")
    parser.add_argument("--month", type=_month, help='AMFI TER month as "MM-YYYY"; default: the latest published month')
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        result = asyncio.run(main_async(db, month=args.month))
    if result.pages_failed > 0:
        print(f"ALERT ter-daily: {result.pages_failed} of {result.pages_total} pages failed", file=sys.stderr)
        return 1
    if not result.success:
        print(f"ALERT ter-daily: {result.reason or 'no expense ratios saved'}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
