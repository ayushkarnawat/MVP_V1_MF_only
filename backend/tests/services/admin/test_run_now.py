from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import MappingProxyType, SimpleNamespace

import httpx
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser, JobExecution, JobRegistry
from app.services.admin import run_now
from app.services.admin.audit import verify_chain
from app.services.admin.job_catalog import CATALOG, ParamSpec, sync_registry


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setattr(settings, "worker_container_url", "http://worker.example.test:8008")
    monkeypatch.setattr(settings, "admin_worker_token", "invented-worker-test-token")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminAuditLog.__table__, JobRegistry.__table__, JobExecution.__table__])
    with Session(engine) as db:
        sync_registry(db)
        yield db
    engine.dispose()


@pytest.fixture
def actor(db):
    actor = AdminUser(email="invented.ops@example.test", name="Invented Ops", role="ops", status="active")
    db.add(actor)
    db.commit()
    return actor


@pytest.fixture
def requests(monkeypatch):
    calls = []
    def post(url, **kwargs):
        calls.append((url, kwargs))
        return SimpleNamespace(raise_for_status=lambda: None)
    monkeypatch.setattr(run_now.httpx, "post", post)
    return calls


def test_params_are_whitelisted_and_typed():
    spec = next(row for row in CATALOG if row.name == "news-refresh")
    assert run_now.validate_params(spec, {"hours": 7}) == ["--hours", "7"]
    for params in ({"hours": True}, {"hours": "7"}, {"hours": 0}, {"hours": 169}, {"command": "invented"}):
        with pytest.raises(ValueError):
            run_now.validate_params(spec, params)
    spec = replace(spec, params=MappingProxyType({"held_only": ParamSpec("bool"), "mode": ParamSpec("choice", choices=("held", "all"))}))
    assert run_now.validate_params(spec, {"held_only": True, "mode": "held"}) == ["--held-only", "--mode", "held"]
    assert run_now.validate_params(spec, {"held_only": False}) == []
    with pytest.raises(ValueError):
        run_now.validate_params(spec, {"mode": "held; invented"})


def test_pipeline_intake_worker_requires_both_parameters():
    spec = run_now.catalogue_job('pipeline-intake', internal=True)
    assert run_now.command(spec, {'action': 'save', 'intake_id': 12}, False) == [
        'scripts/jobs/pipeline_intake.py', '--action', 'save', '--intake-id', '12']
    for params in ({}, {'action': 'check'}, {'intake_id': 12}):
        with pytest.raises(ValueError):
            run_now.validate_params(spec, params)


def test_run_now_is_recorded_audited_and_sent_to_worker(db, actor, requests):
    execution_id = run_now.queue(db, actor, "news-refresh", {"hours": 7}, dry_run=True, reason="Test run")
    row = db.get(JobExecution, execution_id)
    assert row.status == "running" and row.triggered_by == f"admin:{actor.id}" and row.dry_run
    assert row.params == {"hours": 7}
    assert requests[0][0] == "http://worker.example.test:8008/jobs/run"
    assert requests[0][1]["json"] == {"job": "news-refresh", "execution_id": execution_id, "params": ["--hours", "7"], "dry_run": True}
    assert requests[0][1]["headers"] == {"X-Worker-Token": "invented-worker-test-token"}
    audit = db.scalar(select(AdminAuditLog))
    assert audit.action == "jobs.run" and audit.after["params"] == {"hours": 7}
    assert verify_chain(db).ok


@pytest.mark.parametrize("job", ["unknown", "backup", "delete-expired-accounts-daily", "cas-file-expiry-daily", "auth-guard-cleanup"])
def test_unknown_and_forbidden_jobs_refused(db, actor, requests, job):
    with pytest.raises((ValueError, run_now.RunDenied)):
        run_now.queue(db, actor, job, {}, dry_run=False, reason="Test")
    assert requests == [] and db.scalars(select(JobExecution)).all() == []


def test_dry_run_without_catalogue_support_refused(db, actor, requests):
    with pytest.raises(ValueError):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=True, reason="Test")
    assert requests == []


def test_run_now_refused_while_running_and_old_reservation_can_expire(db, actor, requests):
    first = run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Test")
    with pytest.raises(run_now.RunConflict):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Test again")
    assert len(requests) == 1
    row = db.get(JobExecution, first)
    row.started_at = datetime.now(timezone.utc) - timedelta(hours=2)
    db.commit()
    assert run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="New reservation") != first


def test_run_now_needs_permission_reason_and_active_actor(db, actor, requests):
    with pytest.raises(ValueError):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="  ")
    actor.role = "support"
    db.commit()
    with pytest.raises(run_now.RunDenied):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Test")
    actor.role, actor.status = "ops", "deactivated"
    db.commit()
    with pytest.raises(run_now.RunDenied):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Test")
    assert requests == []


def test_dispatch_timeout_keeps_reservation_to_prevent_duplicate_run(db, actor, monkeypatch):
    def unavailable(*args, **kwargs):
        raise httpx.ReadTimeout("Invented worker timeout")
    monkeypatch.setattr(run_now.httpx, "post", unavailable)
    with pytest.raises(run_now.DispatchError):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Test")
    row = db.scalar(select(JobExecution))
    assert row.status == "running"
    with pytest.raises(run_now.RunConflict):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Retry")


def test_worker_configuration_and_audit_failure_never_dispatch(db, actor, requests, monkeypatch):
    monkeypatch.setattr(settings, "admin_worker_token", "")
    with pytest.raises(run_now.DispatchError):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Test")
    monkeypatch.setattr(settings, "admin_worker_token", "invented-worker-test-token")
    def failed(*args, **kwargs):
        raise RuntimeError("Invented audit failure")
    monkeypatch.setattr(run_now, "audit", failed)
    with pytest.raises(RuntimeError):
        run_now.queue(db, actor, "nav-daily", {}, dry_run=False, reason="Test")
    assert requests == [] and db.scalars(select(JobExecution)).all() == []
