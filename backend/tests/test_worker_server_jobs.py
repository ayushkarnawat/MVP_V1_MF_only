import subprocess
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import worker_server as worker
from app.config import settings
from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry
from app.services.admin.job_catalog import sync_registry
from app.services.admin.job_recording import end_execution, start_execution


@pytest.fixture
def database(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    factory = sessionmaker(bind=engine)
    monkeypatch.setattr(worker, "SessionLocal", factory)
    monkeypatch.setattr(settings, "admin_worker_token", "invented-worker-test-token")
    worker._job_submissions.clear()
    with factory() as db:
        sync_registry(db)
        db.commit()
    yield factory
    worker._job_submissions.clear()
    engine.dispose()


def payload(database, job="nav-daily", dry_run=False, params=None):
    params = params or {}
    with database() as db:
        execution_id = start_execution(db, job, triggered_by="admin:00000000-0000-0000-0000-000000000001", dry_run=dry_run, params=params)
        db.commit()
    suffix = ["--hours", str(params["hours"])] if "hours" in params else []
    return {"job": job, "execution_id": execution_id, "params": suffix, "dry_run": dry_run}


def test_catalogue_command_ignores_supplied_argv(database, monkeypatch):
    body = payload(database)
    body["argv"] = ["invented-unapproved-command"]
    commands = []
    def run(command, **kwargs):
        commands.append(command)
        return SimpleNamespace(returncode=0, stdout="done", stderr="")
    monkeypatch.setattr(worker.subprocess, "run", run)
    worker._run_catalogue_job(worker.WorkerJobRequest.model_validate(body))
    assert commands == [[worker.sys.executable, "scripts/jobs/refresh_nav_daily.py"]]
    with database() as db:
        assert db.get(JobExecution, body["execution_id"]).status == "ok"


@pytest.mark.parametrize("timed_out", [False, True])
def test_worker_records_failure_and_timeout(database, monkeypatch, timed_out):
    body = payload(database)
    def run(command, **kwargs):
        if timed_out:
            raise subprocess.TimeoutExpired(command, 1, output=b"token=invented", stderr=b"failed")
        return SimpleNamespace(returncode=7, stdout="token=invented", stderr="abcde1234f")
    monkeypatch.setattr(worker.subprocess, "run", run)
    worker._run_catalogue_job(worker.WorkerJobRequest.model_validate(body))
    with database() as db:
        row = db.get(JobExecution, body["execution_id"])
        assert row.status == "failed" and row.exit_code == (124 if timed_out else 7)
        assert "token=invented" not in row.log_excerpt and "abcde1234f" not in row.log_excerpt


def test_worker_rechecks_params_dry_run_and_completed_execution(database, monkeypatch):
    body = payload(database, job="news-refresh", dry_run=True, params={"hours": 7})
    commands = []
    def run(command, **kwargs):
        commands.append(command)
        return SimpleNamespace(returncode=0, stdout="done", stderr="")
    monkeypatch.setattr(worker.subprocess, "run", run)
    worker._run_catalogue_job(worker.WorkerJobRequest.model_validate(body))
    assert commands[0][-3:] == ["--dry-run", "--hours", "7"]
    worker._run_catalogue_job(worker.WorkerJobRequest.model_validate(body))
    assert len(commands) == 1


@pytest.mark.parametrize("token", [None, "wrong"])
def test_worker_rejects_missing_or_wrong_token(database, token):
    with TestClient(worker.app) as client:
        response = client.post("/jobs/run", json=payload(database), headers={"X-Worker-Token": token} if token else {})
    assert response.status_code == 401


def test_worker_endpoint_validates_params_and_prevents_duplicate_submission(database, monkeypatch):
    submitted = []
    class Pool:
        def submit(self, function, *args):
            submitted.append((function, args))
    monkeypatch.setattr(worker, "_pool", Pool())
    body = payload(database)
    with TestClient(worker.app) as client:
        headers = {"X-Worker-Token": "invented-worker-test-token"}
        bad = client.post("/jobs/run", json={**body, "params": ["--command", "invented"]}, headers=headers)
        assert bad.status_code == 422
        assert client.post("/jobs/run", json={**body, "argv": ["invented"]}, headers=headers).status_code == 202
        assert client.post("/jobs/run", json=body, headers=headers).status_code == 409
    assert len(submitted) == 1


@pytest.mark.parametrize("token", [None, "wrong", "invalid-µ"])
def test_worker_token_guard_directly(database, token):
    body = worker.WorkerJobRequest.model_validate(payload(database))
    with pytest.raises(HTTPException) as error:
        worker.run_job(body, x_worker_token=token)
    assert error.value.status_code == 401


def test_worker_dispatch_validation_and_duplicate_guard_directly(database, monkeypatch):
    submitted = []
    class Pool:
        def submit(self, function, *args):
            submitted.append((function, args))
    monkeypatch.setattr(worker, "_pool", Pool())
    body = payload(database)
    invalid = worker.WorkerJobRequest.model_validate({**body, "params": ["--command", "invented"]})
    with pytest.raises(HTTPException) as error:
        worker.run_job(invalid, x_worker_token="invented-worker-test-token")
    assert error.value.status_code == 422 and submitted == []
    valid = worker.WorkerJobRequest.model_validate({**body, "argv": ["invented"]})
    assert worker.run_job(valid, x_worker_token="invented-worker-test-token") == {"execution_id": body["execution_id"]}
    with pytest.raises(HTTPException) as error:
        worker.run_job(valid, x_worker_token="invented-worker-test-token")
    assert error.value.status_code == 409 and len(submitted) == 1
