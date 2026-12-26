import asyncio
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.contacts.directory_builder import BuildOutcome, build_drafts
from scripts.job_summary import emit_summary

logger = logging.getLogger(__name__)


async def main_async(db: Session) -> BuildOutcome:
    result = await build_drafts(db, now=datetime.now(timezone.utc))
    db.commit()
    emit_summary(new_drafts=result.new_drafts, changed=result.changed, unchanged=result.unchanged,
                 failed_sources=len(result.failed_sources))
    logger.info("directory_builder_monthly: new_drafts=%s changed=%s unchanged=%s failed_sources=%s",
                result.new_drafts, result.changed, result.unchanged, len(result.failed_sources))
    return result


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        result = asyncio.run(main_async(db))
    if result.failed_sources:
        print(f"ALERT directory-builder-monthly: could not read {', '.join(result.failed_sources)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
