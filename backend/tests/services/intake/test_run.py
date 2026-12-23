import importlib
import io
from datetime import date, datetime, timedelta, timezone

import openpyxl
import pytest

from app.services.analytics import portfolio_disclosure_manual as manual
from tests.services.analytics.test_portfolio_disclosure_manual import seed, workbook, _dated_workbook

PERIOD = date(2026, 11, 30)
TODAY = date(2026, 12, 3)


def detailed(db, files):
    return manual.import_manual_files_detailed(db, 'ITI Mutual Fund', files,
        as_of=PERIOD, today=TODAY, source_tag='manual:i12/', quiet=True)


def test_unreadable_file_does_not_stop_other_files(db_session):
    seed(db_session)
    result = detailed(db_session, [('a.xlsx', _dated_workbook('30 November 2026')), ('bad.xlsx', b'broken'), ('b.xlsx', _dated_workbook('30 November 2026'))])
    assert [o.result for o in result.outcomes] == ['ok', 'unreadable', 'ok']
    assert result.matched == 2


def test_wrong_house_names_the_registered_house(db_session):
    seed(db_session)
    seed(db_session, 'HSBC Small Cap Fund', 'HSBC Mutual Fund')
    result = detailed(db_session, [('other.xlsx', workbook('HSBC Small Cap Fund'))])
    assert result.outcomes[0].result == 'wrong_house'
    assert result.outcomes[0].other_house == 'HSBC Mutual Fund'


def test_workbook_without_holdings_is_no_table(db_session):
    buffer = io.BytesIO()
    wb = openpyxl.Workbook()
    wb.active.append(['Notes'])
    wb.save(buffer)
    result = detailed(db_session, [('notes.xlsx', buffer.getvalue())])
    assert result.outcomes[0].result == 'no_table'


def test_file_in_another_month_is_wrong_month(db_session):
    result = detailed(db_session, [('old.xlsx', _dated_workbook('31 October 2026'))])
    assert result.outcomes[0].result == 'wrong_month'
    assert result.outcomes[0].date_found == date(2026, 10, 31)


def test_save_writes_source_url_with_the_intake_id(db_session):
    from app.models.reference import DisclosureBatch
    seed(db_session)
    detailed(db_session, [('HSBC Small Cap Fund.xlsx', _dated_workbook('30 November 2026'))])
    assert db_session.query(DisclosureBatch).one().source_url == 'manual:i12/HSBC Small Cap Fund.xlsx'


@pytest.mark.parametrize('outcomes,last,matched,failures,want', [
    ([], 10, 9, [], []), ([], 100, 89, [], ['few_matched']),
    ([], None, 9, [], ['few_matched']),
    ([('wrong_house', None), ('wrong_month', None), ('ok', 'file_name'), ('no_table', None)],
     10, 10, [True], ['wrong_house', 'wrong_month', 'date_from_file_name', 'unreadable', 'weight_failure']),
    ([], 10, 10, [False], []),
])
def test_blockers(outcomes, last, matched, failures, want):
    from app.schemas.pipelines import CheckResult, WeightFailure
    run = importlib.import_module('app.services.intake.run')
    result = CheckResult(checked_at=datetime.now(timezone.utc), matched=matched, last_month_matched=last,
        date_found=None, date_from=None, weight_failures=[WeightFailure(scheme='Fund', our_total='80.0',
        file_total=None, is_new=new) for new in failures], sheets=[], unmatched=[], can_auto_save=False, blockers=[])
    files = [manual.FileOutcome('file', kind, None, None, source, None) for kind, source in outcomes]
    assert run.auto_save_blockers(result, files) == want


@pytest.mark.parametrize('ended,age', [(True, 0), (False, 31)])
def test_worker_restart_does_not_leave_checking(db_session, ended, age):
    from app.models.admin import AdminUser, JobExecution, JobRegistry
    from app.models.pipelines import PipelineIntake
    from uuid import uuid4
    run = importlib.import_module('app.services.intake.run')
    admin = AdminUser(id=uuid4(), email='ops@example.test', name='Operator', role='ops')
    db_session.add_all([admin, JobRegistry(name='pipeline-intake', group='pipeline-intake', display_name='Pipeline intake', schedule='@manual', owner='ops',
        expected_minutes=10, late_after_minutes=15, recorded=True)])
    db_session.flush()
    execution = JobExecution(job='pipeline-intake', triggered_by='admin:test', status='ok' if ended else 'running',
        started_at=datetime.now(timezone.utc)-timedelta(minutes=age))
    db_session.add(execution)
    db_session.flush()
    row = PipelineIntake(kind='holdings', amc_name='ITI Mutual Fund', period=PERIOD,
        source='admin_drop', created_by=admin.id, status='checking', execution_id=execution.id)
    db_session.add(row)
    db_session.flush()
    assert run.run_state(db_session, row) == (False, 'check_stopped')
    assert row.status == 'open'
    assert run.run_state(db_session, row) == (False, 'check_stopped')


@pytest.fixture
def intake_ctx(db_session, monkeypatch):
    from uuid import uuid4
    from sqlalchemy.orm import sessionmaker
    from app.models.admin import AdminUser
    from app.models.pipelines import PipelineIntake
    from tests.services.intake.test_due import file
    run = importlib.import_module('app.services.intake.run')
    seed(db_session)
    admin = AdminUser(id=uuid4(), email='operator@example.test', name='Operator', role='ops', status='active')
    db_session.add(admin)
    db_session.flush()
    row = PipelineIntake(kind='holdings', amc_name='ITI Mutual Fund', period=PERIOD,
        source='admin_drop', created_by=admin.id, files=[file('portfolio')])
    row.files = [{**f, 'result': 'received'} for f in row.files]
    db_session.add(row)
    db_session.commit()
    monkeypatch.setattr(run, 'SessionLocal', sessionmaker(bind=db_session.get_bind()), raising=False)
    monkeypatch.setattr(run, 'read_file', lambda intake, sha: _dated_workbook('30 November 2026'), raising=False)
    return run, db_session, admin, row


def test_check_changes_nothing(intake_ctx, monkeypatch):
    from sqlalchemy import select
    from app.db.base import Base
    from app.services.admin import degraded
    run, db, _, row = intake_ctx
    def snapshot():
        return {t.name: list(db.execute(select(t))) for t in Base.metadata.sorted_tables
                if t.name not in {'pipeline_intakes', 'job_executions'}}
    before = snapshot()
    degraded_calls, archive_calls = [], []
    monkeypatch.setattr(degraded, 'record_degraded', lambda *a, **kw: degraded_calls.append(a))
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a, **kw: archive_calls.append(a))
    run.run_check(row.id)
    db.expire_all()
    assert snapshot() == before and degraded_calls == [] and archive_calls == []
    assert row.status == 'ready' and row.result['matched'] == 1


def test_check_and_save_give_the_same_numbers(intake_ctx, monkeypatch):
    from app.models.reference import DisclosureBatch
    run, db, _, row = intake_ctx
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a, **kw: True)
    run.run_check(row.id)
    db.refresh(row)
    matched = row.result['matched']
    run.run_save(row.id)
    db.refresh(row)
    assert row.status == 'saved' and row.result['matched'] == matched == 1
    assert db.query(DisclosureBatch).one().source_url == f'manual:i{row.id}/portfolio.xlsx'


def test_save_refused_when_a_file_came_after_the_check(intake_ctx):
    from app.services.intake.files import IntakeError
    run, db, admin, row = intake_ctx
    run.run_check(row.id)
    db.refresh(row)
    row.files = [*row.files, {**row.files[0], 'sha256': 'b' * 64, 'result': 'received'}]
    db.commit()
    with pytest.raises(IntakeError, match='check_out_of_date'):
        run.queue_action(db, admin, row.id, 'save')


def test_save_refused_when_fingerprints_differ_after_check(intake_ctx, monkeypatch):
    from app.services.intake.files import IntakeError
    run, db, admin, row = intake_ctx
    row.files = [*row.files, {**row.files[0], 'name': 'second.xlsx', 'sha256': 'b' * 64}]
    db.commit()
    monkeypatch.setattr(run.run_now, 'dispatch', lambda *a: None)
    run.queue_action(db, admin, row.id, 'check')
    run.run_check(row.id)
    db.refresh(row)
    row.files = row.files[:1]
    db.commit()
    with pytest.raises(IntakeError, match='check_out_of_date'):
        run.queue_action(db, admin, row.id, 'save')


def test_remove_deletes_own_batch_and_keeps_other_intake_and_automatic(intake_ctx, monkeypatch):
    from app.models.reference import DisclosureBatch, SchemeHolding
    from app.models.enums import DisclosureBatchStatus as Status
    run, db, admin, row = intake_ctx
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    run.run_check(row.id)
    run.run_save(row.id)
    for base, url in [('Synthetic Other Fund', 'manual:i12/other.xlsx'),
                      ('Synthetic Automatic Fund', 'https://example.test/auto.xlsx')]:
        fund = seed(db, base)
        db.add(DisclosureBatch(scheme_id=fund.id, amc_name=row.amc_name, as_of_date=PERIOD,
                              status=Status.WRITTEN, source_url=url))
    db.commit()
    result = run.remove(db, admin, row.id, 'Wrong file')
    assert result.holdings_batches == 1
    rows = db.query(DisclosureBatch).all()
    assert {b.source_url for b in rows if b.status == Status.WRITTEN} == {
        'manual:i12/other.xlsx', 'https://example.test/auto.xlsx'}
    assert sum(b.status == Status.AWAITING_MANUAL_UPLOAD for b in rows) == 1
    assert db.query(SchemeHolding).count() == 0


def test_auto_save_off_never_saves_by_itself(intake_ctx, monkeypatch):
    from app.config import settings
    run, db, _, row = intake_ctx
    monkeypatch.setattr(settings, 'intake_auto_save', False)
    run.run_check(row.id)
    db.refresh(row)
    assert row.status == 'ready'


def test_remove_takes_back_only_this_intake(intake_ctx, monkeypatch):
    from app.models.reference import DisclosureBatch
    run, db, admin, row = intake_ctx
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a, **kw: True)
    run.run_check(row.id)
    run.run_save(row.id)
    db.expire_all()
    batch = db.query(DisclosureBatch).one()
    batch.source_url = 'manual:i12/other.xlsx'
    db.commit()
    result = run.remove(db, admin, row.id, 'Wrong upload')
    assert result.holdings_batches == 0
    assert db.query(DisclosureBatch).one().source_url == 'manual:i12/other.xlsx'
    assert row.status == 'removed'


def test_internal_job_not_publicly_runnable():
    from app.services.admin import run_now
    from app.services.admin.job_catalog import CATALOG
    spec = next((s for s in CATALOG if s.name == 'pipeline-intake'), None)
    assert spec is not None
    assert spec.internal_only and spec.schedule == '@manual' and spec.expected_minutes == 10
    assert run_now.decode_params(spec, ['--action', 'check', '--intake-id', '12']) == {'action': 'check', 'intake_id': 12}
    with pytest.raises(run_now.RunDenied):
        run_now.catalogue_job('pipeline-intake')


def test_save_crash_leaves_everything_as_before(intake_ctx, monkeypatch):
    from app.models.reference import DisclosureBatch
    run, db, _, row = intake_ctx
    run.run_check(row.id)
    def crash(*args, **kwargs):
        raise RuntimeError('crash')
    monkeypatch.setattr(run, 'close_house', crash)
    with pytest.raises(RuntimeError, match='crash'):
        run.run_save(row.id)
    db.refresh(row)
    assert row.status == 'ready'
    assert db.query(DisclosureBatch).count() == 0


def test_check_retains_files_arriving_during_check(intake_ctx, monkeypatch):
    from app.models.pipelines import PipelineIntake
    run, db, _, row = intake_ctx
    original = run._import
    def uploading(session, intake, files):
        result = original(session, intake, files)
        session.rollback()
        with run.SessionLocal() as other:
            current = other.get(PipelineIntake, row.id)
            current.files = [*current.files, {**current.files[0], 'sha256': 'b' * 64, 'name': 'late.xlsx', 'result': 'received'}]
            other.commit()
        return result
    monkeypatch.setattr(run, '_import', uploading)
    run.run_check(row.id)
    db.refresh(row)
    assert row.files[-1]['result'] == 'received' and row.status == 'needs_look'


def test_worker_unavailable_restores_status(intake_ctx, monkeypatch):
    from app.services.intake.files import IntakeError
    run, db, admin, row = intake_ctx
    def unavailable(*a):
        raise run.run_now.DispatchError('unavailable')
    monkeypatch.setattr(run.run_now, 'dispatch', unavailable)
    with pytest.raises(IntakeError, match='worker_unavailable'):
        run.queue_action(db, admin, row.id, 'check')
    assert row.status == 'open'


def test_second_action_waits_and_says_so(intake_ctx, monkeypatch):
    run, db, admin, row = intake_ctx
    monkeypatch.setattr(run.run_now, 'dispatch', lambda *a: None)
    run.queue_action(db, admin, row.id, 'check')
    execution_id = row.execution_id
    run.queue_action(db, admin, row.id, 'check')
    assert row.execution_id == execution_id
    assert run.run_state(db, row) == (True, None)


def test_check_can_restart_after_worker_ended(intake_ctx, monkeypatch):
    from app.services.admin.job_recording import end_execution
    run, db, admin, row = intake_ctx
    monkeypatch.setattr(run.run_now, 'dispatch', lambda *a: None)
    run.queue_action(db, admin, row.id, 'check')
    previous = row.execution_id
    end_execution(db, previous, exit_code=1, output='Stopped')
    db.commit()
    run.queue_action(db, admin, row.id, 'check')
    assert row.execution_id != previous and row.status == 'checking'


def test_auto_save_on_with_no_blockers_saves_with_saved_by_null_and_an_audit_entry(intake_ctx, monkeypatch):
    from app.models.pipelines import PipelineIntake
    from app.models.admin import AdminAuditLog
    from app.config import settings
    run, db, admin, row = intake_ctx
    db.add(PipelineIntake(kind='holdings', amc_name=row.amc_name, period=date(2026, 10, 31),
        source='admin_drop', created_by=admin.id, status='saved', saved_at=datetime.now(timezone.utc), result={'matched': 1}))
    db.commit()
    monkeypatch.setattr(settings, 'intake_auto_save', True)
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a: True)
    run.run_check(row.id)
    db.refresh(row)
    assert row.status == 'saved' and row.saved_by is None
    assert db.query(AdminAuditLog).filter_by(action='pipelines.save').one().actor_id is None


def test_fund_with_bad_weights_keeps_last_month_and_others_save(db_session):
    from app.models.reference import DisclosureBatch
    seed(db_session)
    manual.import_manual_files_detailed(db_session, 'ITI Mutual Fund',
        [('old.xlsx', _dated_workbook('31 October 2026'))], as_of=date(2026, 10, 31),
        today=TODAY, source_tag='manual:i1/', quiet=True)
    db_session.commit()
    wb = openpyxl.load_workbook(io.BytesIO(_dated_workbook('30 November 2026')))
    wb.active.cell(4, 6, 50)
    buf = io.BytesIO()
    wb.save(buf)
    result = detailed(db_session, [('bad.xlsx', buf.getvalue()), ('good.xlsx', _dated_workbook('30 November 2026'))])
    assert result.weight_failures[0].our_total == '50.0'
    assert db_session.query(DisclosureBatch).count() == 2
    assert db_session.query(DisclosureBatch).filter_by(as_of_date=date(2026, 10, 31)).one().source_url == 'manual:i1/old.xlsx'


def test_weights_outside_nav_band_fail_even_when_declared_total_agrees(db_session):
    seed(db_session)
    wb = openpyxl.load_workbook(io.BytesIO(_dated_workbook('30 November 2026')))
    wb.active.cell(4, 6, 50)
    wb.active.cell(5, 6, 50)
    buf = io.BytesIO()
    wb.save(buf)
    result = detailed(db_session, [('bad.xlsx', buf.getvalue())])
    assert len(result.weight_failures) == 1


def test_worker_lock_timeout_exits_one(intake_ctx, monkeypatch):
    job = importlib.import_module('scripts.jobs.pipeline_intake')
    run, db, admin, row = intake_ctx
    monkeypatch.setattr(run.run_now, 'dispatch', lambda *a: None)
    run.queue_action(db, admin, row.id, 'check')
    monkeypatch.setattr(job, 'SessionLocal', run.SessionLocal)
    monkeypatch.setattr(job, '_try_lock', lambda db: False)
    assert job.execute(row.id, 'check', timeout_seconds=0) == 1
    db.refresh(row)
    assert run.run_state(db, row) == (False, 'check_stopped')


def test_worker_summary_keeps_check_fingerprints(intake_ctx, monkeypatch, capsys):
    import sys
    from app.services.admin.job_recording import end_execution
    job = importlib.import_module('scripts.jobs.pipeline_intake')
    run, db, admin, row = intake_ctx
    monkeypatch.setattr(run.run_now, 'dispatch', lambda *a: None)
    run.queue_action(db, admin, row.id, 'check')
    monkeypatch.setattr(job, 'SessionLocal', run.SessionLocal)
    monkeypatch.setattr(sys, 'argv', ['pipeline_intake.py', '--intake-id', str(row.id), '--action', 'check'])
    assert job.main() == 0
    output = capsys.readouterr().out
    execution = end_execution(db, row.execution_id, exit_code=0, output=output)
    assert execution.counts['checked_files'] == ['a' * 64]


def test_remove_factsheet_takes_back_managers_and_ratios_of_that_month_only(intake_ctx, monkeypatch):
    from app.models.reference import SchemeFundManager, SchemeReportedValuation, Scheme
    from app.services.analytics.portfolio_disclosure_manual import ManualImportResult
    from app.schemas.pipelines import SheetRow
    from decimal import Decimal
    run, db, admin, row = intake_ctx
    archives = []
    def archive(*args):
        archives.append(args)
        return True
    monkeypatch.setattr(manual.client, 'save_scheme_document', archive)
    row.kind, row.status = 'factsheet', 'ready'
    row.files = [{**f, 'result': 'ok'} for f in row.files]
    row.result = dict(matched=1)
    fund = db.query(Scheme).one()
    db.add(SchemeFundManager(scheme_id=fund.id, manager_name='Earlier manager', reference_period=date(2026, 11, 1), match_method='MANUAL'))
    db.commit()
    def importing(session, intake, files):
        session.add(SchemeFundManager(scheme_id=fund.id, manager_name='New manager', reference_period=date(2026, 12, 1), match_method='MANUAL'))
        session.add(SchemeReportedValuation(scheme_id=fund.id, reference_period=date(2026, 12, 1), metric='pe', value=Decimal('20'), basis='not_stated', method='factsheet', source_file='portfolio.xlsx', page=1))
        session.flush()
        return ManualImportResult(matched=1, sheets=[SheetRow(file='portfolio.xlsx', sheet='1', scheme=fund.name, rows=1, our_total=None)])
    monkeypatch.setattr(run, '_import', importing)
    run.run_save(row.id)
    db.refresh(row)
    assert len(archives) == 1 and archives[0][1:3] == ('factsheet', date(2026, 12, 1))
    result = run.remove(db, admin, row.id, 'Wrong file')
    assert (result.manager_rows, result.ratio_rows) == (1, 1)
    assert db.query(SchemeFundManager).one().manager_name == 'Earlier manager'
    assert db.query(SchemeReportedValuation).count() == 0


def test_factsheet_last_month_count_comes_from_managers_not_holdings(intake_ctx):
    from app.models.reference import Scheme, SchemeFundManager
    run, db, _, row = intake_ctx
    row.kind = 'factsheet'
    fund = db.query(Scheme).one()
    db.commit()
    assert run._previous(db, row) == (None, set())
    # October's factsheet is filed under its reference period, 1 November.
    db.add(SchemeFundManager(scheme_id=fund.id, manager_name='A manager', reference_period=date(2026, 11, 1),
                             match_method='MANUAL'))
    db.commit()
    assert run._previous(db, row) == (1, set())


@pytest.mark.parametrize('failures, status, matched', [(1, 'saved', 2), (3, 'needs_look', 3)])
def test_saved_count_leaves_out_funds_with_bad_weights(intake_ctx, monkeypatch, failures, status, matched):
    from app.schemas.pipelines import WeightFailure
    from app.services.analytics.portfolio_disclosure_manual import ManualImportResult
    run, db, _, row = intake_ctx
    monkeypatch.setattr(manual.client, 'save_raw_disclosure', lambda *a, **kw: True)
    row.status, row.result = 'needs_look', {'matched': 3}
    row.files = [{**f, 'result': 'ok'} for f in row.files]
    db.commit()
    monkeypatch.setattr(run, '_import', lambda *a: ManualImportResult(matched=3, weight_failures=[
        WeightFailure(scheme=f'Fund {i}', our_total='50.0', file_total=None, is_new=True) for i in range(failures)]))
    run.run_save(row.id)
    db.refresh(row)
    assert (row.status, row.result['matched']) == (status, matched)


def test_only_the_month_end_file_is_the_month(db_session):
    # Bandhan and Edelweiss also publish a file for the 15th; it once passed as the month's portfolio.
    seed(db_session)
    from app.models.reference import DisclosureBatch
    result = detailed(db_session, [('HSBC Small Cap Fund.xlsx', _dated_workbook('15 November 2026'))])
    assert result.outcomes[0].result == 'wrong_month'
    assert db_session.query(DisclosureBatch).count() == 0


def test_last_working_day_is_the_month_end(db_session):
    seed(db_session)
    result = manual.import_manual_files_detailed(db_session, 'ITI Mutual Fund', [('HSBC Small Cap Fund.xlsx', _dated_workbook('30 October 2026'))],
        as_of=date(2026, 10, 31), today=date(2026, 11, 20), source_tag='manual:i12/', quiet=True)
    assert result.outcomes[0].result == 'ok' and result.outcomes[0].date_found == date(2026, 10, 31)


@pytest.mark.parametrize('source,auto', [('https://example.test/auto.xlsx', False), ('manual:i1/portfolio.xlsx', True)])
def test_replacing_another_source_is_never_saved_by_itself(intake_ctx, monkeypatch, source, auto):
    from app.models.enums import DisclosureBatchStatus as Status
    from app.models.reference import DisclosureBatch, Scheme
    run, db, _, row = intake_ctx
    monkeypatch.setattr(run, 'auto_save_blockers', lambda *a: [])
    db.add(DisclosureBatch(scheme_id=db.query(Scheme).first().id, amc_name=row.amc_name, as_of_date=PERIOD,
                           status=Status.WRITTEN, source_url=source.replace('i1/', f'i{row.id}/')))
    db.commit()
    run.run_check(row.id)
    db.expire_all()
    assert row.result['can_auto_save'] is auto
    assert row.result['blockers'] == ([] if auto else ['replaces_other_source'])


def test_status_read_never_reopens_a_save_that_just_ended(intake_ctx, monkeypatch):
    run, db, _, row = intake_ctx
    row.status = 'checking'
    db.commit()
    real = run._lock
    def worker_was_faster(session, intake):
        from sqlalchemy import update
        from app.models.pipelines import PipelineIntake
        session.execute(update(PipelineIntake).where(PipelineIntake.id == row.id).values(status='saved'),
                        execution_options={'synchronize_session': False})
        return real(session, intake)
    monkeypatch.setattr(run, '_lock', worker_was_faster)
    assert run.run_state(db, row) == (False, None)
    assert row.status == 'saved'


def test_check_holds_the_house_lock_before_it_writes(intake_ctx, monkeypatch):
    run, _, _, row = intake_ctx
    seen, real = [], run._import
    monkeypatch.setattr(run, 'lock_house', lambda db, house: seen.append(house))
    monkeypatch.setattr(run, '_import', lambda *a: (seen.append('import'), real(*a))[1])
    run.run_check(row.id)
    assert seen == ['ITI Mutual Fund', 'import']


def test_a_file_that_unpacks_too_large_is_refused(monkeypatch):
    from app.services.analytics import portfolio_disclosure_parsing as parsing
    body = _dated_workbook('30 November 2026')
    parsing.check_unpacked_size(body)
    monkeypatch.setattr(parsing, 'MAX_UNPACKED_BYTES', 100)
    with pytest.raises(ValueError):
        parsing.check_unpacked_size(body)


def test_uploaded_files_wait_in_their_own_queue(monkeypatch):
    from types import SimpleNamespace
    from app import worker_server as worker
    used = []
    monkeypatch.setattr(worker.settings, 'admin_worker_token', 'synthetic')
    monkeypatch.setattr(worker, '_catalogue_command', lambda body: [])
    for name in ('_pool', '_intake_pool'):
        monkeypatch.setattr(worker, name, SimpleNamespace(submit=lambda *a, name=name: used.append(name)))
    monkeypatch.setattr(worker, '_job_submissions', set())
    for number, job in enumerate(('pipeline-intake', 'gold-rate-daily'), 1):
        worker.run_job(worker.WorkerJobRequest(job=job, execution_id=number), 'synthetic')
    assert used == ['_intake_pool', '_pool']


def test_remove_factsheet_brings_back_debt_numbers_worked_out_from_holdings(intake_ctx, monkeypatch):
    from decimal import Decimal
    from app.models.enums import DisclosureBatchStatus as Status
    from app.models.reference import DisclosureBatch, Scheme, SchemeReportedValuation as Ratio
    from app.schemas.pipelines import SheetRow
    from app.services.analytics import portfolio_disclosure_writer as writer
    from app.services.analytics.portfolio_disclosure_manual import ManualImportResult
    run, db, admin, row = intake_ctx
    monkeypatch.setattr(manual.client, 'save_scheme_document', lambda *a: True)
    monkeypatch.setattr(writer, 'computed_debt_numbers', lambda *a: {'average_maturity': Decimal('2.5')})
    row.kind, row.status, row.result = 'factsheet', 'ready', dict(matched=1)
    row.files = [{**f, 'result': 'ok'} for f in row.files]
    fund = db.query(Scheme).one()
    db.add(DisclosureBatch(scheme_id=fund.id, amc_name=row.amc_name, as_of_date=PERIOD, status=Status.WRITTEN,
                           source_url='https://example.test/auto.xlsx'))
    db.add(Ratio(scheme_id=fund.id, reference_period=PERIOD, metric='average_maturity', value=Decimal('2.5'),
                 basis='not_stated', method='computed', source_file='auto.xlsx', page=0))
    db.commit()
    def importing(session, intake, files):
        writer.upsert_debt_metric(session, fund.id, PERIOD, 'average_maturity', Decimal('9'), 'factsheet', 'portfolio.xlsx', 1)
        session.flush()
        return ManualImportResult(matched=1, sheets=[SheetRow(file='portfolio.xlsx', sheet='1', scheme=fund.name, rows=1, our_total=None)])
    monkeypatch.setattr(run, '_import', importing)
    run.run_save(row.id)
    assert db.query(Ratio).one().method == 'factsheet'
    assert run.remove(db, admin, row.id, 'Wrong file').ratio_rows == 1
    db.expire_all()
    restored = db.query(Ratio).one()
    assert (restored.method, restored.value) == ('computed', Decimal('2.5'))
