import importlib.util
import os
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi import Depends, FastAPI, HTTPException
from fastapi.routing import APIRoute
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models.app_settings import FeatureFlag
from app.models.notifications import NotificationKind
from app.services import settings

ROOT = Path(__file__).resolve().parents[1]
KINDS = {"sgb_maturity", "asset_value_stale", "rent_renewal", "loan_balance_stale"}
JOBS = {
    "gold-rate-daily": ("scripts/jobs/refresh_metal_rates_daily.py", "0 7 * * *"),
    "sgb-notices-weekly": ("scripts/jobs/load_sgb_notices.py", "0 7 * * 1"),
    "price-index-quarterly": ("scripts/jobs/load_price_index.py", "0 7 1 1,4,7,10 *"),
    "pin-directory-monthly": ("scripts/jobs/refresh_pin_directory_monthly.py", "0 7 1 * *"),
    "asset-reminders-daily": ("scripts/jobs/asset_reminders_daily.py", "0 8 * * *"),
}


def migration(name):
    spec = importlib.util.spec_from_file_location(name, next((ROOT / "alembic/versions").glob(f"[0-9]*_gre_{name}.py")))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def plumbing_db():
    engine = create_engine("sqlite://")
    FeatureFlag.__table__.create(engine)
    NotificationKind.__table__.create(engine)
    with engine.begin() as connection:
        module = migration("plumbing")
        with Operations.context(MigrationContext.configure(connection)):
            module.upgrade()
    with Session(engine) as db:
        yield db
    engine.dispose()


def test_settings_defaults():
    expected = {
        "gold.making_pct.jewellery": 12, "gold.making_pct.coin": 3, "gold.making_pct.bar": 1,
        "gold.purity_factor.22k": Decimal("0.916"), "gold.purity_factor.18k": Decimal("0.750"),
        "gold.purity_factor.14k": Decimal("0.585"), "gold.anchor_warn_days": 45,
        "gold.anchor_low_confidence_days": 60, "gold.anchor_stop_days": 120,
        "gold.min_clean_etfs": 3, "gold.unit_break_factor": 3, "gold.median_outlier_pct": 3,
        "gold.spread_alert_pct": Decimal("0.30"), "gold.stale_business_days": 3,
        "metal.rate_chain": ["etf_nav_derived", "admin_manual"], "re.value_nudge_months": 12,
        "re.reminder_repeat_months": 6, "re.nhb_link_ratio_by2018_to_by2024": None,
        "reminders.family_weekly_cap": 1, "reminders.sgb_maturity_days": 60,
        "reminders.loan_balance_months": 6,
    }
    for key, value in expected.items():
        actual, unit = settings.KNOWN_SETTING_KEYS[key]
        assert actual == value
        assert type(actual) is type(value)
        assert unit


def test_flags_exist_and_default_off(plumbing_db):
    assert {"gold", "real_estate"} <= set(settings.KNOWN_FLAG_KEYS)
    flags = plumbing_db.scalars(select(FeatureFlag)).all()
    assert {(row.key, row.environment) for row in flags} == {
        (key, env) for key in ("gold", "real_estate") for env in ("local", "staging", "production")
    }
    assert all(row.on is False and row.allow_list == [] and row.approved_by for row in flags)
    assert all(not settings.flag_enabled(plumbing_db, key) for key in ("gold", "real_estate"))


def test_flags_admin_labels(plumbing_db):
    from app.services.admin.settings_catalog import flags

    rows = {row.key: row for row in flags(plumbing_db, SimpleNamespace(role="owner"))}
    assert rows["gold"].label == "Gold"
    assert rows["real_estate"].label == "Real estate"


def test_kinds_seeded_and_have_copy_keys(plumbing_db):
    from app.services.notifications.kinds import KIND_SEED
    from app.services.notifications.templates import DEFAULT_TEMPLATES, render_inapp

    seeded = {row.key: row for row in plumbing_db.scalars(select(NotificationKind))}
    assert set(seeded) == KINDS
    for kind in (kind for kind in KIND_SEED if kind.key in KINDS):
        assert {key: getattr(seeded[kind.key], key) for key in asdict(kind)} == asdict(kind)
        assert kind.template_key in DEFAULT_TEMPLATES
        assert kind.email_mode == "weekly_capped"
        assert kind.can_turn_off
        title, body = render_inapp(kind.key, {"locker_items": ["PRIVATE ITEM"], "weight": "999"})
        assert title and body and "PRIVATE ITEM" not in body and "999" not in body
    assert seeded["sgb_maturity"].default_on["email"] is False


def test_consent_purpose_added_up_and_down():
    from app.models.enums import ConsentPurpose

    assert ConsentPurpose.ASSET_TRACKING.value == "asset_tracking"
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            module = migration("consent_purpose")
            module.upgrade()
            module.downgrade()
    engine.dispose()


@pytest.mark.postgres
def test_consent_purpose_added_up_and_down_postgres():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is required")
    engine = create_engine(url)
    assert engine.dialect.name == "postgresql"
    schema = "gre_" + uuid4().hex
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
                connection.execute(text("CREATE TYPE consentpurpose AS ENUM ('service_agreement')"))
                with Operations.context(MigrationContext.configure(connection)):
                    module = migration("consent_purpose")
                    module.upgrade()
                    module.upgrade()
                    module.downgrade()
                labels = connection.scalars(text(
                    "SELECT e.enumlabel FROM pg_enum e JOIN pg_type t ON t.oid=e.enumtypid "
                    "JOIN pg_namespace n ON n.oid=t.typnamespace "
                    "WHERE t.typname='consentpurpose' AND n.nspname=:schema"
                ), {"schema": schema}).all()
                assert set(labels) == {"service_agreement", "asset_tracking"}
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


def test_plumbing_downgrade_preserves_other_seeds(plumbing_db):
    plumbing_db.add(FeatureFlag(key="existing", environment="local", on=False, allow_list=[]))
    plumbing_db.flush()
    with Operations.context(MigrationContext.configure(plumbing_db.connection())):
        migration("plumbing").downgrade()
    plumbing_db.expire_all()
    assert [row.key for row in plumbing_db.scalars(select(FeatureFlag))] == ["existing"]
    assert not plumbing_db.scalars(select(NotificationKind)).all()


def test_catalog_lists_every_gre_job():
    from app.services.admin.job_catalog import CATALOG

    catalog = {job.name: job for job in CATALOG}
    for name, (script, schedule) in JOBS.items():
        # The gold rate asks early at 07:00; its 10:30 retry runs without the flag (R2-6).
        assert catalog[name].argv == ((script, "--early") if name == "gold-rate-daily" else (script,))
        assert catalog[name].schedule == schedule
        # Future lanes supply the executable and cron together.
        if not (ROOT / script).is_file():
            assert catalog[name].recorded is False
            assert catalog[name].run_now is False


def test_source_watch_covers_gre_hosts():
    from app.services.source_watch.registry import REGISTRY

    entries = {entry.name: entry for entry in REGISTRY}
    for name, host in {
        "rbi_sgb_notices": "www.rbi.org.in", "nhb_residex": "residex.nhbonline.org.in",
        "india_post_pin_directory": "www.data.gov.in", "nse_sgb_security_list": "nsearchives.nseindia.com",
    }.items():
        assert entries[name].expected_host == host
    assert not any("igrmaharashtra" in entry.expected_host for entry in REGISTRY)


def assert_gre_routes_require_asset_consent(app):
    from app.services.auth.session import get_asset_user

    def gated(dependant):
        return dependant.call is get_asset_user or any(gated(child) for child in dependant.dependencies)

    prefixes = ("/assets", "/gold", "/real-estate", "/networth", "/metals", "/places")
    for route in app.routes:
        if isinstance(route, APIRoute) and any(route.path == prefix or route.path.startswith(prefix + "/") for prefix in prefixes):
            assert gated(route.dependant), f"Missing get_asset_user: {route.path}"


def test_asset_routes_403_without_consent():
    from app.main import app

    assert_gre_routes_require_asset_consent(app)


@pytest.mark.parametrize("prefix", ["/assets", "/gold", "/real-estate", "/networth", "/metals", "/places"])
def test_route_guard_detects_missing_dependency(prefix):
    from app.services.auth.session import get_asset_user

    app = FastAPI()
    @app.get(prefix + "/guarded")
    def guarded(user=Depends(get_asset_user)):
        return {}
    assert_gre_routes_require_asset_consent(app)
    @app.get(prefix + "/unguarded")
    def unguarded():
        return {}
    with pytest.raises(AssertionError, match="Missing get_asset_user"):
        assert_gre_routes_require_asset_consent(app)


@pytest.mark.parametrize("state,current,allowed", [
    (None, 1, False), ("withdrawn", 1, False), ("given", None, False),
    ("given", 2, False), ("given", 1, True),
])
def test_asset_dependency(state, current, allowed, monkeypatch):
    from app.models.enums import ConsentAction, ConsentPurpose
    from app.services.admin import content
    from app.services.auth.session import get_asset_user
    from app.services.legal import consent

    user = SimpleNamespace(id=uuid4())
    record = SimpleNamespace(action=ConsentAction(state), document_version="1") if state else None
    monkeypatch.setattr(consent, "latest_state", lambda db, uid: {ConsentPurpose.ASSET_TRACKING: record})
    monkeypatch.setattr(content, "current", lambda *args, **kwargs: SimpleNamespace(version=current) if current else None)
    if allowed:
        assert get_asset_user(user=user, db=None) is user
    else:
        with pytest.raises(HTTPException) as exc:
            get_asset_user(user=user, db=None)
        assert exc.value.status_code == 403
        assert exc.value.detail["code"] == "asset_consent_required"


def test_asset_dependency_fake_route():
    from fastapi.testclient import TestClient
    from app.db.session import get_db
    from app.services.auth.session import get_asset_user, get_data_user

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    from app.models.consent import ConsentRecord
    from app.services.admin.content import ContentVersion
    ConsentRecord.__table__.create(engine)
    ContentVersion.__table__.create(engine)
    app = FastAPI()
    user = SimpleNamespace(id=uuid4())
    app.dependency_overrides[get_data_user] = lambda: user
    def db_override():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = db_override
    @app.get("/gold/test")
    def route(user=Depends(get_asset_user)):
        return {"ok": True}
    assert_gre_routes_require_asset_consent(app)
    with TestClient(app) as client:
        response = client.get("/gold/test")
        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "asset_consent_required"
    engine.dispose()
