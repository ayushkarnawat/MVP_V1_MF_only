from datetime import date, timedelta
from decimal import Decimal
import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.admin import AdminUser, JobRegistry
from app.models.app_settings import AppSetting
from app.models.mfc_hit import MfcHit
from app.services.admin import settings_admin as settings
from app.services.settings import clear_settings_cache, get_setting
from tests.services.admin.conftest import NOW

TODAY = NOW.date()


@pytest.fixture
def actors(db_session, monkeypatch):
    monkeypatch.setattr('app.config.settings.environment', 'production')
    clear_settings_cache()
    people = [AdminUser(name=role, email=f'{role}@example.test', role=role, status='active')
              for role in ('owner', 'ops', 'reviewer', 'support')]
    db_session.add_all(people)
    db_session.commit()
    yield people
    clear_settings_cache()


def test_family_key_validated(db_session, actors):
    key = f'exit_load.{uuid.uuid4()}'
    for value in ({'pct': '7', 'days': 365}, {'pct': 'NaN', 'days': 1}, {'pct': 0.5, 'days': 1},
                  {'pct': '1', 'days': True}, {'none': False}, {'none': True, 'days': 1},
                  {'pct': '1', 'days': 1096}):
        with pytest.raises(settings.SettingsError):
            settings.propose_setting(db_session, actors[0], key, value, effective_from=TODAY, reason='Check')
    row = settings.propose_setting(db_session, actors[0], key, {'pct': '1', 'days': 365}, effective_from=TODAY, reason='Check')
    assert get_setting(db_session, key, {}, on=TODAY) == {'pct': '1', 'days': 365}
    settings.rollback_setting(db_session, actors[0], key, row, effective_from=TODAY, reason='Restore')
    with pytest.raises(settings.SettingsError):
        settings.propose_setting(db_session, actors[0], 'exit_load.', {'none': True}, effective_from=TODAY, reason='Check')


def test_register_setting_family(db_session, actors):
    settings.register_setting_family('test_family.', settings.SettingSpec('int', 1, 5, 2))
    try:
        settings.propose_setting(db_session, actors[0], 'test_family.alpha', 4, effective_from=TODAY, reason='Check')
        assert get_setting(db_session, 'test_family.alpha', 2, on=TODAY) == 4
        with pytest.raises(settings.SettingsError):
            settings.propose_setting(db_session, actors[0], 'test_family.alpha', 6, effective_from=TODAY, reason='Check')
    finally:
        settings.SETTING_FAMILIES.pop('test_family.', None)


@pytest.mark.parametrize('key,value', [
    ('mfc.quota.yearly_budget', 12500), ('mfc.quota.reserve', 500), ('mfc.quota.year_start', '01-01'),
    ('mfc.quota.warn_levels_pct', [70, 90]), ('mfc.quota.member_period_days', 30),
    ('mfc.quota.member_pulls', 2), ('mfc.quota.family_pulls_per_month', 6),
    ('xray.exposure_pct', '0.1'), ('xray.corporate_actions', []),
    ('admin.session_idle_minutes', 30), ('admin.session_max_hours', 8),
    ('privacy.due_days', 30), ('contacts.register_short_pct', 80),
])
def test_new_setting_specs(db_session, actors, key, value):
    settings.propose_setting(db_session, actors[0], key, value, effective_from=TODAY, reason='Check')
    assert db_session.scalar(select(AppSetting).where(AppSetting.key == key)).value == value


@pytest.mark.parametrize('key,value', [
    ('privacy.due_days', 91), ('contacts.register_short_pct', 101), ('mfc.quota.year_start', '02-30'),
    ('mfc.quota.warn_levels_pct', [90, 70]), ('mfc.quota.warn_levels_pct', [True]),
    ('mfc.quota.member_pulls', 0), ('xray.exposure_pct', 'NaN'), ('xray.corporate_actions', {}),
])
def test_invalid_new_setting_specs(db_session, actors, key, value):
    with pytest.raises(settings.SettingsError):
        settings.propose_setting(db_session, actors[0], key, value, effective_from=TODAY, reason='Check')


def test_catalog_history_excludes_pending_and_orders_dates(db_session, actors):
    from app.services.admin import settings_catalog
    key = 'privacy.due_days'
    for actor, value, offset, reason in [(actors[0],20,-2,'Old'), (actors[0],25,0,'Current'),
                                         (actors[0],28,2,'Future'), (actors[1],29,0,'Pending')]:
        settings.propose_setting(db_session, actor, key, value, effective_from=TODAY + timedelta(days=offset), reason=reason)
    assert next(r for r in settings_catalog.rows(db_session, TODAY) if r.key == key).value == 25
    history = settings_catalog.history(db_session, key, today=TODAY)
    assert {(r.value, r.state) for r in history} == {(20, 'past'), (25, 'now'), (28, 'scheduled'), (30, 'seed')}
    assert next(r for r in history if r.state == 'now').reason == 'Current'


def test_catalog_rows_say_what_kind_of_value_each_key_takes(db_session, actors):
    # fix/admin-rc7: the Settings page needs the kind and range to draw the right input (a switch for
    # the Explore on/off keys, a number with its range for the others) instead of a number box for all.
    from app.services.admin import settings_catalog
    import app.services.explore.settings  # noqa: F401  (registers the explore.* keys)
    rows = {r.key: r for r in settings_catalog.rows(db_session, TODAY)}
    assert (rows['privacy.due_days'].kind, rows['privacy.due_days'].min, rows['privacy.due_days'].max) == ('int', '1', '90')
    assert rows['explore.score_visible'].kind == 'bool' and rows['explore.score_visible'].min is None
    assert rows['explore.backfill_min_depth'].kind == 'int'
    assert rows['notify.quiet_from'].kind == 'time'
    # An Owner's proposal is live at once (auto-approved), so the list shows it as the value now.
    settings.propose_setting(db_session, actors[0], 'explore.score_visible', True, effective_from=TODAY, reason='Show score')
    assert {r.key: r for r in settings_catalog.rows(db_session, TODAY)}['explore.score_visible'].value is True


def test_flags_have_read_only_local_and_role_cells(db_session, actors, monkeypatch):
    monkeypatch.setattr('app.config.settings.environment', 'staging')
    from app.api.admin import flags_view
    settings.propose_flag(db_session, actors[1], 'mfcentral', 'staging', True, [], reason='Stage')
    settings.propose_flag(db_session, actors[0], 'mfcentral', 'production', True, [], reason='Pending')
    row = next(r for r in flags_view.page(actor=actors[1], db=db_session) if r.key == 'mfcentral')
    assert not row.cells['local'].editable
    assert row.cells['staging'].on and row.cells['staging'].editable
    assert not row.cells['production'].on and not row.cells['production'].editable
    assert row.last_change is not None


def test_mf_central_hidden_while_flag_off(db_session, actors):
    from app.api.admin import mf_central
    with pytest.raises(HTTPException) as error:
        mf_central.page(actor=actors[0], db=db_session)
    assert error.value.status_code == 404


def test_mfc_usage_and_policy(db_session, actors, family_sharma):
    from app.services.admin import mfc_admin
    db_session.add(MfcHit(member_id=family_sharma['rahul'].id, user_id=family_sharma['account'].id,
                          request_ref='invented-request', reserved_at=NOW))
    db_session.commit()
    page = mfc_admin.page(db_session, NOW)
    assert page.used == 1 and page.limit == 12000
    assert Decimal(page.pct) == Decimal(100) / 12000
    assert page.by_day[TODAY] == 1 and page.by_member[family_sharma['rahul'].id] == 1
    assert page.policy['mfc.quota.member_pulls'] == 2


def test_tax_routes_unavailable_until_registered(db_session, actors, monkeypatch):
    from app.services.admin import tax_admin
    monkeypatch.setattr(tax_admin, '_adapter', None)
    with pytest.raises(tax_admin.TaxAdminError) as error:
        tax_admin.versions(db_session, actors[0], '2026-27')
    assert (error.value.status_code, error.value.detail) == (404, 'not_available')


def test_drafter_cannot_approve_own_tax_draft(db_session, actors, monkeypatch):
    from app.services.admin import tax_admin
    class Adapter:
        def drafted_by(self, db, tax_year, version_no):
            return str(actors[2].id)
        def approve(self, *args, **kwargs):
            pytest.fail('Own draft reached adapter')
    monkeypatch.setattr(tax_admin, '_adapter', None)
    tax_admin.register_tax_rules_admin(Adapter())
    with pytest.raises(tax_admin.TaxAdminError) as error:
        tax_admin.approve(db_session, actors[2], '2026-27', 2, reason='Review')
    assert (error.value.status_code, error.value.detail) == (403, 'own_draft')


def test_tax_adapter_permissions_and_forwarding(db_session, actors, monkeypatch):
    from app.services.admin import tax_admin
    class Adapter:
        def versions(self, db, tax_year):
            return [{'tax_year': tax_year, 'version_no': 1}]
        def drafted_by(self, db, tax_year, version_no):
            return actors[1].id
        def approve(self, db, actor, tax_year, version_no, *, reason):
            return {'version_no': version_no, 'reason': reason}
    monkeypatch.setattr(tax_admin, '_adapter', None)
    tax_admin.register_tax_rules_admin(Adapter())
    assert tax_admin.versions(db_session, actors[2], '2026-27')[0]['version_no'] == 1
    assert tax_admin.approve(db_session, actors[2], '2026-27', 1, reason='Reviewed') == {'version_no': 1, 'reason': 'Reviewed'}
    for actor in (actors[0], actors[1], actors[3]):
        with pytest.raises(tax_admin.TaxAdminError) as error:
            tax_admin.approve(db_session, actor, '2026-27', 1, reason='Review')
        assert error.value.status_code == 403


def test_contacts_jobs_sync_registry(db_session):
    from app.services.admin.job_catalog import CATALOG, sync_registry
    expected = {'sebi-register-weekly': ('0 2 * * 0', 'scripts/jobs/sebi_register_weekly.py'),
                'directory-builder-monthly': ('30 2 1 * *', 'scripts/jobs/directory_builder_monthly.py')}
    sync_registry(db_session)
    for name, (schedule, path) in expected.items():
        row = db_session.get(JobRegistry, name)
        assert row is not None
        assert row.schedule == schedule and row.recorded
        assert next(s for s in CATALOG if s.name == name).argv == (path,)
    assert sync_registry(db_session) == 0

def test_flags_only_current_environment_is_live(db_session, actors, monkeypatch):
    from app.api.admin import flags_view
    settings.propose_flag(db_session, actors[1], 'mfcentral', 'staging', True, [], reason='Stage')
    row = next(r for r in flags_view.page(actor=actors[0], db=db_session) if r.key == 'mfcentral')
    assert not row.cells['staging'].on and not row.cells['staging'].editable
    assert row.cells['production'].editable
    assert row.last_change is None


@pytest.mark.parametrize('key', ['tutorial_links', 'monthly_reminder_email', 'news', 'nse_symbol_fill'])
def test_additional_flags_are_registered(db_session, actors, key):
    from app.api.admin import flags_view
    settings.propose_flag(db_session, actors[1], key, 'staging', True, [], reason='Check')
    assert key in {r.key for r in flags_view.page(actor=actors[0], db=db_session)}


@pytest.mark.parametrize('operation,role', [('draft', 1), ('send_back', 2), ('activate', 0)])
def test_tax_remaining_writes_forward(db_session, actors, monkeypatch, operation, role):
    from app.services.admin import tax_admin
    class Adapter:
        def draft(self, db, actor, tax_year, rows, *, effective_from, reason):
            return (tax_year, rows, effective_from, reason)
        def send_back(self, db, actor, tax_year, version_no, *, note):
            return (tax_year, version_no, note)
        def activate(self, db, actor, tax_year, version_no, *, reason):
            return (tax_year, version_no, reason)
    monkeypatch.setattr(tax_admin, '_adapter', None)
    tax_admin.register_tax_rules_admin(Adapter())
    actor = actors[role]
    if operation == 'draft':
        assert tax_admin.draft(db_session, actor, '2026-27', [], effective_from=TODAY, reason='Check') == ('2026-27', [], TODAY, 'Check')
    elif operation == 'send_back':
        assert tax_admin.send_back(db_session, actor, '2026-27', 2, note='Check') == ('2026-27', 2, 'Check')
    else:
        assert tax_admin.activate(db_session, actor, '2026-27', 2, reason='Check') == ('2026-27', 2, 'Check')


def test_tax_read_forwarding_and_deactivated_actor(db_session, actors, monkeypatch):
    from app.services.admin import tax_admin
    class Adapter:
        def diff(self, db, tax_year, a, b):
            return [tax_year, a, b]
        def case_suite(self, db, tax_year, version_no):
            return [tax_year, version_no]
    monkeypatch.setattr(tax_admin, '_adapter', None)
    tax_admin.register_tax_rules_admin(Adapter())
    assert tax_admin.diff(db_session, actors[2], '2026-27', 1, 2) == ['2026-27', 1, 2]
    assert tax_admin.case_suite(db_session, actors[2], '2026-27', 2) == ['2026-27', 2]
    actors[2].status = 'deactivated'
    db_session.commit()
    with pytest.raises(tax_admin.TaxAdminError):
        tax_admin.case_suite(db_session, actors[2], '2026-27', 2)


def test_settings_and_flags_csv_and_history_routes(db_session, actors):
    from app.api.admin import settings_view, flags_view
    assert settings_view.page(actor=actors[0], db=db_session)
    assert settings_view.history('privacy.due_days', actor=actors[0], db=db_session)[0].state == 'seed'
    assert settings_view.export(actor=actors[0], db=db_session).body.startswith(b'\xef\xbb\xbf')
    assert b'MF Central' in flags_view.export(actor=actors[0], db=db_session).body


def test_mf_central_visible_with_flag_on(db_session, actors):
    from app.api.admin import mf_central
    pending = settings.propose_flag(db_session, actors[0], 'mfcentral', 'production', True, [], reason='Enable')
    second = AdminUser(name='Second owner', email='second@example.test', role='owner', status='active')
    db_session.add(second)
    db_session.commit()
    settings.approve_flag(db_session, second, pending, reason='Reviewed')
    assert mf_central.page(actor=actors[0], db=db_session).used == 0


def test_tax_http_routes(db_session, actors, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.admin import tax_rules, mf_central
    from app.db.session import get_db
    from app.services.admin import tax_admin
    class Adapter:
        def drafted_by(self, db, tax_year, version_no):
            return actors[2].id
    monkeypatch.setattr(tax_admin, '_adapter', None)
    app = FastAPI()
    for router in (tax_rules.router, mf_central.router):
        app.include_router(router)
        for route in router.routes:
            for dep in route.dependant.dependencies:
                if dep.name == 'actor':
                    app.dependency_overrides[dep.call] = lambda: actors[2]
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        response = client.get('/admin/api/tax-rules?tax_year=2026-27')
        assert response.status_code == 404 and response.json() == {'detail': 'not_available'}
        tax_admin.register_tax_rules_admin(Adapter())
        response = client.post('/admin/api/tax-rules/2026-27/2/approve', json={'reason': 'Check'})
        assert response.status_code == 403 and response.json() == {'detail': 'own_draft'}
        assert client.get('/admin/api/mf-central').status_code == 404

@pytest.mark.parametrize('operation,args,kwargs', [
    ('versions', ('2026-27',), {}), ('diff', ('2026-27',1,2), {}),
    ('case_suite', ('2026-27',1), {}),
    ('draft', ('2026-27',[]), {'effective_from': TODAY, 'reason': 'Check'}),
    ('approve', ('2026-27',1), {'reason':'Check'}),
    ('send_back', ('2026-27',1), {'note':'Check'}),
    ('activate', ('2026-27',1), {'reason':'Check'}),
])
def test_every_tax_operation_unavailable_without_adapter(db_session, actors, monkeypatch, operation, args, kwargs):
    from app.services.admin import tax_admin
    monkeypatch.setattr(tax_admin, '_adapter', None)
    role = 2 if operation in ('approve', 'send_back') else 0
    with pytest.raises(tax_admin.TaxAdminError) as error:
        getattr(tax_admin, operation)(db_session, actors[role], *args, **kwargs)
    assert (error.value.status_code, error.value.detail) == (404, 'not_available')


def test_tax_http_handlers_translate_errors(db_session, actors, monkeypatch):
    from app.api.admin import tax_rules
    from app.services.admin import tax_admin
    monkeypatch.setattr(tax_admin, '_adapter', None)
    calls = [lambda: tax_rules.versions('2026-27', actors[0], db_session),
             lambda: tax_rules.diff('2026-27', 1, 2, actors[0], db_session),
             lambda: tax_rules.case_suite('2026-27', 1, actors[0], db_session),
             lambda: tax_rules.draft('2026-27', tax_rules.Draft(rows=[], effective_from=TODAY, reason='Check'), actors[0], db_session),
             lambda: tax_rules.approve('2026-27', 1, tax_rules.Reason(reason='Check'), actors[2], db_session),
             lambda: tax_rules.send_back('2026-27', 1, tax_rules.SendBack(note='Check'), actors[2], db_session),
             lambda: tax_rules.activate('2026-27', 1, tax_rules.Reason(reason='Check'), actors[0], db_session)]
    for call in calls:
        with pytest.raises(HTTPException) as error:
            call()
        assert error.value.status_code == 404 and error.value.detail == 'not_available'


def test_exit_load_none_is_a_dated_setting(db_session, actors):
    key = f'exit_load.{uuid.uuid4()}'
    settings.propose_setting(db_session, actors[1], key, {'none': True}, effective_from=TODAY, reason='Check')
    row = db_session.scalar(select(AppSetting).where(AppSetting.key == key))
    assert row.approved_by is None
    settings.approve_setting(db_session, actors[0], row.id, reason='Reviewed')
    assert get_setting(db_session, key, {}, on=TODAY) == {'none': True}
