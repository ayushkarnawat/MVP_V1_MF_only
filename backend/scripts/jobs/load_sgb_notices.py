#!/usr/bin/env python3
"""Load RBI reference anchors only; holding redemption belongs to H-G6a."""
import argparse
import asyncio
import logging
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.metals import MetalRateAnchor
from app.services.analytics import rbi_release_discovery as discovery
from app.services.metals.anchors import NoticeFormatError, parse_notice, store_anchors
from app.services.metals.calibration import check_anchor_error

logger = logging.getLogger(__name__)

# One notice RBI words in a new way is skipped (SGB_NOTICE_UNPARSED) and the rest still load. The run fails
# only when no fetched notice parsed, or when more than this share could not be read: then the wording has
# changed broadly and an operator must look before anchors go further stale.
MAX_UNPARSED_SHARE = 0.25


class NoticesUnreadable(RuntimeError):
    pass


class _SgbListing(discovery._ListingParser):
    def handle_endtag(self, tag):
        if tag == 'a':
            title = ' '.join(''.join(self._text).split()).casefold()
            # The half-yearly "SGB Scheme Calendar for premature redemption" (real prid 61071, 62269, 63416)
            # lists dates only, never a price, so it is not a price notice.
            if self._prid is not None and 'sovereign gold bond' in title and 'calendar' not in title and (
                    'redemption' in title or 'issue price' in title):
                self.prids.add(self._prid)
            self._prid = None


async def fetch_notices(start: date, end: date) -> list[tuple[str, str]]:
    async with httpx.AsyncClient(timeout=60) as http:
        response = await discovery._request(http, 'GET')
        response.raise_for_status()
        fields = discovery.parse_form(response.text)
        year, month = start.year, start.month
        prids = set()
        while (year, month) <= (end.year, end.month):
            response = await discovery._request(http, 'POST', data={**fields,
                'hdnYear': str(year), 'hdnMonth': str(month), 'UsrFontCntr$btn': ''})
            response.raise_for_status()
            parser = _SgbListing()
            parser.feed(response.text)
            parser.close()
            fields = discovery.parse_form(response.text)
            prids.update(parser.prids)
            year, month = (year+1, 1) if month == 12 else (year, month+1)
        notices = []
        for prid in sorted(prids):
            await asyncio.sleep(1)
            url = discovery.RBI_LISTING_URL + '?prid=' + str(prid)
            response = await http.get(url, headers={'User-Agent': discovery.USER_AGENT}, follow_redirects=False)
            response.raise_for_status()
            if response.status_code != 200:
                raise ValueError('RBI notice did not return 200')
            notices.append((url, response.text))
        return notices


def run(db: Session, notices: list[tuple[str, str]]) -> dict[int, int]:
    # Parse everything before writes; exact notice dates feed tracking checks unchanged.
    parsed = []
    unparsed = 0
    for url, html in notices:
        try:
            parsed.extend((anchor, url) for anchor in parse_notice(html))
        except NoticeFormatError as exc:
            # No guessed date or price is ever stored for a notice the parser cannot read.
            unparsed += 1
            logger.warning('SGB_NOTICE_UNPARSED source=%s reason=%s', url, exc)
    if unparsed:
        logger.warning('SGB_NOTICE_ALERT unparsed=%s of %s notices; skipped, nothing guessed', unparsed, len(notices))
    if notices and (not parsed or unparsed / len(notices) > MAX_UNPARSED_SHARE):
        raise NoticesUnreadable(f'{unparsed} of {len(notices)} RBI SGB notices unparsable '
                                f'(limit {MAX_UNPARSED_SHARE:.0%}); no anchors stored')
    for anchor, url in sorted(parsed, key=lambda item: (item[0].anchor_date, item[0].window_end)):
        error = check_anchor_error(db, anchor)
        logger.info('METAL_NOTICE_TRACKING date=%s window=%s:%s error_pct=%s source=%s',
                    anchor.anchor_date, anchor.window_start, anchor.window_end, error, url)
        store_anchors(db, [anchor], url)
    counts = dict(sorted(Counter(row.anchor_date.year for row in db.scalars(
        select(MetalRateAnchor).where(MetalRateAnchor.metal == 'gold'))).items()))
    logger.info('METAL_ANCHOR_COUNTS %s', counts)
    return counts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Store RBI SGB anchors; never close holdings.')
    parser.add_argument('--from', dest='start', type=date.fromisoformat)
    parser.add_argument('--to', dest='end', type=date.fromisoformat)
    parser.add_argument('--file', type=Path)
    parser.add_argument('--source-url')
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    end = args.end or datetime.now(ZoneInfo('Asia/Kolkata')).date()
    try:
        with SessionLocal() as db:
            latest = db.scalar(select(MetalRateAnchor.anchor_date).where(
                MetalRateAnchor.metal == 'gold', MetalRateAnchor.kind != 'rbi_statistics')
                .order_by(MetalRateAnchor.anchor_date.desc()).limit(1))
            # RBI publishes a notice a day or more before its due date, so a due date early in a month
            # has its notice in the month before.
            start = args.start or ((latest - timedelta(days=7)).replace(day=1) if latest else date(2015, 1, 1))
            if start > end or (args.file and not args.source_url):
                raise ValueError('Invalid date range or missing --source-url for local notice')
            notices = [(args.source_url, args.file.read_text(encoding='utf-8'))] if args.file else asyncio.run(fetch_notices(start, end))
            if args.start is None and not args.file and latest and not notices:
                raise ValueError(f"RBI's list from {start} holds no gold bond notice; the last saved one is {latest}")
            run(db, notices)
            db.commit()
    except Exception:
        logger.exception('sgb-notices-weekly failed')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
