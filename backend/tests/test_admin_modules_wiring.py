from datetime import datetime, timezone
import importlib
from app.services.admin import today

MODULES = ('results', 'system', 'quality', 'sources', 'settings_view', 'tax_rules',
           'flags_view', 'mf_central', 'reference', 'users', 'search', 'privacy', 'email', 'content', 'pipelines', 'collector')

def test_every_admin_module_is_mounted():
    from app.main import app
    mounted = {(path, method.upper()) for path, operations in app.openapi()['paths'].items() for method in operations}
    for name in MODULES:
        router = importlib.import_module('app.api.admin.' + name).router
        assert {(r.path, method) for r in router.routes for method in r.methods} <= mounted, name
    assert ('/admin/api/pipelines/due', 'GET') in mounted

def test_admin_module_routes_are_mounted_once(monkeypatch):
    import warnings
    from app.main import app
    monkeypatch.setattr(app, 'openapi_schema', None)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        app.openapi()
    duplicates = [str(w.message) for w in caught if 'Duplicate Operation ID' in str(w.message)]
    assert not duplicates, duplicates

def test_today_adapters_are_idempotent_and_pipelines_stay_absent(db_session, monkeypatch):
    from app.services.admin.today_modules import register_providers
    monkeypatch.setattr(today, '_PROVIDERS', {'jobs': today._PROVIDERS['jobs']})
    register_providers()
    register_providers()
    assert list(today._PROVIDERS) == ['jobs', 'debt', 'scorer_v2', 'degraded', 'sources', 'quality', 'privacy', 'reference', 'mfcentral', 'email', 'system']
    result = today.today(db_session, datetime(2026, 12, 2, tzinfo=timezone.utc))
    assert [t.key for t in result.tiles] == ['jobs', 'sources', 'quality', 'mfcentral', 'email', 'degraded']
    assert all(t.note != 'Could not be read' for t in result.tiles)
    assert any(line.link == '/admin/system' for line in result.needs_a_person.lines)

def test_source_checks_are_scheduled_and_manual_jobs_are_not():
    from pathlib import Path
    from app.services.admin.job_catalog import CATALOG
    from app.services.admin.cron import parse_crontab
    entries = {r.name: r.schedule for r in parse_crontab(Path('../deploy/leapswitch/crontab.leapswitch').read_text())}
    specs = {r.name: r for r in CATALOG}
    assert specs['check-sources-daily'].schedule == entries['check-sources-daily'] == '0 3 * * *'
    for name in ('close-stuck-cams-requests', 'analytics-recompute-family'):
        assert specs[name].schedule == '@manual'
        assert name not in entries

def test_quota_warning_is_a_shell_line(db_session, monkeypatch):
    from app.services.admin import today_modules as adapters
    from app.services.admin.mfc_admin import MfcPage
    monkeypatch.setattr(adapters.mfc_admin, 'page', lambda db, now: MfcPage(
        used=95, limit=100, pct='95', by_day={}, by_member={}, policy={}))
    result = adapters._mfc(db_session, datetime(2026, 12, 2, tzinfo=timezone.utc))
    assert result.tile.tone == 'warn'
    assert any(line.link == '/admin/mf-central' for line in result.lines)

def test_held_folios_need_a_person(db_session, monkeypatch):
    from app.services.admin import today_modules as adapters
    monkeypatch.setattr(adapters.quality, 'tiles', lambda db, now: adapters.quality.QualityTiles(
        source_differences=0, units_differ=0, held_folios=2, stuck_cams_requests=1))
    result = adapters._quality(db_session, datetime(2026, 12, 2, tzinfo=timezone.utc))
    assert result.tile.tone == 'warn'
    assert result.lines

def test_line_provider_failure_preserves_six_tiles(db_session, monkeypatch):
    from app.services.admin import today_modules as adapters
    monkeypatch.setattr(today, '_PROVIDERS', {'jobs': today._PROVIDERS['jobs']})
    adapters.register_providers()
    def unavailable(*args, **kwargs):
        raise RuntimeError('private data')
    monkeypatch.setattr(adapters.privacy, 'rows', unavailable)
    result = today.today(db_session, datetime(2026, 12, 2, tzinfo=timezone.utc))
    assert len(result.tiles) == 6  # the sixth, 'Quietly failing parts', was added 21 Dec 2026
    assert any(line.link == '/admin/privacy' for line in result.needs_a_person.lines)
    assert 'private data' not in result.model_dump_json()
