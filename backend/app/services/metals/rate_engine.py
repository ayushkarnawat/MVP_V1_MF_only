import logging
from datetime import date
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import GoldEtfBacking, MetalRate, MetalRateAnchor, MetalRateCalibration
from app.models.reference import NavHistory, Scheme
from app.services.metals.provider import RateQuote
from app.services.metals.quality import EtfQuote, MetalsConfig, clean_etfs, nav_break
from app.services.settings import get_setting

logger = logging.getLogger(__name__)


class RateUnavailable(ValueError):
    pass


def eligible_etf_scheme_ids(db: Session) -> list[UUID]:
    category = Scheme.sebi_category
    return list(db.scalars(select(Scheme.id).where(
        category.ilike('%Gold ETF%'), ~category.ilike('%fund of fund%'),
        ~category.ilike('%fof%')).order_by(Scheme.id)))


def daily_rate(db: Session, on: date, purity: str = '24k') -> RateQuote:
    cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db, key, default, on=on))
    factor = cfg.purity_factor(purity)
    fitted = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of <= on)
                        .order_by(MetalRateCalibration.as_of.desc(), MetalRateCalibration.id.desc())).first()
    drift = fitted.drift if fitted else Decimal('0.0108')
    quotes: list[EtfQuote] = []
    previous: dict[UUID, Decimal] = {}
    dates: dict[UUID, date] = {}
    for sid in eligible_etf_scheme_ids(db):
        backing = db.scalars(select(GoldEtfBacking).where(GoldEtfBacking.scheme_id == sid,
            GoldEtfBacking.kind == 'rbi_anchor', GoldEtfBacking.as_of_date <= on)
            .order_by(GoldEtfBacking.as_of_date.desc())).first()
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
    clean = clean_etfs(quotes, previous, cfg=cfg)
    if not clean:
        raise RateUnavailable('No clean gold ETF NAVs for the requested date')
    prices = [q.price_per_g for q in clean]
    mid = median(prices)
    spread = (max(prices) - min(prices)) / mid * 100
    newest = db.scalars(select(MetalRateAnchor).where(MetalRateAnchor.metal == 'gold',
        MetalRateAnchor.anchor_date <= on).order_by(MetalRateAnchor.anchor_date.desc())).first()
    anchor_date = min([dates[q.scheme_id] for q in clean] + ([newest.anchor_date] if newest else []))
    age = (on - anchor_date).days
    warn = age > cfg.anchor_warn_days
    tracking_error = Decimal(str(fitted.fit_inputs.get('tracking_error_pct', '0'))) if fitted else Decimal('0')
    blocked = age > cfg.anchor_stop_days or abs(tracking_error) > Decimal('1.5')
    low = len(clean) < cfg.min_clean_etfs or spread > cfg.spread_alert_pct or age > cfg.anchor_low_confidence_days or blocked
    if low:
        logger.warning('METAL_RATE_LOW_CONFIDENCE date=%s inputs=%s spread=%s', on, len(clean), spread)
    elif warn:
        logger.warning('METAL_ANCHOR_OLD date=%s age=%s', on, age)
    label = 'Indicative gold price' if low or blocked else 'Unifolio gold rate · ' + purity.upper() + ' · derived from gold ETF NAVs'
    price = mid * factor
    key = (on, 'gold', purity, 'etf_nav_derived')
    stored = db.get(MetalRate, key)
    if stored is None:
        stored = MetalRate(rate_date=on, metal='gold', purity_code=purity, method='etf_nav_derived',
            price_per_g=price, inputs_count=len(clean), spread_pct=spread)
        db.add(stored)
    else:
        stored.price_per_g, stored.inputs_count, stored.spread_pct = price, len(clean), spread
    db.flush()
    return RateQuote(price, on, 'etf_nav_derived', label, low, 0, warn, blocked, len(clean), spread)
