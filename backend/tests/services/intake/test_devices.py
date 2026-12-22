import asyncio
import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session

from app.api.admin.origin import AdminOriginMiddleware
from app.api.admin.startup import assert_admin_config
from app.config import Settings, settings
from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminSession, AdminUser
from app.models.pipelines import CollectorDevice, PipelineIntake
from app.services.admin.audit import verify_chain


EXTENSION = "chrome-extension://" + "a" * 32
ADMIN = "https://admin.example.test"
NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


@pytest.fixture
def context(monkeypatch):
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__,
                                          AdminAuditLog.__table__, CollectorDevice.__table__,
                                          PipelineIntake.__table__])
    with Session(engine, expire_on_commit=False) as db:
        admin = AdminUser(email="invented.owner@example.test", name="Invented Owner",
                          role="owner", status="active")
        db.add(admin)
        db.commit()
        yield db, admin
    engine.dispose()


def request(headers=(), path="/admin/api/collector/due"):
    return Request({"type": "http", "path": path, "headers": list(headers),
                    "client": ("192.0.2.7", 1234)})


def authenticate(db, key):
    from app.api.admin.collector_deps import require_collector
    return require_collector(request([(b"authorization", f"Collector {key}".encode())]), db)


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def test_connect_and_revoke_are_in_the_audit_log_without_the_key(context, caplog):
    from app.services.intake.devices import create_device, revoke
    db, admin = context
    before = datetime.now(timezone.utc)
    device, key = create_device(db, admin, "Invented laptop")
    assert len(key) == 43
    assert device.token_hash == hashlib.sha256(key.encode()).hexdigest()
    assert before <= utc(device.created_at) <= datetime.now(timezone.utc)
    assert utc(device.expires_at) - utc(device.created_at) == timedelta(days=90)
    assert key not in repr(device)
    revoke(db, admin, device.id)
    revoked_at = device.revoked_at
    revoke(db, admin, device.id)
    assert utc(device.revoked_at) == utc(revoked_at)
    rows = db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id)).all()
    assert [(row.action, row.target, row.after, row.reason) for row in rows] == [
        ("pipelines.collector_connected", str(device.id), {"name": "Invented laptop"}, "Collector connected"),
        ("pipelines.collector_revoked", str(device.id), {"name": "Invented laptop"}, "Collector revoked"),
    ]
    assert all(row.actor_id == admin.id for row in rows)
    assert key not in str([row.__dict__ for row in rows]) + caplog.text
    assert verify_chain(db).ok
    with pytest.raises(LookupError):
        revoke(db, admin, uuid4())


@pytest.mark.parametrize("change", ["revoked", "expired", "missing_admin", "deactivated", "role"])
def test_key_invalid_at_the_next_request(context, change):
    from app.services.intake.devices import create_device
    db, admin = context
    device, key = create_device(db, admin, "Invented laptop")
    assert authenticate(db, key) == (admin, device)
    with Session(db.bind) as other:
        if change in {"revoked", "expired", "missing_admin"}:
            row = other.get(CollectorDevice, device.id)
            if change == "revoked":
                row.revoked_at = datetime.now(timezone.utc)
            elif change == "expired":
                row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            else:
                row.admin_id = uuid4()
        else:
            row = other.get(AdminUser, admin.id)
            if change == "deactivated":
                row.status = "deactivated"
            else:
                row.role = "reviewer"
        other.commit()
    with pytest.raises(HTTPException) as error:
        authenticate(db, key)
    assert (error.value.status_code, error.value.detail) == (401, "collector_key_invalid")


@pytest.mark.parametrize("headers", [[], [(b"authorization", b"Bearer invented")],
    [(b"authorization", b"collector invented")], [(b"authorization", b"Collector ")],
    [(b"authorization", b"Collector  invented")], [(b"authorization", b"Collector invented ")],
    [(b"authorization", b"Collector invented, Collector other")],
    [(b"authorization", b"Collector invented"), (b"authorization", b"Collector invented")],
    [(b"authorization", b"Collector unknown")]])
def test_invalid_authorization_has_one_error(context, headers):
    from app.api.admin.collector_deps import require_collector
    with pytest.raises(HTTPException) as error:
        require_collector(request(headers), context[0])
    assert (error.value.status_code, error.value.detail) == (401, "collector_key_invalid")


@pytest.mark.parametrize("allowlist", ["198.51.100.0/24", "invalid", ",192.0.2.0/24"])
def test_ip_allow_list_applies_to_collector_keys(context, monkeypatch, allowlist):
    from app.services.intake.devices import create_device
    db, admin = context
    device, key = create_device(db, admin, "Invented laptop")
    monkeypatch.setattr(settings, "admin_ip_allowlist", allowlist)
    with pytest.raises(HTTPException) as error:
        authenticate(db, key)
    assert (error.value.status_code, error.value.detail) == (403, "ip_not_allowed")
    db.refresh(device)
    assert device.last_used_at is None
    with pytest.raises(HTTPException) as error:
        authenticate(db, "unknown")
    assert (error.value.status_code, error.value.detail) == (401, "collector_key_invalid")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "192.0.2.0/24")
    assert authenticate(db, key) == (admin, device)


def test_last_used_written_at_most_once_a_minute(context, monkeypatch):
    from app.api.admin import collector_deps
    from app.services.intake.devices import create_device
    db, admin = context
    device, key = create_device(db, admin, "Invented laptop")
    device.expires_at = NOW + timedelta(days=90)
    db.commit()
    class Clock(datetime):
        current = NOW

        @classmethod
        def now(cls, tz=None):
            return cls.current
    monkeypatch.setattr(collector_deps, "datetime", Clock)
    authenticate(db, key)
    assert utc(device.last_used_at) == NOW
    Clock.current = NOW + timedelta(seconds=59)
    authenticate(db, key)
    assert utc(device.last_used_at) == NOW
    Clock.current = NOW + timedelta(seconds=60)
    authenticate(db, key)
    assert utc(device.last_used_at) == NOW + timedelta(seconds=60)


def test_list_devices_counts_india_calendar_month_and_includes_revoked(context, monkeypatch):
    from app.services.intake import devices
    db, admin = context
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW
    monkeypatch.setattr(devices, "datetime", Clock)
    first, _ = devices.create_device(db, admin, "First")
    second, _ = devices.create_device(db, admin, "Second")
    first.created_at = NOW - timedelta(days=1)
    devices.revoke(db, admin, first.id)
    db.add(PipelineIntake(kind="holdings", amc_name="Invented Fund", period=date(2026, 11, 30),
        source="extension", created_by=admin.id, files=[
            {"device_id": str(first.id), "received_at": "2026-11-30T18:29:59Z"},
            {"device_id": str(first.id), "received_at": "2026-11-30T18:30:00Z"},
            {"device_id": str(first.id), "received_at": "2026-12-31T18:29:59Z"},
            {"device_id": str(first.id), "received_at": "2026-12-31T18:30:00Z"},
            {"device_id": str(second.id), "received_at": "2026-12-05T12:00:00+05:30"},
            {"device_id": None, "received_at": "2026-12-05T12:00:00Z"},
        ]))
    db.commit()
    listed = devices.list_devices(db)
    assert [(row.id, row.name, row.files_this_month) for row in listed] == [
        (second.id, "Second", 1), (first.id, "First", 2)]
    assert listed[1].connected_at == utc(first.created_at)
    assert listed[1].revoked_at is not None
    assert set(listed[0].model_dump()) == {"id", "name", "connected_at", "last_used_at",
                                          "files_this_month", "expires_at", "revoked_at"}


@pytest.mark.parametrize("operation", ["connect", "revoke"])
def test_device_and_audit_are_one_transaction(context, monkeypatch, operation):
    from app.services.intake import devices
    db, admin = context
    if operation == "revoke":
        device, _ = devices.create_device(db, admin, "Invented laptop")
    def fail_commit():
        raise RuntimeError("invented commit failure")
    monkeypatch.setattr(db, "commit", fail_commit)
    with pytest.raises(RuntimeError, match="invented commit failure"):
        if operation == "connect":
            devices.create_device(db, admin, "Invented laptop")
        else:
            devices.revoke(db, admin, device.id)
    with Session(db.bind) as other:
        assert len(other.scalars(select(AdminAuditLog)).all()) == (0 if operation == "connect" else 1)
        rows = other.scalars(select(CollectorDevice)).all()
        assert len(rows) == (0 if operation == "connect" else 1)
        if rows:
            assert rows[0].revoked_at is None


def test_admin_cookie_is_ignored_on_collector_addresses(context):
    from app.api.admin.collector_deps import require_collector
    with pytest.raises(HTTPException) as error:
        require_collector(request([(b"cookie", b"__Host-admin_session=invented")]), context[0])
    assert (error.value.status_code, error.value.detail) == (401, "collector_key_invalid")


def test_collector_key_opens_no_other_admin_address(context):
    from app.api.admin.deps import require_admin
    from app.services.intake.devices import create_device
    db, admin = context
    _, key = create_device(db, admin, "Invented laptop")
    for path in ("/admin/api/me", "/admin/api/jobs", "/admin/api/collector", "/admin/api/collectors"):
        with pytest.raises(HTTPException) as error:
            require_admin("pipelines.run")(request([(b"authorization", f"Collector {key}".encode())], path), db)
        assert error.value.status_code == 401


def call_origin(monkeypatch, *, method="POST", origins=(), path="/admin/api/collector/due",
                raw_path=None, extension=EXTENSION, admin_origin=ADMIN, hosts=("admin.example.test",)):
    monkeypatch.setattr(settings, "admin_origin", admin_origin)
    monkeypatch.setattr(settings, "collector_extension_origin", extension)
    async def run():
        messages = []
        async def endpoint(scope, receive, send):
            await send({"type": "http.response.start", "status": 204, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}
        async def send(message):
            messages.append(message)
        scope = {"type": "http", "method": method, "path": path,
                 "raw_path": raw_path if raw_path is not None else path.encode(),
                 "headers": [(b"host", host.encode()) for host in hosts] +
                            [(b"origin", origin.encode()) for origin in origins]}
        await AdminOriginMiddleware(endpoint)(scope, receive, send)
        assert (b"cache-control", b"no-store") in messages[0]["headers"]
        assert not any(key.startswith(b"access-control-") for key, _ in messages[0]["headers"])
        body = b"".join(message.get("body", b"") for message in messages[1:])
        return messages[0]["status"], json.loads(body) if body else None
    return asyncio.run(run())


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("origins", [(), (ADMIN,), ("null",), ("chrome-extension://" + "b" * 32,),
                                    (EXTENSION, EXTENSION), (EXTENSION + "/",)])
@pytest.mark.parametrize("admin_origin", [ADMIN, ""])
def test_only_the_extension_origin_may_post_to_collector(monkeypatch, method, origins, admin_origin):
    assert call_origin(monkeypatch, method=method, origins=origins, admin_origin=admin_origin) == (
        403, {"detail": "origin_denied"})
    assert call_origin(monkeypatch, method=method, origins=(EXTENSION,), admin_origin=admin_origin)[0] == 204


@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_collector_get_without_origin_needs_a_key(context, monkeypatch, method):
    from app.api.admin.collector_deps import require_collector
    assert call_origin(monkeypatch, method=method)[0] == 204
    with pytest.raises(HTTPException) as error:
        require_collector(request(), context[0])
    assert error.value.status_code == 401
    assert call_origin(monkeypatch, method=method, origins=(EXTENSION,))[0] == 204
    for origins in ((ADMIN,), ("null",), (EXTENSION, EXTENSION)):
        assert call_origin(monkeypatch, method=method, origins=origins) == (403, {"detail": "origin_denied"})


@pytest.mark.parametrize("method", ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
@pytest.mark.parametrize("admin_origin", [ADMIN, ""])
def test_empty_setting_closes_collector_addresses(monkeypatch, method, admin_origin):
    assert call_origin(monkeypatch, method=method, extension="", admin_origin=admin_origin) == (
        404, {"detail": "Not Found"})


@pytest.mark.parametrize("path,raw_path", [
    ("/admin/api/collector/../jobs", None), ("/admin/api/collector//due", None),
    ("/admin/api/collector/due", b"/admin/api/collector/%64ue"),
    ("/admin/api/collector/%2e%2e/jobs", None),
])
def test_ambiguous_collector_path_is_closed(monkeypatch, path, raw_path):
    assert call_origin(monkeypatch, path=path, raw_path=raw_path, origins=(EXTENSION,)) == (
        404, {"detail": "Not Found"})


@pytest.mark.parametrize("hosts", [(), ("wrong.example.test",), ("admin.example.test", "admin.example.test")])
def test_host_is_checked_before_collector_origin(monkeypatch, hosts):
    assert call_origin(monkeypatch, hosts=hosts, origins=(ADMIN,)) == (404, {"detail": "Not Found"})


@pytest.mark.parametrize("path", ["/admin/api/jobs", "/admin/api/collector", "/admin/api/collectors"])
def test_other_admin_addresses_keep_todays_rule(monkeypatch, path):
    assert call_origin(monkeypatch, path=path, origins=(EXTENSION,)) == (403, {"detail": "origin_denied"})
    assert call_origin(monkeypatch, path=path, origins=(ADMIN,))[0] == 204
    assert call_origin(monkeypatch, path=path, method="GET", origins=(EXTENSION,))[0] == 204
    assert call_origin(monkeypatch, path=path, admin_origin="", origins=("http://localhost:5173",))[0] == 204


@pytest.mark.parametrize("origin", ["https://admin.example.test", "chrome-extension://" + "q" * 32,
    EXTENSION + "/", EXTENSION + "\n", "chrome-extension://" + "a" * 31,
    "chrome-extension://" + "a" * 33, "chrome-extension://" + "A" * 32])
@pytest.mark.parametrize("environment", ["development", "staging"])
def test_startup_refuses_a_bad_extension_origin(origin, environment):
    config = Settings(_env_file=None, environment=environment, admin_origin=ADMIN,
                      admin_hash_pepper="invented-test-admin-pepper-123456789",
                      admin_worker_token="invented-test-worker-value-987654321",
                      collector_extension_origin=origin)
    with pytest.raises(RuntimeError, match="COLLECTOR_EXTENSION_ORIGIN"):
        assert_admin_config(config)


@pytest.mark.parametrize("origin", ["", EXTENSION])
def test_startup_accepts_empty_or_exact_extension_origin(origin):
    assert assert_admin_config(Settings(_env_file=None, collector_extension_origin=origin)) is None


def test_a_key_revoked_while_the_request_waits_is_refused(context, monkeypatch):
    from app.api.admin import collector_deps
    from app.services.intake.devices import create_device
    db, admin = context[0], context[1]
    _, key = create_device(db, admin, "Invented laptop")

    def revoke_now(request):
        db.execute(update(CollectorDevice).values(revoked_at=datetime.now(timezone.utc)))
        db.commit()

    monkeypatch.setattr(collector_deps, "check_admin_ip", revoke_now)
    request = Request({"type": "http", "headers": [(b"authorization", f"Collector {key}".encode())]})
    with pytest.raises(HTTPException) as refused:
        collector_deps.require_collector(request, db)
    assert (refused.value.status_code, refused.value.detail) == (401, "collector_key_invalid")
