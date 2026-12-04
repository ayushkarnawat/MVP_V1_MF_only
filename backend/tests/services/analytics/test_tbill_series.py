import importlib
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics import tbill_series as tbill

ROOT = Path(__file__).resolve().parents[4]
FIXTURES = ROOT / 'backend/tests/fixtures/rbi_tbill'


def test_import_without_beautifulsoup(monkeypatch):
    monkeypatch.setitem(sys.modules, 'bs4', None)
    importlib.reload(tbill)


@pytest.mark.parametrize(('filename', 'day', 'rate'), [
    ('2016-05-11-prid36953.html', date(2016, 5, 11),
     ((Decimal(100) / Decimal('98.32') - 1) * 365 / 91 * 100).quantize(Decimal('.000001'))),
    ('2020-07-15-prid50085.html', date(2020, 7, 15), Decimal('3.200000')),
    ('2026-03-18-prid62402.html', date(2026, 3, 18), Decimal('5.317100')),
])
def test_parse_rbi_auction_sample(filename, day, rate):
    assert tbill.parse_rbi_auction((FIXTURES / filename).read_text(encoding='utf-8')) == (day, rate)


def test_reject_missing_way_in_multi_tenor_layout():
    html = (FIXTURES / '2026-03-18-prid62402.html').read_text(encoding='utf-8')
    with pytest.raises(ValueError):
        tbill.parse_rbi_auction(html.replace('WAY:', 'YTM:'))


def test_load_is_idempotent_and_updates_without_touching_tri(db_session):
    day = date(2026, 3, 18)
    db_session.add(BenchmarkIndexHistory(index_name='tbill_91d', date=day,
                   return_type=BenchmarkReturnType.TRI, value=Decimal('100')))
    db_session.flush()
    assert tbill.load_series(db_session, 'tbill_91d', [(day, Decimal('5.3'))]) == 1
    assert tbill.load_series(db_session, 'tbill_91d', [(day, Decimal('5.3'))]) == 0
    assert tbill.load_series(db_session, 'tbill_91d', [(day, Decimal('5.4'))]) == 1
    assert db_session.get(BenchmarkIndexHistory, ('tbill_91d', day, BenchmarkReturnType.TRI)).value == 100


def test_weekly_points_not_gap_filled(db_session):
    rows = [(date(2026, 3, 11), Decimal('5.2')), (date(2026, 3, 18), Decimal('5.3'))]
    tbill.load_series(db_session, 'tbill_91d', rows)
    assert [(r.date, r.value) for r in db_session.query(BenchmarkIndexHistory).order_by(BenchmarkIndexHistory.date)] == rows


def test_settings_registered_once_even_if_module_imported_twice():
    from app.services.admin.settings_admin import SETTING_SPECS
    importlib.reload(tbill)
    importlib.reload(tbill)
    assert SETTING_SPECS['risk_free.series'].default == 'tbill_91d'
    assert SETTING_SPECS['risk_free.max_age_days'].default == 10
    assert (SETTING_SPECS['risk_free.max_age_days'].min, SETTING_SPECS['risk_free.max_age_days'].max) == (1, 3650)


def test_settings_registered_at_app_startup():
    assert 'from app.services.analytics import tbill_series' in (ROOT / 'backend/app/main.py').read_text()


def test_registry_lists_weekly_address_only():
    from app.services.source_watch.registry import REGISTRY, SourceKind
    entry = next(r for r in REGISTRY if r.name == 'rbi_tbill_auctions')
    assert entry.url == tbill.RBI_AUCTION_URL.format(prid=62402)
    assert entry.expected_host == 'www.rbi.org.in'
    assert entry.kind == SourceKind.HTML
    assert entry.cadence == 'weekly'


def test_catalog_has_tbill_job_and_crontab_has_its_line():
    from app.services.admin.job_catalog import CATALOG
    spec = next(r for r in CATALOG if r.name == 'tbill-series-daily')
    assert spec.argv == ('scripts/jobs/tbill_series_daily.py',)
    assert spec.expected_minutes == 5
    cron = (ROOT / 'deploy/leapswitch/crontab.leapswitch').read_text()
    line = next(line for line in cron.splitlines() if '$RUN tbill-series-daily ' in line)
    assert ' '.join(line.split()[:5]) == spec.schedule
    assert line.endswith('scripts/jobs/tbill_series_daily.py')


def test_job_runs_under_run_rm_T_pattern_not_exec():
    wrapper = ROOT / 'deploy/leapswitch/scripts/run-job.sh'
    text = wrapper.read_text()
    assert 'docker compose run --rm -T backend python' in text
    assert 'compose exec' not in text
    if __import__('os').name != 'nt':
        assert wrapper.stat().st_mode & 0o111


def test_backfill_starts_2016_01_01(db_session, monkeypatch):
    from scripts import tbill_backfill
    seen = []

    class Client:
        async def fetch(self, since):
            raise AssertionError('async execution is blocked in this check')

    def fake_run(coro):
        seen.append(coro.cr_frame.f_locals['since'])
        coro.close()
        return [(date(2016, 5, 11), Decimal('6.853'))]

    monkeypatch.setattr(tbill_backfill.asyncio, 'run', fake_run)
    assert tbill_backfill.backfill(db_session, client=Client(), on=date(2026, 3, 18)) == 1
    assert seen == [date(2016, 1, 1)]


@pytest.mark.parametrize(('day', 'expected'), [(date(2026, 3, 28), False), (date(2026, 3, 29), True)])
def test_job_logs_stale_alert_after_limit_and_quiet_when_fresh(db_session, monkeypatch, caplog, day, expected):
    from scripts.jobs import tbill_series_daily as job
    tbill.load_series(db_session, 'tbill_91d', [(date(2026, 3, 18), Decimal('5.3171'))])
    monkeypatch.setattr(job, 'backfill', lambda *a, **kw: 0)
    assert job.run(db_session, today=day) == 0
    assert ('TBILL_SERIES_STALE days=11' in caplog.text) == expected
    if expected:
        assert 'BENCHMARK_ALERT' in caplog.text


def test_job_alerts_when_series_empty(db_session, monkeypatch, caplog):
    from scripts.jobs import tbill_series_daily as job
    monkeypatch.setattr(job, 'backfill', lambda *a, **kw: 0)
    assert job.run(db_session, today=date(2026, 3, 18)) == 0
    assert 'TBILL_SERIES_STALE days=missing' in caplog.text


def test_job_refuses_sqlite_before_fetch(db_session, monkeypatch):
    from scripts.jobs import tbill_series_daily as job
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr(job, 'backfill', lambda *a, **kw: pytest.fail('must reject before network'))
    assert job.main([]) == 1
