"""Long-lived worker container for the LeapSwitch staging recompute dispatch
(D2, option 1, go received 2026-10-15:
Docs/orchestration/leapswitch-staging-plan.html). Reachable only on the VM's
internal Docker network -- deploy/leapswitch/docker-compose.yml never
publishes this container's port to the host. AWS staging and production
never run this module; WorkerContainerDispatcher (services/analytics/
dispatch.py) is the only caller, and only when
ANALYTICS_DISPATCH_MODE=worker_container.

Run with: uvicorn app.worker_server:app --host 0.0.0.0 --port 8008
"""
from __future__ import annotations

import hmac
import logging
import os
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from fastapi import FastAPI, Header, HTTPException
from sqlalchemy import select
from pydantic import BaseModel, Field

from app.config import settings
from app.db.session import SessionLocal
from app.models.admin import JobExecution
from app.services.admin import run_now
from app.services.admin.job_recording import end_execution

logger = logging.getLogger(__name__)

app = FastAPI()

# 3, matching the AWS "bump" load-test shape this plan otherwise sizes
# against (see leapswitch-staging-plan.html's D2 and "Which VM size"
# sections). Briefly raised to 5 on 16 Oct 2026, then reverted the same day
# in favour of a 3rd uvicorn worker instead -- dashboard concurrency (what
# QA actually exercises) outranks recompute-pool depth (a rare-overlap edge
# case that was never observed to need more than 3; a queued recompute is
# invisible to the user, just a longer "pending" state, not a failure). A
# 4th concurrent recompute queues behind these 3.
MAX_CONCURRENT_RECOMPUTES = 3
_pool = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_RECOMPUTES)
# Uploaded files are checked one at a time anyway (advisory lock 7103): waiting here, not in _pool,
# keeps the three recompute slots for members.
_intake_pool = ThreadPoolExecutor(max_workers=1)

# Matches EcsRunTaskDispatcher's own staleness ceiling (dispatch.py / the
# should_dispatch_recompute 15-minute self-heal) -- a hung recompute here
# should not wait indefinitely before the existing self-heal logic takes over.
RECOMPUTE_TIMEOUT_SECONDS = 15 * 60


def _run_recompute(user_id: str) -> None:
    # Capture this reservation before starting the child: a late exit must not
    # finish a replacement run created after an admin release.
    with SessionLocal() as db:
        execution_id = next((row.id for row in db.scalars(select(JobExecution).where(
            JobExecution.job == "analytics-recompute-family", JobExecution.status == "running")
            .order_by(JobExecution.id.desc())) if row.params.get("account_id") == user_id), None)
    try:
        result = subprocess.run(
            [sys.executable, "scripts/run_analytics_recompute.py", "--household", user_id],
            capture_output=True,
            text=True,
            timeout=RECOMPUTE_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        logger.error("worker_server: recompute timed out for user %s", user_id)
        if execution_id is not None:
            with SessionLocal() as db:
                end_execution(db, execution_id, exit_code=124, output="Recompute process timed out")
                db.commit()
        return
    if execution_id is not None:
        with SessionLocal() as db:
            end_execution(db, execution_id, exit_code=result.returncode,
                          output="Recompute process exited " + str(result.returncode))
            db.commit()
    if result.returncode != 0:
        logger.error(
            "worker_server: recompute failed for user %s (exit %s): %s",
            user_id,
            result.returncode,
            result.stderr[-4000:],
        )
    else:
        logger.info("worker_server: recompute completed for user %s", user_id)


@app.post("/recompute/{user_id}")
def recompute(user_id: uuid.UUID) -> dict[str, str]:
    """Queues the recompute and returns immediately. Accepting here is the
    worker's equivalent of ECS RunTask reporting a task placed -- actual
    execution may wait behind the 5-slot pool, which only happens under
    genuine time-overlap between recomputes, not sequential back-to-back
    ones (each prior job's slot frees up before a merely-sequential next one
    would need it)."""
    _pool.submit(_run_recompute, str(user_id))
    return {"status": "accepted"}


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


class WorkerJobRequest(BaseModel):
    job: str
    execution_id: int = Field(gt=0)
    params: list[str] = Field(default_factory=list)
    dry_run: bool = Field(default=False, strict=True)


_job_submission_lock = Lock()
_job_submissions: set[int] = set()


def _catalogue_command(body: WorkerJobRequest) -> list[str]:
    spec = run_now.catalogue_job(body.job, internal=True)
    values = run_now.decode_params(spec, body.params)
    argv = run_now.command(spec, values, body.dry_run)
    with SessionLocal() as db:
        row = db.get(JobExecution, body.execution_id)
        if row is None or row.job != body.job or row.dry_run != body.dry_run or not row.triggered_by.startswith("admin:"):
            raise ValueError("Execution does not match job request")
        if row.status != "running" or row.ended_at is not None:
            raise run_now.RunConflict("Execution has already ended")
        if run_now.validate_params(spec, row.params) != body.params:
            raise ValueError("Execution parameters do not match job request")
    return ["sh", *argv] if argv[0].endswith(".sh") else [sys.executable, *argv]


def _output(value: str | bytes | None) -> str:
    return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else value or ""


def _run_catalogue_job(body: WorkerJobRequest) -> None:
    try:
        try:
            argv = _catalogue_command(body)
        except (ValueError, run_now.RunDenied, run_now.RunConflict):
            return
        spec = run_now.catalogue_job(body.job, internal=True)
        try:
            result = subprocess.run(argv, capture_output=True, text=True, timeout=spec.expected_minutes * 3 * 60,
                                    env={**os.environ, "JOB_EXECUTION_ID": str(body.execution_id)})
            exit_code = result.returncode
            output = _output(result.stdout) + "\n" + _output(result.stderr)
        except subprocess.TimeoutExpired as error:
            exit_code = 124
            output = _output(error.stdout) + "\n" + _output(error.stderr) + "\nJob timed out."
        except Exception:
            exit_code, output = 127, "Worker job could not be executed."
        with SessionLocal() as db:
            end_execution(db, body.execution_id, exit_code=exit_code, output=output)
            db.commit()
    except Exception:
        logger.error("worker_server: job result could not be recorded")
    finally:
        with _job_submission_lock:
            _job_submissions.discard(body.execution_id)


@app.post("/jobs/run", status_code=202)
def run_job(body: WorkerJobRequest, x_worker_token: str | None = Header(default=None)) -> dict[str, int]:
    expected = settings.admin_worker_token
    if not expected or not x_worker_token or not hmac.compare_digest(x_worker_token.encode(), expected.encode()):
        raise HTTPException(401, "unauthorized")
    try:
        _catalogue_command(body)
    except run_now.RunDenied:
        raise HTTPException(403, "job_not_allowed") from None
    except run_now.RunConflict:
        raise HTTPException(409, "execution_already_ended") from None
    except ValueError:
        raise HTTPException(422, "invalid_job_request") from None
    with _job_submission_lock:
        if body.execution_id in _job_submissions:
            raise HTTPException(409, "execution_already_submitted")
        _job_submissions.add(body.execution_id)
    try:
        (_intake_pool if body.job == "pipeline-intake" else _pool).submit(_run_catalogue_job, body)
    except Exception:
        with _job_submission_lock:
            _job_submissions.discard(body.execution_id)
        raise HTTPException(503, "worker_unavailable") from None
    return {"execution_id": body.execution_id}
