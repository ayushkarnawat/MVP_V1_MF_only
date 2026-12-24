"""Anonymous route timings; only aggregate counts and milliseconds are persisted."""
import asyncio
import logging
import time
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import case, delete, func, select
from sqlalchemy.orm import Session
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import settings
from app.db.session import SessionLocal
from app.models.page_speed import PageSpeed
from app.services.admin import degraded
from app.services.admin.page_speed_names import names_for
from app.services.dashboard.held_nav_refresh import today_ist

logger = logging.getLogger(__name__)
Week = Literal["this", "last", "4"]


def slow_limit_ms(part: str) -> int:
    if part == "POST /imports/parse":
        return 20000
    if part == "job:analytics_rebuild":
        return 30000
    if part.startswith("job:pdf_"):
        return 60000
    return 2000


class SpeedCounter:
    def __init__(self) -> None:
        self._rows: dict[tuple[date, str], list[int]] = {}
        self._cleaned_day: date | None = None

    def add(self, part: str, ms: int, day: date) -> None:
        row = self._rows.setdefault((day, part), [0, 0, 0, 0])
        row[0] += 1
        row[1] += int(ms > slow_limit_ms(part))
        row[2] += ms
        row[3] = max(row[3], ms)

    def detach(self) -> "SpeedCounter":
        # Called on the event loop before the detached batch goes to a thread.
        batch = SpeedCounter()
        batch._rows, self._rows = self._rows, {}
        batch._cleaned_day = self._cleaned_day
        return batch

    def save(self) -> int:
        rows, self._rows = self._rows, {}
        try:
            today = today_ist()
            if not rows and self._cleaned_day == today:
                return 0
            with SessionLocal() as db:
                if db.get_bind().dialect.name == "postgresql":
                    from sqlalchemy.dialects.postgresql import insert
                else:
                    from sqlalchemy.dialects.sqlite import insert
                # One fixed order: several processes save at once and must lock the rows in the same order.
                for (day, part), (count, slow, total, maximum) in sorted(rows.items()):
                    stmt = insert(PageSpeed).values(day=day, part=part, count=count, slow_count=slow,
                                                    total_ms=total, max_ms=maximum)
                    db.execute(stmt.on_conflict_do_update(
                        index_elements=[PageSpeed.day, PageSpeed.part],
                        set_={"count": PageSpeed.count + stmt.excluded.count,
                              "slow_count": PageSpeed.slow_count + stmt.excluded.slow_count,
                              "total_ms": PageSpeed.total_ms + stmt.excluded.total_ms,
                              "max_ms": case((PageSpeed.max_ms > stmt.excluded.max_ms, PageSpeed.max_ms),
                                             else_=stmt.excluded.max_ms)},
                    ))
                if self._cleaned_day != today:
                    db.execute(delete(PageSpeed).where(PageSpeed.day < today - timedelta(days=90)))
                db.commit()
            self._cleaned_day = today
            return len(rows)
        except Exception:
            logger.warning("PAGE_SPEED_SAVE_FAILED")
            degraded.record_degraded("Page speed", "save_failed")
            return 0


counter = SpeedCounter()


async def flush_counter() -> None:
    batch = counter.detach()
    saving = asyncio.create_task(asyncio.to_thread(batch.save))
    try:
        await asyncio.shield(saving)
    except asyncio.CancelledError:
        await saving
        raise
    finally:
        counter._cleaned_day = batch._cleaned_day


async def save_periodically() -> None:
    while True:
        await asyncio.sleep(60)
        await flush_counter()


class PageSpeedMiddleware:
    def __init__(self, app: ASGIApp, counter: SpeedCounter = counter) -> None:
        self.app = app
        self.counter = counter

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (scope["type"] != "http" or not settings.page_speed_enabled
                or scope["method"] == "OPTIONS" or scope["path"] == "/health"):
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        has_body = headers.get(b"content-length", b"0") != b"0" or b"transfer-encoding" in headers
        started = None if has_body else time.perf_counter()
        recorded = False
        body_finished = False

        async def timed_receive() -> Message:
            nonlocal started, body_finished, has_body
            message = await receive()
            if message["type"] == "http.request" and not body_finished:
                has_body = has_body or bool(message.get("body")) or message.get("more_body", False)
                if message.get("more_body", False):
                    started = None
                else:
                    body_finished = True
                    if has_body:
                        started = time.perf_counter()
            return message

        async def timed_send(message: Message) -> None:
            nonlocal recorded
            if message["type"] == "http.response.start" and not recorded:
                recorded = True
                route = scope.get("route")
                if route is not None and started is not None:
                    self.counter.add(scope["method"] + " " + route.path,
                                     max(0, int((time.perf_counter() - started) * 1000)), today_ist())
            await send(message)

        await self.app(scope, timed_receive, timed_send)


def record_job(part: str, ms: int) -> None:
    if not settings.page_speed_enabled:
        return
    try:
        batch = SpeedCounter()
        batch.add(part, ms, today_ist())
        batch.save()
    except Exception:
        logger.warning("PAGE_SPEED_SAVE_FAILED")
        degraded.record_degraded("Page speed", "save_failed")


def week_range(week: Week, today: date) -> tuple[date, date]:
    monday = today - timedelta(days=today.weekday())
    if week == "last":
        return monday - timedelta(days=7), monday - timedelta(days=1)
    if week == "4":
        return monday - timedelta(days=21), monday + timedelta(days=6)
    if week != "this":
        raise ValueError("Invalid week")
    return monday, monday + timedelta(days=6)


class SpeedRow(BaseModel):
    key: str
    page: str
    part: str
    average_ms: int
    max_ms: int
    slow: int
    count: int
    previous_average_ms: int | None = None


class Slowest(BaseModel):
    part: str
    average_ms: int


class PageSpeedOut(BaseModel):
    week: Week
    from_: date = Field(alias="from")
    to: date
    slow_parts: int = 0
    total_parts: int = 0
    slow_requests: int = 0
    total_requests: int = 0
    slowest: Slowest | None = None
    rows: list[SpeedRow] = Field(default_factory=list)


def _average(total: int, count: int) -> int:
    return int((Decimal(total) / Decimal(count)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def read_week(db: Session, week: str, today: date) -> PageSpeedOut:
    start, end = week_range(week, today)
    def grouped(first: date, last: date):
        return db.execute(select(PageSpeed.part, func.sum(PageSpeed.count), func.sum(PageSpeed.slow_count),
                                 func.sum(PageSpeed.total_ms), func.max(PageSpeed.max_ms))
                          .where(PageSpeed.day.between(first, last)).group_by(PageSpeed.part)).all()
    # Previous seven days, including for the four-week view.
    previous = {part: _average(total, count) for part, count, _, total, _
                in grouped(start - timedelta(days=7), start - timedelta(days=1))}
    rows = []
    for part, count, slow, total, maximum in grouped(start, end):
        page, name = names_for(part)
        rows.append(SpeedRow(key=part, page=page, part=name, average_ms=_average(total, count),
                             max_ms=maximum, slow=slow, count=count, previous_average_ms=previous.get(part)))
    rows.sort(key=lambda row: (-row.average_ms, row.key))
    return PageSpeedOut(**{"week": week, "from": start, "to": end}, rows=rows,
                        slow_parts=sum(row.slow > 0 for row in rows), total_parts=len(rows),
                        slow_requests=sum(row.slow for row in rows), total_requests=sum(row.count for row in rows),
                        slowest=Slowest(part=rows[0].part, average_ms=rows[0].average_ms) if rows else None)
