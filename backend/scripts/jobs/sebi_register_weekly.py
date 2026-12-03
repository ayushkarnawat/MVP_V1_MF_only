import asyncio
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import httpx
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.contacts.register_copy import REGISTER_KINDS, REQUEST_GAP_SECONDS, apply_kind, fetch_kind
from app.services.source_watch.hooks import client_hooks

logger = logging.getLogger(__name__)


async def main_async(db: Session) -> None:
    written = skipped_short = count = last_count = 0
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, event_hooks=client_hooks("sebi_intermediary_register")) as client:
        for index, kind in enumerate(REGISTER_KINDS):
            if index:
                await asyncio.sleep(REQUEST_GAP_SECONDS)
            rows = await fetch_kind(kind, client)
            result = apply_kind(db, kind, rows, now=datetime.now(timezone.utc))
            db.commit()
            written += result.written
            skipped_short += int(result.skipped_short)
            count += result.count
            last_count += result.last_count
    # TODO(AD1-8): emit_summary(written=written, skipped_short=skipped_short, count=count, last_count=last_count).
    logger.info("sebi_register_weekly: written=%s skipped_short=%s count=%s last_count=%s", written, skipped_short, count, last_count)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        asyncio.run(main_async(db))


if __name__ == "__main__":
    main()
