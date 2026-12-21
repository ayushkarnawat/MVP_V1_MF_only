"""Backfill completed disclosure months into scheme_holdings_history.

Sources (--source, default bucket): "bucket" reads the raw files the daily disclosure job kept in
PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET (portfolio-disclosures/<amc>/<yyyy-mm>/); "public" downloads the
fund house's own monthly files through the daily job's locator, paced by --pace-seconds before every
request (public downloads: get the owner's yes first); "both" tries the bucket first, then the site.
Files go through the daily job's own parser, matcher and sum check; see
app/services/analytics/portfolio_disclosure_backfill.py. Always run --dry-run first: it reads and
parses but writes nothing.
Commits are all-or-nothing per run: any reader or write failure rolls back
every row staged by that invocation.
Undo deletes by run_id alone; --amc is optional and does not restrict undo.
"""
import argparse
import json
import logging
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeHoldingHistory
from app.services.analytics.portfolio_disclosure_backfill import (
    DEFAULT_PACE_SECONDS, ArchiveHolding, DisclosureArchiveReader, UnknownFundHouseError, build_sources,
)

logger = logging.getLogger(__name__)

__all__ = ["ArchiveHolding", "ArchiveReader", "BackfillResult", "main", "run"]


class ArchiveReader(Protocol):
    def read_month(self, amc: str, month: date) -> Sequence[ArchiveHolding] | None:
        """Return matched holdings from the AMC archive, or None if unavailable."""
        ...


class UnconfiguredReader:
    def read_month(self, amc: str, month: date) -> None:
        return None


@dataclass
class BackfillResult:
    amc: str | None
    run_id: str | None = None
    status: str = "complete"
    months_requested: int = 0
    months_without_archive: int = 0
    scheme_months_skipped: int = 0
    rows_available: int = 0
    rows_written: int = 0
    rows_colliding: int = 0
    rows_deleted: int = 0


class UnknownSchemeError(ValueError):
    """The archive references a scheme outside the resolved fund house."""


def _existing_months(db: Session, first_scheme_ids: Sequence[UUID]) -> dict[UUID, set[date]]:
    # Resolve the reader's AMC key through its matched scheme IDs, rather than
    # assuming the key equals the display name stored in schemes.amc_name.
    houses = select(Scheme.amc_name).where(Scheme.id.in_(first_scheme_ids))
    scheme_ids = list(db.scalars(select(Scheme.id).where(Scheme.amc_name.in_(houses))))
    existing: dict[UUID, set[date]] = {scheme_id: set() for scheme_id in scheme_ids}
    for scheme_id, month in db.execute(select(
        SchemeHoldingHistory.scheme_id, SchemeHoldingHistory.month,
    ).where(SchemeHoldingHistory.scheme_id.in_(scheme_ids)).distinct()):
        existing[scheme_id].add(month)
    for scheme_id, day in db.execute(select(
        DisclosureBatch.scheme_id, DisclosureBatch.as_of_date,
    ).where(
        DisclosureBatch.scheme_id.in_(scheme_ids),
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        select(SchemeHolding.id).where(SchemeHolding.batch_id == DisclosureBatch.id).exists(),
    )):
        existing[scheme_id].add(day.replace(day=1))
    return existing


def run(
    db: Session, reader: ArchiveReader, *, amc: str, months: int,
    today: date, dry_run: bool,
) -> BackfillResult:
    """Stage history rows only; the caller owns commit or rollback."""
    if months < 1:
        raise ValueError("months must be positive")
    run_id = None if dry_run else uuid4()
    result = BackfillResult(amc=amc, run_id=str(run_id) if run_id else None, months_requested=months)
    existing: dict[UUID, set[date]] | None = None
    # The current month is still incomplete: start at the preceding month.
    current = today.year * 12 + today.month - 1
    for offset in range(1, months + 1):
        index = current - offset
        month = date(index // 12, index % 12 + 1, 1)
        rows = reader.read_month(amc, month)
        if rows is None:
            result.months_without_archive += 1
            continue
        by_scheme: dict[UUID, list[ArchiveHolding]] = {}
        for row in rows:
            by_scheme.setdefault(row.scheme_id, []).append(row)
        if by_scheme and existing is None:
            existing = _existing_months(db, list(by_scheme))
        for scheme_id, holdings in by_scheme.items():
            if scheme_id not in existing:
                raise UnknownSchemeError(f"Unknown scheme_id {scheme_id} for this fund house")
            if month in existing[scheme_id]:
                result.scheme_months_skipped += 1
                continue
            unique: dict[tuple[str | None, str], ArchiveHolding] = {}
            for row in holdings:
                unique.setdefault((row.isin, row.name), row)
            written = len(unique)
            if not dry_run:
                insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
                inserted = db.execute(insert(SchemeHoldingHistory.__table__).values([
                    dict(asdict(row), month=month, run_id=run_id) for row in unique.values()
                ]).on_conflict_do_nothing())
                written = inserted.rowcount
                result.rows_written += written
            result.rows_available += written
            skipped = len(holdings) - written
            result.rows_colliding += skipped
            if skipped:
                logger.warning("holdings backfill: %s colliding rows skipped for scheme %s month %s",
                               skipped, scheme_id, month)
            existing[scheme_id].add(month)
    if result.months_without_archive == months:
        result.status = "no_archive"
        result.run_id = None
    if not dry_run:
        db.flush()
    return result


def main(
    argv: Sequence[str] | None = None, *, reader: ArchiveReader | None = None,
    today: date | None = None,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--amc", help="Required for dry-run and commit; ignored for undo")
    parser.add_argument("--months", type=int, default=36)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--commit", action="store_true")
    modes.add_argument("--undo", type=UUID, metavar="run_id")
    parser.add_argument("--source", choices=("bucket", "public", "both"), default="bucket",
                        help="Where to read old months from (default: the archive bucket only)")
    parser.add_argument("--pace-seconds", type=Decimal, default=DEFAULT_PACE_SECONDS,
                        help="Pause before every request to a fund house's site (public source)")
    args = parser.parse_args(argv)
    if args.undo is None and not args.amc:
        parser.error("--amc is required for --dry-run and --commit")
    if args.months < 1:
        parser.error("--months must be positive")
    if not args.pace_seconds.is_finite() or args.pace_seconds < 0:
        parser.error("--pace-seconds must be zero or more")
    with SessionLocal() as db:
        summary = None
        missing: list[str] = []
        try:
            if args.undo is not None:
                deleted = db.execute(delete(SchemeHoldingHistory).where(
                    SchemeHoldingHistory.run_id == args.undo,
                ))
                result = BackfillResult(amc=args.amc, run_id=str(args.undo), rows_deleted=deleted.rowcount)
            else:
                active = reader
                if active is None:
                    sources, missing = build_sources(args.source, pace_seconds=args.pace_seconds)
                    if sources:
                        active = DisclosureArchiveReader(db, args.amc, sources)
                        summary = active
                result = run(
                    db, active if active is not None else UnconfiguredReader(),
                    amc=args.amc, months=args.months, today=today if today is not None else date.today(),
                    dry_run=args.dry_run,
                )
            if not args.dry_run and result.status != "no_archive":
                db.commit()
        except (UnknownSchemeError, UnknownFundHouseError) as error:
            db.rollback()
            print(f"Error: {error}", file=sys.stderr)
            return 1
        except Exception:
            db.rollback()
            raise
        payload = asdict(result)
        payload["reader_configured"] = reader is not None or summary is not None
        if args.undo is None and reader is None:
            payload["source"] = args.source
            if missing:
                payload["source_unavailable"] = missing
            if summary is not None:
                payload["reader"] = summary.summary()
        print(json.dumps(payload, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
