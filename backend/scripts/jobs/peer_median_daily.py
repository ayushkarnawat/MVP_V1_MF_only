"""Rebuild debt peer levels and risk bands from the local NAV store."""
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.reference import NavHistory, Scheme
from app.services.analytics.peer_median import compute_debt_thresholds, store_peer_median
from app.services.analytics.scheme_universe import canonical_category
from app.services.fund_classification import AssetClass, classify_fund
from app.services.classifier_overrides import overrides_for

logger = logging.getLogger(__name__)


def run(db: Session, *, today: date) -> int:
    try:
        groups, types = set(), set()
        overrides = overrides_for(db, on=today)
        for scheme in db.scalars(select(Scheme).where(Scheme.plan_type.is_not(None))):
            fc = classify_fund(scheme.sebi_category, scheme.name, override=overrides.get(scheme.id))
            if fc.asset_class != AssetClass.DEBT:
                continue
            groups.add((canonical_category(scheme.sebi_category), scheme.plan_type))
            if fc.debt_type is not None:
                types.add((fc.debt_type, scheme.plan_type))
        start = db.scalar(select(func.min(NavHistory.date)).where(NavHistory.date <= today))
        if start is not None:
            for category, plan in sorted(groups):
                store_peer_median(db, category, plan, start, today)
        for debt_type, plan in sorted(types):
            compute_debt_thresholds(db, debt_type, plan, today)
        db.commit()
        logger.info("PEER_MEDIAN groups=%s", len(groups))
        return 0
    except Exception:
        db.rollback()
        logger.exception("peer_median_failed")
        return 1


def main(argv: list[str]) -> int:
    if argv:
        raise ValueError("No arguments accepted")
    with SessionLocal() as db:
        if db.get_bind().dialect.name != "postgresql":
            logger.error("Peer median job requires Postgres")
            return 1
        return run(db, today=datetime.now(ZoneInfo("Asia/Kolkata")).date())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sys.exit(main(sys.argv[1:]))
