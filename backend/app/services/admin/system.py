from datetime import datetime, timedelta
from pathlib import Path

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import JobExecution
from app.services.admin.job_recording import _utc
from app.services.admin.watcher import drift_report


REQUIRED_SECRETS: tuple[str, ...] = (
    "auth_guard_secret", "admin_origin", "admin_hash_pepper", "admin_worker_token", "admin_ip_allowlist",
    "pan_encryption_key", "pan_lookup_pepper", "vault_master_key", "vault_hmac_pepper",
    "unsubscribe_secret", "export_pass_secret", "object_storage_secret_key", "ses_feedback_topic_arn",
)


class BackupStatus(BaseModel):
    at: datetime | None = None
    status: str | None = None
    bytes: int | None = None
    alert: bool = True


class ResourceStatus(BaseModel):
    pct: int | None = None
    alert: bool = True


class SecretStatus(BaseModel):
    set_count: int
    total: int
    missing: list[str]


class CronStatus(BaseModel):
    matches: bool
    missing: list[str]
    differs: list[str]
    extra: list[str] = []
    checked_at: datetime | None = None
    stale: bool = True


class SystemSnapshot(BaseModel):
    backup: BackupStatus
    disk: ResourceStatus
    memory: ResourceStatus
    version: str | None = None
    migration: str | None = None
    secrets: SecretStatus
    cron: CronStatus
    host_at: datetime | None = None


def _latest(db: Session, job: str, now: datetime) -> JobExecution | None:
    return db.scalar(select(JobExecution).where(JobExecution.job == job, JobExecution.dry_run.is_(False),
                     JobExecution.started_at <= now).order_by(JobExecution.started_at.desc(), JobExecution.id.desc()).limit(1))


def snapshot(db: Session, now: datetime) -> SystemSnapshot:
    backup, host = _latest(db, "backup", now), _latest(db, "host-stats", now)
    backup_at = backup.ended_at if backup else None
    backup_ok = backup is not None and backup.status in {"ok", "attention"} and backup_at is not None
    counts = host.counts if host and host.status in {"ok", "attention"} else {}
    def resource(key: str, threshold: int) -> ResourceStatus:
        pct = counts.get(key)
        pct = pct if type(pct) is int and 0 <= pct <= 100 else None
        return ResourceStatus(pct=pct, alert=pct is None or pct >= threshold)
    missing = [name.upper() for name in REQUIRED_SECRETS if not getattr(settings, name).strip()]
    report = drift_report(db, Path("/var/lib/unifolio/crontab.snapshot"), now=now)
    return SystemSnapshot(
        backup=BackupStatus(at=backup_at, status=backup.status if backup else None,
                            bytes=backup.counts.get("bytes") if backup else None,
                            alert=not backup_ok or _utc(now)-_utc(backup_at) > timedelta(hours=26)),
        disk=resource("disk_pct", 80), memory=resource("memory_pct", 80),
        version=counts.get("version"), migration=counts.get("migration"), host_at=host.ended_at if host else None,
        secrets=SecretStatus(set_count=len(REQUIRED_SECRETS)-len(missing), total=len(REQUIRED_SECRETS), missing=missing),
        cron=CronStatus(matches=report.ok if report else False,
                        missing=report.missing_in_crontab if report else [],
                        differs=[r[0] for r in report.schedule_differs] if report else [],
                        extra=report.extra_in_crontab if report else [],
                        checked_at=report.checked_at if report else None, stale=report.stale if report else True))
