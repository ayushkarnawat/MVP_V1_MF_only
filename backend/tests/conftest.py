import base64
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def pytest_collection_modifyitems(config, items):
    for item in items:
        if "functional_postgres" in str(item.fspath):
            item.add_marker("postgres")


def _enforce_sqlite_foreign_keys(engine):
    """SQLite ignores FK constraints unless each connection turns them on --
    without this, a test can pass with a delete order that would violate FK
    constraints on the real Postgres target."""

    @event.listens_for(engine, "connect")
    def _set_pragma(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")


@pytest.fixture(autouse=True)
def _gold_and_real_estate_flags_on(request, monkeypatch):
    """The gold and real_estate flags default OFF in production. Switch them on for every test so the
    asset suites stay green, except tests marked `real_asset_flags`, which exercise the real reader."""
    if request.node.get_closest_marker("real_asset_flags"):
        return
    from app.services.assets import flag_gate

    real = flag_gate.flag_enabled
    monkeypatch.setattr(flag_gate, "flag_enabled",
                        lambda db, key, **kw: True if key in flag_gate.ASSET_CLASS_FLAGS.values() else real(db, key, **kw))


@pytest.fixture(autouse=True)
def _default_stub_delivery_mode(monkeypatch):
    """Forces OTP_DELIVERY_MODE and EMAIL_DELIVERY_MODE back to "stub" before
    every test, regardless of what a developer's local backend/.env has set
    -- e.g. EMAIL_DELIVERY_MODE=ses, left on permanently so the live
    app sends real email. Without this, any test exercising the email or
    phone channel without its own explicit monkeypatch would silently pick
    up the real value and fire a real outbound call. A test that needs a
    non-stub value still monkeypatches it explicitly in its own body --
    that call runs after this fixture and simply overrides it for that one
    test; pytest's monkeypatch teardown still restores the true original
    value once the test ends."""
    from app.config import settings

    monkeypatch.setattr(settings, "otp_delivery_mode", "stub")
    monkeypatch.setattr(settings, "email_delivery_mode", "stub")
    monkeypatch.setattr(settings, "page_speed_enabled", False)


# Fixed, valid base64-encoded 32-byte test values for PAN_ENCRYPTION_KEY /
# PAN_LOOKUP_PEPPER -- generated once via os.urandom(32); not secrets, just
# stand-ins that satisfy crypto.py's _decode_key length check so tests never
# depend on a developer's or CI's shell environment happening to have real
# values set. Two distinct values so a bug that swapped the two constants
# would still be caught (using the same value for both would mask that).
_TEST_PAN_ENCRYPTION_KEY = "7UMJtaHR2bypSVyQCiYW6jUd1ZEjneoe23nh7kDG3Sc="
_TEST_PAN_LOOKUP_PEPPER = "FJrdkXb4DItLemwtT7lzt611BmNBmLY3ZVvEuk5POc4="


@pytest.fixture(autouse=True)
def _default_test_pan_keys(monkeypatch):
    """Forces PAN_ENCRYPTION_KEY/PAN_LOOKUP_PEPPER to fixed valid test values
    before every test, regardless of the shell environment -- both default to
    "" in app.config.Settings, and crypto.py's _decode_key raises RuntimeError
    on an empty/invalid value. Without this, a fresh clone or a CI run with no
    .env gets RuntimeError on every test that touches PAN encryption/matching
    (see Fix 2 of the 2026-09-18 whole-branch review). Same autouse pattern as
    _default_stub_delivery_mode above; a test needing different keys still
    monkeypatches over this in its own body."""
    from app.config import settings

    monkeypatch.setattr(settings, "pan_encryption_key", _TEST_PAN_ENCRYPTION_KEY)
    monkeypatch.setattr(settings, "pan_lookup_pepper", _TEST_PAN_LOOKUP_PEPPER)


@pytest.fixture(autouse=True)
def _default_test_vault_keys(monkeypatch):
    """Fixed, distinct test values keep shell secrets out of tests and expose
    accidental swaps between the master keys, pepper and unsubscribe secret."""
    from app.config import settings

    monkeypatch.setattr(settings, "vault_master_key_previous_version", 2)

    for name, value in (
        ("vault_master_key", b"v" * 32),
        ("vault_master_key_previous", b"p" * 32),
        ("vault_hmac_pepper", b"h" * 32),
        ("unsubscribe_secret", b"u" * 32),
    ):
        monkeypatch.setattr(settings, name, base64.b64encode(value).decode("ascii"))


@pytest.fixture(autouse=True)
def _isolated_navall_cache(monkeypatch, tmp_path_factory):
    """Keep every test away from the shared AMFI NAVAll cache. Without this, a test that reached the
    category-universe client fetched the live file into backend/.cache/amfi_navall (the hand-kept copy the
    run4c real-data checks read) and memoised the rows on the module-level client, so later tests saw
    whatever AMFI served that day: an order-dependent leak. Tests that pass their own cache_dir are unaffected."""
    from app.services.analytics import scheme_universe

    cache = tmp_path_factory.mktemp("navall_cache")
    monkeypatch.setattr(scheme_universe, "DEFAULT_CACHE_DIR", cache)
    monkeypatch.setattr(scheme_universe.scheme_universe_client, "cache_dir", cache)
    monkeypatch.setattr(scheme_universe.scheme_universe_client, "_rows", None)


@pytest.fixture(autouse=True)
def _enable_legacy_unflowed_phone_signup(monkeypatch):
    """~16 test files mint a session with a bare, flow-less phone verify
    (the legacy branch of /auth/otp/verify). That branch is off by default
    (settings.legacy_unflowed_phone_signup=False) in every deployed
    environment; turn it on for tests. A test checking the refusal sets it
    back to False in its own body."""
    from app.config import settings

    monkeypatch.setattr(settings, "legacy_unflowed_phone_signup", True)


@pytest.fixture()
def db_session():
    """An isolated in-memory DB session for unit tests."""
    from app.db.base import Base

    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    _enforce_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    seed_security_kind(engine)
    TestSessionLocal = sessionmaker(autoflush=False, bind=engine)
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    """A TestClient backed by an isolated in-memory DB — StaticPool so every
    request in a test shares the same connection/data, autoflush=False to
    match production's real session config (see Global Constraints)."""
    from app.db.base import Base
    from app.db.session import get_db
    from app.main import app
    from fastapi.testclient import TestClient

    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    _enforce_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    seed_security_kind(engine)
    TestSessionLocal = sessionmaker(autoflush=False, bind=engine)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)



def seed_security_kind(engine):
    """create_all has no migration seed data; mirror the required-mail FK row."""
    from dataclasses import asdict
    from app.models.notifications import NotificationKind
    from app.services.notifications.kinds import KIND_SEED
    with engine.begin() as connection:
        connection.execute(NotificationKind.__table__.insert(), asdict(next(k for k in KIND_SEED if k.key == "security_account")))


@pytest.fixture(autouse=True)
def _never_write_degraded_rows_to_the_default_database(monkeypatch):
    """Guards record failures by themselves; tests must not write them to the default database. Tests of the
    recorder itself replace SessionLocal with their own."""
    from app.services.admin import degraded

    def refuse(*args, **kwargs):
        raise RuntimeError("tests must not write degraded rows to the default database")

    monkeypatch.setattr(degraded, "SessionLocal", refuse)
