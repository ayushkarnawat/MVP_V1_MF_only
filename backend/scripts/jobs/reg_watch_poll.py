import argparse
import asyncio
import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import httpx
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, engine
from app.models.admin import JobExecution
from app.services.admin.degraded import record_degraded
from app.services.reg_watch.mail import send_friday, send_waiting
from app.services.reg_watch.poll import PollResult, check_package, poll
from scripts.job_summary import emit_summary


def _first_run_today(db: Session, now: datetime) -> bool:
    local_day = now.astimezone(ZoneInfo('Asia/Kolkata')).date()
    start = datetime.combine(local_day, time.min, tzinfo=ZoneInfo('Asia/Kolkata')).astimezone(timezone.utc)
    return not db.scalar(select(JobExecution.id).where(
        JobExecution.job == 'reg-watch-poll', JobExecution.started_at >= start,
        JobExecution.ended_at.is_not(None), JobExecution.status != 'missed',
        JobExecution.dry_run.is_(False)).limit(1))


LOCK_KEY = 710401


@contextmanager
def only_run() -> Iterator[bool]:
    """"Check now" and the timetable can start together, and two runs would send the same mail twice.

    The lock has a connection of its own, outside any transaction, because the run commits page by page."""
    if engine.dialect.name != 'postgresql':
        yield True
        return
    with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as connection:
        got = bool(connection.scalar(text('SELECT pg_try_advisory_lock(:key)'), {'key': LOCK_KEY}))
        try:
            yield got
        finally:
            if got:
                connection.execute(text('SELECT pg_advisory_unlock(:key)'), {'key': LOCK_KEY})


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--weekly', action='store_true')
    args = parser.parse_args(argv)
    if args.weekly:
        return _run(weekly=True)
    with only_run() as alone:
        if alone:
            return _run(weekly=False)
    logging.getLogger(__name__).info('Another Rule radar run is reading the pages')
    return 0


def _run(*, weekly: bool) -> int:
    result = PollResult(0, 0, 0, 0)
    try:
        with SessionLocal() as db:
            now = datetime.now(timezone.utc)
            if weekly:
                result = result._replace(emailed=send_friday(db, now))
            else:
                # Preserve the page counters if sending fails after a successful poll.
                async def run() -> None:
                    nonlocal result
                    # Asked before the pages: a run that starts and ends beside this one would count as the first.
                    first = _first_run_today(db, now)
                    db.rollback()  # no open transaction while the pages download
                    async with httpx.AsyncClient() as client:
                        result = await poll(db, client, now)
                        if first:  # before sending: a mail failure must not cost the day's check
                            await check_package(db, client)
                        result = result._replace(emailed=send_waiting(db, now))
                asyncio.run(run())
        return 0 if weekly or result.pages_ok else 1
    except Exception:
        record_degraded('rule-radar', 'job_failed', 'weekly' if weekly else 'poll')
        logging.getLogger(__name__).error('Rule radar job failed')
        return 1
    finally:
        emit_summary(**result._asdict())


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
