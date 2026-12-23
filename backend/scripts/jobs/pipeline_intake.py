"""Internal worker entry point; queued intakes wait for one worker lock."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import text
from app.db.session import SessionLocal
from app.models.admin import JobExecution
from app.models.pipelines import PipelineIntake
from app.services.intake.run import run_check, run_save


def _try_lock(db) -> bool:
    return (bool(db.scalar(text('SELECT pg_try_advisory_lock(7103)')))
            if db.get_bind().dialect.name == 'postgresql' else True)


def execute(intake_id: int, action: str, *, timeout_seconds: int = 600) -> int:
    deadline = time.monotonic() + timeout_seconds
    with SessionLocal() as lock_db:
        acquired = False
        try:
            while not (acquired := _try_lock(lock_db)):
                if time.monotonic() >= deadline:
                    with SessionLocal() as db:
                        intake = db.get(PipelineIntake, intake_id)
                        intake.status = 'open'
                        execution = db.get(JobExecution, intake.execution_id)
                        execution.counts = {**execution.counts, 'check_stopped': True}
                        db.commit()
                    return 1
                time.sleep(1)
            with SessionLocal() as db:
                intake = db.get(PipelineIntake, intake_id)
                if intake.execution_id:
                    execution = db.get(JobExecution, intake.execution_id)
                    execution.counts = {**execution.counts, 'lock_acquired': True}
                    db.commit()
            (run_check if action == 'check' else run_save)(intake_id)
            return 0
        finally:
            if acquired and lock_db.get_bind().dialect.name == 'postgresql':
                lock_db.execute(text('SELECT pg_advisory_unlock(7103)'))
                lock_db.commit()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--intake-id', required=True, type=int)
    parser.add_argument('--action', required=True, choices=['check', 'save'])
    args = parser.parse_args()
    result = execute(args.intake_id, args.action)
    with SessionLocal() as db:
        intake = db.get(PipelineIntake, args.intake_id)
        execution = db.get(JobExecution, intake.execution_id) if intake and intake.execution_id else None
        if execution:
            print('JOB_SUMMARY ' + json.dumps(execution.counts))
    return result


if __name__ == '__main__':
    raise SystemExit(main())
