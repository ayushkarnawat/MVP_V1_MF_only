import asyncio
import binascii
import logging
import sys
from contextlib import asynccontextmanager
from contextlib import suppress

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import Receive, Scope, Send

from app.api import analytics, auth, cas_imports, dashboard, fund_page, fund_xray, home, home_news, imports, legal, portfolio, portfolio_insights, scenarios, search
from app.api import notifications, vault
from app.api import assets as gre_assets, gold as gre_gold, metals as gre_metals, networth as gre_networth, places as gre_places, real_estate as gre_real_estate
from app.api import contacts, folio_health, freshness, reminders
from app.config import settings
from app.api.admin import page_speed as admin_page_speed
from app.services.admin import page_speed
from app.api import export as report_export
from app.api import reports, mira
from app.api.admin import auth as admin_auth, admins as admin_admins, audit as admin_audit, jobs as admin_jobs, me as admin_me, settings_flags, today as admin_today
from app.api.admin import email as admin_email, content as admin_content
from app.api.admin import scorer_v2 as admin_scorer_v2
from app.api.admin import radar as admin_radar
from app.api.admin import mira as admin_mira
from app.api.admin import pipelines as admin_pipelines, collector as admin_collector
from app.api import site_banner
from app.api.admin import results as admin_results, system as admin_system, quality as admin_quality, sources as admin_sources, settings_view as admin_settings_view, tax_rules as admin_tax_rules, flags_view as admin_flags_view, mf_central as admin_mf_central, reference as admin_reference, users as admin_users, search as admin_search, privacy as admin_privacy
from app.api.admin.origin import AdminOriginMiddleware
from app.api.admin.startup import assert_admin_config
from app.db.session import SessionLocal
from app.services.admin.job_catalog import sync_registry
from app.services.admin.run_now import _lock as _lock_admin_state
from app.services.admin.watcher import ensure_watcher_registry
from app.api import journal
from app.api import explore as explore_api
from app.api import tax_gains, tax_profiles, what_if
from app.services.tax.rules_admin import register as register_tax_admin
from app.services.analytics.pdf_export import start_browser, stop_browser
from app.services.export.browser_pool import close_pool
from app.services.tax import reminders as tax_reminders  # registers the journal generator and setting
from app.services.analytics import tbill_series  # registers the shared risk-free settings
from app.services.explore import settings as explore_settings  # registers Explore settings
from app.services.analytics import debt_numbers  # noqa: F401  registers debt.computed_min_coverage
from app.services import fund_status  # noqa: F401  registers debt.stale_nav_days
from app.services.import_.crypto import decode_key
from app.services.import_.file_storage import LocalFileStorage, default_file_storage

# INFO-level so the timing logs in nav.py/category_ranking.py/scorer.py
# (added 2026-08-20 to root-cause a reported post-fix load-time regression)
# actually reach the console — root logger defaults to WARNING otherwise.
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")

DEFAULT_LOCAL_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "http://localhost:5175",
    "http://127.0.0.1:5175",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


def _allowed_cors_origins(configured_origins: str) -> list[str]:
    origins = [origin.strip() for origin in configured_origins.split(",") if origin.strip()]
    return origins or DEFAULT_LOCAL_CORS_ORIGINS.copy()


def _assert_pan_keys_configured() -> None:
    """Fail fast at boot, not per-request, when PAN_ENCRYPTION_KEY/
    PAN_LOOKUP_PEPPER are missing or malformed outside development.
    Without this, a container deployed with these secrets unset starts
    cleanly and only surfaces the problem as an uncaught 500 on the first
    import that parses a PAN (crypto.py's _decode_key raises RuntimeError
    deep in the request path) -- see Fix 2 of the 2026-09-18 whole-branch
    review. Reuses crypto.py's own decode_key rather than duplicating the
    base64/32-byte-length check here."""
    try:
        decode_key(settings.pan_encryption_key, "PAN_ENCRYPTION_KEY")
        decode_key(settings.pan_lookup_pepper, "PAN_LOOKUP_PEPPER")
    except RuntimeError as exc:
        raise RuntimeError(
            f"Refusing to start in environment={settings.environment!r}: {exc} "
            "Both must be set to a base64-encoded 32-byte key before serving traffic."
        ) from exc


def _assert_vault_keys_configured() -> None:
    if settings.environment == "development":
        return
    # Vault documents are long-lived customer files; local container disk loses them on every redeploy, so outside
    # development the only accepted backend is S3 (unlike CAS files, which only warn below).
    if settings.vault_storage_backend != "s3":
        raise RuntimeError(
            "Refusing to start: VAULT_STORAGE_BACKEND must be s3 outside development "
            f"(got {settings.vault_storage_backend!r})."
        )
    try:
        master = decode_key(settings.vault_master_key, "VAULT_MASTER_KEY")
        pepper = decode_key(settings.vault_hmac_pepper, "VAULT_HMAC_PEPPER")
        decode_key(settings.unsubscribe_secret, "UNSUBSCRIBE_SECRET")
        pan = decode_key(settings.pan_encryption_key, "PAN_ENCRYPTION_KEY")
        if master in (pan, pepper):
            raise RuntimeError("VAULT_MASTER_KEY must differ from the PAN key and vault pepper")
        previous = settings.vault_master_key_previous
        version = settings.vault_master_key_previous_version
        if settings.vault_master_key_version <= 0 or settings.vault_master_key_version >= 2**32:
            raise RuntimeError("VAULT_MASTER_KEY_VERSION must be a positive 32-bit version")
        if bool(previous) != (version != 0) or (previous and (version <= 0 or version >= 2**32 or version == settings.vault_master_key_version)):
            raise RuntimeError("VAULT_MASTER_KEY_PREVIOUS and its version must form a distinct valid pair")
        if previous:
            decode_key(previous, "VAULT_MASTER_KEY_PREVIOUS")
    except (RuntimeError, ValueError, binascii.Error) as exc:
        raise RuntimeError(f"Refusing to start: invalid vault configuration: {exc}") from None


def _assert_export_pass_secret_configured() -> None:
    if settings.environment == "development":
        return
    secret = settings.export_pass_secret
    other_values = (
        getattr(settings, name) for name in type(settings).model_fields
        if name != "export_pass_secret"
    )
    # Strength, not just length: "a" * 32 must not pass. Staging holds real household data too, so every environment except
    # local development runs this check.
    if len(secret) < 32 or len(set(secret)) < 8 or any(secret == value for value in other_values if isinstance(value, str)):
        raise RuntimeError("Refusing to start: EXPORT_PASS_SECRET must have at least 32 random characters and differ from every other secret.")


def _assert_export_api_origin_configured() -> None:
    if settings.environment == "development":
        return
    from urllib.parse import urlsplit
    from app.services.export.render import origin

    try:
        parts = urlsplit(settings.export_api_origin)
        valid = parts.scheme == "https" and parts.path in ("", "/") and not parts.query and not parts.fragment
        # The print browser carries the read proof to every API request it makes, so whoever serves FRONTEND_BASE_URL holds
        # that capability: outside development it must be an HTTPS address too (never the localhost default).
        valid = valid and urlsplit(settings.frontend_base_url).scheme == "https"
        origin(settings.export_api_origin)
    except ValueError:
        valid = False
    if not valid:
        raise RuntimeError("Refusing to start: EXPORT_API_ORIGIN must be an HTTPS origin.")


def _warn_if_local_file_storage_in_non_dev() -> None:
    """Non-blocking warning (not a startup failure): outside development, the
    30-day CAS file retention should be backed by durable storage (S3 +
    Lifecycle rule per the design spec's "Production mapping"), not
    LocalFileStorage's ephemeral container disk, which loses every retained
    file on redeploy/restart. The S3-backed backend isn't built in this pass
    (see Fix 2's task description), so this only logs -- it must not block
    startup the way _assert_pan_keys_configured does."""
    if isinstance(default_file_storage, LocalFileStorage):
        logging.getLogger(__name__).warning(
            "CAS file storage is LocalFileStorage (ephemeral local disk) while "
            "environment=%r. Retained files will not survive a redeploy/restart. "
            "An S3-backed FileStorage implementation is not yet built.",
            settings.environment,
        )


def _initialize_admin_registry() -> None:
    register_tax_admin()
    from app.services.admin.today_modules import register_providers
    register_providers()
    with SessionLocal() as db:
        _lock_admin_state(db)
        sync_registry(db)
        ensure_watcher_registry(db)
        db.commit()
    _seed_consent_drafts()


def _seed_consent_drafts() -> None:
    # The Vault consent drafts must exist for the owner to approve and publish them in
    # Admin > Content, and nothing else creates them on a fresh database. Drafts only:
    # nothing is approved or published here. Own transaction under the admin state lock
    # (several workers start at once); a failure is logged by type and never blocks
    # start-up of the customer app.
    try:
        from app.services.admin.content import seed_consents_at_startup
        with SessionLocal() as db:
            _lock_admin_state(db)
            seed_consents_at_startup(db)
            db.commit()
    except Exception as exc:  # noqa: BLE001
        logging.getLogger(__name__).warning("admin consent seeding skipped: %s", type(exc).__name__)

    try:
        from app.services.explore.fit import seed_fit_consent
        with SessionLocal() as db:
            _lock_admin_state(db)
            seed_fit_consent(db)
            db.commit()
    except Exception as exc:  # noqa: BLE001
        logging.getLogger(__name__).warning("explore fit consent seeding skipped: %s", type(exc).__name__)

    try:
        from app.services.explore.category_explainers import seed_category_explainers
        with SessionLocal() as db:
            _lock_admin_state(db)
            seed_category_explainers(db)
            db.commit()
    except Exception as exc:  # noqa: BLE001
        logging.getLogger(__name__).warning("explore category explainer seeding skipped: %s", type(exc).__name__)


class CustomerCORSMiddleware(CORSMiddleware):
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"].startswith("/admin/api/"):
            await self.app(scope, receive, send)
        else:
            await super().__call__(scope, receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment == "production" and settings.auth_guard_enabled and not settings.auth_guard_secret:
        raise RuntimeError("Refusing to start in production: AUTH_GUARD_SECRET is required when the auth guard is enabled.")
    _assert_export_pass_secret_configured()
    assert_admin_config(settings)
    _assert_export_api_origin_configured()
    if settings.environment != "development":
        _assert_pan_keys_configured()
        _assert_vault_keys_configured()
        _warn_if_local_file_storage_in_non_dev()
    _initialize_admin_registry()
    speed_task = asyncio.create_task(page_speed.save_periodically()) if settings.page_speed_enabled else None
    try:
        yield
    finally:
        if speed_task is not None:
            speed_task.cancel()
            with suppress(asyncio.CancelledError):
                await speed_task
            await page_speed.flush_counter()
        await stop_browser()
        await close_pool()


# The interactive docs and the schema list every route, admin ones included. Useful on a developer's machine,
# but on a public host they hand a scanner the whole map, so they exist only in development.
_PUBLIC_DOCS = {} if settings.environment == "development" else {"docs_url": None, "redoc_url": None, "openapi_url": None}
app = FastAPI(title="Unifolio API", lifespan=lifespan, **_PUBLIC_DOCS)

app.add_middleware(
    CustomerCORSMiddleware,
    allow_origins=_allowed_cors_origins(settings.allowed_origins),
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(AdminOriginMiddleware)
app.add_middleware(page_speed.PageSpeedMiddleware)

app.include_router(auth.router)
app.include_router(imports.router)
app.include_router(journal.router)
app.include_router(tax_gains.router)
app.include_router(tax_profiles.router)
app.include_router(what_if.router)
app.include_router(cas_imports.router)
app.include_router(dashboard.router)
app.include_router(home.router)
app.include_router(home_news.router)
app.include_router(portfolio.router)
app.include_router(portfolio_insights.router)
app.include_router(fund_xray.router)
app.include_router(analytics.router)
app.include_router(report_export.router)
app.include_router(reports.router)
app.include_router(mira.router)
app.include_router(scenarios.router)
app.include_router(legal.router)
app.include_router(notifications.router)
app.include_router(vault.router)
app.include_router(contacts.router)
app.include_router(folio_health.router)
app.include_router(freshness.router)
app.include_router(reminders.router)
app.include_router(fund_page.router)
app.include_router(search.router)
app.include_router(admin_auth.router)
app.include_router(admin_admins.router)
app.include_router(settings_flags.router)
app.include_router(admin_jobs.router)
app.include_router(admin_jobs.history_router)
app.include_router(admin_me.router)
app.include_router(admin_today.router)
app.include_router(admin_audit.router)
app.include_router(admin_email.router)
app.include_router(admin_content.router)
app.include_router(admin_results.router)
app.include_router(admin_system.router)
app.include_router(admin_page_speed.router)
app.include_router(admin_quality.router)
app.include_router(admin_scorer_v2.router)
app.include_router(admin_radar.router)
app.include_router(admin_mira.router)
app.include_router(admin_sources.router)
app.include_router(admin_settings_view.router)
app.include_router(admin_tax_rules.router)
app.include_router(admin_flags_view.router)
app.include_router(admin_mf_central.router)
app.include_router(admin_reference.router)
app.include_router(admin_users.router)
app.include_router(admin_search.router)
app.include_router(admin_privacy.router)
app.include_router(admin_pipelines.router)
app.include_router(admin_collector.router)
app.include_router(site_banner.router)
app.include_router(explore_api.router)
for _gre_router in (gre_assets, gre_gold, gre_metals, gre_networth, gre_places, gre_real_estate):  # Gold and Real Estate program
    app.include_router(_gre_router.router)
# Keep the auth-prefixed endpoint and the red-lane shell's sign-out URL.
app.add_api_route("/admin/api/sign-out", admin_auth.sign_out, methods=["POST"], status_code=204)

from app.api.dev_health import register_dev_routes  # noqa: E402

register_dev_routes(app, settings.environment)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
