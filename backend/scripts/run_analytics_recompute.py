"""Entrypoint for the ECS Fargate RunTask that runs analytics recompute
out-of-process (Docs/superpowers/specs/2026-09-02-analytics-precompute-architecture-design.md).

Two modes:
  --household <uuid>  One event-triggered recompute (CAS import, retry) --
                       the exact argument EcsRunTaskDispatcher passes.
  --all                Daily EventBridge backstop: loops every user with a
                       household member in this one process run, so nav.py's
                       in-process NAV HTTP-fetch dedup and freshly warmed
                       nav_history rows benefit every household in the run,
                       not just the first.

Run from backend/: .venv/bin/python scripts/run_analytics_recompute.py --household <uuid>
                    .venv/bin/python scripts/run_analytics_recompute.py --all
"""
import argparse
import asyncio
import logging
import json
import os
import sys
import uuid
from pathlib import Path
from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.session import SessionLocal
from app.models.user import User
from app.models.admin import JobExecution
from app.services.admin.job_recording import end_execution, set_progress
from app.services.analytics.recompute import recompute_household_analytics, try_claim_recompute

logger = logging.getLogger(__name__)


async def _run_one(user_id: uuid.UUID) -> None:
    # No claim here: --household mode's only caller is an ECS task launched
    # by a dispatch site (analytics.py GET/retry, imports.py CAS-confirm)
    # that already claimed this slot before RunTask was invoked. Claiming
    # again here would race that already-successful claim on the same
    # fresh row and always lose, silently skipping every event-triggered
    # recompute -- the claim is one continuous operation split across two
    # processes, not two independent claimants.
    db = SessionLocal()
    execution_id = None
    try:
        # Admin family runs use the existing UUID-only dispatcher contract.
        # Capture their reservation before computing; ordinary imports have none.
        runs = db.scalars(select(JobExecution).where(JobExecution.job == "analytics-recompute-family",
                          JobExecution.status == "running").order_by(JobExecution.id.desc()))
        execution_id = next((r.id for r in runs if r.params.get("account_id") == str(user_id)), None)
        await recompute_household_analytics(db, user_id)
        if execution_id is not None:
            end_execution(db, execution_id, exit_code=0,
                          output='JOB_SUMMARY {"done":1,"failed":0,"skipped":0}')
            db.commit()
    except Exception:
        db.rollback()
        if execution_id is not None:
            end_execution(db, execution_id, exit_code=1,
                          output='JOB_SUMMARY {"done":0,"failed":1,"skipped":0}')
            db.commit()
        raise
    finally:
        db.close()


async def _run_all() -> None:
    db = SessionLocal()
    try:
        user_ids = [row[0] for row in db.query(User.id).all()]
    finally:
        db.close()

    counts = {"done": 0, "failed": 0, "skipped": 0}
    execution_id = os.environ.get("JOB_EXECUTION_ID")

    def progress():
        if execution_id:
            with_db = SessionLocal()
            try:
                set_progress(with_db, int(execution_id), **counts)
                with_db.commit()
            finally:
                with_db.close()

    for index, user_id in enumerate(user_ids, 1):
        # Unlike --household mode, nothing has claimed on this loop's
        # behalf -- claim per user here so the daily backstop can't race
        # an already-in-flight event-triggered recompute for the same
        # household.
        claim_db = SessionLocal()
        try:
            claimed = try_claim_recompute(claim_db, user_id)
        finally:
            claim_db.close()
        if not claimed:
            logger.info("run_analytics_recompute: skipping user %s, recompute already in flight", user_id)
            counts["skipped"] += 1
        else:
            try:
                await _run_one(user_id)
                counts["done"] += 1
            except Exception:
                counts["failed"] += 1
                logger.exception("run_analytics_recompute: recompute failed for user %s", user_id)
        if index % 25 == 0:
            progress()
    progress()
    print("JOB_SUMMARY " + json.dumps(counts))
    if counts["failed"]:
        print(f"ANALYTICS_RECOMPUTE_ALERT failed_households={counts['failed']}")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--household", type=uuid.UUID, help="Recompute one household (user id).")
    group.add_argument("--all", action="store_true", help="Recompute every household, one process run.")
    args = parser.parse_args()

    if args.all:
        asyncio.run(_run_all())
    else:
        asyncio.run(_run_one(args.household))


if __name__ == "__main__":
    main()
