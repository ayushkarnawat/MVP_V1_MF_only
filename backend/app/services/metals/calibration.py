import logging
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import GoldEtfBacking, MetalRateCalibration
from app.models.reference import NavHistory
from app.services.metals.anchors import Anchor, store_anchors
from app.models.metals import MetalRateAnchor
from app.services.settings import get_setting
from app.services.metals.quality import MetalsConfig, nav_break

logger = logging.getLogger(__name__)


def fit_ratio(anchor_price: Decimal, navs: Sequence[Decimal]) -> Decimal:
    if anchor_price <= 0 or not navs or any(n <= 0 for n in navs):
        raise ValueError('Calibration requires positive price and NAVs')
    return anchor_price / (sum(navs) / len(navs))


def fit_drift(anchors: Sequence[GoldEtfBacking]) -> Decimal:
    slopes: list[Decimal] = []
    schemes = {a.scheme_id for a in anchors}
    for sid in schemes:
        rows = sorted((a for a in anchors if a.scheme_id == sid), key=lambda a: a.as_of_date)
        for left, right in zip(rows, rows[1:]):
            days = (right.as_of_date - left.as_of_date).days
            ratio = right.ratio / left.ratio
            # A unit split resets the ratio; it is not expense drift.
            if days > 0 and Decimal('0.97') <= ratio <= Decimal('1.03'):
                slopes.append(ratio.ln() * 365 / days)
    if not slopes:
        raise ValueError('No comparable anchor pairs for drift')
    return median(slopes)


def reestimate_drift(db: Session, on: date) -> MetalRateCalibration:
    rows = list(db.scalars(select(GoldEtfBacking).where(GoldEtfBacking.kind == 'rbi_anchor',
        GoldEtfBacking.as_of_date <= on)))
    drift = fit_drift(rows)
    previous = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of <= on)
                          .order_by(MetalRateCalibration.as_of.desc(), MetalRateCalibration.id.desc())).first()
    if previous and abs(drift - previous.drift) > Decimal('0.003'):
        logger.warning('METAL_DRIFT_MOVED old=%s new=%s', previous.drift, drift)
    inputs = {'anchors': [
        {'scheme_id': str(a.scheme_id), 'as_of': a.as_of_date.isoformat(), 'ratio': str(a.ratio)} for a in rows],
        'tracking_error_pct': previous.fit_inputs.get('tracking_error_pct', '0') if previous else '0'}
    if previous and previous.as_of == on:
        result = previous
        result.drift, result.fit_inputs = drift, inputs
    else:
        result = MetalRateCalibration(as_of=on, drift=drift, fit_inputs=inputs)
    db.add(result)
    db.flush()
    return result


def window_navs(db: Session, scheme_id: UUID, days: Sequence[date]) -> tuple[list[Decimal], bool]:
    values: list[Decimal] = []
    partial = False
    for day in days:
        row = db.scalars(select(NavHistory).where(NavHistory.scheme_id == scheme_id, NavHistory.date <= day)
                         .order_by(NavHistory.date.desc())).first()
        if row is None:
            raise ValueError('No preceding NAV for RBI window')
        partial |= row.date != day
        values.append(row.nav)
    return values, partial


def calibrate_anchor(db: Session, anchor: Anchor, source_url: str = '') -> list[GoldEtfBacking]:
    from app.services.metals.rate_engine import eligible_etf_scheme_ids

    check_anchor_error(db, anchor)
    stored = store_anchors(db, [anchor], source_url)[0]
    rows: list[GoldEtfBacking] = []
    cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db, key, default, on=anchor.anchor_date))
    for sid in eligible_etf_scheme_ids(db):
        try:
            values, partial = window_navs(db, sid, anchor.window_dates)
        except ValueError:
            continue
        if any(nav_break(b, a, cfg) for a, b in zip(values, values[1:])):
            logger.warning('METAL_CALIBRATION_SPLIT scheme=%s', sid)
            continue
        stored.window_partial |= partial
        # Convert a weekly price to the last-three-NAV basis before fitting.
        nav3 = values[-3:]
        normalized_price = anchor.price_per_g_999 * (sum(nav3) / len(nav3)) / (sum(values) / len(values))
        ratio = fit_ratio(normalized_price, nav3)
        key = (sid, anchor.anchor_date, 'rbi_anchor')
        row = db.get(GoldEtfBacking, key)
        latest_end = db.scalar(select(MetalRateAnchor.window_end).where(
            MetalRateAnchor.anchor_date == anchor.anchor_date, MetalRateAnchor.metal == 'gold')
            .order_by(MetalRateAnchor.window_end.desc()).limit(1))
        if row is not None and anchor.window_end < latest_end:
            continue
        if row is None:
            row = GoldEtfBacking(scheme_id=sid, as_of_date=anchor.anchor_date, kind='rbi_anchor',
                nav_on_date=sum(nav3) / len(nav3), ratio=ratio)
            db.add(row)
        else:
            row.nav_on_date, row.ratio = sum(nav3) / len(nav3), ratio
        rows.append(row)
    db.flush()
    return rows


def disclosure_price(gold_value: Decimal, grams: Decimal, fineness: Decimal) -> Decimal:
    if min(gold_value, grams, fineness) <= 0 or fineness > 999:
        raise ValueError('Invalid disclosure gold inputs')
    return gold_value / grams * Decimal('999') / fineness


def copy_disclosure_backing(db: Session, *, scheme_id: UUID, as_of: date, grams: Decimal,
                            fineness: Decimal, gold_value: Decimal, nav: Decimal,
                            batch_id: UUID | None) -> GoldEtfBacking:
    ratio = fit_ratio(disclosure_price(gold_value, grams, fineness), [nav])
    key = (scheme_id, as_of, 'disclosure_check')
    row = db.get(GoldEtfBacking, key)
    if row is None:
        row = GoldEtfBacking(scheme_id=scheme_id, as_of_date=as_of, kind='disclosure_check',
            grams_held=grams, fineness=fineness, gold_value=gold_value, nav_on_date=nav,
            ratio=ratio, disclosure_batch_id=batch_id)
        db.add(row)
        db.flush()
    return row


def check_anchor_error(db: Session, anchor: Anchor) -> Decimal | None:
    """Call before recalibration; persist the error and retain a block until review."""
    from app.services.metals.rate_engine import RateUnavailable, daily_rate

    predicted: list[Decimal] = []
    for day in anchor.window_dates:
        nav_day = db.scalar(select(NavHistory.date).where(NavHistory.date <= day)
                            .order_by(NavHistory.date.desc()).limit(1))
        if nav_day is None:
            return None
        try:
            predicted.append(daily_rate(db, nav_day).price_per_g)
        except RateUnavailable:
            return None
    error = (sum(predicted) / len(predicted) / anchor.price_per_g_999 - 1) * 100
    previous = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of <= anchor.anchor_date)
                          .order_by(MetalRateCalibration.as_of.desc(), MetalRateCalibration.id.desc())).first()
    inputs = dict(previous.fit_inputs) if previous else {}
    old_error = Decimal(str(inputs.get('tracking_error_pct', '0')))
    inputs['tracking_error_pct'] = str(old_error if abs(old_error) > Decimal('1.5') else error)
    inputs['last_anchor_error_pct'] = str(error)
    inputs['checked_anchor_date'] = anchor.anchor_date.isoformat()
    if previous and previous.as_of == anchor.anchor_date:
        result = previous
        result.fit_inputs = inputs
    else:
        result = MetalRateCalibration(as_of=anchor.anchor_date,
            drift=previous.drift if previous else Decimal('0.0108'), fit_inputs=inputs)
    db.add(result)
    db.flush()
    if abs(error) > Decimal('1.5'):
        logger.warning('METAL_TRACKING_ERROR_BLOCKED date=%s error_pct=%s', anchor.anchor_date, error)
    return error
