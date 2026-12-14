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
            try:
                rows = await fetch_kind(kind, client)
            except (ValueError, httpx.HTTPError) as error:
                # Fix round 3 (14 Dec 2026): a page that cannot be read (layout change, cut-off page, blocked or slow
                # site) writes nothing for this kind and keeps the stored list, and the run carries on with the other
                # kinds. SEBI_REGISTER_SHORT_ALERT is already on run-job.sh's allow-list, so the run is marked
                # 'attention' and e-mailed instead of failing with a traceback that stops every later kind.
                detail = " ".join(str(error).split()).replace('"', "'")[:200] or type(error).__name__
                print(f'SEBI_REGISTER_SHORT_ALERT kind={kind} reason=fetch_failed detail="{detail}"')
                logger.warning("sebi_register_weekly: %s not refreshed: %r", kind, error)
                continue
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
