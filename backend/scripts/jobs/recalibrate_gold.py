#!/usr/bin/env python3
"""Recompute gold ETF calibration over a date range after bad inputs (manual, never scheduled).

Steps, in order:
  1. (--fill-nav-gap) fetch full NAV history for every eligible gold ETF and insert missing days only
     (existing NAVs are never overwritten). Committed on its own; skipped with --dry-run.
  2. Refit every stored RBI anchor in [--from, --to]. A window that cannot be priced (NAV older than one
     business day, a split, a window wider than a week) gets no ratio and its old ratio is removed.
  3. Re-estimate drift on each calibration row in range (current valuation regime only).
  4. Re-check every tracking block held on those rows against its own evidence anchor, now. A block whose
     evidence window can no longer be priced, or whose recomputed error is within 1.5%, is cleared
     (cleared_by=recalibration); one still over 1.5% stays, with the new error.
  5. Recompute the stored gold rates (all purities) for every date in range that has one.

  python scripts/jobs/recalibrate_gold.py --from 2026-09-01 --to 2026-12-15 [--fill-nav-gap] [--dry-run]
"""
import argparse
import asyncio
import logging
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.metals import GoldEtfBacking, MetalRate, MetalRateAnchor, MetalRateCalibration
from app.models.reference import Scheme
from app.services.metals.calibration import (
    _tracking_error, anchor_errors, calibrate_anchor, reestimate_drift, stored_anchor,
)
from app.services.metals.rate_engine import RateUnavailable, daily_rate, eligible_etf_scheme_ids

logger = logging.getLogger(__name__)
BLOCK_PCT = Decimal('1.5')


def _anchor_rows(db: Session, start: date, end: date) -> list[MetalRateAnchor]:
    return list(db.scalars(select(MetalRateAnchor).where(
        MetalRateAnchor.metal == 'gold', MetalRateAnchor.kind != 'rbi_statistics',
        MetalRateAnchor.anchor_date >= start, MetalRateAnchor.anchor_date <= end)
        .order_by(MetalRateAnchor.anchor_date, MetalRateAnchor.window_end)))


def _evidence(db: Session, event: str, drift: Decimal) -> dict | None:
    """Recomputed errors for the anchor a tracking state names ('anchor:window_end:window_start')."""
    try:
        anchor_day, end, start = (date.fromisoformat(part) for part in event.split(':'))
    except ValueError:
        return None
    row = db.scalars(select(MetalRateAnchor).where(
        MetalRateAnchor.metal == 'gold', MetalRateAnchor.anchor_date == anchor_day,
        MetalRateAnchor.window_start == start, MetalRateAnchor.window_end == end)).first()
    if row is None:
        return None
    return {str(sid): error for sid, error in anchor_errors(db, stored_anchor(row), drift).items()}


def _recheck_blocks(db: Session, row: MetalRateCalibration, now: str) -> int:
    inputs = dict(row.fit_inputs)
    blocks = {sid: dict(state) for sid, state in inputs.get('tracking_blocks', {}).items()}
    cleared = 0
    cache: dict[str, dict | None] = {}
    for sid, state in blocks.items():
        event = state.get('last_anchor')
        if not state.get('blocked') or not event:
            continue
        if event not in cache:
            cache[event] = _evidence(db, event, row.drift)
        errors = cache[event]
        if errors is None:
            continue  # evidence anchor not stored: nothing to re-check, the block stays
        error = errors.get(sid)
        if error is not None and abs(error) > BLOCK_PCT:
            state.update(error_pct=str(error), last_error_pct=str(error))
            logger.warning('METAL_TRACKING_BLOCK_KEPT scheme=%s evidence=%s error_pct=%s', sid, event, error)
            continue
        reason = 'recalibration_unpriceable_window' if error is None else 'recalibration_within_limit'
        logger.warning('METAL_TRACKING_BLOCK_CLEARED scheme=%s evidence=%s old_error_pct=%s new_error_pct=%s by=%s',
                       sid, event, state.get('error_pct'), error, reason)
        state.update(blocked=False, good_anchors=0, cleared_by=reason, cleared_at=now)
        if error is not None:
            state['last_error_pct'] = str(error)
        cleared += 1
    if 'tracking_blocks' in inputs:
        inputs['tracking_blocks'] = blocks
        inputs['tracking_error_pct'] = _tracking_error(blocks)
        row.fit_inputs = inputs
    return cleared


def recalibrate(db: Session, *, start: date, end: date) -> dict:
    before = db.scalar(select(func.count()).select_from(GoldEtfBacking).where(
        GoldEtfBacking.kind == 'rbi_anchor')) or 0
    anchors = _anchor_rows(db, start, end)
    written = 0
    for row in anchors:
        written += len(calibrate_anchor(db, stored_anchor(row), row.source_url, check_tracking=False))
    db.flush()
    after = db.scalar(select(func.count()).select_from(GoldEtfBacking).where(
        GoldEtfBacking.kind == 'rbi_anchor')) or 0

    calibrations = list(db.scalars(select(MetalRateCalibration).where(
        MetalRateCalibration.as_of >= start, MetalRateCalibration.as_of <= end)
        .order_by(MetalRateCalibration.as_of, MetalRateCalibration.id)))
    if not calibrations:
        calibrations = [reestimate_drift(db, end)]
    drifts = {}
    for row in calibrations:
        refit = reestimate_drift(db, row.as_of)
        refit.fit_inputs = {**refit.fit_inputs, 'drift_reestimated_on': row.as_of.isoformat()}
        drifts[row.as_of.isoformat()] = str(refit.drift)
    db.flush()

    now = datetime.now(timezone.utc).isoformat()
    cleared = sum(_recheck_blocks(db, row, now) for row in calibrations)
    db.flush()

    rate_days = sorted(set(db.scalars(select(MetalRate.rate_date).where(
        MetalRate.metal == 'gold', MetalRate.method == 'etf_nav_derived',
        MetalRate.rate_date >= start, MetalRate.rate_date <= end))))
    rates = {}
    for day in rate_days:
        for purity in ('24k', '22k', '18k', '14k'):
            try:
                quote = daily_rate(db, day, purity)
            except RateUnavailable as exc:
                logger.warning('METAL_RECALIBRATION_RATE_UNAVAILABLE date=%s purity=%s %s', day, purity, exc)
                continue
            if purity == '24k':
                rates[day.isoformat()] = {'price': str(quote.price_per_g), 'inputs': quote.inputs_count,
                    'spread_pct': str(quote.spread_pct.quantize(Decimal('0.0001'))),
                    'as_of': quote.as_of.isoformat(), 'low_confidence': quote.low_confidence,
                    'blocked': quote.label_blocked}
    summary = {'anchors_refit': len(anchors), 'rows_written': written, 'rows_removed': before - after,
               'drift': drifts, 'blocks_cleared': cleared, 'rates': rates}
    logger.info('METAL_RECALIBRATION_SUMMARY %s', summary)
    return summary


def fill_nav_gap(db: Session) -> None:
    from app.services.dashboard.nav import warm_nav_history

    schemes = [db.get(Scheme, sid) for sid in eligible_etf_scheme_ids(db)]
    counts = asyncio.run(warm_nav_history(db, schemes, fresh_ids=set(), retries=2, retry_errors=True,
                                          pace_seconds=0.5, concurrency=4))
    logger.info('METAL_NAV_GAP_FILL attempted=%s failed=%s missing=%s', counts[0], counts[1], counts.missing)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Recompute gold ETF calibration over a date range.')
    parser.add_argument('--from', dest='start', type=date.fromisoformat, required=True)
    parser.add_argument('--to', dest='end', type=date.fromisoformat, required=True)
    parser.add_argument('--fill-nav-gap', action='store_true',
                        help='First insert missing gold ETF NAV days from full NAV history (committed).')
    parser.add_argument('--dry-run', action='store_true', help='Print the summary and roll everything back.')
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    if args.start > args.end:
        logger.error('--from is after --to')
        return 2
    try:
        with SessionLocal() as db:
            if args.fill_nav_gap and not args.dry_run:
                fill_nav_gap(db)
            summary = recalibrate(db, start=args.start, end=args.end)
            print(summary)
            if args.dry_run:
                db.rollback()
            else:
                db.commit()
    except Exception:
        logger.exception('gold recalibration failed')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
