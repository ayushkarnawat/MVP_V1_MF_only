import hashlib
import io
import json
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import event, select

from app.models import mira
from app.models.degraded import DegradedPart
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.dates import IST
from app.services.mira.errors import MiraError

NOW = datetime(2026, 12, 30, 1, 45, tzinfo=IST)


def user(db):
    row = User(phone_number='+919000009701', created_at=NOW)
    db.add(row)
    db.flush()
    return row


def test_merge_preserves_every_member_scoped_mira_table_and_job_preview(db_session):
    from app.models.enums import MemberOrigin, Relationship
    from app.services.dashboard.member_merge import merge_member_into
    from app.services.mira.jobs import store
    from test_tables import seed_owned
    db = db_session
    owner = user(db)
    source = HouseholdMember(user_id=owner.id, name='Duplicate Person', origin=MemberOrigin.CAS_DETECTED, created_at=NOW)
    target = HouseholdMember(user_id=owner.id, name='Invented Person', relationship=Relationship.PARENT, created_at=NOW)
    db.add_all([source, target]); db.flush()
    seed_owned(db, owner)
    scoped = [mapper.class_ for mapper in mira.Base.registry.mappers
              if mapper.class_.__module__ == mira.__name__ and 'member_id' in mapper.columns]
    ids = {}
    for cls in scoped:
        row = db.scalar(select(cls))
        assert row is not None, cls.__name__
        row.member_id = source.id
        ids[cls] = row.id
    job = db.scalar(select(mira.MiraJob))
    job.status = 'done'
    job.preview_encrypted = store.seal({'members': [str(source.id)], 'preview': {
        'draft': {'member_id': str(source.id), 'member_ids': [str(source.id), str(target.id)]}}})
    db.flush()
    target_id = target.id
    merge_member_into(db, owner.id, source.id, target_id)
    for cls, key in ids.items():
        row = db.get(cls, key)
        assert row is not None, cls.__name__
        assert row.member_id == target_id
    payload = store.unseal(db.get(mira.MiraJob, ids[mira.MiraJob]).preview_encrypted)
    assert payload['members'] == [str(target_id)]
    assert payload['preview']['draft'] == {'member_id': str(target_id), 'member_ids': [str(target_id)]}


def test_merge_keeps_target_goal_watch_and_reminder(db_session):
    from app.models.enums import MemberOrigin, Relationship
    from app.services.dashboard.member_merge import merge_member_into
    db = db_session
    owner = user(db)
    source = HouseholdMember(user_id=owner.id, name='Duplicate', origin=MemberOrigin.CAS_DETECTED, created_at=NOW)
    target = HouseholdMember(user_id=owner.id, name='Invented', relationship=Relationship.PARENT, created_at=NOW)
    db.add_all([source, target]); db.flush()
    kept = {}
    for index, person in enumerate((target, source)):
        rows = [mira.MiraGoalProfile(user_id=owner.id, member_id=person.id, goal='home', name='Home'),
                mira.MiraWatch(user_id=owner.id, member_id=person.id, skill_key='portfolio.total_value',
                               inputs={'_last_fired_price_day': f'2026-12-{28+index}'},
                               condition={'op': 'gt', 'key': 'total', 'value': '1000'}),
                mira.UserReminder(user_id=owner.id, member_id=person.id, title='Statement', next_on=date(2026, 12, 30))]
        db.add_all(rows); db.flush()
        if person is target:
            kept = {type(row): row.id for row in rows}
    merge_member_into(db, owner.id, source.id, target.id)
    for cls, key in kept.items():
        assert [row.id for row in db.scalars(select(cls))] == [key]


def test_retention_removes_old_briefings_investigations_and_world_events(db_session):
    from app.services.mira.nightly import run_nightly
    from test_nightly import _SessionBox
    db = db_session
    owner = user(db)
    old = NOW - timedelta(days=400)
    briefing = mira.MiraBriefing(user_id=owner.id, since=old, until=old, text_encrypted=encrypt_bytes(b'Old briefing'))
    visit = mira.MiraBriefing(user_id=owner.id, since=old, until=old, facts_json={'visit': {'at': old.isoformat()}})
    silenced = mira.MiraBriefing(user_id=owner.id, since=NOW-timedelta(days=100), until=NOW-timedelta(days=100),
        text_encrypted=encrypt_bytes(b'Private clash'), reaction='both_right',
        facts_json={'clash': {'members': ['a', 'b'], 'family_key': 'home', 'private': 'remove'}, 'private': 'remove'})
    event_row = mira.MiraWorldEvent(kind='test', title='Old event', starts_at=NOW-timedelta(days=1000))
    db.add_all([briefing, visit, silenced, event_row]); db.flush()
    investigation = mira.MiraInvestigation(briefing_id=briefing.id, recipe='change')
    db.add(investigation); db.flush()
    ids = briefing.id, visit.id, silenced.id, event_row.id, investigation.id
    result = run_nightly(NOW, session_factory=lambda: _SessionBox(db))
    assert result['failed'] == []
    assert db.get(mira.MiraBriefing, ids[0]) is None
    assert db.get(mira.MiraInvestigation, ids[4]) is None
    assert db.get(mira.MiraWorldEvent, ids[3]) is None
    assert db.get(mira.MiraBriefing, ids[1]) is not None
    silence = db.get(mira.MiraBriefing, ids[2])
    assert silence.text_encrypted is None
    assert silence.facts_json == {'clash': {'members': ['a', 'b'], 'family_key': 'home'}}
    run_nightly(NOW + timedelta(days=266), session_factory=lambda: _SessionBox(db))
    assert db.get(mira.MiraBriefing, ids[2]) is None
    assert db.get(mira.MiraBriefing, ids[1]) is not None


@pytest.mark.parametrize('fund,middle,ahead,behind,waiting', [('9', '5', 12, 0, 0), ('5', '5', 12, 0, 0),
                                                            ('4', '5', 0, 12, 0), ('9', None, 0, 0, 12)])
def test_admin_reads_real_suggestion_fields(db_session, fund, middle, ahead, behind, waiting):
    from app.services.mira.admin import suggestions_summary
    owner = user(db_session)
    for i in range(12):
        db_session.add(mira.MiraSuggestion(user_id=owner.id, kind='buy', rule_version='1', created_at=NOW,
            reaction='useful' if i < 6 else 'not_useful',
            later_result_json={'fund_return_pct': fund, 'category_middle_pct': middle}))
    db_session.flush()
    row, = suggestions_summary(db_session)
    assert (row.makes_sense, row.does_not, row.ahead, row.behind, row.waiting) == (6, 6, ahead, behind, waiting)


def test_health_counts_mira_task_degradations_in_last_24_hours(db_session):
    from app.services.mira.admin import _health
    db = db_session
    owner = user(db)
    thread = mira.MiraThread(user_id=owner.id); db.add(thread); db.flush()
    for outcome, ms in [('failed', 2000), ('answered', 4000), ('asked', None)]:
        db.add(mira.MiraTurn(user_id=owner.id, thread_id=thread.id, question_encrypted='x',
            language='en', route_step='quick', outcome=outcome, duration_ms=ms, created_at=NOW))
    for feature, kind, age in [('mira', 'watch_failed', 1), ('mira', 'nightly_part_failed', 1),
                               ('mira', 'model_failed', 1), ('mira', 'reminder_failed', 25), ('other', 'watch_failed', 1)]:
        db.add(DegradedPart(feature=feature, kind=kind, last_seen=NOW-timedelta(hours=age)))
    db.flush()
    health = {item.label: item for item in _health(db, NOW)}
    assert health['Average turn time'].value == '3000 ms'
    assert not health['Failed turns (7d)'].ok
    failures = [item for item in health.values() if item.label.startswith('Failed tasks')]
    assert len(failures) == 1 and not failures[0].ok and failures[0].value == 'under 5'


def test_receipt_report_checks_switch_consent_and_maps_expired_to_404(db_session, monkeypatch):
    from app.services.reports import mira_receipt_doc as service
    owner = user(db_session)
    monkeypatch.setattr(service, 'open_receipt', lambda *args: SimpleNamespace(id='x'))
    with pytest.raises(HTTPException) as exc:
        service.receipt_params(db_session, owner, {'id': 'x'})
    assert exc.value.status_code == 404


def test_expired_receipt_report_is_404_with_consent(db_session, monkeypatch):
    from app.services.reports import mira_receipt_doc as service
    from app.services.mira import status
    from test_watches_reminders import _active_status
    monkeypatch.setattr(status, 'load_status', lambda *a: _active_status())
    def expired(*args):
        raise MiraError('not_found')
    monkeypatch.setattr(service, 'open_receipt', expired)
    with pytest.raises(HTTPException) as exc:
        service.receipt_params(db_session, user(db_session), {'id': 'missing'})
    assert exc.value.status_code == 404


@pytest.mark.parametrize('disabled,age,count,code', [(True, 40, 100, 'not_enabled'), (False, 40, 0, 'expired'),
                                                   (False, 1, 100, 'limit_reached')])
def test_memory_reaction_obeys_confirm_memory_rules(db_session, disabled, age, count, code):
    from app.api.mira.reactions import ReactionIn, react
    db = db_session
    owner = user(db)
    db.add(mira.MiraPreference(user_id=owner.id, remember_facts=not disabled))
    thread = mira.MiraThread(user_id=owner.id); db.add(thread); db.flush()
    turn = mira.MiraTurn(user_id=owner.id, thread_id=thread.id, question_encrypted='x',
                        language='en', route_step='quick', created_at=NOW-timedelta(hours=age))
    db.add(turn); db.flush()
    pending = mira.MiraMemory(user_id=owner.id, kind='goal', text_encrypted=encrypt_bytes(b'I am retired'), source_turn_id=turn.id)
    db.add(pending)
    db.add_all([mira.MiraMemory(user_id=owner.id, kind='style', text_encrypted='x', confirmed_at=NOW) for _ in range(count)])
    db.flush()
    with pytest.raises(MiraError, match=code):
        react(db, owner, ReactionIn(target='memory', id=pending.id, value='yes'), NOW)
    assert pending.confirmed_at is None


def test_consent_creates_first_preference(db_session):
    from test_status import EVIDENCE, publish
    from app.services.mira.status import set_consent
    owner = user(db_session)
    publish(db_session, ('mira',))
    set_consent(db_session, owner, 'mira', True, EVIDENCE)
    assert db_session.get(mira.MiraPreference, owner.id) is not None


def test_first_preference_insert_tolerates_another_tab(db_session, monkeypatch):
    from app.services.mira.status import set_preferences
    db = db_session
    owner = user(db)
    real_get = db.get
    def race(cls, key, **kwargs):
        if cls is mira.MiraPreference:
            monkeypatch.setattr(db, 'get', real_get)
            db.add(mira.MiraPreference(user_id=owner.id, language='hi')); db.flush()
            return None
        return real_get(cls, key, **kwargs)
    monkeypatch.setattr(db, 'get', race)
    assert set_preferences(db, owner, popup=False).popup is False
    assert real_get(mira.MiraPreference, owner.id).language == 'hi'


def test_own_export_includes_decrypted_mira_content_and_preferences(db_session):
    from app.services.admin.user_data import export_bytes
    from test_tables import seed_owned
    db = db_session
    owner = user(db)
    seed_owned(db, owner)
    values = [(mira.MiraMemory, 'text_encrypted', 'I am retired', 'text'),
              (mira.MiraTurn, 'question_encrypted', 'Show my holdings', 'question'),
              (mira.MiraBriefing, 'text_encrypted', 'Your changes', 'text'),
              (mira.MiraPitch, 'text_encrypted', 'A synthetic pitch', 'text'),
              (mira.MiraOutgoing, 'amount_encrypted', '25000', 'amount'),
              (mira.MiraPromise, 'told_by_encrypted', 'Invented Adviser', 'told_by')]
    for cls, field, value, _ in values:
        setattr(db.scalar(select(cls)), field, encrypt_bytes(value.encode()))
    pref = db.get(mira.MiraPreference, owner.id)
    pref.saved_chats_days, pref.remember_facts = 90, False
    db.flush()
    with zipfile.ZipFile(io.BytesIO(export_bytes(db, owner.id))) as archive:
        for cls, _, value, key in values:
            row, = json.loads(archive.read(cls.__tablename__ + '.json'))
            assert row.get(key) == value
        pref, = json.loads(archive.read('mira_preferences.json'))
        assert (pref['saved_chats_days'], pref['remember_facts']) == (90, False)


def test_status_dependency_with_flag_off_uses_at_most_two_queries(db_session):
    from app.api.mira.status import signed_in_user
    from starlette.requests import Request
    from app.services.settings import clear_settings_cache
    clear_settings_cache()
    owner = user(db_session)
    queries = []
    def count(*args):
        queries.append(1)
    engine = db_session.get_bind()
    event.listen(engine, 'before_cursor_execute', count)
    try:
        with pytest.raises(MiraError, match='not_enabled'):
            from app.api.mira.status import enabled_user
            request = Request({'type': 'http'})
            signed_in_user(request, db_session, owner)
            enabled_user(db_session, owner)
        assert len(queries) <= 2
    finally:
        event.remove(engine, 'before_cursor_execute', count)
        clear_settings_cache()


def test_host_only_jobs_cannot_run_from_admin():
    from app.services.admin.job_catalog import CATALOG
    assert all(not job.run_now for job in CATALOG if job.name in {'mira-model-stop', 'mira-model-start', 'mira-warm'})


def test_library_command_loads_once_and_preserves_admin_edit(db_session, monkeypatch):
    from app.scripts import mira_library
    from app.models.admin import AdminUser
    from app.models.admin_modules import ContentVersion
    from app.services.mira.library_drafts import DRAFTS
    from test_nightly import _SessionBox
    actor = AdminUser(name='Library Owner', email='library@example.test', role='owner', status='active')
    db_session.add(actor); db_session.flush()
    monkeypatch.setattr(mira_library, 'SessionLocal', lambda: _SessionBox(db_session))
    mira_library.main()
    first = list(db_session.scalars(select(ContentVersion).where(ContentVersion.kind == 'mira_explainer')))
    assert len(first) == len(DRAFTS) == 40
    first[0].body = {**first[0].body, 'admin_edit': 'keep'}
    db_session.flush()
    mira_library.main()
    assert len(list(db_session.scalars(select(ContentVersion).where(ContentVersion.kind == 'mira_explainer')))) == 40
    assert first[0].body['admin_edit'] == 'keep'


@pytest.mark.parametrize('reminders', [False, True])
def test_nightly_commits_each_item_before_checking_the_next(db_session, monkeypatch, reminders):
    from app.services.mira import watches
    from app.services import reminders_personal
    from test_watches_reminders import _allow_mira, _seed_kinds
    db = db_session
    owner = user(db)
    _seed_kinds(db); _allow_mira(monkeypatch)
    cls = mira.UserReminder if reminders else mira.MiraWatch
    for _ in range(2):
        db.add(cls(user_id=owner.id, **({'title': 'Statement', 'next_on': NOW.date()} if reminders else {'skill_key': 'portfolio.total_value'})))
    db.commit()
    commits = []
    event.listen(db, 'after_commit', lambda session: commits.append(1) if not session.in_nested_transaction() else None)
    calls = []
    def stop():
        if calls:
            assert len(commits) == 1
        calls.append(1)
        return False
    if reminders:
        assert reminders_personal.run_due_reminders(db, NOW, stop_check=stop) == 2
    else:
        monkeypatch.setattr(watches, 'evaluate_watch', lambda *a: False)
        watches.run_due_watches(db, NOW, stop_check=stop)
    assert len(commits) == 2


def test_model_and_checker_releases_activate_and_roll_back_independently(db_session, tmp_path, monkeypatch):
    from app.models.admin import AdminUser
    from app.scripts import mira_release as service
    from app.services.mira import skill_prompt
    db = db_session
    actor = AdminUser(name='Release Owner', email='release@example.test', role='owner', status='active')
    db.add(actor); db.flush()
    for name in ('model-v1.gguf', 'model-v2.gguf', 'checker-v1.onnx', 'checker-v2.onnx'):
        artifact = tmp_path / name
        artifact.write_bytes(name.encode())
        scores = {'file_sha256': hashlib.sha256(name.encode()).hexdigest(), 'gates': {key: True for key in service.GATES}}
        service.add(db, name=name, file=artifact, licence='Synthetic', scores=scores)
        service.activate(db, name, approved_by=actor.name)
    active = list(db.scalars(select(mira.MiraModelRelease).where(mira.MiraModelRelease.active)))
    assert {r.name for r in active} == {'model-v2.gguf', 'checker-v2.onnx'}
    monkeypatch.setattr(skill_prompt, 'flag_enabled', lambda *a, **k: True)
    assert skill_prompt.approved_model(db, None) == (True, hashlib.sha256(b'model-v2.gguf').hexdigest())
    assert service.back(db, kind='checker').name == 'checker-v1.onnx'
    assert service.back(db, kind='model').name == 'model-v1.gguf'


def test_release_registration_streams_and_refuses_other_file_types(db_session, tmp_path, monkeypatch):
    from app.scripts import mira_release as service
    artifact = tmp_path / 'mira.gguf'
    artifact.write_bytes(b'synthetic')
    scores = {'file_sha256': hashlib.sha256(b'synthetic').hexdigest()}
    def forbid(*a):
        pytest.fail('Release registration read the whole model into memory')
    monkeypatch.setattr(Path, 'read_bytes', forbid)
    assert service.add(db_session, name='streamed', file=artifact, licence='Synthetic', scores=scores)
    other = tmp_path / 'model.zip'; other.write_bytes(b'synthetic')
    with pytest.raises(ValueError):
        service.add(db_session, name='zip', file=other, licence='Synthetic', scores=scores)


def test_cold_model_hash_does_not_wait_in_question(db_session, tmp_path, monkeypatch):
    import threading
    from app.services.mira import model_client as service
    artifact = tmp_path / 'mira.gguf'; artifact.write_bytes(b'synthetic')
    entered, finish, returned = threading.Event(), threading.Event(), threading.Event()
    original = service._digest
    def slow(path):
        entered.set()
        assert finish.wait(5)
        return original(path)
    monkeypatch.setattr(service, '_digest', slow)
    monkeypatch.setattr(service, 'record_degraded', lambda *a: None)
    result = []
    def construct():
        result.append(service.ModelClient(base_url='http://synthetic.invalid', model_file=artifact,
                      approved_sha=hashlib.sha256(b'synthetic').hexdigest()))
        returned.set()
    question = threading.Thread(target=construct)
    question.start()
    try:
        assert entered.wait(2)
        assert returned.wait(.5), 'Question waited for the model fingerprint'
        assert result[0]._approved() is False
    finally:
        finish.set(); question.join(5)
        worker = service.start_fingerprint(artifact)
        if worker is not None:
            worker.join(5)
    assert result[0]._approved() is True


def test_move_watch_fires_on_second_price_day_and_stays_silent_without_new_nav(db_session, monkeypatch):
    from app.models.reference import NavHistory
    from app.services.mira import watches
    from test_watches_reminders import _seed_kinds, _allow_mira, _make_user_with_member, _add_holding
    from decimal import Decimal
    db = db_session
    _seed_kinds(db); _allow_mira(monkeypatch)
    owner, member = _make_user_with_member(db)
    scheme = _add_holding(db, member)
    db.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 28), nav=Decimal('124'))); db.flush()
    watch = watches.create(db, user_id=owner.id, member_id=None, kind='day_change', inputs={}, value='2', op='move', now=NOW)
    assert watches.evaluate_watch(db, watch, NOW)
    db.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 30), nav=Decimal('99.6'))); db.flush()
    assert watches.evaluate_watch(db, watch, NOW+timedelta(days=1))
    assert not watches.evaluate_watch(db, watch, NOW+timedelta(days=1))
    assert not watches.evaluate_watch(db, watch, NOW+timedelta(days=2))


@pytest.mark.parametrize('override, old_compose', [(False, False), (True, False), (False, True), (True, True)])
def test_model_start_uses_compose_environment_and_shell_override(tmp_path, override, old_compose):
    import os
    import shutil
    import subprocess
    shell = shutil.which('sh') or 'C:/Program Files/Git/bin/sh.exe'
    if not Path(shell).is_file():
        pytest.skip('POSIX shell is required')
    root = Path(__file__).resolve().parents[4]
    scripts = tmp_path / 'scripts'; scripts.mkdir()
    script = scripts / 'mira-model.sh'
    script.write_bytes((root / 'deploy/leapswitch/scripts/mira-model.sh').read_bytes())
    configured = tmp_path / 'configured models'; configured.mkdir()
    selected = tmp_path / 'override models' if override else configured
    selected.mkdir(exist_ok=True)
    (selected / 'mira.gguf').write_bytes(b'synthetic model')
    (tmp_path / '.env').write_text(f'MIRA_MODELS_DIR="{configured.as_posix()}"\n', encoding='utf-8')
    tools = tmp_path / 'bin'; tools.mkdir()
    docker = tools / 'docker'
    docker.write_text('''#!/bin/sh
case "$*" in
'compose config --environment')
    [ -z "$OLD_COMPOSE" ] || exit 16
    value=${MIRA_MODELS_DIR:-$(sed -n 's/^MIRA_MODELS_DIR=//p' .env | tr -d '\\042')}
    printf 'MIRA_MODELS_DIR=%s\\n' "$value"
    ;;
'compose --profile mira up -d --wait mira-llm')
    printf 'started\\n' > "$CALLS"
    ;;
*) exit 99 ;;
esac
''', encoding='utf-8', newline='\n')
    docker.chmod(0o755)
    calls = tmp_path / 'calls'
    env = {**os.environ, 'PATH': str(tools) + os.pathsep + os.environ['PATH'], 'CALLS': calls.as_posix()}
    env.pop('MIRA_MODELS_DIR', None)
    env['OLD_COMPOSE'] = 'yes' if old_compose else ''
    if override:
        env['MIRA_MODELS_DIR'] = selected.as_posix()
    result = subprocess.run([shell, script.as_posix(), 'start'], env=env, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert calls.is_file(), result.stdout


def test_release_migration_matches_kind_constraints_and_downgrades():
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.exc import IntegrityError
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0107_mira_models.py'
    spec = importlib.util.spec_from_file_location('mira_0107_test', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    binding = create_engine('sqlite://')
    with binding.begin() as connection:
        module.op = Operations(MigrationContext.configure(connection))
        module.upgrade()
        columns = {c['name']: c for c in inspect(connection).get_columns('mira_model_releases')}
        assert not columns['kind']['nullable'] and columns['kind']['default'] == "'model'"
        for key, kind in [('1', 'model'), ('2', 'checker')]:
            connection.execute(text("INSERT INTO mira_model_releases (id,name,kind,file_sha256,licence,active) VALUES (:id,:id,:kind,'a','test',true)"), {'id': key, 'kind': kind})
        with pytest.raises(IntegrityError):
            connection.execute(text("INSERT INTO mira_model_releases (id,name,kind,file_sha256,licence,active) VALUES ('3','3','model','a','test',true)"))
        module.downgrade()
        assert 'mira_model_releases' not in inspect(connection).get_table_names()
    binding.dispose()
