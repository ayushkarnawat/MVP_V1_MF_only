#!/usr/bin/env python3
"""AMFI-verified gold rates. Nonzero exits are emailed by run-job.sh."""
import argparse
import asyncio
import logging
import re
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.metals import GoldEtfBacking, MetalRateAnchor, MetalRateCalibration
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeHolding
from app.services.analytics.scheme_universe import SchemeUniverseClient, _parse_nav_all
from app.services.metals.anchors import Anchor
from app.services.metals.history import backfill, load_annual_statistics
from app.services.metals.calibration import calibrate_anchor, copy_disclosure_backing, reestimate_drift
from app.services.metals.provider import RateQuote
from app.services.metals.rate_engine import RateUnavailable, daily_rate, eligible_etf_scheme_ids

logger = logging.getLogger(__name__)


def _copy_disclosures(db: Session, ids: list[UUID], on: date) -> None:
    for batch in db.scalars(select(DisclosureBatch).where(
            DisclosureBatch.scheme_id.in_(ids), DisclosureBatch.as_of_date<=on)):
        if db.get(GoldEtfBacking,(batch.scheme_id,batch.as_of_date,'disclosure_check')) is not None:
            continue
        nav = db.get(NavHistory,(batch.scheme_id,batch.as_of_date))
        holdings = list(db.scalars(select(SchemeHolding).where(SchemeHolding.batch_id==batch.id)))
        gold = [(h,re.fullmatch(r'GOLD\s*[-(]?\s*(995|999)\)?',h.instrument_name.strip(),re.I)) for h in holdings]
        gold = [(h,m) for h,m in gold if m is not None]
        if nav is None or nav.nav<=0 or not gold or len({m[1] for h,m in gold})!=1:
            continue
        if any(h.quantity is None or h.quantity<=0 or h.market_value<=0 for h,m in gold):
            continue
        copy_disclosure_backing(db,scheme_id=batch.scheme_id,as_of=batch.as_of_date,
            grams=sum(h.quantity for h,m in gold),fineness=Decimal(gold[0][1][1]),
            gold_value=sum(h.market_value for h,m in gold),nav=nav.nav,batch_id=batch.id)


def run(db: Session, *, on: date, navall_text: str) -> list[RateQuote]:
    ids = eligible_etf_scheme_ids(db)
    snapshot = {r.amfi_code: r for r in _parse_nav_all(navall_text.lstrip('\ufeff'))
                if r.nav_date == on and r.nav is not None and r.nav.is_finite() and r.nav > 0}
    verified = {}
    for sid in ids:
        scheme = db.get(Scheme, sid)
        row = snapshot.get(scheme.amfi_code)
        if row is not None:
            verified[sid] = row.nav
        elif db.get(NavHistory, (sid, on)) is not None:
            raise RateUnavailable('Gold ETF NAV is not verified by AMFI NAVAll for the requested date')
    if not verified:
        raise RateUnavailable('No gold ETF NAV dated the requested date in AMFI NAVAll')
    for sid, nav in verified.items():
        row = db.get(NavHistory, (sid, on))
        if row is None:
            db.add(NavHistory(scheme_id=sid, date=on, nav=nav))
        else:
            row.nav = nav
    db.flush()
    _copy_disclosures(db, ids, on)
    previous_fit = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of<=on)
        .order_by(MetalRateCalibration.as_of.desc(),MetalRateCalibration.id.desc())).first()
    processed = set(previous_fit.fit_inputs.get('calibrated_notice_keys', [])) if previous_fit else set()
    anchors = db.scalars(select(MetalRateAnchor).where(MetalRateAnchor.metal == 'gold',
        MetalRateAnchor.kind != 'rbi_statistics', MetalRateAnchor.anchor_date <= on)
        .order_by(MetalRateAnchor.anchor_date, MetalRateAnchor.window_end))
    for row in anchors:
        key = ':'.join((row.anchor_date.isoformat(),row.window_start.isoformat(),row.window_end.isoformat(),
                        str(row.price_per_g_999),row.kind))
        if key in processed and all(db.get(GoldEtfBacking, (sid, row.anchor_date, 'rbi_anchor')) is not None for sid in ids):
            continue
        days = tuple(row.window_start + timedelta(days=n)
                     for n in range((row.window_end-row.window_start).days+1)
                     if (row.window_start+timedelta(days=n)).weekday() < 5
                     or row.window_start+timedelta(days=n) in (row.window_start, row.window_end))
        calibrate_anchor(db, Anchor(row.anchor_date, days, row.price_per_g_999, row.kind), row.source_url)
        processed.add(key)
    fitted = db.scalars(select(MetalRateCalibration).where(MetalRateCalibration.as_of <= on)
        .order_by(MetalRateCalibration.as_of.desc())).first()
    estimated_on = fitted.fit_inputs.get('drift_reestimated_on') if fitted else None
    estimated = date.fromisoformat(estimated_on) if estimated_on else None
    if estimated is None or (estimated.year, (estimated.month-1)//3) != (on.year, (on.month-1)//3):
        fitted = reestimate_drift(db, on)
        fitted.fit_inputs = {**fitted.fit_inputs, 'drift_reestimated_on': on.isoformat()}
        db.flush()
    fitted.fit_inputs = {**fitted.fit_inputs, 'calibrated_notice_keys': sorted(processed)}
    db.flush()
    quotes = [daily_rate(db, on, purity) for purity in ('24k', '22k', '18k', '14k')]
    if any(q.as_of != on for q in quotes):
        raise RateUnavailable('No clean AMFI-verified gold ETF inputs for the requested date')
    return quotes


def main(argv=None, *, on=None, downloader=None) -> int:
    parser = argparse.ArgumentParser(description='Compute AMFI-verified gold rates.')
    parser.add_argument('--on', type=date.fromisoformat)
    parser.add_argument('--file', type=Path)
    parser.add_argument('--backfill-from', type=date.fromisoformat)
    parser.add_argument('--annual-file', type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    # Morning job computes yesterday, whose NAV was published in the evening.
    target = args.on or on or (datetime.now(ZoneInfo('Asia/Kolkata')).date()-timedelta(days=1))
    if target.weekday() >= 5:
        logger.info('weekend: no NAV expected, nothing to do')
        return 0
    try:
        text = args.file.read_text(encoding='utf-8-sig') if args.file else (
            downloader() if downloader else asyncio.run(SchemeUniverseClient()._fetch_nav_all_text()))
        with SessionLocal() as db:
            quotes = run(db, on=target, navall_text=text)
            if args.backfill_from:
                if args.annual_file:
                    load_annual_statistics(db, args.annual_file)
                else:
                    load_annual_statistics(db)
                backfill(db, start=args.backfill_from, end=target)
            db.commit()
        if any(q.low_confidence for q in quotes):
            logger.error('METAL_RATE_LOW_CONFIDENCE date=%s; rates stored, operator review required', target)
            return 1  # run-job.sh emails even though the indicative rates were stored.
    except Exception:
        logger.exception('gold-rate-daily failed date=%s', target)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
