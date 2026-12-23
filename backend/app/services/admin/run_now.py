import re
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import AdminUser, JobExecution
from app.services.admin.audit import audit
from app.services.admin.job_catalog import CATALOG, JobSpec, sync_registry
from app.services.admin.job_recording import start_execution
from app.services.admin.roles import has_permission


class RunConflict(Exception):
    pass


class RunDenied(Exception):
    pass


class DispatchError(Exception):
    pass


def catalogue_job(name: str, *, internal: bool = False) -> JobSpec:
    spec = next((row for row in CATALOG if row.name == name), None)
    if spec is None:
        raise ValueError("Unknown job")
    if not spec.run_now and not (internal and spec.internal_only):
        raise RunDenied("Job cannot be run from the panel")
    return spec


def validate_params(spec: JobSpec, params: Mapping[str, Any]) -> list[str]:
    if spec.internal_only and set(params) != set(spec.params):
        raise ValueError('Missing internal job parameter')
    if any(key not in spec.params for key in params):
        raise ValueError("Unknown job parameter")
    result = []
    for name in sorted(params):
        rule, value = spec.params[name], params[name]
        flag = "--" + name.replace("_", "-")
        if rule.kind == "int":
            if type(value) is not int or (rule.min is not None and value < rule.min) or (rule.max is not None and value > rule.max):
                raise ValueError("Invalid integer job parameter")
            result.extend((flag, str(value)))
        elif rule.kind == "bool":
            if type(value) is not bool:
                raise ValueError("Invalid boolean job parameter")
            if value:
                result.append(flag)
        elif rule.kind == "choice":
            if not isinstance(value, str) or value not in rule.choices:
                raise ValueError("Invalid job parameter choice")
            result.extend((flag, value))
        else:
            raise ValueError("Unsupported job parameter kind")
    return result


def decode_params(spec: JobSpec, argv: list[str]) -> dict[str, Any]:
    flags = {"--" + name.replace("_", "-"): name for name in spec.params}
    values: dict[str, Any] = {}
    index = 0
    while index < len(argv):
        name = flags.get(argv[index])
        if name is None or name in values:
            raise ValueError("Invalid worker job parameters")
        rule = spec.params[name]
        index += 1
        if rule.kind == "bool":
            values[name] = True
        else:
            if index >= len(argv):
                raise ValueError("Missing worker job parameter value")
            value = argv[index]
            index += 1
            if rule.kind == "int":
                if not re.fullmatch(r"-?\d+", value):
                    raise ValueError("Invalid worker integer parameter")
                values[name] = int(value)
            else:
                values[name] = value
    if validate_params(spec, values) != argv:
        raise ValueError("Noncanonical worker job parameters")
    return values


def command(spec: JobSpec, params: Mapping[str, Any], dry_run: bool) -> list[str]:
    if type(dry_run) is not bool or (dry_run and spec.dry_run_argv is None):
        raise ValueError("Dry run is unavailable for this job")
    base = spec.dry_run_argv if dry_run else spec.argv
    return [*base, *validate_params(spec, params)]


def _lock(db: Session) -> None:
    connection = db.connection()
    if connection.dialect.name == "postgresql":
        connection.execute(text("SELECT pg_advisory_xact_lock(7002)"))
    elif connection.dialect.name == "sqlite":
        if connection.connection.driver_connection.in_transaction:
            connection.exec_driver_sql("UPDATE admin_audit_log SET id=id WHERE 0")
        else:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
    else:
        raise RuntimeError("Unsupported job queue database dialect")


def queue(db: Session, actor: AdminUser, job: str, params: Mapping[str, Any], *, dry_run: bool, reason: str) -> int:
    try:
        if not reason.strip():
            raise ValueError("A reason is required")
        spec = catalogue_job(job)
        command(spec, params, dry_run)
        suffix = validate_params(spec, params)
        if not settings.worker_container_url or not settings.admin_worker_token:
            raise DispatchError("Worker is not configured")
        _lock(db)
        current = db.scalar(select(AdminUser).where(AdminUser.id == actor.id).with_for_update()
                            .execution_options(populate_existing=True))
        if current is None or current.status != "active" or not has_permission(current.role, "jobs.run"):
            raise RunDenied("Permission denied")
        now = datetime.now(timezone.utc)
        conflict = db.scalar(select(JobExecution.id).where(JobExecution.job == job, JobExecution.status == "running",
                              JobExecution.started_at >= now - timedelta(minutes=spec.expected_minutes * 3)).limit(1))
        if conflict is not None:
            raise RunConflict("Job is already running")
        sync_registry(db)
        execution_id = start_execution(db, job, triggered_by=f"admin:{current.id}", params=params, dry_run=dry_run, now=now)
        audit(db, current, "jobs.run", job, before={"running": False},
              after={"execution_id": execution_id, "params": dict(params), "dry_run": dry_run}, reason=reason)
        db.commit()
    except Exception:
        db.rollback()
        raise
    # Commit before dispatch: the worker must see the reservation. An ambiguous
    # HTTP failure retains it, preventing an immediate duplicate run.
    dispatch(job, execution_id, suffix, dry_run)
    return execution_id


def dispatch(job: str, execution_id: int, suffix: list[str], dry_run: bool) -> None:
    if not settings.worker_container_url or not settings.admin_worker_token:
        raise DispatchError('Worker is not configured')
    try:
        response = httpx.post(settings.worker_container_url.rstrip("/") + "/jobs/run",
                              json={"job": job, "execution_id": execution_id, "params": suffix, "dry_run": dry_run},
                              headers={"X-Worker-Token": settings.admin_worker_token}, timeout=5.0)
        response.raise_for_status()
    except httpx.HTTPError:
        raise DispatchError("Worker dispatch could not be confirmed") from None
