import logging
from collections.abc import Mapping, Sequence
from datetime import date, datetime, timedelta, timezone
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
from app.services.metals.quality import MetalsConfig, TrackingBlock, business_days_since

logger = logging.getLogger(__name__)

# An RBI window is priced from NAVs of its own days. The ETF must have a NAV on the window's last weekday (an
# RBI pricing day), and a day with no NAV (an exchange holiday inside the window, even two in a row) may borrow
# a NAV no older than one business day before the window opens. Staging, Oct-Dec 2026: nav_history had no gold
# ETF NAV from early October to 11 Dec, and every window from 15 Oct reused one October NAV, fitting ratios 14%
# low, a -4%/yr drift and 16-22% tracking errors (reproduced from the staging export in
# tests/services/metals/test_nav_gap_calibration.py).
MAX_WINDOW_NAV_LAG_BUSINESS_DAYS = 1
# RBI averages three to five consecutive business days. A wider stored window is a misread notice (staging
# holds a 17 Sep 2026 anchor whose window runs from 15 Sep 2025).
MAX_WINDOW_SPAN_DAYS = 7
# SEBI's gold ETF valuation change took effect on 1 Apr 2026. The ratio's slope changed with it (median
# per-ETF slope 1.67%/yr before, 0.49%/yr after on the staging export) and one-anchor-ahead dispersion fell
# from 0.44% to 0.044%, so a slope fitted across the change mixes two regimes. Drift uses this regime only.
VALUATION_REGIME_START = date(2026, 4, 1)


class StaleWindowNav(ValueError):
    """The newest NAV on or before an RBI window day is too old to price that day."""


def window_is_plausible(window_start: date, window_end: date) -> bool:
    return 0 <= (window_end - window_start).days <= MAX_WINDOW_SPAN_DAYS


def stored_anchor(row: MetalRateAnchor) -> Anchor:
    """Rebuild an Anchor from its stored row: the weekdays of its window plus both ends."""
    days = tuple(row.window_start + timedelta(days=n)
                 for n in range((row.window_end - row.window_start).days + 1)
                 if (row.window_start + timedelta(days=n)).weekday() < 5
                 or row.window_start + timedelta(days=n) in (row.window_start, row.window_end))
    return Anchor(row.anchor_date, days, row.price_per_g_999, row.kind)


def fit_ratio(anchor_price: Decimal, navs: Sequence[Decimal]) -> Decimal:
    if anchor_price <= 0 or not navs or any(n <= 0 for n in navs):
        raise ValueError('Calibration requires positive price and NAVs')
    return anchor_price / (sum(navs) / len(navs))


def _drift_slopes(anchors: Sequence[GoldEtfBacking], since: date | None = VALUATION_REGIME_START) -> list[Decimal]:
    slopes: list[Decimal] = []
    anchors = [a for a in anchors if since is None or a.as_of_date >= since]
    for sid in {a.scheme_id for a in anchors}:
        rows = sorted((a for a in anchors if a.scheme_id == sid), key=lambda a: a.as_of_date)
        spans: list[list[GoldEtfBacking]] = [[]]
        for row in rows:
            if row.ratio <= 0:
                spans.append([])
                continue
            if spans[-1] and max(row.ratio / spans[-1][-1].ratio,
                                 spans[-1][-1].ratio / row.ratio) >= Decimal('1.8'):
                spans.append([])
            spans[-1].append(row)
        valid = [span for span in spans if len(span) >= 12 and
                 (span[-1].as_of_date - span[0].as_of_date).days >= 180]
        if not valid:
            continue
        span = max(valid, key=lambda part: ((part[-1].as_of_date - part[0].as_of_date).days, len(part)))
        xs = [Decimal((row.as_of_date - span[0].as_of_date).days) for row in span]
        ys = [row.ratio.ln() for row in span]
        x_mean, y_mean = sum(xs) / len(xs), sum(ys) / len(ys)
        slopes.append(sum((x-x_mean)*(y-y_mean) for x, y in zip(xs, ys)) /
                      sum((x-x_mean)**2 for x in xs) * 365)
    return slopes


def fit_drift(anchors: Sequence[GoldEtfBacking], since: date | None = VALUATION_REGIME_START) -> Decimal:
    slopes = _drift_slopes(anchors, since)
    return median(slopes) if slopes else Decimal('0')


def reestimate_drift(db: Session, on: date) -> MetalRateCalibration:
    rows = list(db.scalars(select(GoldEtfBacking).where(GoldEtfBacking.kind == 'rbi_anchor',
        GoldEtfBacking.as_of_date <= on)))
    slopes = _drift_slopes(rows)
    drift = median(slopes) if slopes else Decimal('0')
    previous = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of <= on)
                          .order_by(MetalRateCalibration.as_of.desc(), MetalRateCalibration.id.desc())).first()
    if slopes and previous and abs(drift - previous.drift) > Decimal('0.003'):
        logger.warning('METAL_DRIFT_MOVED old=%s new=%s', previous.drift, drift)
    inputs = dict(previous.fit_inputs) if previous else {}
    inputs['anchors'] = [
        {'scheme_id': str(a.scheme_id), 'as_of': a.as_of_date.isoformat(), 'ratio': str(a.ratio)} for a in rows]
    inputs['drift_basis'] = 'long_span_least_squares' if slopes else 'insufficient'
    inputs['drift_since'] = VALUATION_REGIME_START.isoformat()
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
    dated: dict[date, date] = {}
    for day in days:
        row = db.scalars(select(NavHistory).where(NavHistory.scheme_id == scheme_id, NavHistory.date <= day)
                         .order_by(NavHistory.date.desc())).first()
        if row is None:
            raise ValueError('No preceding NAV for RBI window')
        if business_days_since(row.date, min(days)) > MAX_WINDOW_NAV_LAG_BUSINESS_DAYS:
            raise StaleWindowNav(f'NAV of {row.date} is too old for window day {day}')
        partial |= row.date != day
        values.append(row.nav)
        dated[day] = row.date
    closing = max((day for day in days if day.weekday() < 5), default=None)
    if closing is not None and dated[closing] != closing:
        raise StaleWindowNav(f'no NAV on the window closing day {closing} (newest {dated[closing]})')
    return values, partial


def calibrate_anchor(db: Session, anchor: Anchor, source_url: str = '', *,
                     check_tracking: bool = True) -> list[GoldEtfBacking]:
    """Fit each ETF's ratio on this anchor's window. An ETF whose window cannot be priced (stale NAV, a split
    inside the window, a misread window) gets no ratio, and a ratio stored earlier from the same window is
    removed: it is derived data, and keeping it would price every later day off evidence now known bad."""
    from app.services.metals.rate_engine import eligible_etf_scheme_ids

    if check_tracking:
        check_anchor_error(db, anchor)
    stored = store_anchors(db, [anchor], source_url)[0]
    latest_end = db.scalar(select(MetalRateAnchor.window_end).where(
        MetalRateAnchor.anchor_date == anchor.anchor_date, MetalRateAnchor.metal == 'gold')
        .order_by(MetalRateAnchor.window_end.desc()).limit(1))
    plausible = window_is_plausible(anchor.window_start, anchor.window_end)
    if not plausible:
        logger.warning('METAL_ANCHOR_WINDOW_INVALID date=%s window=%s:%s', anchor.anchor_date,
                       anchor.window_start, anchor.window_end)
    rows: list[GoldEtfBacking] = []
    for sid in eligible_etf_scheme_ids(db):
        key = (sid, anchor.anchor_date, 'rbi_anchor')
        row = db.get(GoldEtfBacking, key)
        if row is not None and anchor.window_end < latest_end:
            continue
        unusable = not plausible
        values: list[Decimal] = []
        partial = False
        if not unusable:
            try:
                values, partial = window_navs(db, sid, anchor.window_dates)
            except StaleWindowNav as exc:
                logger.warning('METAL_CALIBRATION_STALE_NAV scheme=%s date=%s %s', sid, anchor.anchor_date, exc)
                unusable = True
            except ValueError:
                continue
        if not unusable and any(a <= 0 or b <= 0 or max(b / a, a / b) >= Decimal('1.8')
                                for a, b in zip(values, values[1:])):
            logger.warning('METAL_CALIBRATION_SPLIT scheme=%s', sid)
            unusable = True
        if unusable:
            if row is not None:
                logger.warning('METAL_CALIBRATION_ROW_REMOVED scheme=%s date=%s ratio=%s',
                               sid, anchor.anchor_date, row.ratio)
                db.delete(row)
            continue
        stored.window_partial |= partial
        mean_nav = sum(values) / len(values)
        ratio = fit_ratio(anchor.price_per_g_999, values)
        if row is None:
            row = GoldEtfBacking(scheme_id=sid, as_of_date=anchor.anchor_date, kind='rbi_anchor',
                nav_on_date=mean_nav, ratio=ratio)
            db.add(row)
        else:
            row.nav_on_date, row.ratio = mean_nav, ratio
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


def _latest_calibration(db: Session, on: date) -> MetalRateCalibration | None:
    return db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of <= on)
        .order_by(MetalRateCalibration.as_of.desc(), MetalRateCalibration.id.desc())).first()


def _tracking_error(blocks: Mapping[str, TrackingBlock]) -> str:
    active = [Decimal(state.get('error_pct', '0')) for state in blocks.values()
              if state.get('blocked')]
    return str(max(active, key=abs) if active else Decimal('0'))


def clear_tracking_block(db: Session, scheme_id: UUID, cleared_by: UUID | str) -> None:
    row = db.scalars(select(MetalRateCalibration).order_by(
        MetalRateCalibration.as_of.desc(), MetalRateCalibration.id.desc())).first()
    if row is None:
        return
    inputs = dict(row.fit_inputs)
    blocks: dict[str, TrackingBlock] = {sid: dict(state)
        for sid, state in inputs.get('tracking_blocks', {}).items()}
    if 'tracking_blocks' not in inputs and abs(Decimal(str(inputs.get('tracking_error_pct', '0')))) > Decimal('1.5'):
        from app.services.metals.rate_engine import eligible_etf_scheme_ids

        blocks = {str(sid): {'blocked': True, 'good_anchors': 0,
                  'error_pct': str(inputs['tracking_error_pct'])} for sid in eligible_etf_scheme_ids(db)}
    state = blocks.get(str(scheme_id))
    if state is None or not state.get('blocked'):
        return
    state.update(blocked=False, good_anchors=0, cleared_by=str(cleared_by),
                 cleared_at=datetime.now(timezone.utc).isoformat())
    inputs['tracking_blocks'] = blocks
    inputs['tracking_error_pct'] = _tracking_error(blocks)
    row.fit_inputs = inputs
    db.flush()


def anchor_errors(db: Session, anchor: Anchor, drift: Decimal) -> dict[UUID, Decimal]:
    """Each ETF's predicted window price against the RBI price, in percent, from the ratios fitted before
    this anchor. ETFs whose window cannot be priced (stale NAV, split) and misread windows give no error."""
    from app.services.metals.rate_engine import _etf_inputs, eligible_etf_scheme_ids

    errors: dict[UUID, Decimal] = {}
    if not window_is_plausible(anchor.window_start, anchor.window_end):
        return errors
    cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db, key, default, on=anchor.anchor_date))
    cached: dict[date, dict[UUID, Decimal]] = {}
    for sid in eligible_etf_scheme_ids(db):
        try:
            values, _ = window_navs(db, sid, anchor.window_dates)
        except ValueError:
            continue
        if any(a <= 0 or b <= 0 or max(b / a, a / b) >= Decimal('1.8')
               for a, b in zip(values, values[1:])):
            continue
        predicted: list[Decimal] = []
        for day in anchor.window_dates:
            nav_day = db.scalar(select(NavHistory.date).where(
                NavHistory.scheme_id == sid, NavHistory.date <= day)
                .order_by(NavHistory.date.desc()).limit(1))
            if nav_day not in cached:
                quotes, _, _ = _etf_inputs(db, nav_day, cfg, drift, anchor_before=anchor.anchor_date)
                cached[nav_day] = {quote.scheme_id: quote.price_per_g for quote in quotes}
            price = cached[nav_day].get(sid)
            if price is None:
                break
            predicted.append(price)
        if len(predicted) == len(anchor.window_dates):
            errors[sid] = (sum(predicted) / len(predicted) / anchor.price_per_g_999 - 1) * 100
    return errors


def check_anchor_error(db: Session, anchor: Anchor) -> Decimal | None:
    """Compare each ETF before fitting this anchor; never persist historical daily rates."""
    from app.services.metals.rate_engine import eligible_etf_scheme_ids

    previous = _latest_calibration(db, anchor.anchor_date)
    drift = previous.drift if previous else Decimal('0')
    errors = anchor_errors(db, anchor, drift)
    if not errors:
        return None
    error = median(errors.values())
    inputs = dict(previous.fit_inputs) if previous else {}
    blocks: dict[str, TrackingBlock] = {sid: dict(state)
        for sid, state in inputs.get('tracking_blocks', {}).items()}
    if 'tracking_blocks' not in inputs and abs(Decimal(str(inputs.get('tracking_error_pct', '0')))) > Decimal('1.5'):
        blocks = {str(sid): {'blocked': True, 'good_anchors': 0,
                  'error_pct': str(inputs['tracking_error_pct'])} for sid in eligible_etf_scheme_ids(db)}
    event = ':'.join((anchor.anchor_date.isoformat(), anchor.window_end.isoformat(), anchor.window_start.isoformat()))
    for sid, etf_error in errors.items():
        state = blocks.setdefault(str(sid), {'blocked': False, 'good_anchors': 0})
        if event <= state.get('last_anchor', ''):
            continue
        state['last_anchor'] = event
        state['last_error_pct'] = str(etf_error)
        if abs(etf_error) > Decimal('1.5'):
            if not state['blocked']:
                state['low_alerted'] = False
                state['blocked_at'] = datetime.now(timezone.utc).isoformat()
                logger.warning('METAL_TRACKING_ERROR_BLOCKED scheme=%s date=%s error_pct=%s',
                               sid, anchor.anchor_date, etf_error)
            state.update(blocked=True, good_anchors=0, error_pct=str(etf_error))
        elif state['blocked']:
            state['good_anchors'] += 1
            if state['good_anchors'] >= 2:
                state.update(blocked=False, cleared_by='two_good_anchors',
                             cleared_at=datetime.now(timezone.utc).isoformat())
    inputs['tracking_blocks'] = blocks
    inputs['tracking_error_pct'] = _tracking_error(blocks)
    inputs['last_anchor_error_pct'] = str(error)
    inputs['checked_anchor_date'] = anchor.anchor_date.isoformat()
    if previous and previous.as_of == anchor.anchor_date:
        result = previous
        result.fit_inputs = inputs
    else:
        result = MetalRateCalibration(as_of=anchor.anchor_date, drift=drift, fit_inputs=inputs)
    db.add(result)
    db.flush()
    return error
