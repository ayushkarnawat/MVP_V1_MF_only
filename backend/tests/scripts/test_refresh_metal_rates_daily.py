from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import Mock

import pytest

from sqlalchemy import event

from sqlalchemy import select

from app.models.metals import MetalRate
from app.models.reference import NavHistory, Scheme
from scripts.jobs import refresh_metal_rates_daily as job
from scripts.jobs import load_sgb_notices as notices
from tests.services.metals.test_engine import ON, seed, FIXTURES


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
    assert db_session.scalars(select(MetalRate)).all() == []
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
        assert len(db.scalars(select(MetalRate)).all()) == 4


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
