"""RBI weekly backfill. Source: RBI. Use a migrated Postgres database.

Example: python scripts/tbill_backfill.py --prids-file /data/rbi-prids.json
The JSON list is [{"date": "2016-05-11", "prid": 36953}, ...].
"""
import argparse
import asyncio
import json
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.analytics.tbill_series import DEFAULT_CACHE, RbiAuctionClient, load_series
from app.services.settings import get_setting


def backfill(db: Session, since: date = date(2016, 1, 1), *, client: RbiAuctionClient | None = None,
             on: date | None = None) -> int:
    on = on or datetime.now(ZoneInfo('Asia/Kolkata')).date()
    series = get_setting(db, 'risk_free.series', 'tbill_91d', on=on)
    rows = asyncio.run((client or RbiAuctionClient()).fetch(since))
    return load_series(db, series, [(day, rate) for day, rate in rows if since <= day <= on])


def arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--since', type=date.fromisoformat, default=date(2016, 1, 1))
    parser.add_argument('--prids-file', type=Path)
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
            count = backfill(db, args.since, client=client_for(args))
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
