"""Historical gold rates from RBI annual statistics and interpolated ETF ratios."""
import csv
import logging
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import GoldEtfBacking, MetalRate, MetalRateAnchor
from app.models.reference import NavHistory
from app.services.metals.quality import EtfQuote, MetalsConfig, clean_etfs
from app.services.metals.rate_engine import RateUnavailable, daily_rate, eligible_etf_scheme_ids
from app.services.settings import get_setting

logger = logging.getLogger(__name__)
ANNUAL_CSV = Path(__file__).resolve().parents[2] / 'data/rbi_gold_annual.csv'


def load_annual_statistics(db: Session, path: Path = ANNUAL_CSV) -> int:
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError('RBI Handbook annual gold statistics CSV has no verified data rows')
    parsed = []
    for row in rows:
        year = int(row['financial_year'][:4])
        if row['financial_year'] != f'{year}-{(year+1)%100:02d}':
            raise ValueError('Expected RBI financial year YYYY-YY')
        price = Decimal(row['price_per_10g']) / 10
        if not price.is_finite() or price <= 0 or not row['source_url']:
            raise ValueError('Invalid RBI annual gold statistic')
        parsed.append((year, price, row['source_url']))
    for year, price, url in parsed:
        start, end = date(year,4,1), date(year+1,3,31)
        key = (end, start, end, 'gold', price, 'rbi_statistics')
        if db.get(MetalRateAnchor, key) is None:
            db.add(MetalRateAnchor(anchor_date=end, window_start=start, window_end=end,
                metal='gold', price_per_g_999=price, kind='rbi_statistics', source_url=url))
    db.flush()
    return len(parsed)


def backfill(db: Session, *, start: date = date(2007,1,1), end: date, alert: bool = True) -> dict:
    if start > end or start < date(2007,1,1):
        raise ValueError('Backfill starts in 2007 or later and requires start <= end')
    ids = eligible_etf_scheme_ids(db)
    cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db, key, default, on=end))
    statistics = list(db.scalars(select(MetalRateAnchor).where(
        MetalRateAnchor.kind == 'rbi_statistics', MetalRateAnchor.metal == 'gold')))
    inputs = defaultdict(list)
    previous = defaultdict(dict)
    for sid in ids:
        navs = list(db.scalars(select(NavHistory).where(NavHistory.scheme_id == sid)
                    .order_by(NavHistory.date)))
        anchors = list(db.scalars(select(GoldEtfBacking).where(
            GoldEtfBacking.scheme_id == sid, GoldEtfBacking.kind == 'rbi_anchor')
            .order_by(GoldEtfBacking.as_of_date)))
        annual = []
        for stat in statistics:
            window = [n for n in navs if stat.window_start <= n.date <= stat.window_end]
            # An annual mean spanning a unit split cannot calibrate one stable ratio.
            if not window or any(n.nav <= 0 for n in window) or any(
                    max(a.nav/b.nav, b.nav/a.nav) >= Decimal('1.8') for a,b in zip(window,window[1:])):
                continue
            ratio = stat.price_per_g_999 / (sum(n.nav for n in window)/len(window))
            annual.append((stat.window_start, stat.window_end, ratio))
        for index, nav in enumerate(navs):
            if not start <= nav.date <= end or nav.nav <= 0:
                continue
            left = next((a for a in reversed(anchors) if a.as_of_date <= nav.date), None)
            right = next((a for a in anchors if a.as_of_date >= nav.date), None)
            ratio = None
            if left is not None and right is not None:
                window = [n for n in navs if left.as_of_date <= n.date <= right.as_of_date]
                if any(n.nav <= 0 for n in window) or any(
                        max(a.nav/b.nav,b.nav/a.nav) >= Decimal('1.8') for a,b in zip(window,window[1:])):
                    continue
                span = (right.as_of_date-left.as_of_date).days
                ratio = left.ratio if not span else left.ratio + (right.ratio-left.ratio) * (
                    Decimal((nav.date-left.as_of_date).days)/span)
            elif left is None and nav.date < date(2015,11,1):
                points = sorted((first+timedelta(days=(last-first).days//2), r) for first,last,r in annual)
                before = next(((day,r) for day,r in reversed(points) if day<=nav.date), None)
                after = next(((day,r) for day,r in points if day>=nav.date), None)
                if before is not None and after is not None:
                    span = (after[0]-before[0]).days
                    ratio = before[1] if not span else before[1]+(after[1]-before[1])*(
                        Decimal((nav.date-before[0]).days)/span)
                else:
                    ratio = next((r for first,last,r in annual if first<=nav.date<=last), None)
            if ratio is not None and ratio > 0:
                inputs[nav.date].append(EtfQuote(sid, nav.nav, ratio))
                previous[nav.date][sid] = navs[index-1].nav if index else nav.nav
    dates = []
    for day in sorted(inputs):
        clean = clean_etfs(inputs[day], previous[day], cfg=cfg)
        if not clean:
            continue
        price = median(q.price_per_g for q in clean)
        spread = (max(q.price_per_g for q in clean)-min(q.price_per_g for q in clean))/price*100
        for purity in ('24k','22k','18k','14k'):
            key = (day,'gold',purity,'etf_nav_derived')
            row = db.get(MetalRate,key)
            if row is None:
                row = MetalRate(rate_date=day,metal='gold',purity_code=purity,method='etf_nav_derived')
                db.add(row)
            row.price_per_g = price*cfg.purity_factor(purity)
            row.inputs_count, row.spread_pct = len(clean),spread
        dates.append(day)
    # Forward history beyond the last anchor uses the existing drift/quality engine.
    last = db.scalar(select(GoldEtfBacking.as_of_date).where(GoldEtfBacking.kind=='rbi_anchor')
                     .order_by(GoldEtfBacking.as_of_date.desc()).limit(1))
    if last is not None:
        for day in db.scalars(select(NavHistory.date).where(NavHistory.scheme_id.in_(ids),
                NavHistory.date > last, NavHistory.date >= start, NavHistory.date <= end)
                .distinct().order_by(NavHistory.date)):
            try:
                quote = daily_rate(db, day, alert=alert)
            except RateUnavailable:
                continue
            if quote.as_of == day:
                for purity in ('22k','18k','14k'):
                    daily_rate(db, day, purity, alert=alert)
                dates.append(day)
    db.flush()
    counts = Counter(row.anchor_date.year for row in db.scalars(select(MetalRateAnchor).where(
        MetalRateAnchor.metal=='gold')))
    report = {'anchor_counts': dict(sorted(counts.items())),
              'coverage': [min(dates).isoformat(),max(dates).isoformat()] if dates else [],
              'dates_written': len(dates)}
    logger.info('METAL_HISTORY %s', report)
    return report
