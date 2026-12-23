"""Short-lived, month-scoped TER pages in the disclosure archive."""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta, timezone

from app.services.import_.file_storage import build_s3_client
from app.services.admin import degraded

logger = logging.getLogger(__name__)


class TerPageStore:
    def __init__(self):
        self.bucket = os.environ.get('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET')

    def load(self, month: str) -> dict[int, dict]:
        """Pages of a run that did not finish. After a complete run there is nothing to resume: ratios change
        during the month, so the next run asks for every page again."""
        pages = {}
        if not self.bucket:
            return pages
        unfinished = self._days(month)
        if unfinished == []:
            return pages
        # Pages of an earlier complete run stay in the bucket: only those saved since the first unfinished day count.
        since = unfinished[0] if unfinished else ''
        try:
            client = build_s3_client()
            for listing in client.get_paginator('list_objects_v2').paginate(
                Bucket=self.bucket, Prefix=f'ter/{month}/page-',
            ):
                for obj in listing.get('Contents', []):
                    stored = json.loads(client.get_object(Bucket=self.bucket, Key=obj['Key'])['Body'].read())
                    if stored['saved_at'][:10] < since:
                        continue
                    if datetime.fromisoformat(stored['saved_at']) >= datetime.now(timezone.utc) - timedelta(days=3):
                        page = int(obj['Key'].rsplit('page-', 1)[1].removesuffix('.json'))
                        pages[page] = stored['payload']
        except Exception:
            logger.warning('TER page archive load failed', exc_info=True)
            degraded.record_degraded('Expense ratios', 'archive', month, 'Stored pages could not be loaded')
        if 1 in pages:
            count = pages[1].get('meta', {}).get('pageCount')
            pages = {page: payload for page, payload in pages.items()
                     if payload.get('meta', {}).get('pageCount') == count}
        return pages

    def save(self, month: str, page: int, payload: dict) -> None:
        self._put(f'ter/{month}/page-{page}.json', {
            'saved_at': datetime.now(timezone.utc).isoformat(),
            'page_count': payload.get('meta', {}).get('pageCount'), 'payload': payload,
        })

    def _put(self, key: str, payload: dict) -> None:
        if not self.bucket:
            return
        try:
            build_s3_client().put_object(Bucket=self.bucket, Key=key, Body=json.dumps(payload).encode())
        except Exception:
            logger.warning('TER page archive save failed', exc_info=True)
            degraded.record_degraded('Expense ratios', 'archive', key.split('/')[1], 'Stored pages could not be saved')

    def incomplete_days(self, month: str, incomplete: bool) -> int:
        if not self.bucket:
            return int(incomplete)
        today = datetime.now(timezone.utc).date().isoformat()
        days = sorted(set((self._days(month) or []) + [today])) if incomplete else []
        self._put(f'ter/{month}/incomplete.json', {'days': days})
        return len(days)

    def _days(self, month: str) -> list[str] | None:
        """Days without a complete run; [] after a complete one; None when no run has ended yet."""
        try:
            stored = json.loads(build_s3_client().get_object(
                Bucket=self.bucket, Key=f'ter/{month}/incomplete.json')['Body'].read())
            return stored['days']
        except Exception as exc:
            if getattr(exc, 'response', {}).get('Error', {}).get('Code') not in ('NoSuchKey', '404'):
                logger.warning('TER incomplete marker load failed', exc_info=True)
                degraded.record_degraded('Expense ratios', 'archive', month, 'Incomplete day count could not be loaded')
            return None
