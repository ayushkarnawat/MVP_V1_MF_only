"""Load the stored RBI weekly auction list and warn when the series is stale."""
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics.tbill_series import RbiAuctionClient
from app.services.settings import get_setting
from scripts.tbill_backfill import arguments, backfill, client_for

logger = logging.getLogger(__name__)


def run(db: Session, *, today: date, since: date = date(2016, 1, 1),
        client: RbiAuctionClient | None = None) -> int:
    try:
        month = today.replace(day=1)
        previous_month = date(month.year - 1, 12, 1) if month.month == 1 else date(month.year, month.month - 1, 1)
        count = backfill(db, since=since, client=client, on=today, discovery_start=previous_month,
                         discovery_optional=True)
        db.commit()
        series = get_setting(db, 'risk_free.series', 'tbill_91d', on=today)
        limit = get_setting(db, 'risk_free.max_age_days', 10, on=today)
        newest = db.scalar(select(func.max(BenchmarkIndexHistory.date)).where(
            BenchmarkIndexHistory.index_name == series,
            BenchmarkIndexHistory.return_type == BenchmarkReturnType.PRICE,
            BenchmarkIndexHistory.date <= today))
        days = (today - newest).days if newest else None
        if days is None or days > limit:
            # Existing cron wrapper emails BENCHMARK_ALERT lines on successful runs.
            logger.warning('BENCHMARK_ALERT TBILL_SERIES_STALE days=%s series=%s Source: RBI',
                           days if days is not None else 'missing', series)
        logger.info('TBILL_SERIES rows=%s label="91-day T-bill auction yield (RBI)" Source: RBI', count)
        return 0
    except Exception:
        db.rollback()
        logger.exception('BENCHMARK_ALERT tbill_series_failed Source: RBI')
        return 1


def main(argv: list[str]) -> int:
    args = arguments(argv)
    with SessionLocal() as db:
        if db.get_bind().dialect.name != 'postgresql':
            logger.error('T-bill job requires Postgres')
            return 1
        try:
            return run(db, today=datetime.now(ZoneInfo('Asia/Kolkata')).date(),
                       since=args.since, client=client_for(args))
        except Exception:
            logger.exception('BENCHMARK_ALERT tbill_config_failed Source: RBI')
            return 1


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    sys.exit(main(sys.argv[1:]))
