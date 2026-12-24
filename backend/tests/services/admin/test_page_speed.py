import asyncio
import importlib
import time
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

DAY = date(2026, 12, 23)
PATTERN = "GET /household-members/{member_id}/holdings"


@pytest.fixture
def speed(monkeypatch):
    service = importlib.import_module("app.services.admin.page_speed")
    model = importlib.import_module("app.models.page_speed").PageSpeed
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    model.__table__.create(engine)
    factory = sessionmaker(bind=engine)
    monkeypatch.setattr(service, "SessionLocal", factory)
    monkeypatch.setattr(service.settings, "page_speed_enabled", True)
    monkeypatch.setattr(service, "today_ist", lambda: DAY)
    monkeypatch.setattr(service.degraded, "record_degraded", lambda *args: None)
    yield service, model, factory
    engine.dispose()


async def request(service, counter, *, path="/household-members/00000000-0000-0000-0000-000000000123/holdings", method="GET", pattern="/household-members/{member_id}/holdings", upload=False, headers=None):
    messages = []
    async def app(scope, receive, send):
        if upload:
            await receive()
            await receive()
        if pattern:
            scope["route"] = SimpleNamespace(path=pattern)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})
    chunks = iter([True, False])
    async def receive():
        await asyncio.sleep(0.06)
        return {"type": "http.request", "body": b"file", "more_body": next(chunks)}
    async def send(message):
        messages.append(message)
    scope = {"type": "http", "method": method, "path": path, "query_string": b"q=Asha&amount=12345", "headers": [(b"content-length", b"8")] if upload else []}
    if headers is not None:
        scope["headers"] = headers
    await service.PageSpeedMiddleware(app, counter=counter)(scope, receive, send)
    return SimpleNamespace(status_code=messages[0]["status"])


def test_a_request_adds_one_to_its_pattern(speed):
    s, model, factory = speed
    counter = s.SpeedCounter()
    asyncio.run(request(s, counter))
    assert counter.save() == 1
    with factory() as db:
        row = db.scalar(select(model))
        assert row.part == PATTERN and row.count == 1


def test_no_id_name_amount_or_search_text_is_stored(speed):
    s, model, factory = speed
    counter = s.SpeedCounter()
    asyncio.run(request(s, counter))
    counter.save()
    with factory() as db:
        row = db.scalar(select(model))
        stored = repr([getattr(row, col.name) for col in model.__table__.columns])
        assert all(value not in stored for value in ("000000000123", "Asha", "12345", "q="))


def test_two_counters_add_up(speed):
    s, model, factory = speed
    for times in ((2500, 500), (400, 400, 500)):
        counter = s.SpeedCounter()
        for ms in times:
            counter.add(PATTERN, ms, DAY)
        assert counter.save() == 1
        assert counter.save() == 0
    with factory() as db:
        row = db.scalar(select(model))
        assert (row.count, row.slow_count, row.total_ms, row.max_ms) == (5, 1, 4300, 2500)


def test_limits(speed):
    s, _, _ = speed
    assert [s.slow_limit_ms(p) for p in ("GET /x", "POST /imports/parse", "job:analytics_rebuild", "job:pdf_full")] == [2000, 20000, 30000, 60000]


def test_exactly_at_the_limit_is_not_slow(speed):
    s, model, factory = speed
    counter = s.SpeedCounter()
    counter.add(PATTERN, 2000, DAY)
    counter.save()
    with factory() as db:
        assert db.scalar(select(model)).slow_count == 0


def test_failed_save_leaves_the_request_alone(speed, monkeypatch, caplog):
    s, _, _ = speed
    def broken():
        raise RuntimeError("private error must not be logged")
    counter = s.SpeedCounter()
    response = asyncio.run(request(s, counter))
    monkeypatch.setattr(s, "SessionLocal", broken)
    assert counter.save() == 0
    assert counter.save() == 0
    assert response.status_code == 200 and "PAGE_SPEED_SAVE_FAILED" in caplog.text
    assert "private error" not in caplog.text


def test_upload_time_starts_when_the_file_has_arrived(speed):
    s, model, factory = speed
    counter = s.SpeedCounter()
    asyncio.run(request(s, counter, upload=True))
    counter.save()
    with factory() as db:
        assert db.scalar(select(model)).max_ms < 100


def test_unknown_address_preflight_and_health_are_not_counted(speed):
    s, _, _ = speed
    counter = s.SpeedCounter()
    for kwargs in ({"pattern": None}, {"method": "OPTIONS"}, {"path": "/health", "pattern": "/health"}):
        asyncio.run(request(s, counter, **kwargs))
    assert counter.save() == 0


def test_disabled_counts_nothing(speed, monkeypatch):
    s, _, _ = speed
    monkeypatch.setattr(s.settings, "page_speed_enabled", False)
    counter = s.SpeedCounter()
    asyncio.run(request(s, counter))
    s.record_job("job:pdf_full", 100)
    assert counter.save() == 0


def test_day_is_the_india_date(speed, monkeypatch):
    s, _, _ = speed
    from app.services.dashboard import held_nav_refresh
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 22, 19, tzinfo=timezone.utc).astimezone(tz)
    monkeypatch.setattr(held_nav_refresh, "datetime", Clock)
    monkeypatch.setattr(s, "today_ist", held_nav_refresh.today_ist)
    counter = s.SpeedCounter()
    asyncio.run(request(s, counter))
    counter.save()
    with speed[2]() as db:
        assert db.scalar(select(speed[1])).day == DAY


def test_week_ranges(speed):
    s, _, _ = speed
    today = date(2026, 12, 27)
    assert s.week_range("this", today) == (date(2026, 12, 21), today)
    assert s.week_range("last", today) == (date(2026, 12, 14), date(2026, 12, 20))
    assert s.week_range("4", today) == (date(2026, 11, 30), today)


def test_read_week_matches_the_worked_example(speed):
    s, model, factory = speed
    with factory() as db:
        db.add_all([
            model(day=DAY, part="job:pdf_full", count=9, slow_count=6, total_ms=1008000, max_ms=211000),
            model(day=date(2026, 12, 16), part="job:pdf_full", count=2, slow_count=1, total_ms=216000, max_ms=120000),
            model(day=DAY, part="GET /z", count=2, slow_count=0, total_ms=201, max_ms=101),
            model(day=DAY, part="GET /a", count=2, slow_count=0, total_ms=201, max_ms=101),
        ])
        db.commit()
        out = s.read_week(db, "this", date(2026, 12, 27)).model_dump(by_alias=True, mode="json")
    assert out == {"week": "this", "from": "2026-12-21", "to": "2026-12-27", "slow_parts": 1, "total_parts": 3, "slow_requests": 6, "total_requests": 13,
                   "slowest": {"part": "Full report", "average_ms": 112000}, "rows": [
                       {"key": "job:pdf_full", "page": "PDF reports", "part": "Full report", "average_ms": 112000, "max_ms": 211000, "slow": 6, "count": 9, "previous_average_ms": 108000},
                       *[{"key": "GET /" + key, "page": "Other", "part": "GET /" + key, "average_ms": 101, "max_ms": 101, "slow": 0, "count": 2, "previous_average_ms": None} for key in ("a", "z")]]}


def test_empty_week(speed):
    s, _, factory = speed
    with factory() as db:
        out = s.read_week(db, "this", DAY)
        assert out.slowest is None and out.rows == [] and out.total_requests == 0


def test_rows_older_than_90_days_go(speed):
    from datetime import timedelta
    s, model, factory = speed
    with factory() as db:
        for age in (90, 91):
            db.add(model(day=DAY-timedelta(days=age), part=PATTERN, count=1, slow_count=0, total_ms=1, max_ms=1))
        db.commit()
    s.SpeedCounter().save()
    with factory() as db:
        assert [r.day for r in db.scalars(select(model))] == [DAY-timedelta(days=90)]


def test_added_time_per_request_is_under_1_ms(speed):
    s, _, _ = speed
    async def app(scope, receive, send):
        scope["route"] = SimpleNamespace(path="/x")
        await send({"type": "http.response.start", "status": 200})
    async def noop(*args):
        pass
    async def bench(app):
        start = time.perf_counter()
        for _ in range(2000):
            await app({"type": "http", "method": "GET", "path": "/x", "headers": []}, noop, noop)
        return time.perf_counter() - start
    baseline = asyncio.run(bench(app))
    measured = asyncio.run(bench(s.PageSpeedMiddleware(app, counter=s.SpeedCounter())))
    assert (measured - baseline) * 1000 / 2000 < 1


def test_every_name_points_to_a_real_route(speed):
    from app.main import app
    from app.services.admin.page_speed_names import PART_NAMES
    routes = {method.upper() + " " + path for path, methods in app.openapi()["paths"].items() for method in methods}
    assert set(PART_NAMES) - {p for p in PART_NAMES if p.startswith("job:")} <= routes


def test_migration_up_and_down(speed):
    from importlib.util import module_from_spec, spec_from_file_location
    from pathlib import Path
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import inspect
    spec = spec_from_file_location("page_speed_migration", Path("alembic/versions/0103_page_speed.py"))
    migration = module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            assert "page_speed" in inspect(connection).get_table_names()
            migration.downgrade()
            assert "page_speed" not in inspect(connection).get_table_names()
    engine.dispose()


@pytest.mark.parametrize("sections,status,expected", [(24, "ready", "job:pdf_full"), (2, "ready", "job:pdf_sections"), (24, "failed", None)])
def test_ready_exports_record_their_part(speed, monkeypatch, sections, status, expected):
    from uuid import UUID
    from app.services.export import render
    s, _, _ = speed
    calls = []
    async def pdf(*args, **kwargs):
        if status == "failed":
            raise render._PrintError()
        return b"invented PDF"
    monkeypatch.setattr(render, "_print_pdf", pdf)
    monkeypatch.setattr(render.jobs, "store_pdf", lambda *args: None)
    monkeypatch.setattr(render.jobs, "update_job", lambda *args, **kwargs: None)
    monkeypatch.setattr(render.jobs, "read_job", lambda *args: {"status": status})
    monkeypatch.setattr(s, "record_job", lambda part, ms: calls.append((part, ms)))
    asyncio.run(render.run_export("invented", UUID(int=1), render.ExportOptions(scope="family", section_ids=[f"section-{n}" for n in range(sections)]), [], {}))
    assert [part for part, _ in calls] == ([expected] if expected else [])
    assert all(isinstance(ms, int) and ms >= 0 for _, ms in calls)


def test_record_job_uses_its_own_session_and_never_raises(speed, monkeypatch):
    s, model, factory = speed
    s.record_job("job:pdf_document", 60001)
    with factory() as db:
        row = db.scalar(select(model))
        assert (row.part, row.count, row.slow_count) == ("job:pdf_document", 1, 1)
    monkeypatch.setattr(s, "SessionLocal", lambda: (_ for _ in ()).throw(RuntimeError()))
    s.record_job("job:pdf_document", 1)


def test_flush_detaches_on_the_loop_and_keeps_new_requests(speed, monkeypatch):
    s, model, factory = speed
    counter = s.SpeedCounter()
    counter.add(PATTERN, 10, DAY)
    monkeypatch.setattr(s, "counter", counter)
    async def thread(func):
        counter.add(PATTERN, 20, DAY)
        return func()
    monkeypatch.setattr(s.asyncio, "to_thread", thread)
    asyncio.run(s.flush_counter())
    counter.save()
    with factory() as db:
        row = db.scalar(select(model))
        assert (row.count, row.total_ms) == (2, 30)


def test_upload_without_length_excludes_receiving_time(speed):
    s, model, factory = speed
    counter = s.SpeedCounter()
    asyncio.run(request(s, counter, upload=True, headers=[]))
    counter.save()
    with factory() as db:
        assert db.scalar(select(model)).max_ms < 100


def test_lifespan_saves_every_60_seconds_and_on_shutdown(speed, monkeypatch):
    from app import main
    s, _, _ = speed
    for name in ("_assert_export_pass_secret_configured", "assert_admin_config", "_assert_export_api_origin_configured", "_initialize_admin_registry"):
        monkeypatch.setattr(main, name, lambda *args: None)
    monkeypatch.setattr(main.settings, "environment", "development")
    calls = []
    async def closed():
        pass
    monkeypatch.setattr(main, "stop_browser", closed)
    monkeypatch.setattr(main, "close_pool", closed)
    original_sleep = asyncio.sleep
    async def scenario():
        saved = asyncio.Event()
        async def sleep(seconds):
            calls.append(seconds)
            if len(calls) > 1:
                await asyncio.Event().wait()
        async def flush():
            calls.append("save")
            saved.set()
        monkeypatch.setattr(s.asyncio, "sleep", sleep)
        monkeypatch.setattr(s, "flush_counter", flush)
        async with main.lifespan(main.app):
            await saved.wait()
            await original_sleep(0)
        assert calls == [60, "save", 60, "save"]
    asyncio.run(scenario())


def test_shutdown_waits_for_the_detached_save(speed, monkeypatch):
    s, model, factory = speed
    counter = s.SpeedCounter()
    counter.add(PATTERN, 10, DAY)
    monkeypatch.setattr(s, "counter", counter)
    async def scenario():
        started, finish = asyncio.Event(), asyncio.Event()
        async def thread(func):
            started.set()
            await finish.wait()
            return func()
        monkeypatch.setattr(s.asyncio, "to_thread", thread)
        task = asyncio.create_task(s.flush_counter())
        await started.wait()
        task.cancel()
        await asyncio.sleep(0)
        try:
            assert not task.done()
        finally:
            finish.set()
            with pytest.raises(asyncio.CancelledError):
                await task
    asyncio.run(scenario())
    with factory() as db:
        assert db.scalar(select(model)).count == 1


def test_parts_are_saved_in_one_fixed_order(speed):
    """Several processes save at once. Rows locked in different orders would block each other in Postgres."""
    from sqlalchemy import event
    s, _, factory = speed
    counter = s.SpeedCounter()
    for part in ("GET /z", "GET /a", "GET /m"):
        counter.add(part, 1, DAY)
    seen = []
    with factory() as db:
        engine = db.get_bind()
    def note(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO page_speed"):
            seen.extend(value for value in parameters if str(value).startswith("GET "))
    event.listen(engine, "before_cursor_execute", note)
    assert counter.save() == 3
    assert seen == ["GET /a", "GET /m", "GET /z"]
