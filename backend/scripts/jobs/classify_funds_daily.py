"""Append class history only when a scheme's classification changes."""
import logging
import sys
import uuid
from collections import Counter
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.reference import FundClassLog, Scheme
from app.services.classifier_overrides import overrides_for
from app.services.admin import degraded
from app.services.fund_classification import ClassSource, classify_fund

logger = logging.getLogger(__name__)


def run(db: Session, *, today: date, now: datetime | None = None) -> int:
    try:
        seen_at = now if now is not None else datetime.now(timezone.utc)
        overrides = overrides_for(db, on=today)
        unknown, changed = {}, 0
        unknown_counts: Counter[str] = Counter()
        for scheme in db.scalars(select(Scheme).order_by(Scheme.id)):
            fc = overrides.get(scheme.id)
            if fc is None:
                fc = unknown.get(scheme.sebi_category)
                if fc is None:
                    fc = classify_fund(scheme.sebi_category, scheme.name)
                    if fc.source == ClassSource.UNKNOWN_HEADING:
                        unknown[scheme.sebi_category] = fc
            if fc.source == ClassSource.UNKNOWN_HEADING:
                unknown_counts[scheme.sebi_category or ""] += 1
            if scheme.tax_class_override:
                fc = replace(fc, tax_class=scheme.tax_class_override)
            newest = db.scalar(select(FundClassLog).where(
                FundClassLog.scheme_id == scheme.id, FundClassLog.seen_on <= today,
            ).order_by(FundClassLog.seen_on.desc(), FundClassLog.seen_at.desc(), FundClassLog.id.desc()).limit(1))
            current = (fc.asset_class.value, fc.debt_type.value if fc.debt_type else None,
                       fc.tax_class, fc.source.value)
            if newest is not None and current == (newest.asset_class, newest.debt_type, newest.tax_class, newest.source):
                continue
            # Ids are random, so same-day order is carried by seen_at (readers sort seen_on, seen_at, id).
            row = FundClassLog(id=uuid.uuid4(), scheme_id=scheme.id, seen_on=today, seen_at=seen_at)
            db.add(row)
            row.asset_class, row.debt_type, row.tax_class, row.source = current
            changed += 1
        db.commit()
        for heading, count in sorted(unknown_counts.items()):
            degraded.record_degraded(feature="fund-categories", kind="unknown_name",
                                     scope_key=heading, detail=f"{count} funds")
        logger.info("CLASSIFY_FUNDS changed=%s", changed)
        return 0
    except Exception:
        db.rollback()
        logger.exception("classify_funds_failed")
        return 1


def main(argv: list[str]) -> int:
    if argv:
        raise ValueError("No arguments accepted")
    with SessionLocal() as db:
        if db.get_bind().dialect.name != "postgresql":
            logger.error("Class log job requires Postgres")
            return 1
        return run(db, today=datetime.now(ZoneInfo("Asia/Kolkata")).date())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sys.exit(main(sys.argv[1:]))
