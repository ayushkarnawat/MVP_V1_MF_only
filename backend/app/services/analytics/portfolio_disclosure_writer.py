# backend/app/services/analytics/portfolio_disclosure_writer.py
"""Write stage: delete-all-rows-for-batch_id-then-reinsert, never a partial upsert --
re-running Write for the same batch is always safe, since nothing partial is ever left
behind to merge with (spec's Write-stage constraint)."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, SchemeHolding, SchemeReportedValuation
from app.services.analytics.debt_instruments import prc_cell_to_numbers, riskometer_to_number
from app.services.analytics.amfi_factsheet_client import FundFamily
from app.services.analytics.debt_numbers import computed_debt_numbers
from app.services.analytics.portfolio_disclosure_parsing import DebtFooter, ParsedHolding, SUM_CHECK_MIN, SUM_CHECK_MAX
from app.services.fund_classification import AssetClass, classify_fund

metric_priority = ("file_footer", "factsheet", "computed")


def upsert_debt_metric(db: Session, scheme_id: uuid.UUID, reference_period: date,
                       metric: str, value: Decimal, method: str, source_file: str, page: int = 0) -> None:
    """Keep the best available source for this exact scheme, period and metric."""
    db.flush()
    row = db.query(SchemeReportedValuation).filter_by(
        scheme_id=scheme_id, reference_period=reference_period, metric=metric).one_or_none()
    if row is not None and row.method in metric_priority:
        if metric_priority.index(row.method) < metric_priority.index(method):
            return
    if row is None:
        row = SchemeReportedValuation(scheme_id=scheme_id, reference_period=reference_period, metric=metric)
        db.add(row)
    row.value, row.basis, row.method = value, "not_stated", method
    row.source_file, row.page = source_file, page
    row.parsed_at = datetime.now(timezone.utc)

# Deliberately wide (Q9's deepened fix): exists to catch a header/terminator mismatch
# the fixture set didn't cover (an entire section silently dropped), not to flag normal
# day-to-day variation in a fund's actual disclosed total.
_SUM_CHECK_MIN = SUM_CHECK_MIN
_SUM_CHECK_MAX = SUM_CHECK_MAX
HEDGE_BALANCE_TOLERANCE = Decimal("5")  # percentage points: net risk exposure may not be below -this
RECONCILIATION_TOLERANCE = Decimal("1.5")  # percentage points; never adjusts source weights


def declared_total_reconciles(holdings: list[ParsedHolding], declared_total: Decimal) -> bool:
    """True when the sheet's Grand Total is in the 90-101 band and the parsed rows reconcile
    to it within RECONCILIATION_TOLERANCE on the signed basis or (hedge balanced) the
    non-derivative basis."""
    total_pct = sum((h.pct_to_nav for h in holdings), Decimal("0"))
    if not (total_pct.is_finite() and declared_total.is_finite()):
        return False
    nav_pct = sum((h.pct_to_nav for h in holdings if h.asset_type is not AssetType.DERIVATIVE), Decimal("0"))
    deriv_pct = total_pct - nav_pct
    risk_pct = sum((h.pct_to_nav for h in holdings if h.asset_type not in (AssetType.DERIVATIVE, AssetType.CASH_EQUIVALENT)), Decimal("0"))
    # The non-derivative basis is only trusted when net risk exposure (non-cash,
    # non-derivative rows plus derivative legs) is not negative: a real fund is not net short,
    # so a negative net means the risk assets were dropped while its short legs survived
    # (a fund that nets futures into cash would otherwise still reconcile).
    # AMCs differ on whether futures sit inside NAV (Axis) or are memo exposure (DSP).
    hedge_balanced = deriv_pct == 0 or (risk_pct + deriv_pct) >= -HEDGE_BALANCE_TOLERANCE
    return (
        _SUM_CHECK_MIN <= declared_total <= _SUM_CHECK_MAX
        and (abs(total_pct - declared_total) <= RECONCILIATION_TOLERANCE
             or (hedge_balanced and abs(nav_pct - declared_total) <= RECONCILIATION_TOLERANCE))
    )


def batch_failed(batch: DisclosureBatch) -> bool:
    return batch.status is DisclosureBatchStatus.FAILED or any(
        error.get("kept_previous") is True for error in (batch.parse_errors or [])
    )


def write_disclosure_batch(
    db: Session, family: FundFamily, as_of_date: date, amc_name: str, source_url: str,
    holdings: list[ParsedHolding], match_method: str, match_confidence: Decimal,
    parse_errors: list[dict] | None = None,
    declared_total: Decimal | None = None,
    footer: DebtFooter | None = None,
) -> int:
    """Writes to every plan/option row of the matched family -- holdings are identical
    across a fund's plan variants, the same precedent as attribute 04's
    `upsert_scheme_fund_managers`. Returns the number of scheme batches written.

    A failed re-parse keeps the saved rows and records the failure; `batch_failed`
    tells callers. The refresh caller skips an already-WRITTEN URL.
    """
    total_pct = sum((h.pct_to_nav for h in holdings), Decimal("0"))
    valid_total = total_pct.is_finite()
    if declared_total is not None:
        valid_total = valid_total and declared_total_reconciles(holdings, declared_total)
    else:
        valid_total = valid_total and _SUM_CHECK_MIN <= total_pct <= _SUM_CHECK_MAX
    status = (
        DisclosureBatchStatus.WRITTEN
        if holdings and not parse_errors and valid_total
        else DisclosureBatchStatus.FAILED
    )
    errors = list(parse_errors or [])
    if not valid_total:
        errors.append({
            "error": "weights", "our_total": str(total_pct),
            "file_total": str(declared_total) if declared_total is not None else None,
            "rule": "declared±1.5" if declared_total is not None else "90-101",
        })
    written = 0
    for scheme in family.schemes:
        batch = (
            db.query(DisclosureBatch)
            .filter_by(scheme_id=scheme.id, as_of_date=as_of_date)
            .one_or_none()
        )
        if (batch is not None and batch.status is DisclosureBatchStatus.WRITTEN
                and status is DisclosureBatchStatus.FAILED):
            batch.parse_errors = errors + [{"kept_previous": True, "failed_source_url": source_url}]
            continue
        if batch is None:
            batch = DisclosureBatch(
                id=uuid.uuid4(), scheme_id=scheme.id, as_of_date=as_of_date, amc_name=amc_name,
                status=DisclosureBatchStatus.PENDING,
            )
            db.add(batch)
            db.flush()
        else:
            db.query(SchemeHolding).filter_by(batch_id=batch.id).delete()
            db.query(SchemeReportedValuation).filter_by(
                scheme_id=scheme.id, reference_period=as_of_date).filter(
                SchemeReportedValuation.method.in_(("file_footer", "computed"))).delete(
                synchronize_session=False)
        batch.source_url = source_url
        batch.amc_name = amc_name
        batch.match_method = match_method
        batch.match_confidence = match_confidence
        batch.parse_errors = list(errors) if errors else None
        batch.status = status
        if status is DisclosureBatchStatus.WRITTEN:
            batch.raw_file_reference = None
        batch.written_at = datetime.now(timezone.utc)
        for holding in holdings:
            db.add(SchemeHolding(
                id=uuid.uuid4(), batch_id=batch.id, instrument_name=holding.instrument_name,
                isin=holding.isin, sector_raw=holding.sector_raw, asset_type=holding.asset_type,
                quantity=holding.quantity, market_value=holding.market_value, pct_to_nav=holding.pct_to_nav,
                rating_raw=holding.rating_raw, rating_bucket=holding.rating_bucket, ytm=holding.ytm,
                maturity_date=holding.maturity_date, instrument_kind=holding.instrument_kind,
            ))
        is_debt_family = (status is DisclosureBatchStatus.WRITTEN
                          and classify_fund(scheme.sebi_category, scheme.name).asset_class in {AssetClass.DEBT, AssetClass.HYBRID})
        if is_debt_family and footer is not None:
            metrics = {key: getattr(footer, key) for key in (
                "portfolio_ytm", "modified_duration", "macaulay_duration", "average_maturity")}
            prc = prc_cell_to_numbers(footer.prc_cell) if footer.prc_cell else None
            if prc is not None:
                metrics.update(prc_rate_class=Decimal(prc[0]), prc_credit_class=Decimal(prc[1]))
            risk = riskometer_to_number(footer.riskometer) if footer.riskometer else None
            if risk is not None:
                metrics["riskometer"] = Decimal(risk)
            for metric, value in metrics.items():
                if value is not None:
                    upsert_debt_metric(db, scheme.id, as_of_date, metric, value, "file_footer", source_url)
        if is_debt_family:
            _write_computed_metrics(db, scheme.id, batch, as_of_date, source_url)
        written += 1
    db.flush()
    return written


def _write_computed_metrics(db: Session, scheme_id: uuid.UUID, batch: DisclosureBatch,
                            as_of_date: date, source_url: str) -> None:
    """Computed fallback (lowest source priority): only for the scheme's newest WRITTEN
    batch, so an older re-parse never stamps a stale period; the writer's priority rule
    keeps a footer or factsheet value for the same scheme, period and metric."""
    db.flush()
    newest = (
        db.query(DisclosureBatch.as_of_date)
        .filter_by(scheme_id=scheme_id, status=DisclosureBatchStatus.WRITTEN)
        .order_by(DisclosureBatch.as_of_date.desc()).limit(1).scalar()
    )
    if newest != as_of_date:
        return
    holdings = db.query(SchemeHolding).filter_by(batch_id=batch.id).all()
    holdings = [h for h in holdings if h.market_value is not None]
    for metric, value in computed_debt_numbers(db, holdings, as_of_date).items():
        upsert_debt_metric(db, scheme_id, as_of_date, metric, value.quantize(Decimal("0.0001")),
                           "computed", source_url)
