"""Staging 16 Dec 2026: gold rate 14% low, spread 0.40-0.44%, drift -4%/yr, every ETF tracking-blocked.

Root cause: nav_history held no gold ETF NAV between early October and 11 Dec 2026, and window_navs
forward-filled the last pre-gap NAV into every RBI window from 15 Oct onward, so 15 anchors per ETF were
fitted against one frozen October NAV. The fixture is cut from the staging export by
scripts/dev/make_gold_nav_gap_fixture.py (six ETFs, every anchor, their stored backing rows).
"""
import json
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.models.metals import GoldEtfBacking, MetalRate, MetalRateAnchor, MetalRateCalibration
from app.models.reference import NavHistory, Scheme
from app.services.metals.anchors import Anchor, NoticeFormatError, parse_notice
from app.services.metals.calibration import (
    StaleWindowNav, calibrate_anchor, check_anchor_error, fit_drift, window_navs,
)
from app.services.metals.rate_engine import daily_rate

FIXTURE = json.loads((Path(__file__).resolve().parents[2] / 'fixtures/metals/gold_nav_gap_2026_12.json')
                     .read_text(encoding='utf-8'))
NOTICES = Path(__file__).resolve().parents[2] / 'fixtures/gre/rbi_notices'
RBI_11_DEC = D('12894')  # RBI price for the 8-10 Dec window
STALE_EVENT = '2026-12-11:2026-12-10:2026-12-08'


def _d(text):
    return date.fromisoformat(text)


def load_staging(db, *, gap_filled=False):
    """nav_history, anchors, backing and calibration as staging held them on 16 Dec 2026."""
    gap_day = _d(FIXTURE['last_pre_gap_nav_date']['value'])
    sids = []
    for sid_text, etf in FIXTURE['etfs'].items():
        sid = UUID(sid_text)
        sids.append(sid)
        db.add(Scheme(id=sid, name=etf['name'], amc_name='Example AMC', sebi_category='Gold ETF'))
        db.flush()
        backing = sorted(etf['backing'])
        for as_of, nav, ratio in backing:
            db.add(GoldEtfBacking(scheme_id=sid, as_of_date=_d(as_of), kind='rbi_anchor',
                                  nav_on_date=D(nav), ratio=D(ratio)))
        # Window NAVs of the last good anchor, then the one NAV every later window reused.
        good = [row for row in backing if _d(row[0]) <= date(2026, 9, 11)][-1]
        for day in (date(2026, 9, 8), date(2026, 9, 9), date(2026, 9, 10)):
            db.add(NavHistory(scheme_id=sid, date=day, nav=D(good[1])))
        db.add(NavHistory(scheme_id=sid, date=gap_day, nav=D(backing[-1][1])))
        for day, nav in etf['navs'].items():
            db.add(NavHistory(scheme_id=sid, date=_d(day), nav=D(nav)))
        if gap_filled:
            # A NAV per window day for 8-10 Dec, scaled from the real 11 Dec NAV by the RBI move.
            nav_11 = D(etf['navs']['2026-12-11'])
            for day in (date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10)):
                db.add(NavHistory(scheme_id=sid, date=day, nav=nav_11))
    for row in FIXTURE['anchors']:
        db.add(MetalRateAnchor(anchor_date=_d(row['anchor_date']), window_start=_d(row['window_start']),
            window_end=_d(row['window_end']), metal='gold', price_per_g_999=D(row['price']),
            kind=row['kind'], window_partial=False, source_url='https://example.invalid/rbi'))
    blocks = {str(sid): {'blocked': True, 'good_anchors': 0, 'error_pct': '22.7', 'last_error_pct': '22.7',
                         'last_anchor': STALE_EVENT, 'low_alerted': True} for sid in sids}
    db.add(MetalRateCalibration(as_of=date(2026, 12, 14), drift=D(FIXTURE['calibration_2026_12_14_drift']),
        fit_inputs={'tracking_blocks': blocks, 'tracking_error_pct': '22.7',
                    'drift_reestimated_on': '2026-12-14'}))
    db.flush()
    return sids


def test_fixture_reproduces_the_staging_rate(db_session):
    load_staging(db_session)
    quote = daily_rate(db_session, date(2026, 12, 15))
    staged = next(r for r in FIXTURE['rates'] if r['date'] == '2026-12-15')
    # Same 14% low level as staging's stored rate (10,903.51 from 23 ETFs) and blocked.
    assert abs(quote.price_per_g / D(staged['price']) - 1) < D('0.005')
    assert quote.price_per_g < RBI_11_DEC * D('0.87') and quote.label_blocked


def test_window_priced_from_an_earlier_nav_is_stale(db_session):
    sid = uuid4()
    db_session.add(Scheme(id=sid, name='Example Gold ETF', amc_name='Example AMC', sebi_category='Gold ETF'))
    db_session.flush()
    for day, nav in ((date(2026, 10, 9), '144'), (date(2026, 10, 14), '146')):
        db_session.add(NavHistory(scheme_id=sid, date=day, nav=D(nav)))
    db_session.flush()
    # Two exchange holidays inside the window (Mon 12, Tue 13 Oct) borrow Friday's NAV ...
    window = [date(2026, 10, 9), date(2026, 10, 12), date(2026, 10, 13), date(2026, 10, 14)]
    assert window_navs(db_session, sid, window)[0] == [D('144'), D('144'), D('144'), D('146')]
    # ... but a window with no NAV on its closing day is the staging gap, and so is any December window.
    with pytest.raises(StaleWindowNav):
        window_navs(db_session, sid, [date(2026, 10, 12), date(2026, 10, 13)])
    with pytest.raises(StaleWindowNav):
        window_navs(db_session, sid, [date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10)])
    # A NAV older than one business day before the window opens never prices it, even with a closing NAV.
    with pytest.raises(StaleWindowNav):
        window_navs(db_session, sid, [date(2026, 10, 13), date(2026, 10, 14)])


def test_recalibrating_a_gap_window_removes_its_stale_backing_rows(db_session, caplog):
    sids = load_staging(db_session)
    anchor = Anchor(date(2026, 12, 11), (date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10)),
                    RBI_11_DEC, 'sgb_premature_redemption')
    assert calibrate_anchor(db_session, anchor, check_tracking=False) == []
    assert all(db_session.get(GoldEtfBacking, (sid, anchor.anchor_date, 'rbi_anchor')) is None for sid in sids)
    assert 'METAL_CALIBRATION_STALE_NAV' in caplog.text


def test_gap_window_is_not_used_as_tracking_evidence(db_session):
    load_staging(db_session)
    anchor = Anchor(date(2026, 12, 11), (date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10)),
                    RBI_11_DEC, 'sgb_premature_redemption')
    assert check_anchor_error(db_session, anchor) is None


def test_invesco_october_block_was_the_stale_nav(db_session):
    """The 1.53% that blocked Invesco on 15 Oct is 11 Sep's ratio applied to a pre-window NAV."""
    load_staging(db_session)
    sid = UUID('f6173b07-ce2f-4ea2-a211-5a6e02f94f25')
    sept = db_session.get(GoldEtfBacking, (sid, date(2026, 9, 11), 'rbi_anchor'))
    october = db_session.get(GoldEtfBacking, (sid, date(2026, 10, 15), 'rbi_anchor'))
    error = (sept.ratio * october.nav_on_date / D('14725') - 1) * 100
    assert abs(error - D('1.53')) < D('0.01')
    with pytest.raises(StaleWindowNav):
        window_navs(db_session, sid, [date(2026, 10, 12), date(2026, 10, 13), date(2026, 10, 14)])


def test_window_spanning_more_than_a_week_is_rejected(db_session):
    """Staging stores a 17 Sep 2026 anchor whose window runs 15 Sep 2025 to 11 Sep 2026."""
    sids = load_staging(db_session)
    days = tuple(date(2025, 9, 15) + timedelta(days=n) for n in range(362)
                 if (date(2025, 9, 15) + timedelta(days=n)).weekday() < 5)
    anchor = Anchor(date(2026, 9, 17), days, D('15173'), 'sgb_premature_redemption')
    assert check_anchor_error(db_session, anchor) is None
    assert calibrate_anchor(db_session, anchor, check_tracking=False) == []
    assert all(db_session.get(GoldEtfBacking, (sid, date(2026, 9, 17), 'rbi_anchor')) is None for sid in sids)


def test_parser_rejects_a_window_spanning_more_than_a_week():
    html = (NOTICES / 'three_day.html').read_text().replace(
        'on December 01, December 02 and December 03, 2026', 'on December 15, December 02 and December 03, 2026')
    with pytest.raises(NoticeFormatError):
        parse_notice(html)


def test_drift_is_fitted_on_the_current_valuation_regime_only():
    """Before 1 Apr 2026 the ratios rose faster and scattered ten times more (staging export:
    next-anchor spread 0.44% before, 0.044% after); only the current regime predicts forward."""
    sid = uuid4()
    rows = []
    start = date(2025, 4, 1)
    for i in range(100):
        day = start + timedelta(days=i * 6)
        before = min((day - start).days, (date(2026, 4, 1) - start).days)
        after = max(0, (day - date(2026, 4, 1)).days)
        ratio = D('100') * (D('0.03') * before / 365 + D('0.005') * after / 365).exp()
        rows.append(GoldEtfBacking(scheme_id=sid, as_of_date=day, ratio=ratio, kind='rbi_anchor'))
    assert abs(fit_drift(rows) - D('0.005')) < D('0.001')


def test_recalibration_on_the_staging_data_restores_the_level_and_stays_honest(db_session):
    from scripts.jobs.recalibrate_gold import recalibrate

    sids = load_staging(db_session)
    db_session.add(MetalRate(rate_date=date(2026, 12, 15), metal='gold', purity_code='24k',
        method='etf_nav_derived', price_per_g=D('10903.5053'), inputs_count=23, spread_pct=D('0.404710')))
    db_session.flush()
    summary = recalibrate(db_session, start=date(2026, 9, 1), end=date(2026, 12, 15))
    # Every row from the 17 Sep anchor (a one-year window) and the 15 gap anchors (15 Oct-11 Dec) goes.
    bad = sum(1 for etf in FIXTURE['etfs'].values() for row in etf['backing'] if row[0] >= '2026-09-12')
    assert bad == 94 and summary['rows_removed'] == bad
    assert summary['blocks_cleared'] == 6
    calibration = db_session.scalars(select(MetalRateCalibration)
        .order_by(MetalRateCalibration.as_of.desc())).first()
    # Clean regime anchors span 15 Apr-11 Sep (149 days): too short for a slope, so no drift is guessed.
    assert calibration.drift == 0 and calibration.fit_inputs['drift_basis'] == 'insufficient'
    # 11 Dec, the day after the 8-10 Dec RBI window: within 1.5% (staging stored 11,009, 14.6% low).
    assert abs(daily_rate(db_session, date(2026, 12, 11)).price_per_g / RBI_11_DEC - 1) < D('0.015')
    quote = daily_rate(db_session, date(2026, 12, 15))
    assert quote.price_per_g > RBI_11_DEC * D('0.97')
    assert quote.inputs_count == 6 and not quote.label_blocked
    # Ratios are three months old: flagged, never shown as a confident rate.
    assert quote.low_confidence and quote.anchor_warning
    stored = db_session.get(MetalRate, (date(2026, 12, 15), 'gold', '24k', 'etf_nav_derived'))
    assert stored.price_per_g == quote.price_per_g
    assert all(db_session.get(GoldEtfBacking, (sid, date(2026, 9, 11), 'rbi_anchor')) for sid in sids)


def test_once_the_gap_is_filled_the_fresh_anchor_calibrates_and_the_spread_is_tight(db_session):
    from scripts.jobs.recalibrate_gold import recalibrate

    load_staging(db_session, gap_filled=True)
    recalibrate(db_session, start=date(2026, 9, 1), end=date(2026, 12, 15))
    quote = daily_rate(db_session, date(2026, 12, 15))
    assert quote.spread_pct < D('0.30') and not quote.low_confidence
    assert abs(quote.price_per_g / RBI_11_DEC - 1) < D('0.02')
