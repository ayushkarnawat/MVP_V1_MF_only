import ast
import io
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import Response, UploadFile
from pydantic import ValidationError
from sqlalchemy.orm import sessionmaker

from app.api.admin import collector, pipelines
from app.config import settings
from app.models.admin import AdminUser, JobExecution
from app.services.intake import files, intakes, run
from app.services.analytics import portfolio_disclosure_manual as manual
from tests.services.analytics.test_portfolio_disclosure_manual import seed, _dated_workbook
from tests.services.intake.test_run import intake_ctx, PERIOD


def direct_worker(job, execution_id, argv, force):
    assert job == 'pipeline-intake' and not force
    spec = next(s for s in run.CATALOG if s.name == job)
    params = run.run_now.decode_params(spec, argv)
    getattr(run, 'run_' + params['action'])(params['intake_id'])


def endpoint(module, action):
    route = next((r for r in module.router.routes
                  if r.path.endswith('/intakes/{id}/' + action) and 'POST' in r.methods), None)
    assert route is not None, f'Missing {action} route'
    assert route.response_model is pipelines.Intake
    assert route.status_code == (200 if action == 'remove' else 202)
    return route.endpoint


@pytest.mark.parametrize('code,status', [('permission_denied', 403), ('reason_required', 422),
                                        ('invalid_action', 422), ('unknown_future_code', 500)])
def test_action_error_status_and_unknown_fallback(code, status):
    error = pipelines.intake_http_error(files.IntakeError(code))
    assert (error.status_code, error.detail) == (status, 'intake_error' if status == 500 else code)


def test_every_service_intake_error_is_mapped():
    codes = set()
    for path in Path(files.__file__).parent.glob('*.py'):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == 'IntakeError' and node.args
                    and isinstance(node.args[0], ast.Constant)):
                codes.add(node.args[0].value)
    assert codes
    for code in sorted(codes):
        error = pipelines.intake_http_error(files.IntakeError(code))
        assert error.status_code != 500, code
        assert error.detail == code


@pytest.mark.parametrize('reason', ['', '  ', 'x' * 501, ' ' + 'x' * 501 + ' ', None, 123, [], {}])
def test_remove_reason_rejected_before_service(reason):
    with pytest.raises(ValidationError):
        pipelines.RemoveIntake(reason=reason)


@pytest.mark.parametrize('reason', ['x', 'x' * 500])
def test_remove_reason_is_trimmed(reason):
    assert pipelines.RemoveIntake(reason='  ' + reason + '  ').reason == reason


@pytest.mark.parametrize('module', [pipelines, collector])
@pytest.mark.parametrize('action', ['check', 'save'])
def test_action_returns_fresh_intake(intake_ctx, monkeypatch, module, action):
    service, db, admin, row = intake_ctx
    if action == 'save':
        service.run_check(row.id)
        db.refresh(row)
    db.expire_on_commit = False
    def dispatch(job, execution_id, argv, force):
        assert argv == ['--action', action, '--intake-id', str(row.id)]
        direct_worker(job, execution_id, argv, force)
    monkeypatch.setattr(service.run_now, 'dispatch', dispatch)
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    identity = (admin, SimpleNamespace()) if module is collector else admin
    result = endpoint(module, action)(row.id, db, identity)
    assert result.status == ('ready' if action == 'check' else 'saved')
    execution = db.get(JobExecution, row.execution_id)
    assert execution.triggered_by == f'admin:{admin.id}'
    if action == 'save':
        assert result.saved_by_name == admin.name


def test_start_recovers_stopped_check(intake_ctx, monkeypatch):
    service, db, admin, row = intake_ctx
    row.amc_name = 'HDFC Mutual Fund'
    db.commit()
    monkeypatch.setattr(service.run_now, 'dispatch', lambda *a: None)
    service.queue_action(db, admin, row.id, 'check')
    execution = db.get(JobExecution, row.execution_id)
    execution.status = 'failed'
    db.commit()
    response = Response()
    body = pipelines.StartIntake(kind=row.kind, amc_name=row.amc_name, period=PERIOD, source='admin_drop')
    result = pipelines.start_intake(body, response, db, admin)
    assert response.status_code == 200 and result.id == row.id
    assert (result.status, result.error, result.waiting) == ('open', 'check_stopped', False)
    assert intakes.get(db, row.id).status == 'open'


def test_save_while_check_runs_is_out_of_date(intake_ctx, monkeypatch):
    service, db, admin, row = intake_ctx
    monkeypatch.setattr(service.run_now, 'dispatch', lambda *a: None)
    service.queue_action(db, admin, row.id, 'check')
    with pytest.raises(files.IntakeError, match='^check_out_of_date$'):
        service.queue_action(db, admin, row.id, 'save')


def test_save_after_another_admin_saved_is_closed(intake_ctx, monkeypatch):
    service, db, admin, row = intake_ctx
    other = AdminUser(email='other@example.test', name='Other operator', role='ops', status='active')
    db.add(other)
    db.commit()
    service.run_check(row.id)
    monkeypatch.setattr(service.run_now, 'dispatch', lambda *a: service.run_save(row.id))
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    service.queue_action(db, other, row.id, 'save')
    with pytest.raises(files.IntakeError, match='^intake_closed$'):
        service.queue_action(db, admin, row.id, 'save')


def test_check_twice_queues_one_job(intake_ctx, monkeypatch):
    service, db, admin, row = intake_ctx
    calls = []
    monkeypatch.setattr(service.run_now, 'dispatch', lambda *a: calls.append(a))
    service.queue_action(db, admin, row.id, 'check')
    service.queue_action(db, admin, row.id, 'check')
    assert len(calls) == 1 and db.query(JobExecution).count() == 1


def test_worker_unavailable_is_503_and_restores_status(intake_ctx, monkeypatch):
    service, db, admin, row = intake_ctx
    def unavailable(*a):
        raise service.run_now.DispatchError('unavailable')
    monkeypatch.setattr(service.run_now, 'dispatch', unavailable)
    with pytest.raises(files.IntakeError) as caught:
        endpoint(pipelines, 'check')(row.id, db, admin)
    assert pipelines.intake_http_error(caught.value).status_code == 503
    assert intakes.get(db, row.id).status == 'open'


def test_collector_has_no_remove_route():
    assert not any(r.path.endswith('/remove') for r in collector.router.routes)


def test_whole_holdings_path(db_session, tmp_path, monkeypatch):
    db = db_session
    seed(db, amc='HDFC Mutual Fund')
    admin = AdminUser(email='path@example.test', name='Path operator', role='ops', status='active')
    db.add(admin)
    db.commit()
    monkeypatch.setattr(settings, 'intake_file_dir', str(tmp_path))
    monkeypatch.setattr(settings, 'intake_auto_save', False)
    monkeypatch.delenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', raising=False)
    monkeypatch.setattr(run, 'SessionLocal', sessionmaker(bind=db.get_bind()))
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    monkeypatch.setattr(run.run_now, 'dispatch', direct_worker)
    body = pipelines.StartIntake(kind='holdings', amc_name='HDFC Mutual Fund', period=PERIOD, source='admin_drop')
    started = pipelines.start_intake(body, Response(), db, admin)
    for number in (1, 2):
        data = _dated_workbook('30 November 2026')
        # Distinct saved files with the same valid synthetic portfolio.
        data += bytes([number])
        result = pipelines.upload_file(started.id, UploadFile(filename=f'portfolio{number}.xlsx',
                                      file=io.BytesIO(data)), db, admin, None)
        assert len(result.intake.files) == number
    checked = endpoint(pipelines, 'check')(started.id, db, admin)
    assert checked.status == 'ready' and all(f.result == 'ok' for f in checked.files)
    assert pipelines.get_intake(started.id, db, admin).result.matched == 2
    assert endpoint(pipelines, 'save')(started.id, db, admin).status == 'saved'
    assert [i.status for i in pipelines.intake_history(db, admin, PERIOD)] == ['saved']
    removed = endpoint(pipelines, 'remove')(started.id, pipelines.RemoveIntake(reason='  Wrong upload  '), db, admin)
    assert (removed.status, removed.removed_reason) == ('removed', 'Wrong upload')
    assert [i.status for i in pipelines.intake_history(db, admin, PERIOD)] == ['removed']
