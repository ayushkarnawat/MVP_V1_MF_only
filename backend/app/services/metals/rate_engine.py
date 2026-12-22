import logging
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from statistics import median
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import GoldEtfBacking, MetalRate, MetalRateAnchor, MetalRateCalibration
from app.models.reference import NavHistory, Scheme
from app.services.metals.provider import RateQuote
from app.services.metals.quality import EtfQuote, MetalsConfig, TrackingBlock, business_days_since, clean_etfs, nav_break
from app.services.settings import get_setting

logger = logging.getLogger(__name__)


class RateUnavailable(ValueError):
    pass


def eligible_etf_scheme_ids(db: Session) -> list[UUID]:
    category = Scheme.sebi_category
    schemes = db.scalars(select(Scheme).where(
        category.ilike('%Gold ETF%'), ~category.ilike('%fund of fund%'),
        ~category.ilike('%fof%')).order_by(Scheme.id))
    seen: set[str] = set()
    ids: list[UUID] = []
    for scheme in schemes:
        isin = (scheme.isin or '').strip().upper()
        if isin and isin in seen:
            continue
        if isin:
            seen.add(isin)
        ids.append(scheme.id)
    return ids


def _etf_inputs(db: Session, on: date, cfg: MetalsConfig, drift: Decimal, *,
                anchor_before: date | None = None
                ) -> tuple[list[EtfQuote], dict[UUID, Decimal], dict[UUID, date]]:
    quotes: list[EtfQuote] = []
    previous: dict[UUID, Decimal] = {}
    dates: dict[UUID, date] = {}
    for sid in eligible_etf_scheme_ids(db):
        selection = select(GoldEtfBacking).where(GoldEtfBacking.scheme_id == sid,
            GoldEtfBacking.kind == 'rbi_anchor', GoldEtfBacking.as_of_date <= on)
        if anchor_before is not None:
            selection = selection.where(GoldEtfBacking.as_of_date < anchor_before)
        backing = db.scalars(selection.order_by(GoldEtfBacking.as_of_date.desc())).first()
        if backing is None:
            continue
        current = db.get(NavHistory, (sid, on))
        if current is None:
            continue
        window_end = db.scalar(select(MetalRateAnchor.window_end).where(
            MetalRateAnchor.anchor_date == backing.as_of_date, MetalRateAnchor.metal == 'gold')
            .order_by(MetalRateAnchor.window_end.desc()).limit(1)) or backing.as_of_date
        baseline = db.scalar(select(NavHistory.date).where(NavHistory.scheme_id == sid,
            NavHistory.date <= window_end).order_by(NavHistory.date.desc()).limit(1))
        history = list(db.scalars(select(NavHistory).where(NavHistory.scheme_id == sid,
            NavHistory.date >= (baseline or window_end), NavHistory.date <= on).order_by(NavHistory.date)))
        prev = db.scalars(select(NavHistory).where(NavHistory.scheme_id == sid, NavHistory.date < on)
                          .order_by(NavHistory.date.desc())).first()
        if prev is None:
            continue
        # The ratio is unusable after any break until a fresh anchor resets it.
        if any(nav_break(b.nav, a.nav, cfg) for a, b in zip(history, history[1:])):
            logger.warning('METAL_NAV_BREAK scheme=%s', sid)
            continue
        years = Decimal((on - window_end).days) / 365
        quotes.append(EtfQuote(sid, current.nav, backing.ratio * (drift * years).exp()))
        previous[sid] = prev.nav
        dates[sid] = backing.as_of_date
    return quotes, previous, dates


def _tracking_blocked(fitted: MetalRateCalibration | None) -> bool:
    if fitted is None:
        return False
    blocks = fitted.fit_inputs.get('tracking_blocks')
    if blocks is not None:
        return any(state.get('blocked', False) for state in blocks.values())
    return abs(Decimal(str(fitted.fit_inputs.get('tracking_error_pct', '0')))) > Decimal('1.5')


def _alert_low(db: Session, fitted: MetalRateCalibration | None, on: date,
               count: int, spread: Decimal) -> None:
    if fitted is not None and _tracking_blocked(fitted):
        inputs = dict(fitted.fit_inputs)
        blocks: dict[str, TrackingBlock] = {sid: dict(state)
            for sid, state in inputs.get('tracking_blocks', {}).items()}
        pending = [state for state in blocks.values()
                   if state.get('blocked') and not state.get('low_alerted')]
        if blocks:
            if not pending:
                return
            for state in pending:
                state['low_alerted'] = True
            inputs['tracking_blocks'] = blocks
        else:
            if inputs.get('tracking_low_alerted'):
                return
            inputs['tracking_low_alerted'] = True
        fitted.fit_inputs = inputs
        db.flush()
    logger.warning('METAL_RATE_LOW_CONFIDENCE date=%s inputs=%s spread=%s', on, count, spread)


def daily_rate(db: Session, on: date, purity: str = '24k', *, alert: bool = True) -> RateQuote:
    """`alert=False` is for refilling an old day: its warning line would make run-job.sh e-mail about the past."""
    cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db, key, default, on=on))
    factor = cfg.purity_factor(purity)
    fitted = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of <= on)
                        .order_by(MetalRateCalibration.as_of.desc(), MetalRateCalibration.id.desc())).first()
    drift = fitted.drift if fitted else Decimal('0')
    quotes, previous, dates = _etf_inputs(db, on, cfg, drift)
    clean = clean_etfs(quotes, previous, cfg=cfg)
    if not clean:
        stored = db.scalars(select(MetalRate).where(MetalRate.rate_date <= on,
            MetalRate.metal == 'gold', MetalRate.purity_code == purity,
            MetalRate.method == 'etf_nav_derived').order_by(MetalRate.rate_date.desc())).first()
        if stored is None:
            raise RateUnavailable('No clean gold ETF NAVs or stored gold rate for the requested date')
        stale = business_days_since(stored.rate_date, on)
        newest = db.scalar(select(MetalRateAnchor.anchor_date).where(
            MetalRateAnchor.metal == 'gold', MetalRateAnchor.anchor_date <= on)
            .order_by(MetalRateAnchor.anchor_date.desc()).limit(1))
        age = (on - newest).days if newest else cfg.anchor_stop_days
        blocked = stale > cfg.stale_business_days or age >= cfg.anchor_stop_days or _tracking_blocked(fitted)
        if alert:
            _alert_low(db, fitted, on, stored.inputs_count, stored.spread_pct)
        return RateQuote(stored.price_per_g.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP),
            stored.rate_date, stored.method, 'Indicative gold price', True, stale,
            age >= cfg.anchor_warn_days, blocked, stored.inputs_count, stored.spread_pct)
    prices = [q.price_per_g for q in clean]
    mid = median(prices)
    spread = (max(prices) - min(prices)) / mid * 100
    newest = db.scalars(select(MetalRateAnchor).where(MetalRateAnchor.metal == 'gold',
        MetalRateAnchor.anchor_date <= on).order_by(MetalRateAnchor.anchor_date.desc())).first()
    anchor_date = min([dates[q.scheme_id] for q in clean] + ([newest.anchor_date] if newest else []))
    age = (on - anchor_date).days
    warn = age >= cfg.anchor_warn_days
    blocked = age >= cfg.anchor_stop_days or _tracking_blocked(fitted)
    low = len(clean) < cfg.min_clean_etfs or spread > cfg.spread_alert_pct or age >= cfg.anchor_low_confidence_days or blocked
    if low:
        if alert:
            _alert_low(db, fitted, on, len(clean), spread)
    elif warn:
        logger.warning('METAL_ANCHOR_OLD date=%s age=%s', on, age)
    label = 'Indicative gold price' if low or blocked else 'Unifolio gold rate · ' + purity.upper() + ' · derived from gold ETF NAVs'
    price = (mid * factor).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
    key = (on, 'gold', purity, 'etf_nav_derived')
    stored = db.get(MetalRate, key)
    if stored is None:
        stored = MetalRate(rate_date=on, metal='gold', purity_code=purity, method='etf_nav_derived',
            price_per_g=price, inputs_count=len(clean), spread_pct=spread)
        db.add(stored)
    else:
        stored.price_per_g, stored.inputs_count, stored.spread_pct = price, len(clean), spread
    db.flush()
    return RateQuote(price, on, 'etf_nav_derived', label, low, business_days_since(on, on), warn, blocked, len(clean), spread)
