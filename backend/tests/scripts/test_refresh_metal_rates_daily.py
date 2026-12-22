from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import Mock

import pytest

from sqlalchemy import delete, event

from sqlalchemy import select

from app.models.metals import MetalRate
from app.models.reference import NavHistory, Scheme
from scripts.jobs import refresh_metal_rates_daily as job
from scripts.jobs import load_sgb_notices as notices
from tests.services.metals.test_engine import ON, add_scheme, seed, FIXTURES


def snapshot(db, ids, nav='100', day=ON):
    lines = ['Open Ended Schemes(Gold ETF)', 'Example AMC']
    for i, sid in enumerate(ids):
        db.get(Scheme, sid).amfi_code = str(900000+i)
        lines.append(f'{900000+i};-;-;Example Gold ETF;{nav};{day:%d-%b-%Y}')
    db.flush()
    return '\n'.join(lines)


def test_job_refuses_when_no_etf_nav_dated_today(db_session, monkeypatch):
    ids = seed(db_session)
    text = snapshot(db_session, ids, day=ON-timedelta(days=1))
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.main([], on=ON, downloader=lambda: text) == 1
    assert [r.rate_date for r in db_session.scalars(select(MetalRate))] == [ON-timedelta(days=1)] * 4
    # The scheduled wrapper calls the shared failure-email script on this nonzero exit.
    wrapper = (Path(__file__).resolve().parents[3]/'deploy/leapswitch/scripts/run-job.sh').read_text()
    assert '"$status" -ne 0' in wrapper and 'scripts/send_job_failure_alert.py "$job_name" "$status"' in wrapper


def test_job_runs_after_0700():
    cron = (Path(__file__).resolve().parents[3]/'deploy/leapswitch/crontab.leapswitch').read_text()
    line = next(l for l in cron.splitlines() if '$RUN gold-rate-daily' in l and not l.startswith('#'))
    minute, hour = map(int, line.split()[:2])
    assert hour*60+minute >= 420
    assert cron.index('$RUN explore-nav-topup') < cron.index('$RUN gold-rate-daily')


def test_alert_email_on_low_confidence_day(db_session, monkeypatch):
    ids = seed(db_session, count=2)
    text = snapshot(db_session, ids)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.main([], on=ON, downloader=lambda: text) == 1
    with db_session as db:
        assert len(db.scalars(select(MetalRate).where(MetalRate.rate_date == ON)).all()) == 4


def test_nav_verified_against_amfi_navall_not_mfapi(db_session):
    ids = seed(db_session)
    text = snapshot(db_session, ids, nav='101')
    quotes = job.run(db_session, on=ON, navall_text=text)
    assert all(db_session.get(NavHistory, (sid, ON)).nav == D('101') for sid in ids)
    assert quotes[0].price_per_g == D('10100')


def test_tracking_error_logged_against_every_notice(db_session, monkeypatch, caplog):
    html = (FIXTURES/'two_prices.html').read_text()
    check = Mock(return_value=D('0.2'))
    monkeypatch.setattr(notices, 'check_anchor_error', check)
    with caplog.at_level('INFO'):
        notices.run(db_session, [('https://example.invalid/notice', html)])
    assert check.call_count == 2
    assert caplog.text.count('METAL_NOTICE_TRACKING') == 2


def test_load_sgb_notices_closes_nothing_without_confirmation_flag(db_session):
    from app.models.metals import MetalRateAnchor
    html = (FIXTURES/'two_prices.html').read_text()
    touched = set()
    def capture(session, context, instances):
        touched.update(row.__tablename__ for row in session.new | session.dirty | session.deleted)
    event.listen(db_session, 'before_flush', capture)
    assert notices.run(db_session, [('https://example.invalid/notice', html)]) == {2023: 2}
    notices.run(db_session, [('https://example.invalid/notice', html)])
    assert len(db_session.scalars(select(MetalRateAnchor)).all()) == 2
    assert touched <= {'metal_rate_anchors', 'metal_rate_calibrations'}
    event.remove(db_session, 'before_flush', capture)


def test_new_disclosure_is_copied_as_cross_check(db_session):
    from app.models.reference import DisclosureBatch, SchemeHolding
    from app.models.enums import AssetType
    from app.models.metals import GoldEtfBacking
    ids = seed(db_session)
    text = snapshot(db_session, ids)
    batch = DisclosureBatch(scheme_id=ids[0], as_of_date=ON, amc_name='Example AMC')
    db_session.add(batch)
    db_session.flush()
    db_session.add(SchemeHolding(batch_id=batch.id, instrument_name='GOLD 995',
        asset_type=next(iter(AssetType)), quantity=D('100'), market_value=D('995000'), pct_to_nav=D('99')))
    db_session.flush()
    job.run(db_session, on=ON, navall_text=text)
    row = db_session.get(GoldEtfBacking, (ids[0], ON, 'disclosure_check'))
    assert row.grams_held == D('100') and row.fineness == D('995')
    assert row.gold_value == D('995000') and row.disclosure_batch_id == batch.id


@pytest.mark.parametrize('on', [date(2026, 12, 12), date(2026, 12, 13)], ids=['saturday', 'sunday'])
@pytest.mark.parametrize('use_cli', [False, True], ids=['injected-date', 'cli-date'])
def test_job_skips_weekend_without_download_or_writes(db_session, monkeypatch, caplog, on, use_cli):
    session = Mock(return_value=db_session)
    downloader = Mock(return_value='')
    monkeypatch.setattr(job, 'SessionLocal', session)
    argv = ['--on', on.isoformat()] if use_cli else []
    with caplog.at_level('INFO', logger=job.__name__):
        assert job.main(argv, on=ON if use_cli else on, downloader=downloader) == 0
    downloader.assert_not_called()
    session.assert_not_called()
    assert db_session.scalars(select(MetalRate)).all() == []
    assert db_session.scalars(select(NavHistory)).all() == []
    records = [record for record in caplog.records if record.name == job.__name__]
    assert [(record.levelname, record.getMessage()) for record in records] == [
        ('INFO', 'weekend: no NAV expected, nothing to do')
    ]


def saved_rate(db, day, purity='24k', price='1234'):
    db.add(MetalRate(rate_date=day, metal='gold', purity_code=purity,
        method='etf_nav_derived', price_per_g=D(price), inputs_count=5, spread_pct=D('0')))
    db.flush()


def test_missed_tuesday_is_filled_on_wednesday(db_session, monkeypatch):
    ids = seed(db_session)
    text = snapshot(db_session, ids)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.main([], on=ON, downloader=lambda: text) == 0
    rates = db_session.scalars(select(MetalRate).where(MetalRate.rate_date == date(2026, 12, 8))).all()
    assert len(rates) == 4
    assert next(r for r in rates if r.purity_code == '24k').price_per_g == D('10000')


def test_holiday_without_nav_is_not_missing_and_does_not_alert(db_session, monkeypatch):
    ids = seed(db_session)
    db_session.execute(delete(NavHistory).where(NavHistory.date == date(2026, 12, 8)))
    text = snapshot(db_session, ids)
    from app.services.admin import degraded
    alert = Mock()
    monkeypatch.setattr(degraded, 'record_degraded', alert)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.missing_rate_dates(db_session, end=ON-timedelta(days=1)) == []
    assert job.main([], on=ON, downloader=lambda: text) == 0
    alert.assert_not_called()


def test_existing_rate_is_not_rewritten_by_lookback(db_session, monkeypatch):
    ids = seed(db_session)
    text = snapshot(db_session, ids)
    saved_rate(db_session, date(2026, 12, 8))
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.missing_rate_dates(db_session, end=ON-timedelta(days=1)) == []
    assert job.main([], on=ON, downloader=lambda: text) == 0
    rates = db_session.scalars(select(MetalRate).where(MetalRate.rate_date == date(2026, 12, 8))).all()
    assert len(rates) == 1 and rates[0].price_per_g == D('1234')


def test_second_run_of_good_day_changes_nothing(db_session, monkeypatch):
    ids = seed(db_session)
    text = snapshot(db_session, ids)
    job.run(db_session, on=ON, navall_text=text)
    db_session.commit()
    before = [(r.purity_code, r.price_per_g, r.computed_at) for r in db_session.scalars(
        select(MetalRate).where(MetalRate.rate_date == ON).order_by(MetalRate.purity_code))]
    downloader = Mock(side_effect=AssertionError('second run must not download'))
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.main([], on=ON, downloader=downloader) == 0
    downloader.assert_not_called()
    after = [(r.purity_code, r.price_per_g, r.computed_at) for r in db_session.scalars(
        select(MetalRate).where(MetalRate.rate_date == ON).order_by(MetalRate.purity_code))]
    assert after == before
    assert len(db_session.scalars(select(MetalRate).where(MetalRate.rate_date == date(2026, 12, 8))).all()) == 4


def test_missing_rate_dates_filters_window_weekends_and_eligible_positive_navs(db_session):
    ids = seed(db_session)
    other = add_scheme(db_session, 'Silver ETF')
    for day, sid, nav in [(date(2026, 11, 27), ids[0], '100'),
                          (date(2026, 11, 30), ids[0], '100'),
                          (date(2026, 12, 1), ids[0], '100'),
                          (date(2026, 12, 2), ids[0], '0'),
                          (date(2026, 12, 3), other, '100')]:
        db_session.add(NavHistory(scheme_id=sid, date=day, nav=D(nav)))
    db_session.flush()
    assert job.missing_rate_dates(db_session, end=date(2026, 12, 8)) == [
        date(2026, 11, 30), date(2026, 12, 1), date(2026, 12, 8)]
    assert job.missing_rate_dates(db_session, end=date(2026, 12, 8), days=1) == [date(2026, 12, 8)]


def test_filled_gap_survives_failed_target(db_session, monkeypatch):
    ids = seed(db_session)
    text = snapshot(db_session, ids, day=ON-timedelta(days=1))
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.main([], on=ON, downloader=lambda: text) == 1
    assert len(db_session.scalars(select(MetalRate).where(MetalRate.rate_date == date(2026, 12, 8))).all()) == 4
    assert db_session.scalars(select(MetalRate).where(MetalRate.rate_date == ON)).all() == []


@pytest.mark.parametrize('fails', [False, True], ids=['empty', 'exception'])
def test_unfilled_gap_records_degraded_and_target_continues(db_session, monkeypatch, fails):
    ids = seed(db_session)
    text = snapshot(db_session, ids)
    from app.services.admin import degraded
    alert = Mock()
    monkeypatch.setattr(degraded, 'record_degraded', alert)
    def unfilled(db, *, start, end, alert):
        assert start == end == date(2026, 12, 8) and alert is False
        if fails:
            saved_rate(db, start)
            raise ValueError('failed look-back')
    monkeypatch.setattr(job, 'backfill', unfilled)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    db_session.commit()
    assert job.main([], on=ON, downloader=lambda: text) == 0
    alert.assert_called_once_with('Gold rate', 'gap_not_filled', '2026-12-08')
    assert len(db_session.scalars(select(MetalRate).where(MetalRate.rate_date == ON)).all()) == 4
    assert db_session.scalars(select(MetalRate).where(MetalRate.rate_date == date(2026, 12, 8))).all() == []


@pytest.mark.parametrize('early,expected', [(True, 0), (False, 1)])
def test_holiday_waits_only_in_early_run(db_session, monkeypatch, caplog, early, expected):
    ids = seed(db_session)
    db_session.execute(delete(NavHistory).where(NavHistory.date == ON))
    text = snapshot(db_session, ids, day=ON-timedelta(days=1))
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    with caplog.at_level('INFO', logger=job.__name__):
        assert job.main(['--early'] if early else [], on=ON, downloader=lambda: text) == expected
    if early:
        assert 'gold-rate-daily waiting date=2026-12-09' in caplog.text


def test_early_run_does_not_suppress_unverified_nav_error(db_session, monkeypatch):
    ids = seed(db_session)
    text = snapshot(db_session, ids, day=ON-timedelta(days=1))
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    assert job.main(['--early'], on=ON, downloader=lambda: text) == 1


def test_retry_schedule_and_early_flag_match_catalogue():
    from app.services.admin.cron import parse_crontab
    from app.services.admin.job_catalog import CATALOG
    cron = (Path(__file__).resolve().parents[3]/'deploy/leapswitch/crontab.leapswitch').read_text()
    entries = parse_crontab(cron)
    gold = [row for row in entries if row.name in {'gold-rate-daily', 'gold-rate-daily-retry'}]
    assert [(row.name, row.schedule, row.argv) for row in gold] == [
        ('gold-rate-daily', '0 7 * * *', ('scripts/jobs/refresh_metal_rates_daily.py', '--early')),
        ('gold-rate-daily-retry', '30 10 * * *', ('scripts/jobs/refresh_metal_rates_daily.py',))]
    specs = {spec.name: spec for spec in CATALOG}
    for row in gold:
        assert (specs[row.name].schedule, specs[row.name].argv) == (row.schedule, row.argv)


@pytest.mark.parametrize('flag', ['--on', '--file', '--backfill-from'])
def test_explicit_inputs_skip_automatic_lookback(db_session, monkeypatch, tmp_path, flag):
    ids = seed(db_session)
    text = snapshot(db_session, ids)
    path = tmp_path/'nav.txt'
    path.write_text(text, encoding='utf-8')
    discovery = Mock(side_effect=AssertionError('explicit inputs must not discover gaps'))
    monkeypatch.setattr(job, 'missing_rate_dates', discovery)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    value = str(path) if flag == '--file' else ON.isoformat()
    assert job.main([flag, value], on=ON, downloader=lambda: text) == 0
    discovery.assert_not_called()
    assert len(db_session.scalars(select(MetalRate)).all()) == 4


def test_lookback_never_logs_the_line_that_sends_an_email(db_session, monkeypatch, caplog):
    # One clean ETF only: the filled day is low confidence, which e-mails when it is today's rate.
    ids = seed(db_session)
    tuesday = ON - timedelta(days=1)
    db_session.execute(delete(NavHistory).where(NavHistory.date == tuesday, NavHistory.scheme_id != ids[0]))
    text = snapshot(db_session, ids)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    with caplog.at_level('WARNING'):
        assert job.main([], on=ON, downloader=lambda: text) == 0
    assert db_session.get(MetalRate, (tuesday, 'gold', '24k', 'etf_nav_derived')).inputs_count == 1
    assert 'METAL_RATE_LOW_CONFIDENCE' not in caplog.text
