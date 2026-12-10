"""RBI weekly backfill. Source: RBI. Use a migrated Postgres database.

Example: python scripts/tbill_backfill.py --prids-file /data/rbi-prids.json
The JSON list is [{"date": "2016-05-11", "prid": 36953}, ...].
Use --discover to find releases from --since to today. A first run takes about
15 to 20 minutes (about 130 month posts plus about 570 release pages at one per
second); the cache makes a rerun fast.
"""
import argparse
import asyncio
import json
import logging
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.analytics.rbi_release_discovery import discover_prids
from app.services.analytics.tbill_series import DEFAULT_CACHE, RbiAuctionClient, load_series
from app.services.settings import get_setting
from app.services.source_watch.hooks import client_hooks


def backfill(db: Session, since: date = date(2016, 1, 1), *, client: RbiAuctionClient | None = None,
             on: date | None = None, discovery_start: date | None = None,
             discovery_optional: bool = False) -> int:
    on = on or datetime.now(ZoneInfo('Asia/Kolkata')).date()
    series = get_setting(db, 'risk_free.series', 'tbill_91d', on=on)
    client = client or RbiAuctionClient()
    rows = asyncio.run(client.fetch(since) if discovery_start is None else
                       _discover_and_fetch(client, since, discovery_start, on, discovery_optional))
    return load_series(db, series, [(day, rate) for day, rate in rows if since <= day <= on])


async def _discover_and_fetch(client: RbiAuctionClient, since: date, start: date,
                              end: date, optional: bool = False) -> list[tuple[date, Decimal]]:
    try:
        if client.http is None:
            async with httpx.AsyncClient(timeout=30, follow_redirects=False,
                                        event_hooks=client_hooks('rbi_tbill_auctions')) as http:
                prids = await discover_prids(http, start, end)
        else:
            prids = await discover_prids(client.http, start, end)
    except (httpx.HTTPError, ValueError) as exc:
        # A manual backfill must fail loudly. The daily job instead emails this alert, keeps
        # the known releases, and tries again tomorrow (the stale alert covers a long outage).
        if not optional:
            raise
        logging.warning('BENCHMARK_ALERT TBILL_DISCOVERY_FAILED reason=%s Source: RBI', type(exc).__name__)
        prids = []
    else:
        if not prids:
            logging.warning('BENCHMARK_ALERT TBILL_DISCOVERY_EMPTY Source: RBI')
    client.prids = tuple(sorted(set(client.prids) | set(prids)))
    return await client.fetch(since)


def arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--since', type=date.fromisoformat, default=date(2016, 1, 1))
    parser.add_argument('--prids-file', type=Path)
    parser.add_argument('--discover', action='store_true')
    parser.add_argument('--cache-dir', type=Path, default=DEFAULT_CACHE)
    return parser.parse_args(argv)


def client_for(args: argparse.Namespace) -> RbiAuctionClient:
    releases = None
    if args.prids_file:
        entries = json.loads(args.prids_file.read_text(encoding='utf-8'))
        releases = [(date.fromisoformat(row['date']), row['prid']) for row in entries]
    return RbiAuctionClient(releases=releases, cache_dir=args.cache_dir)


def main(argv: list[str]) -> int:
    args = arguments(argv)
    with SessionLocal() as db:
        if db.get_bind().dialect.name != 'postgresql':
            logging.error('T-bill backfill requires Postgres')
            return 1
        try:
            count = backfill(db, args.since, client=client_for(args),
                             discovery_start=args.since if args.discover else None)
            db.commit()
            logging.info('TBILL_BACKFILL rows=%s Source: RBI', count)
        except Exception:
            db.rollback()
            logging.exception('TBILL_BACKFILL failed; Source: RBI')
            return 1
    return 0


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    sys.exit(main(sys.argv[1:]))
