"""Debt disclosure health, shared by the monthly intake and Admin readers."""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeReportedValuation
from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
from app.services.fund_classification import AssetClass, classify_fund

logger = logging.getLogger(__name__)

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


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _footer_month(db: Session, batches, as_of: date):
    """Per family: did any plan's batch for `as_of` carry a file footer; plus each debt batch."""
    families, month_batches = {}, []
    for scheme, batch in batches:
        if batch.as_of_date != as_of:
            continue
        rows = db.query(SchemeHolding).filter_by(batch_id=batch.id).all()
        if not any(row.asset_type in _DEBT_ROWS for row in rows):
            continue
        month_batches.append((scheme, batch, rows))
        has_footer = db.query(SchemeReportedValuation.id).filter_by(
            scheme_id=scheme.id, reference_period=as_of, method="file_footer").first() is not None
        key = scheme.base_name or scheme.name
        families[key] = families.get(key, False) or has_footer
    return families, month_batches


def _gap(families: dict[str, bool]) -> Decimal | None:
    """Share of families without a footer, when more than half lack one."""
    missing = sum(not found for found in families.values())
    if not families or missing * 2 <= len(families):
        return None
    return Decimal(missing) * 100 / Decimal(len(families))


def debt_house_alerts(db: Session, house: str, as_of: date, *, since: datetime | None = None) -> list[str]:
    """Compare each fund to its preceding batch; count footers once per family.

    Returns the lines to e-mail. Most houses never print the footer (average maturity, YTM,
    modified duration), so a footer gap alone is not news: it is e-mailed only when a house that
    printed footers stops, or when an unknown house shows the gap for the first time, and at most
    once per house per disclosure month (`since` = this run's start: if the house already had
    debt batches for the month before it, an earlier run judged that month). The gap itself is
    always logged per house, which the Admin job record keeps as a warning, without an e-mail.
    "Printed before" is True when the registry's `prints_debt_footer` flag (seeded from the 9 Dec 2026
    file check) is True; otherwise the house's previous stored month when there is one, else the flag.
    """
    db.flush()
    batches = _debt_batches(db, house)
    lines = []
    families, month_batches = _footer_month(db, batches, as_of)
    for scheme, batch, rows in month_batches:
        previous = next((old for fund, old in batches
                         if fund.id == scheme.id and old.as_of_date < as_of), None)
        if previous is not None:
            old_rows = db.query(SchemeHolding).filter_by(batch_id=previous.id).all()
            for line in debt_file_alerts(old_rows, rows, house):
                if line not in lines:
                    lines.append(line)
    share = _gap(families)
    if share is None:
        return lines
    pct = format(share.quantize(Decimal("0.01")), "f").rstrip("0").rstrip(".")
    month = as_of.strftime("%Y-%m")
    # Review M2 (10 Dec 2026): a registry flag of True wins over stored months. Batches written before this
    # release were read by a reader that missed these houses' footers, so their stored "gap" is our error, not
    # the house's; letting it win would silence a real stop forever. Stored months decide only when the flag is
    # False or unknown (a house flagged non-printing that did print and stopped is still news).
    entry = AMC_DISCLOSURE_RESOLVERS.get(house)
    flag = entry.prints_debt_footer if entry is not None else None
    printed_before = True if flag is True else None
    if printed_before is None:
        for earlier in sorted({b.as_of_date for _, b in batches if b.as_of_date < as_of}, reverse=True):
            earlier_families, _ = _footer_month(db, batches, earlier)
            if earlier_families:
                printed_before = _gap(earlier_families) is None
                break
    if printed_before is None:
        printed_before = flag
    expected = {True: "printed", False: "not_printed", None: "unknown"}[printed_before]
    # Review M1 (10 Dec 2026): this per-house line is a job-record warning only. Its token must not be one
    # run-job.sh's ATTENTION_PATTERN matches (DEBT_FOOTER_MISSING_MANY was, so every run e-mailed).
    logger.warning("PORTFOLIO_DISCLOSURE_ALERT amc=%s reason=debt_footer_gap detail=DEBT_FOOTER_GAP "
                   "house=%s month=%s share=%s expected=%s", house, house, month, pct, expected)
    already_judged = since is not None and any(
        batch.written_at is None or _aware(batch.written_at) < _aware(since) for _, batch, _ in month_batches)
    if already_judged or printed_before is False:
        return lines
    if printed_before:
        lines.append(f"DEBT_FOOTER_STOPPED house={house} month={month} share={pct} - this fund house used to "
                     "print average maturity, yield and duration at the foot of its debt portfolios and has "
                     "stopped; debt screens use factsheet or computed figures until it prints them again")
    else:
        lines.append(f"DEBT_FOOTER_FIRST_SEEN house={house} month={month} share={pct} - first time seen: this "
                     "fund house does not print average maturity, yield and duration at the foot of its debt "
                     "portfolios; no further e-mail unless it starts printing them and later stops")
    return lines
