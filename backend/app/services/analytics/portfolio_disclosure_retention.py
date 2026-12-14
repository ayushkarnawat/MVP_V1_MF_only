"""Calendar retention and optional private failed-file archive."""
import logging
import os
import re
from datetime import date
from pathlib import PureWindowsPath

from sqlalchemy import Date, cast, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, SchemeHolding, SchemeHoldingHistory
from app.services.import_.file_storage import build_s3_client

logger = logging.getLogger(__name__)

# Calendar months kept per scheme, counting the newest disclosed month.
RETAIN_MONTHS = 6


def prune_old_batches(db: Session, today: date) -> int:
    # Handoff: newest RETAIN_MONTHS calendar months *per scheme*, not relative to the
    # job's current month (a September monthly disclosure must keep April too).
    newest = dict(db.query(DisclosureBatch.scheme_id, func.max(DisclosureBatch.as_of_date))
                  .filter(DisclosureBatch.as_of_date <= today)
                  .group_by(DisclosureBatch.scheme_id).all())
    cutoffs = {}
    for scheme_id, disclosed in newest.items():
        month = disclosed.year * 12 + disclosed.month - RETAIN_MONTHS
        cutoffs[scheme_id] = date(month // 12, month % 12 + 1, 1)
    latest = dict(db.query(DisclosureBatch.scheme_id, func.max(DisclosureBatch.as_of_date))
                  .filter(DisclosureBatch.status == DisclosureBatchStatus.WRITTEN, DisclosureBatch.as_of_date <= today)
                  .group_by(DisclosureBatch.scheme_id).all())
    ids = [batch.id for batch in db.query(DisclosureBatch)
           if batch.as_of_date <= today and batch.as_of_date < cutoffs[batch.scheme_id]
           and not (batch.status is DisclosureBatchStatus.WRITTEN
                   and batch.as_of_date == latest.get(batch.scheme_id))]
    dialect = db.get_bind().dialect.name
    for offset in range(0, len(ids), 400):
        chunk = ids[offset:offset+400]
        # Archive first, in the same transaction and chunk as the delete: if the insert raises,
        # nothing of this chunk (or any later one) is deleted.
        _archive_batches(db, chunk, dialect)
        db.query(SchemeHolding).filter(SchemeHolding.batch_id.in_(chunk)).delete(synchronize_session=False)
        db.query(DisclosureBatch).filter(DisclosureBatch.id.in_(chunk)).delete(synchronize_session=False)
    db.flush()
    return len(ids)


def _archive_batches(db: Session, batch_ids: list, dialect: str) -> None:
    """Copy the holdings of these batches into scheme_holdings_history (set-based, idempotent)."""
    month = (func.date(DisclosureBatch.as_of_date, "start of month") if dialect == "sqlite"
             else cast(func.date_trunc("month", DisclosureBatch.as_of_date), Date))
    columns = [
        "id", "scheme_id", "month", "isin", "name", "sector", "weight_pct", "shares",
        "market_value", "rating_raw", "rating_bucket", "ytm", "maturity_date", "instrument_kind",
    ]
    rows = select(
        SchemeHolding.id, DisclosureBatch.scheme_id, month, SchemeHolding.isin,
        SchemeHolding.instrument_name, SchemeHolding.sector_raw, SchemeHolding.pct_to_nav,
        SchemeHolding.quantity, SchemeHolding.market_value, SchemeHolding.rating_raw,
        SchemeHolding.rating_bucket, SchemeHolding.ytm, SchemeHolding.maturity_date,
        SchemeHolding.instrument_kind,
    ).join(DisclosureBatch, SchemeHolding.batch_id == DisclosureBatch.id).where(
        SchemeHolding.batch_id.in_(batch_ids))
    insert = sqlite_insert if dialect == "sqlite" else pg_insert
    # The source row UUID is the history primary key, so a retry of the same rows is a no-op even
    # when the isin is NULL (NULLs never collide in the unique key). Rows that collide on
    # (scheme, month, isin, name) with a different source row (the same security twice in a
    # month, or two batches in one month) keep the first copy; the skip is logged, never silent.
    result = db.execute(insert(SchemeHoldingHistory).from_select(columns, rows).on_conflict_do_nothing())
    selected = db.execute(select(func.count()).select_from(rows.subquery())).scalar_one()
    if result.rowcount is not None and result.rowcount >= 0 and result.rowcount < selected:
        logger.warning("holdings archive: %s of %s rows already present or colliding were not copied",
                       selected - result.rowcount, selected)


def archive_failed_file(data: bytes, amc_name: str, as_of: date, filename: str) -> str | None:
    bucket = os.environ.get('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET')
    if not bucket:
        return None
    slug = re.sub(r'[^a-z0-9]+', '-', amc_name.lower()).strip('-') or 'unknown'
    filename = PureWindowsPath(filename).name or 'disclosure.bin'
    key = f'failed/{as_of.year:04d}/{as_of.month:02d}/{slug}/{filename}'
    try:
        build_s3_client().put_object(Bucket=bucket, Key=key, Body=data)
    except Exception as exc:
        logger.warning('portfolio disclosure archive failed: %s', exc)
        return None
    return f's3://{bucket}/{key}'
