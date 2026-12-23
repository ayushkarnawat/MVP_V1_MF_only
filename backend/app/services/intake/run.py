"""Intake check decisions and persistent execution state."""
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select, func, delete
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import SessionLocal
from app.models.admin import AdminUser, JobExecution
from app.models.pipelines import PipelineIntake
from app.models.enums import DisclosureBatchStatus as Status
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeReportedValuation, SchemeFundManager
from app.schemas.pipelines import CheckResult
from app.services.admin.audit import audit, audit_system
from app.services.admin import run_now
from app.services.admin.job_catalog import CATALOG, sync_registry
from app.services.admin.job_recording import start_execution, end_execution
from app.services.admin.roles import has_permission
from app.services.admin.job_recording import _utc
from app.services.analytics.portfolio_disclosure_manual import FileOutcome, import_manual_files_detailed
from app.services.analytics.house_lock import lock_house
from app.services.analytics.house_alerts import close_house
from app.services.intake.files import IntakeError, read_file, _lock


def auto_save_blockers(result: CheckResult, outcomes: list[FileOutcome]) -> list[str]:
    codes = {file.result for file in outcomes}
    blockers = []
    for code in ('wrong_house', 'wrong_month'):
        if code in codes:
            blockers.append(code)
    if any(file.date_from == 'file_name' for file in outcomes):
        blockers.append('date_from_file_name')
    if codes & {'unreadable', 'no_table'}:
        blockers.append('unreadable')
    if result.last_month_matched is None or result.matched * 10 < result.last_month_matched * 9:
        blockers.append('few_matched')
    if any(failure.is_new for failure in result.weight_failures):
        blockers.append('weight_failure')
    return blockers


def run_state(db: Session, intake: PipelineIntake) -> tuple[bool, str | None]:
    execution = db.get(JobExecution, intake.execution_id) if intake.execution_id is not None else None
    if intake.status == 'checking':
        if (execution is None or execution.status != 'running' or execution.ended_at is not None
                or _utc(execution.started_at) < datetime.now(timezone.utc) - timedelta(minutes=30)):
            # The worker may have finished between the two reads above: look again, holding the row.
            seen = intake.execution_id
            intake = _lock(db, intake)
            if intake.status != 'checking' or intake.execution_id != seen:
                return False, None
            intake.status = 'open'
            if execution is not None:
                execution.counts = {**execution.counts, 'check_stopped': True}
            db.flush()
            return False, 'check_stopped'
        return not execution.counts.get('lock_acquired', False), None
    return False, 'check_stopped' if execution and execution.counts.get('check_stopped') else None


def _checked(db: Session, intake: PipelineIntake) -> bool:
    if intake.result is None or not intake.files or any(f['result'] == 'received' for f in intake.files):
        return False
    execution = db.get(JobExecution, intake.execution_id) if intake.execution_id else None
    checked_files = execution.counts.get('checked_files') if execution else None
    return checked_files is None or checked_files == sorted(f['sha256'] for f in intake.files)


def _permission(admin: AdminUser) -> None:
    if admin.status != 'active' or not has_permission(admin.role, 'pipelines.run'):
        raise IntakeError('permission_denied')


def queue_action(db: Session, admin: AdminUser, intake_id: int, action: Literal['check', 'save']) -> None:
    _permission(admin)
    if action not in {'check', 'save'}:
        raise IntakeError('invalid_action')
    intake = db.get(PipelineIntake, intake_id)
    if intake is None:
        raise IntakeError('intake_not_found')
    intake = _lock(db, intake)
    if intake.status in {'saved', 'removed', 'cancelled'}:
        raise IntakeError('intake_closed')
    run_state(db, intake)
    if intake.status == 'checking' and action == 'check':
        return
    if action == 'save' and (intake.status not in {'ready', 'needs_look'} or not _checked(db, intake)):
        raise IntakeError('check_out_of_date')
    previous = intake.status
    checked_files = sorted(f['sha256'] for f in intake.files) if action == 'save' else None
    sync_registry(db)
    params = {'action': action, 'intake_id': intake_id}
    intake.execution_id = start_execution(db, 'pipeline-intake', triggered_by=f'admin:{admin.id}', params=params)
    execution_id = intake.execution_id
    if checked_files is not None:
        db.get(JobExecution, execution_id).counts = {'checked_files': checked_files}
    intake.status = 'checking'
    if action == 'save':
        intake.saved_by = admin.id
    db.commit()
    try:
        spec = next(s for s in CATALOG if s.name == 'pipeline-intake')
        run_now.dispatch('pipeline-intake', execution_id, run_now.validate_params(spec, params), False)
    except run_now.DispatchError:
        db.refresh(intake)
        intake.status = previous
        end_execution(db, execution_id, exit_code=1, output='Worker unavailable')
        db.commit()
        raise IntakeError('worker_unavailable') from None


def _import(db: Session, intake: PipelineIntake, files: list[dict]):
    if intake.kind == 'factsheet':
        from scripts.jobs.import_manual_fund_managers import import_factsheets
        return import_factsheets(db, intake.amc_name, [(f['name'], read_file(intake, f['sha256'])) for f in files],
                                 period=intake.period, today=datetime.now(timezone.utc).date(), quiet=True)
    return import_manual_files_detailed(db, intake.amc_name,
        [(f['name'], read_file(intake, f['sha256'])) for f in files], as_of=intake.period,
        today=datetime.now(timezone.utc).date(), source_tag=f'manual:i{intake.id}/', quiet=True)


def _previous(db: Session, intake: PipelineIntake) -> tuple[int | None, set[str]]:
    previous = intake.period.replace(day=1) - timedelta(days=1)
    old = db.scalar(select(PipelineIntake).where(PipelineIntake.kind == intake.kind,
        PipelineIntake.amc_name == intake.amc_name, PipelineIntake.period == previous,
        PipelineIntake.status == 'saved').order_by(PipelineIntake.saved_at.desc(), PipelineIntake.id.desc()).limit(1))
    if old and old.result:
        return old.result['matched'], {f['scheme'] for f in old.result.get('weight_failures', [])}
    if intake.kind == 'factsheet':
        from app.services.analytics.amfi_factsheet_client import factsheet_reference_period
        count = db.scalar(select(func.count(func.distinct(func.coalesce(Scheme.base_name, Scheme.name)))).join(
            SchemeFundManager, SchemeFundManager.scheme_id == Scheme.id).where(
            Scheme.amc_name == intake.amc_name,
            SchemeFundManager.reference_period == factsheet_reference_period(previous)))
        return count or None, set()
    count = db.scalar(select(func.count(func.distinct(func.coalesce(Scheme.base_name, Scheme.name)))).join(
        DisclosureBatch, DisclosureBatch.scheme_id == Scheme.id).where(DisclosureBatch.amc_name == intake.amc_name,
        DisclosureBatch.as_of_date == previous, DisclosureBatch.status == Status.WRITTEN))
    return count or None, set()


def _replaces_others(db: Session, intake: PipelineIntake, names: set[str]) -> bool:
    """Holdings of the same month from another source: Remove cannot bring them back, so a person decides."""
    return intake.kind == 'holdings' and db.scalar(select(DisclosureBatch.id).join(
        Scheme, Scheme.id == DisclosureBatch.scheme_id).where(DisclosureBatch.as_of_date == intake.period,
        DisclosureBatch.status == Status.WRITTEN, Scheme.name.in_(names),
        ~func.coalesce(DisclosureBatch.source_url, '').startswith(f'manual:i{intake.id}/', autoescape=True)).limit(1)) is not None


def run_check(intake_id: int) -> None:
    with SessionLocal() as db:
        intake = db.get(PipelineIntake, intake_id)
        if intake is None or intake.status in {'saved', 'removed', 'cancelled'}:
            raise IntakeError('intake_closed')
        fingerprints = {f['sha256'] for f in intake.files}
        checked_files = list(intake.files)
        previous, failed = _previous(db, intake)
        lock_house(db, intake.amc_name)  # it writes the house's rows before it rolls back
        try:
            imported = _import(db, intake, intake.files)
        finally:
            db.rollback()
    outcomes = {f['sha256']: o for f, o in zip(checked_files, imported.outcomes, strict=True)}
    for failure in imported.weight_failures:
        failure.is_new = failure.scheme not in failed
    dates = [o for o in imported.outcomes if o.result == 'ok']
    result = CheckResult(checked_at=datetime.now(timezone.utc), matched=imported.matched,
        last_month_matched=previous, date_found=dates[0].date_found if dates else None,
        date_from=dates[0].date_from if dates else None, weight_failures=imported.weight_failures,
        sheets=imported.sheets, unmatched=imported.unmatched, can_auto_save=False, blockers=[])
    result.blockers = auto_save_blockers(result, imported.outcomes)
    result.can_auto_save = not result.blockers
    with SessionLocal() as db:
        intake = _lock(db, db.get(PipelineIntake, intake_id))
        if _replaces_others(db, intake, {sheet.scheme for sheet in imported.sheets if sheet.scheme}):
            result.can_auto_save = False
            result.blockers = [*result.blockers, 'replaces_other_source']  # never "All green"
        if intake.status in {'saved', 'removed', 'cancelled'}:
            return
        files = []
        for entry in intake.files:
            entry = dict(entry)
            if entry['sha256'] in fingerprints:
                outcome = outcomes[entry['sha256']]
                entry.update(result=outcome.result, reason=outcome.reason, date_from=outcome.date_from,
                             date_found=outcome.date_found.isoformat() if outcome.date_found else None,
                             other_house=outcome.other_house)
            files.append(entry)
        intake.files, intake.result = files, result.model_dump(mode='json')
        if intake.execution_id:
            execution = db.get(JobExecution, intake.execution_id)
            execution.counts = {**execution.counts, 'checked_files': sorted(fingerprints)}
        intake.status = ('ready' if imported.matched and not imported.weight_failures
                         and all(f['result'] == 'ok' for f in files) else 'needs_look')
        auto = settings.intake_auto_save and result.can_auto_save and _checked(db, intake)
        if auto:
            intake.saved_by = None
        db.commit()
    if auto:
        run_save(intake_id)


def run_save(intake_id: int) -> None:
    archive = []
    with SessionLocal() as db:
        intake = db.get(PipelineIntake, intake_id)
        if intake is None:
            raise IntakeError('intake_not_found')
        lock_house(db, intake.amc_name)
        intake = _lock(db, intake)
        if intake.status in {'saved', 'removed', 'cancelled'}:
            raise IntakeError('intake_closed')
        if not _checked(db, intake):
            raise IntakeError('check_out_of_date')
        good = [f for f in intake.files if f['result'] == 'ok']
        imported = _import(db, intake, good)
        # A fund whose weights do not add up is matched but not written, so it is not counted as saved.
        written = imported.matched - len(imported.weight_failures)
        if written <= 0:
            db.rollback()
            intake = db.get(PipelineIntake, intake_id)
            intake.status = 'needs_look'
            db.commit()
            return
        intake.status, intake.saved_at = 'saved', datetime.now(timezone.utc)
        intake.result = {**intake.result, 'matched': written}
        if intake.kind == 'factsheet':
            from app.services.analytics.amfi_factsheet_client import factsheet_reference_period, build_families
            names = {sheet.scheme for sheet in imported.sheets if sheet.scheme}
            families = build_families(db.query(Scheme).filter_by(amc_name=intake.amc_name).all())
            ids = [s.id for family in families for s in family.schemes
                   if any(member.name in names for member in family.schemes)]
            reference = factsheet_reference_period(intake.period)
            db.flush()
            manifest = {}
            for model, label in ((SchemeFundManager, 'managers'), (SchemeReportedValuation, 'ratios')):
                # Debt numbers are kept under the file's own month end.
                periods = [reference] if label == 'managers' else [reference, intake.period]
                query = select(model).where(model.scheme_id.in_(ids), model.reference_period.in_(periods))
                query = (query.where(model.match_method == 'MANUAL') if label == 'managers'
                         else query.where(model.source_file.in_([f['name'] for f in good]), model.method != 'file_footer'))
                manifest[label] = {str(row.id): _row_values(row) for row in db.scalars(query)}
            if intake.execution_id is None:
                sync_registry(db)
                intake.execution_id = start_execution(db, 'pipeline-intake', triggered_by='system',
                    params={'action': 'save', 'intake_id': intake.id})
                direct = db.get(JobExecution, intake.execution_id)
                direct.status, direct.exit_code, direct.ended_at = 'ok', 0, intake.saved_at
            execution = db.get(JobExecution, intake.execution_id)
            execution.counts = {**execution.counts, 'intake_writes': manifest}
        close_house(db, intake.kind, intake.amc_name)
        actor = db.get(AdminUser, intake.saved_by) if intake.saved_by else None
        if actor:
            audit(db, actor, 'pipelines.save', str(intake.id), after={'matched': written}, reason='Save checked files')
        else:
            audit_system(db, 'pipelines.save', str(intake.id), after={'matched': written}, reason='Saved by the rules')
        from app.services.analytics.amfi_factsheet_client import factsheet_reference_period
        archive_period = intake.period if intake.kind == 'holdings' else factsheet_reference_period(intake.period)
        archive = [(intake.kind, intake.amc_name, archive_period, f['name'], read_file(intake, f['sha256'])) for f in good]
        db.commit()
    from app.services.analytics import portfolio_disclosure_client as client
    from app.services.admin.degraded import record_degraded
    for kind, house, period, name, data in archive:
        saved = (client.save_raw_disclosure(house, period, name, data) if kind == 'holdings'
                 else client.save_scheme_document(house, 'factsheet', period, name, data))
        if not saved:
            record_degraded('AMC holdings' if kind == 'holdings' else 'AMC factsheets', 'storage_failed', house)


@dataclass(frozen=True)
class RemoveResult:
    holdings_batches: int = 0
    manager_rows: int = 0
    ratio_rows: int = 0


def _row_values(row) -> dict[str, str | None]:
    return {column.name: str(getattr(row, column.name)) if getattr(row, column.name) is not None else None
            for column in row.__table__.columns}


def _remove_factsheet(db: Session, intake: PipelineIntake) -> RemoveResult:
    execution = db.get(JobExecution, intake.execution_id) if intake.execution_id else None
    manifest = (execution.counts if execution else {}).get('intake_writes', {})
    later = list(db.scalars(select(PipelineIntake).where(PipelineIntake.kind == 'factsheet',
        PipelineIntake.amc_name == intake.amc_name, PipelineIntake.period == intake.period,
        PipelineIntake.saved_at > intake.saved_at)))
    counts = []
    for model, label in ((SchemeFundManager, 'managers'), (SchemeReportedValuation, 'ratios')):
        owned = dict(manifest.get(label, {}))
        for other in later:
            owner = db.get(JobExecution, other.execution_id) if other.execution_id else None
            for key in (owner.counts if owner else {}).get('intake_writes', {}).get(label, {}):
                owned.pop(key, None)
        count, month_end_schemes = 0, set()
        from uuid import UUID
        for key, snapshot in owned.items():
            row = db.get(model, UUID(key))
            if row is not None and _row_values(row) == snapshot:
                if label == 'ratios' and row.reference_period == intake.period:
                    month_end_schemes.add(row.scheme_id)
                db.delete(row)
                count += 1
        counts.append(count)
        # The factsheet's debt numbers took the place of those worked out from the month's holdings: work them out again.
        if month_end_schemes:
            from app.services.analytics.portfolio_disclosure_writer import _write_computed_metrics
            db.flush()
            for batch in db.scalars(select(DisclosureBatch).where(DisclosureBatch.scheme_id.in_(month_end_schemes),
                    DisclosureBatch.as_of_date == intake.period, DisclosureBatch.status == Status.WRITTEN)):
                _write_computed_metrics(db, batch.scheme_id, batch, intake.period, batch.source_url or '')
    return RemoveResult(manager_rows=counts[0], ratio_rows=counts[1])


def remove(db: Session, admin: AdminUser, intake_id: int, reason: str) -> RemoveResult:
    _permission(admin)
    if not reason.strip():
        raise IntakeError('reason_required')
    intake = db.get(PipelineIntake, intake_id)
    if intake is None:
        raise IntakeError('intake_not_found')
    lock_house(db, intake.amc_name)
    intake = _lock(db, intake)
    if intake.status != 'saved':
        raise IntakeError('intake_closed')
    if intake.kind == 'factsheet':
        result = _remove_factsheet(db, intake)
        intake.status, intake.removed_at, intake.removed_by = 'removed', datetime.now(timezone.utc), admin.id
        intake.removed_reason = reason
        audit(db, admin, 'pipelines.remove', str(intake_id), after={'manager_rows': result.manager_rows,
              'ratio_rows': result.ratio_rows}, reason=reason)
        db.commit()
        return result
    batches = list(db.scalars(select(DisclosureBatch).where(
        DisclosureBatch.source_url.startswith(f'manual:i{intake_id}/', autoescape=True))))
    schemes = [b.scheme_id for b in batches]
    for batch in batches:
        db.execute(delete(SchemeHolding).where(SchemeHolding.batch_id == batch.id))
        db.execute(delete(SchemeReportedValuation).where(SchemeReportedValuation.scheme_id == batch.scheme_id,
            SchemeReportedValuation.reference_period == batch.as_of_date,
            SchemeReportedValuation.method.in_(['file_footer', 'computed'])))
        db.delete(batch)
    db.flush()
    for scheme_id in schemes:
        if db.scalar(select(DisclosureBatch.id).where(DisclosureBatch.scheme_id == scheme_id,
                          DisclosureBatch.as_of_date == intake.period)) is None:
            db.add(DisclosureBatch(scheme_id=scheme_id, amc_name=intake.amc_name, as_of_date=intake.period,
                                   status=Status.AWAITING_MANUAL_UPLOAD))
    intake.status, intake.removed_at, intake.removed_by = 'removed', datetime.now(timezone.utc), admin.id
    intake.removed_reason = reason
    result = RemoveResult(holdings_batches=len(batches))
    audit(db, admin, 'pipelines.remove', str(intake_id), after={'holdings_batches': len(batches)}, reason=reason)
    db.commit()
    return result
