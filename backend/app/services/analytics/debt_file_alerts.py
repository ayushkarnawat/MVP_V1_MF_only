"""Debt disclosure health, shared by the monthly intake and Admin readers."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeReportedValuation
from app.services.fund_classification import AssetClass, classify_fund

_DEBT_ROWS = {AssetType.DEBT, AssetType.CASH_EQUIVALENT}


def _has_ratings(rows) -> bool:
    return any(row.asset_type in _DEBT_ROWS and (row.rating_raw or "").strip() for row in rows)


def debt_file_alerts(previous_rows: list[SchemeHolding], new_rows: list[SchemeHolding], house: str) -> list[str]:
    """Flag lost rating values, including a missing or now-empty rating column."""
    if (any(row.asset_type in _DEBT_ROWS for row in new_rows)
            and _has_ratings(previous_rows) and not _has_ratings(new_rows)):
        return [f"DEBT_FILE_NO_RATING_COLUMN house={house}"]
    return []


@dataclass(frozen=True)
class RatingAlertState:
    scheme_id: uuid.UUID
    fund_name: str
    house: str
    month: date  # first of the disclosure month, never the job's run date


def _debt_batches(db: Session, house: str | None = None):
    query = (db.query(Scheme, DisclosureBatch)
             .join(DisclosureBatch, DisclosureBatch.scheme_id == Scheme.id)
             .filter(DisclosureBatch.status == DisclosureBatchStatus.WRITTEN))
    if house is not None:
        query = query.filter(Scheme.amc_name == house)
    return [(scheme, batch) for scheme, batch in query.order_by(DisclosureBatch.as_of_date.desc())
            if classify_fund(scheme.sebi_category, scheme.name).asset_class == AssetClass.DEBT]


def rating_alert_state(db: Session) -> list[RatingAlertState]:
    """Current missing-rating funds for Admin, even on a fund's first import.

    Reads the newest successful disclosure per scheme; a failed retry cannot
    replace it. No ratings on debt rows is the parser's observable missing-column
    signal; an all-blank rating column has the same state.
    """
    db.flush()
    state, seen = [], set()
    for scheme, batch in _debt_batches(db):
        if scheme.id in seen:
            continue
        seen.add(scheme.id)
        rows = db.query(SchemeHolding).filter_by(batch_id=batch.id).all()
        if any(row.asset_type in _DEBT_ROWS for row in rows) and not _has_ratings(rows):
            state.append(RatingAlertState(scheme.id, scheme.name, scheme.amc_name,
                                          batch.as_of_date.replace(day=1)))
    return sorted(state, key=lambda row: (row.house, row.fund_name, str(row.scheme_id)))


def debt_house_alerts(db: Session, house: str, as_of: date) -> list[str]:
    """Compare each fund to its preceding batch; count footers once per family."""
    db.flush()
    batches = _debt_batches(db, house)
    lines, families = [], {}
    for scheme, batch in batches:
        if batch.as_of_date != as_of:
            continue
        rows = db.query(SchemeHolding).filter_by(batch_id=batch.id).all()
        if not any(row.asset_type in _DEBT_ROWS for row in rows):
            continue
        previous = next((old for fund, old in batches
                         if fund.id == scheme.id and old.as_of_date < as_of), None)
        if previous is not None:
            old_rows = db.query(SchemeHolding).filter_by(batch_id=previous.id).all()
            for line in debt_file_alerts(old_rows, rows, house):
                if line not in lines:
                    lines.append(line)
        has_footer = db.query(SchemeReportedValuation.id).filter_by(
            scheme_id=scheme.id, reference_period=as_of, method="file_footer").first() is not None
        key = scheme.base_name or scheme.name
        families[key] = families.get(key, False) or has_footer
    if families:
        missing = sum(not found for found in families.values())
        if missing * 2 > len(families):
            share = Decimal(missing) * 100 / Decimal(len(families))
            pct = format(share.quantize(Decimal("0.01")), "f").rstrip("0").rstrip(".")
            lines.append(f"DEBT_FOOTER_MISSING_MANY house={house} share={pct}")
    return lines
