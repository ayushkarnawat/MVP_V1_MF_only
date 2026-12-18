# Configuration and Environment Reference

Status: Current
Last verified against code: 2026-12-18 (36a7d8f1, Alembic 0099)

This document lists every way the system is configured: environment variables for the
backend, the worker, scheduled jobs, the web servers and the front end; the deploy files;
the settings and feature flags kept in the database; and the rules for secrets.
**No secret values appear here, and none may be added.**

Related documents: `Docs/Background-Jobs-Reference.md` (jobs and their cron lines),
`Docs/Operations-and-Deployment.md` (how a release is deployed), `deploy/leapswitch/README.md`
(VM runbook), `Docs/PRDs/TDD-Unifolio.md` (architecture).

## Contents

1. How configuration is layered
2. Backend settings (`backend/app/config.py`)
3. Environment variables read outside `config.py`
4. Startup checks (the app refuses to start)
5. Deploy files: `.env.example`, Compose, Caddy, cron, scripts
6. AWS Terraform variables (earlier staging path)
7. Front-end environment
8. Runtime settings kept in the database
9. Feature flags kept in the database
10. Secrets: rules, key generation, rotation
11. Per-environment matrix
12. Not built / deferred
13. Open questions and code-versus-doc conflicts

## 1. How configuration is layered

| Layer | Where it lives | Changed by | Needs restart? |
|---|---|---|---|
| Process environment | `.env` file on the VM (`deploy/leapswitch/.env`), read by Compose `env_file` and by `pydantic-settings` (`Settings`, `env_file=".env"`, unknown keys ignored) | Whoever deploys | Yes (recreate the container) |
| Database runtime settings | table `app_settings` (dated, approved rows) | Admin console, Settings page | No (cached 60 s per process) |
| Feature flags | table `feature_flags` (per environment, approved rows, optional allow-list of account ids) | Admin console, Flags page | No (cached 60 s) |
| Front-end build variables | `VITE_*`, baked into the static bundle at build time | Whoever builds | Rebuild needed |
| Job schedule | `deploy/leapswitch/crontab.leapswitch`, installed into root's crontab | Whoever deploys | Reinstall crontab |

`Settings` is one object (`backend/app/config.py`, `settings`). The environment variable name is the
field name in upper case. Booleans accept `true/false/1/0`. Money-like numbers are `Decimal`, never float.

In the Compose stack the database URL is not set directly: `backend/docker-entrypoint.sh` builds
`DATABASE_URL` from `DB_USERNAME`, `DB_PASSWORD` (URL-encoded), `DB_HOST`, `DB_PORT` and `DB_NAME`,
then starts the command. Every container (backend, worker, and each `docker compose run` job) goes
through this entrypoint.

## 2. Backend settings (`backend/app/config.py`)

"Required" means the app will not start (or the feature fails) outside `development` without it.
"Where used" gives the main code paths.

### 2.1 Core and database

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `ENVIRONMENT` | str, `development` | Yes on servers (`staging`, `production`) | Selects the strict start-up checks, hides API docs, picks the feature-flag column, gates dev routes (`/dev/*` exist only for `staging` and `development`) | `app/main.py`, `app/api/dev_health.py`, `services/settings.py`, `services/auth/otp.py`, `services/legal/consent.py` |
| `DATABASE_URL` | str, `sqlite:///./unifolio_dev.db` | Yes (set by the entrypoint from `DB_*`) | SQLAlchemy URL. SQLite is for local and unit tests only; staging and production are PostgreSQL 16 | `app/db/session.py` and most scripts |
| `TEST_DATABASE_URL` | str, none | Only for Postgres tests | PostgreSQL URL for tests marked `postgres` (`backend/pytest.ini`) | tests only |
| `ALLOWED_ORIGINS` | str (comma list), empty | Yes on servers | CORS origins for the customer API. Empty means the local dev origins (ports 5173-5175, 3000). Localhost origins are always allowed by regex. Admin paths (`/admin/api/*`) bypass this CORS layer | `app/main.py` |
| `FRONTEND_BASE_URL` | str, `http://localhost:5173` | Yes on servers; must be `https` outside development | Links in emails, the PDF export print browser's target, unsubscribe links | `services/export/render.py`, `services/notifications/*`, `services/auth/email_templates.py`, `services/auth/head_change.py`, `app/main.py` |
| `GOOGLE_OAUTH_CLIENT_ID` | str, empty | Only if Google sign-in is offered | Audience checked on Google ID tokens | `services/auth/google_oauth.py` |

### 2.2 Sign-in, OTP and email

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `OTP_DELIVERY_MODE` | str, `stub` | `stub` is refused in `production` | Phone OTP delivery. `stub` echoes the code in the API response (dev only). No real SMS provider is built | `services/auth/otp.py` |
| `EMAIL_DELIVERY_MODE` | str, `stub` | `ses` on servers; `stub` refused in `production` | `stub` or `ses`. Any other value raises `NoEmailProviderConfiguredError`. Postmark was removed in Sept 2026; SES is the only real provider | `services/auth/otp.py`, `services/auth/email_provider.py`, `services/admin/watcher.py`, `scripts/send_job_digest.py`, `scripts/send_job_failure_alert.py` |
| `SES_FROM_EMAIL` | str, empty | Yes when mode is `ses` | Verified SES sender address | `services/auth/email_provider.py` |
| `AWS_REGION` | str, empty | Yes for SES (`ap-south-1`) | Region for the SES client (and the ECS client on the old AWS path) | `services/auth/email_provider.py`, `services/analytics/dispatch.py` |
| `AUTH_GUARD_ENABLED` | bool, `true` | No | Turns the sign-in/sign-up address guard on or off | `services/auth/request_guard.py`, `app/main.py` |
| `AUTH_GUARD_SECRET` | str, empty | **Required in `production` when the guard is enabled** (start-up refuses); required in practice on staging | Keys the hashes of client addresses and identifiers in `auth_request_guard`. If empty the guard is skipped and one ERROR line is logged per process | `services/auth/request_guard.py`, `services/admin/users_admin.py`, `app/main.py` |
| `AUTH_GUARD_CODE_LIMIT` | int, `10` | No | Code requests allowed per window | `request_guard.py` |
| `AUTH_GUARD_CHECK_LIMIT` | int, `30` | No | Code checks allowed per window | `request_guard.py` |
| `AUTH_GUARD_WINDOW_MINUTES` | int, `10` | No | Window length | `request_guard.py` |
| `LEGACY_UNFLOWED_PHONE_SIGNUP` | bool, `false` | No; keep `false` everywhere real | A phone verify with no `flow` and no pending token used to create a phone-only account. The test suite turns it on (conftest) so fixtures can mint sessions | `api/auth.py` |
| `UNSUBSCRIBE_SECRET` | str (base64, 32 bytes), empty | Yes outside development | Signs email unsubscribe tokens | `services/notifications/tokens.py`, `app/main.py` |
| `SES_FEEDBACK_TOPIC_ARN` | str, empty | Only if bounce/complaint feedback is wired | The one SNS topic accepted at `POST /notifications/ses-feedback` (signature verified) | `services/notifications/feedback.py` |

### 2.3 Admin console

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `ADMIN_ORIGIN` | str, empty | Yes outside development; must be a bare `https` origin | The admin site's origin. `AdminOriginMiddleware` checks it on admin requests | `api/admin/origin.py`, `api/admin/startup.py` |
| `ADMIN_HASH_PEPPER` | str, empty | Yes outside development; at least 32 characters, at least 8 distinct | Keys the hashes of admin sign-in codes | `services/admin/crypto.py` |
| `ADMIN_WORKER_TOKEN` | str, empty | Yes outside development; same strength rule | Shared secret the backend sends to the worker for admin "Run now"; the worker checks it with `hmac.compare_digest` | `services/admin/run_now.py`, `app/worker_server.py` |
| `ADMIN_IP_ALLOWLIST` | str (comma CIDRs), empty | No | Optional allow-list of source networks for the admin API; every entry must be a valid CIDR; empty allows any address | `api/admin/deps.py`, `services/admin/signin.py`, `startup.py` |
| `OPS_ALERT_EMAIL` | env only (not in `Settings`) | Recommended | Comma list of failure-alert recipients; see section 3 | see section 3 |

### 2.4 PAN, CAS files and object storage

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `PAN_ENCRYPTION_KEY` | base64 32-byte key, empty | Yes outside development | Envelope encryption of stored PANs (ADR-004 reopened 2026-09-18) | `services/import_/crypto.py`, `app/main.py` |
| `PAN_LOOKUP_PEPPER` | base64 32-byte key, empty | Yes outside development | HMAC pepper for the PAN lookup hash; also reused to hash consent and outbox identifiers | `services/import_/crypto.py`, `services/legal/consent.py`, `services/notifications/outbox.py` |
| `CAS_FILE_STORAGE_BACKEND` | `local` or `s3`, `local` | `s3` on servers with real data | Where the 30-day retained CAS PDFs live. `local` only warns outside development | `services/import_/file_storage.py` |
| `CAS_FILE_STORAGE_DIR` | path, `var/cas_files` | No | Local backend directory (must differ from the Vault directory) | `file_storage.py`, `stored_objects/storage.py` |
| `CAS_FILES_BUCKET_NAME` | str, empty | Yes when backend is `s3` | CAS bucket. Must differ from the Vault bucket | `file_storage.py`, `stored_objects/storage.py` |
| `OBJECT_STORAGE_ENDPOINT_URL` | str, empty | Yes on LeapSwitch | S3-compatible endpoint (CloudPe). Empty means real AWS S3 through boto3's default credential chain | `file_storage.py` |
| `OBJECT_STORAGE_REGION` | str, empty | Per provider | Region for the object-storage client | `file_storage.py` |
| `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY` | str, empty | Yes with an endpoint | Credentials for the object store. Kept separate from the `AWS_*` keys that SES uses on the same VM | `file_storage.py` |
| `OBJECT_STORAGE_FORCE_PATH_STYLE` | bool, `false` | `true` on CloudPe | Path-style bucket addressing | `file_storage.py` |
| `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` | env only | No | Optional bucket for archived AMC portfolio-disclosure files (section 3) | see section 3 |

### 2.5 Vault (documents)

All of these are checked at start-up outside development (section 4).

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `VAULT_MASTER_KEY` | base64 32-byte key | Yes | Wraps every Vault document key. Losing it loses every document; keep an offline copy. Must differ from the PAN key and the Vault pepper | `services/stored_objects/envelope.py` |
| `VAULT_MASTER_KEY_VERSION` | int, `1` | Yes | Positive 32-bit version stamped on wrapped keys | `envelope.py`, `store.py`, `services/vault/privacy.py` |
| `VAULT_MASTER_KEY_PREVIOUS` | base64 key, empty | Only during rotation | The old master key, so old documents still open | `envelope.py` |
| `VAULT_MASTER_KEY_PREVIOUS_VERSION` | int, `0` | With the previous key | Must be set exactly when the previous key is set, positive, and different from the current version | `envelope.py` |
| `VAULT_HMAC_PEPPER` | base64 32-byte key | Yes | Keys Vault lookup hashes; must differ from the master key and the PAN key | `envelope.py` |
| `VAULT_STORAGE_BACKEND` | `local` or `s3`, `local` | **Must be `s3` outside development** | Storage for Vault files | `stored_objects/storage.py`, `app/main.py` |
| `VAULT_STORAGE_DIR` | path, `var/vault_files` | Dev only | Local directory | `storage.py` |
| `VAULT_STORAGE_BUCKET_NAME` | str, empty | Yes with `s3`; must differ from the CAS bucket | Private bucket, no expiry rule | `storage.py` |
| `VAULT_INBOX_DOMAIN` | str, empty | Only for email forwarding | Domain of the per-user forwarding address | `services/vault/inbox.py` (read by `getattr`) |
| `VAULT_INBOUND_BUCKET` | str, empty | Only for email forwarding | Bucket holding inbound raw mail | `services/vault/inbound_worker.py` |
| `VAULT_INBOUND_QUEUE_URL` | str, empty | Only for email forwarding | Queue polled by the `vault-inbox-worker` job; the job is registered only when this is set (`requires_setting` in `services/admin/job_catalog.py`) | `scripts/jobs/vault_inbox_worker.py` |

### 2.6 PDF export

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `EXPORT_PASS_SECRET` | str, empty | Yes outside development: at least 32 characters, at least 8 distinct, different from every other string setting | Signs the one-off read pass given to the print browser | `services/export/pass_token.py`, `app/main.py` |
| `EXPORT_API_ORIGIN` | str, empty | Yes outside development; bare `https` origin | API origin the headless browser calls; `FRONTEND_BASE_URL` must also be `https` | `services/export/render.py`, `app/main.py` |
| `EXPORT_LOCK_DIR` | path, `/tmp/unifolio-export` | No | Lock and working directory for the shared print-browser pool | `services/export/browser_pool.py`, `jobs.py` |
| `EXPORT_JOB_DIR` | path, empty | No | Directory for export job files; empty means `<EXPORT_LOCK_DIR>/jobs` | `services/export/jobs.py` |

### 2.7 Recompute dispatch (analytics background work)

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `ANALYTICS_DISPATCH_MODE` | `ecs` or `worker_container`, `ecs` | LeapSwitch sets `worker_container` (Compose does this) | Chooses the recompute dispatcher | `services/analytics/dispatch.py` |
| `WORKER_CONTAINER_URL` | str, empty | Yes for `worker_container` (`http://worker:8008`) | Where the backend calls the long-lived worker (`POST /recompute/{user_id}`); also used by admin Run now | `dispatch.py`, `services/admin/run_now.py` |
| `ECS_CLUSTER_ARN`, `ECS_TASK_DEFINITION_ARN`, `ECS_CONTAINER_NAME`, `ECS_SUBNET_IDS`, `ECS_SECURITY_GROUP_IDS` | str, empty | Only on the earlier AWS ECS path | `EcsRunTaskDispatcher` runs one Fargate task per recompute; with any value missing it logs and does nothing | `dispatch.py` |

### 2.8 Analytics, news and data-source switches

| Variable | Type, default | Required? | Purpose | Where used |
|---|---|---|---|---|
| `RISK_FREE_RATE` | Decimal, `0.065` | No | Fallback risk-free rate (6.5 percent) used when fewer than 5 T-bill points exist for a period | `services/analytics/risk_free.py` |
| `SCENARIO_HYPOTHETICALS_ENABLED` | bool, `false` | No | Release gate for hypothetical scenarios, used only when no `feature_flags` row exists for the environment; otherwise the flag `scenario_hypotheticals` wins | `services/analytics/scenario_flags.py` |
| `NSE_FILINGS_BASE_URL` | str, `https://www.nseindia.in` | No | Base URL of NSE filings (book value job) | `services/analytics/filings_book_value.py` |
| `SOURCE_CHECK_ENABLED` | bool, `true` | No | Master switch for the daily source-change check | `services/source_watch/check.py`, `scripts/jobs/check_sources_daily.py` |
| `NEWS_ENABLED` | bool, `false` | Set `true` on staging/production to show news | Kill switch for the Home news feed (job and routes) | `api/home_news.py`, `scripts/jobs/refresh_news.py` |
| `NEWS_DISABLED_SOURCES` | str (comma domains), empty | No | Domains dropped at ingest and at request time | `api/home_news.py`, `refresh_news.py` |
| `HEALTHCHECK_NEWS_URL` | str, empty | No | Heartbeat URL pinged after a successful news run | `refresh_news.py` |
| `NSE_SYMBOL_FILL_ENABLED` | bool, `false` | Set `true` to run the fill | Enables the idempotent fill of `stock_master.nse_symbol` | `scripts/jobs/fill_nse_symbols.py` |
| `NSE_SYMBOL_FILL_URL` | str, NSE `EQUITY_L.csv` URL | No | Source CSV | `fill_nse_symbols.py` |

## 3. Environment variables read outside `config.py`

| Variable | Read by | Purpose |
|---|---|---|
| `OPS_ALERT_EMAIL` | `services/admin/watcher.py`, `services/source_watch/check.py`, `scripts/send_job_failure_alert.py`, `scripts/send_job_digest.py` | Comma-separated recipients for job failure alerts, the daily digest and missed-run alerts. Sent only when `EMAIL_DELIVERY_MODE=ses` (watcher) |
| `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` | `services/analytics/portfolio_disclosure_client.py`, `portfolio_disclosure_backfill.py`, `portfolio_disclosure_retention.py`, `services/explore/scheme_facts_extract.py` | Optional bucket for archived disclosure files; empty disables archiving |
| `JOB_EXECUTION_ID` | set by `app/worker_server.py` for child processes; read by `scripts/run_analytics_recompute.py` | Links a recompute subprocess to its `job_executions` row |
| `DATABASE_URL` | `scripts/perf/seed_explore_synthetic.py`, `scripts/propose_sector_map.py` (also `--database-url`) | Direct database access for tooling |
| `DB_USERNAME`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` | `backend/docker-entrypoint.sh`; `deploy/leapswitch/docker-compose.yml` (Postgres service); `scripts/backup.sh`, `clean-db.sh`, `restore.sh` | Build `DATABASE_URL`; create the Postgres container |
| Token variable named by `--token-env` | `scripts/diagnose_export_pipeline.py`, `scripts/measure_export_staging.py` | Staging measurement tools read a bearer token from an environment variable the operator names |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | boto3's default chain (SES sender) | SES-only IAM user keys on the VM. Not read by code directly |

## 4. Startup checks (the app refuses to start)

Run in `lifespan` in `backend/app/main.py` and `backend/app/api/admin/startup.py`. In `development` most are skipped.

| Check | Condition that fails start-up |
|---|---|
| Auth guard | `ENVIRONMENT=production`, guard enabled and `AUTH_GUARD_SECRET` empty |
| Export pass secret (every non-development environment) | `EXPORT_PASS_SECRET` shorter than 32 characters, fewer than 8 distinct characters, or equal to any other string setting |
| Admin config | `ADMIN_ORIGIN` not a bare `https` origin; `ADMIN_HASH_PEPPER` or `ADMIN_WORKER_TOKEN` weak (under 32 chars or under 8 distinct) or equal to another setting; `ADMIN_IP_ALLOWLIST` contains an invalid CIDR |
| Export API origin | `EXPORT_API_ORIGIN` not a bare `https` origin, or `FRONTEND_BASE_URL` not `https` |
| PAN keys (non-development) | `PAN_ENCRYPTION_KEY` or `PAN_LOOKUP_PEPPER` missing or not a base64 32-byte key |
| Vault keys (non-development) | `VAULT_STORAGE_BACKEND` not `s3`; master key, pepper, `UNSUBSCRIBE_SECRET` or PAN key invalid; master key equal to the PAN key or pepper; version not a positive 32-bit integer; previous key and previous version not a valid distinct pair |
| CAS storage (warning only) | `LocalFileStorage` outside development logs a warning (the code comment says "an S3-backed implementation is not yet built", which is out of date; see section 13) |
| OTP delivery (at request time) | `stub` mode in `production` raises on the first OTP request |

After the checks, the app seeds the admin job registry, the missed-run watcher registry and the
Vault, Explore fit and category-explainer consent/content drafts (drafts only, never published).
Interactive API docs (`/docs`, `/redoc`, `/openapi.json`) exist only when `ENVIRONMENT=development`.

## 5. Deploy files (`deploy/leapswitch/`)

### 5.1 `.env.example` (copy to `.env`, `chmod 600`, root only)

| Group | Variables |
|---|---|
| Database | `DB_USERNAME`, `DB_PASSWORD`, `DB_NAME` |
| Domains | `LS_FRONTEND_DOMAIN` (`ls-staging.unifolio.in`), `LS_API_DOMAIN` (`ls-staging-api.unifolio.in`), `LS_REDESIGN_DOMAIN` (`ls-redesign.unifolio.in`) |
| Bundle paths (absolute) | `MAIN_FRONTEND_DIST` (`/opt/unifolio/frontend/dist`), `REDESIGN_FRONTEND_DIST` (`/opt/unifolio-redesign/frontend/dist`), `ADMIN_FRONTEND_DIST` (`/opt/unifolio-redesign/frontend/dist-admin`) |
| Admin | `ADMIN_ORIGIN` (`https://admin.unifolio.in`), `ADMIN_HASH_PEPPER`, `ADMIN_WORKER_TOKEN`, `ADMIN_IP_ALLOWLIST` |
| Vault | `VAULT_MASTER_KEY`, `VAULT_MASTER_KEY_VERSION`, `VAULT_HMAC_PEPPER`, `VAULT_STORAGE_BACKEND=s3`, `VAULT_STORAGE_BUCKET_NAME`, optional `VAULT_INBOUND_QUEUE_URL` |
| Notifications and export | `UNSUBSCRIBE_SECRET`, `EXPORT_PASS_SECRET`, `EXPORT_API_ORIGIN` |
| App | `ENVIRONMENT`, `FRONTEND_BASE_URL`, `ALLOWED_ORIGINS`, `GOOGLE_OAUTH_CLIENT_ID` |
| PAN | `PAN_ENCRYPTION_KEY`, `PAN_LOOKUP_PEPPER` |
| Auth guard | `AUTH_GUARD_SECRET` (limits and enable flag optional) |
| Email | `EMAIL_DELIVERY_MODE`, `SES_FROM_EMAIL`, `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `OPS_ALERT_EMAIL` |
| Object storage | `CAS_FILE_STORAGE_BACKEND`, `CAS_FILES_BUCKET_NAME`, `OBJECT_STORAGE_ENDPOINT_URL`, `OBJECT_STORAGE_REGION`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY`, `OBJECT_STORAGE_FORCE_PATH_STYLE` |
| Backups | `BACKUP_BUCKET_NAME` (used by `scripts/backup.sh`; separate from the CAS bucket) |
| Optional (commented) | `ANALYTICS_DISPATCH_MODE`, `WORKER_CONTAINER_URL` (Compose sets them), `NEWS_ENABLED`, `NEWS_DISABLED_SOURCES`, `HEALTHCHECK_NEWS_URL` |

The template does **not** list `NSE_SYMBOL_FILL_ENABLED`, `SOURCE_CHECK_ENABLED`, `RISK_FREE_RATE`,
`SES_FEEDBACK_TOPIC_ARN`, `VAULT_INBOX_DOMAIN`, `VAULT_INBOUND_BUCKET`, `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`,
`EXPORT_LOCK_DIR`, `EXPORT_JOB_DIR`, `AUTH_GUARD_ENABLED` or the auth-guard limits; set them in `.env` when needed.

### 5.2 `docker-compose.yml` (project name `leapswitch`)

| Service | Image and command | Notes |
|---|---|---|
| `postgres` | `postgres:16-alpine`; `shm_size: 1gb`; flags `shared_buffers=768MB`, `effective_cache_size=2GB`, `work_mem=16MB`, `maintenance_work_mem=128MB` | Volume `pgdata`. Credentials from `DB_*` |
| `backend` | `leapswitch-backend:latest` built from `backend/`; `uvicorn app.main:app --workers 3` on 8000 (internal) | `env_file: .env`; sets `DB_HOST=postgres`, `DB_PORT=5432`, `ANALYTICS_DISPATCH_MODE=worker_container`, `WORKER_CONTAINER_URL=http://worker:8008`. Mounts Alembic, `backend/data` and `/var/lib/unifolio` read-only |
| `worker` | same image; `uvicorn app.worker_server:app` on 8008 (internal only) | `mem_limit 3g`, `cpus 1.0`: one ceiling shared by up to 3 concurrent recompute subprocesses (`MAX_CONCURRENT_RECOMPUTES = 3`, 15-minute timeout each) |
| `caddy` | `caddy:2-alpine`, ports 80 and 443 | Gets only the three `LS_*_DOMAIN` variables (not the whole `.env`), mounts the three bundle directories |

Root `docker-compose.yml` is a developer convenience: one `postgres:16-alpine` on host port 5433
(database `unifolio_test`, user and password `unifolio`) for the Postgres test suite. It is not used on servers.

### 5.3 `Caddyfile`

| Site | Serves | Notes |
|---|---|---|
| `LS_FRONTEND_DOMAIN` | static main bundle (`/srv/frontend`), SPA fallback to `index.html`, gzip | page not cached (`no-cache` except `/assets/*`) |
| `LS_API_DOMAIN` | reverse proxy to `backend:8000`; request body limit 30 MB | The CAS limit is 25 MB (`import_/lifecycle_service.py`); Vault upload default is 10 MB (`vault.upload_max_mb`); raising it above about 29 MB needs the Caddy limit raised too. `X-Frame-Options: DENY` |
| `LS_REDESIGN_DOMAIN` | second static bundle, `X-Robots-Tag: noindex, nofollow` | calls the same API |
| `admin.unifolio.in` | `/admin/api/*` proxied to the backend; everything else the admin bundle with fallback to `admin.html`; no framing; noindex | host name is hard-coded in the Caddyfile, not a variable |

Shared headers on every site: `Strict-Transport-Security: max-age=31536000` (no `includeSubDomains`),
`X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, each set only if the
backend has not set it. No Content-Security-Policy yet (listed as a follow-up in the file).

### 5.4 Cron and helper scripts

`crontab.leapswitch` sets `CRON_TZ=Asia/Kolkata` and path variables (`RUN`, `CHECK_MEM`, `BACKUP`, `RECORD_WRAP`, `HOST_STATS`,
`SNAPSHOT`, `CHECK_DISK`, `NAV_DIGEST`). All times are IST. The full schedule is in `Docs/Background-Jobs-Reference.md`.

| Script variable (optional) | Default | Used by |
|---|---|---|
| `DEPLOY_STATE_DIR` | `/var/lib/unifolio-deploy` | `lib-deploy.sh` |
| `UNIFOLIO_LOCK_DIR` | `/run/lock` | `lib-record.sh` (one run of a job at a time) |
| `UNIFOLIO_CRONTAB_SNAPSHOT` | `/var/lib/unifolio/crontab.snapshot` | `snapshot-crontab.sh` |
| `NAV_LOG` | `/var/log/unifolio-nav.log` | `nav-digest.sh` |
| `PEER_FAIL_PCT`, `PEER_MISSING_PCT` | `10`, `10` | `nav-digest.sh` thresholds |
| `BACKUP_BUCKET_NAME` | none (backup skips upload if unset) | `backup.sh` |
| `REDESIGN_FRONTEND_DIST`, `MAIN_FRONTEND_DIST` | none | `deploy-redesign.sh` checks them before building |
| `LS_API_DOMAIN`, `GOOGLE_OAUTH_CLIENT_ID` | none | `deploy.sh`, `deploy-redesign.sh` pass them as `VITE_API_BASE_URL` and `VITE_GOOGLE_OAUTH_CLIENT_ID` to the front-end build |
| `SWAP_FILE`, `SWAP_SIZE_GB`, `DATA_DEV`, `DATA_MOUNT`, `DATA_UUID` | per script | `bootstrap-vm.sh`, `check-disk.sh` host setup |

`run-job.sh` also contains the list of log tokens (`*_ALERT`, `SOURCE_MOVED`, `TBILL_SERIES_STALE`, ...) that email
the ops address even on a zero exit code; a new job-level alert token must be added there.

## 6. AWS Terraform variables (earlier staging path)

`infra/` is the AWS staging stack (ECS, RDS, CloudFront, EventBridge Scheduler, SES) built in Sept 2026. Staging now
runs on the LeapSwitch VM; this stack is not the live path (`ls-*.unifolio.in`). Treat `infra/` as a reference, and verify
with the owner before applying it.

| Terraform variable (`infra/envs/staging/variables.tf`) | Maps to | Notes |
|---|---|---|
| `aws_region` (`ap-south-1`), `environment` (`staging`), `project` (`unifolio`) | tags and `AWS_REGION`, `ENVIRONMENT` | |
| `google_oauth_client_id` | `GOOGLE_OAUTH_CLIENT_ID` | |
| `pan_encryption_key`, `pan_lookup_pepper` | `PAN_ENCRYPTION_KEY`, `PAN_LOOKUP_PEPPER` | pass via `TF_VAR_*`, never in a tfvars file |
| `otp_delivery_mode`, `email_delivery_mode`, `ses_from_email`, `ses_identity_arn` | delivery settings and SES IAM permission | |
| `alert_emails` | RDS-availability SNS topic subscribers | the default holds two team addresses |

The backend task definition (`infra/modules/backend/main.tf`) passes only: `ALLOWED_ORIGINS`, `AWS_REGION`, `CAS_FILES_BUCKET_NAME`,
`CAS_FILE_STORAGE_BACKEND`, `DB_*`, `ECS_*` (the recompute dispatcher), `EMAIL_DELIVERY_MODE`, `ENVIRONMENT`, `FRONTEND_BASE_URL`,
`GOOGLE_OAUTH_CLIENT_ID`, `OTP_DELIVERY_MODE`, `PAN_*`, `SES_FROM_EMAIL`. It does **not** pass the Vault, admin, export, unsubscribe or
auth-guard settings, so a backend started from it would refuse to start under the current start-up checks. `infra/envs/marketing`
is a separate static marketing-site stack. `infra/modules/scheduler` holds 23 `schedule_expression` lines (the original 11 jobs plus later additions; the VM crontab is the current source of truth).

## 7. Front-end environment

| Variable | Default | Purpose | Where used |
|---|---|---|---|
| `VITE_API_BASE_URL` | if unset: `<page protocol>//<page hostname>:8000` | Backend API base URL. Baked in at build time | `frontend/src/lib/apiClient.ts` |
| `VITE_GOOGLE_OAUTH_CLIENT_ID` | empty | Google Identity Services client id for the Google button; empty hides or disables it | `frontend/src/features/auth/GoogleButton.tsx` |
| `import.meta.env.DEV` | Vite built-in | Enables the dev index page (`devIndexEnabled`) | `frontend/src/App.tsx` |

`frontend/.env.example` lists the first two. Two Vite builds exist: the customer app (`vite.config.ts`, `npm run build` to `dist/`) and the admin
app (`vite.admin.config.ts`, `npm run build:admin` to `dist-admin/`, entry `admin.html`; its dev server proxies `/admin/api` to `127.0.0.1:8000`). The
admin bundle uses the same origin for its API, so it needs no API base variable. The e2e smoke script `frontend/e2e/admin-smoke.mjs` reads `CHROME_PATH` and `LOCALAPPDATA`.

## 8. Runtime settings kept in the database

Table `app_settings`: each change is a dated row (`effective_from`, `set_by`, `approved_by`, `reason`). A reader gets the latest approved row
whose date has arrived (IST date), or the code default when none exists. A stored value that cannot be converted to the default's type is ignored with a
`SETTING_BAD_VALUE` log line. Values are cached 60 seconds per process. Keys containing `secret`, `key`, `token` or `password` are refused.

**Who can change:** the Owner role proposes and approves in one step (`settings.draft` and `settings.approve`); Ops can draft (`settings.draft`) and an Owner
must approve. Changes, approvals, rejections and rollbacks are audit-logged (`Admin > Settings`; routes in `Docs/API-Reference.md`).
Admin permissions are defined in `backend/app/services/admin/roles.py`.

### 8.1 Settings editable in the Admin console (`SETTING_SPECS` and families)

| Key | Type (range) | Default | Effect |
|---|---|---|---|
| `mfc.quota.yearly_budget` | int (min 1) | 12500 | Yearly MF Central call budget |
| `mfc.quota.reserve` | int (min 0) | 500 | Calls held back |
| `mfc.quota.year_start` | month-day | `01-01` | Budget year start |
| `mfc.quota.warn_levels_pct` | percent list | [70, 90] | Warning thresholds |
| `mfc.quota.member_period_days` | int | 30 | Per-member pull window |
| `mfc.quota.member_pulls` | int | 2 | Pulls per member per window |
| `mfc.quota.family_pulls_per_month` | int | 6 | Family pulls per month |
| `xray.exposure_pct` | decimal 0-100 | 0.1 | Fund X-ray exposure threshold |
| `xray.corporate_actions` | list | [] | Corporate-action adjustments |
| `xray.change_pct` | decimal 0-100 | 0.25 | X-ray "change" threshold |
| `xray.highlight_pct` | decimal 0-100 | 1 | Stock highlight threshold |
| `xray.highlight_sector_pct` | decimal 0-100 | 2 | Sector highlight threshold |
| `admin.session_idle_minutes` | int 1-1440 | 30 | Admin idle timeout |
| `admin.session_max_hours` | int 1-24 | 8 | Admin session maximum |
| `admin.invite_expiry_days` | int 1-365 | 7 | Admin invite lifetime |
| `admin.flag_approval_max_hours` | int 1-8760 | 24 | How long a flag proposal stays approvable |
| `journal.overlap_rise_pct` | decimal 0-100 | 10 | Journal "worth noting" overlap rise |
| `journal.stock_line_pct` | decimal 0-100 | 5 | Journal stock-line threshold |
| `journal.silence_months` | int | 12 | Months before a silence prompt |
| `privacy.due_days` | int 1-90 | 30 | Days to action a privacy request |
| `contacts.register_short_pct` | int 1-100 | 80 | Contact register short-list threshold |
| `freshness.amber_days` / `freshness.red_days` | int 1-3650 | 30 / 35 | Folio data freshness colours |
| `reminders.day_of_month` | int 1-31 | 10 | Monthly reminder day |
| `reminders.weekly_cap` | int 0-7 | 1 | Reminder emails per week |
| `overview.small_holding_pct` | decimal 0-100 | 2 | "Small holding" cut-off |
| `vault.storage_mb` | int | 500 | Per-user Vault quota |
| `vault.upload_max_mb` | int | 10 | Largest Vault upload (Caddy limit is 30 MB) |
| `vault.request_overdue_hours` / `vault.request_expire_hours` | int | 24 / 72 | Statement-request timers |
| `vault.held_cas_hours` | int 1-24 | 24 | Hold time for a held CAS |
| `vault.sender_allow_list` | domain list | camsonline.com, kfintech.com, nsdl.co.in, cdslindia.com | Allowed forwarding senders |
| `vault.inbox_per_hour` | int | 30 | Forwarding rate limit |
| `vault.registrar_by_amc` | map AMC to `cams`/`kfintech` | {} | Registrar per AMC |
| `notify.quiet_from` / `notify.quiet_until` | time (IST) | 21:00 / 08:00 | Notification quiet hours |
| `debt.computed_min_coverage` | decimal 0-1 | 0.6 | Minimum coverage to show a computed debt number |
| `debt.peer_min_funds` | int 1-1000 | 6 | Minimum funds for a peer median |
| `debt.stale_nav_days` | int 1-3650 | 30 | Days before a fund NAV counts as stale |
| `risk_free.series` | str | `tbill_91d` | Benchmark series used as risk-free rate |
| `risk_free.max_age_days` | int 1-3650 | 10 | Oldest T-bill point still used |
| `explore.score_visible` | bool | false | Show the Explore score |
| `explore.rank_visible.home` / `.category` / `.screener` / `.compare` / `.fund_page` | bool | false | Show ranks on each Explore surface |
| `explore.gap_repair_done` | bool | false | One-off marker for the history gap repair |
| `explore.backfill_min_depth` | int 1-1000 | 60 | Minimum NAV history depth for backfill |
| `tax.turning_long_term_days` | int 1-180 | 60 | "Turning long-term" reminder window |
| Family `exit_load.<scheme>` | `{"none": true}` or `{"pct": "<0-5>", "days": 1-1095}` | `{"none": true}` | Exit load per scheme |
| Family `scenario.<name>` | decimal -100 to 100 | per key | Scenario assumptions (`services/analytics/scenario_assumptions.py`) |
| Family `classifier.override.<scheme>` | str (JSON) | none | Approved dated fund-classification overrides (`services/classifier_overrides.py`) |

### 8.2 Read-time defaults with no Admin editor (`KNOWN_SETTING_KEYS`)

These keys have code defaults in `backend/app/services/settings.py` and are read with `get_setting`, but the code does **not** register them
as Admin-editable specs, so the Settings page would refuse them as `unknown_setting`. A change today needs a direct database row. (See section 13.)

| Key | Default | Used by |
|---|---|---|
| `gold.making_pct.jewellery` / `.coin` / `.bar` | 12 / 3 / 1 percent | gold cost estimate, `api/gold.py` |
| `gold.purity_factor.22k` / `.18k` / `.14k` | 0.916 / 0.750 / 0.585 | gold valuation, locker |
| `gold.anchor_warn_days`, `gold.anchor_low_confidence_days`, `gold.anchor_stop_days` | 45 / 60 / 120 days | metal rate engine confidence |
| `gold.min_clean_etfs` | 3 | metal rate engine |
| `gold.unit_break_factor` | 3 | metal rate engine |
| `gold.median_outlier_pct`, `gold.spread_alert_pct`, `gold.outlier_mad_k`, `gold.outlier_floor_pct`, `gold.outlier_max_trim_pct` | 3 / 0.30 / 3.5 / 0.10 / 20 | metal rate outlier rules |
| `gold.stale_business_days` | 3 | holdings reader staleness |
| `metal.rate_chain` | `["etf_nav_derived", "admin_manual"]` | metals provider order |
| `assets.xirr_valuation_max_age_months` | 12 | asset XIRR valuation age |
| `re.index_estimate_enabled` | true | property index estimate |
| `re.value_nudge_months`, `re.reminder_repeat_months` | 12 / 6 | property reminders |
| `re.nhb_link_ratio_by2018_to_by2024` | none | NHB base-year link ratio |
| `reminders.family_weekly_cap` | 1 | platform reminder cap |
| `reminders.sgb_maturity_days`, `reminders.loan_balance_months` | 60 / 6 | asset reminders |
| `facts.stale_months` | 6 (inline default; not in the table above) | `services/import_/unknown_reasons.py` |

## 9. Feature flags kept in the database

Table `feature_flags`: one column of values per environment (`local`, `staging`, `production`), each row approved, with an optional allow-list of account ids
that gets a flag on early. A flag with no row is off. The Admin Flags page can change only the **current** environment, and not `local`. Staging changes by
`flags.edit_staging` take effect at once; production changes need `flags.edit_production` (Owner) and approval, and there is a production kill switch.

| Flag key | Read by customer code? | Effect |
|---|---|---|
| `mfcentral` | Yes (`api/auth.py /auth/me`, import and MF Central routes) | MF Central pull |
| `vault_forwarding` | Yes (Vault inbox routes, `/auth/me`) | Vault email forwarding section |
| `scenario_hypotheticals` | Yes (`scenario_flags.py`) | Hypothetical scenarios; falls back to env `SCENARIO_HYPOTHETICALS_ENABLED` if no row exists |
| `gold` | Yes (`flag_gate.require_gold` returns 404 when off; `/auth/me`) | Whole Gold module (18+ routes) |
| `real_estate` | Yes (`flag_gate.require_real_estate`; `/auth/me`) | Whole Real Estate module |
| `assets.minors_enabled` | Yes (assets owners service) | Minors as asset owners |
| `tutorial_links` | No backend reader found | Listed in Admin only |
| `monthly_reminder_email` | No backend reader found | Listed in Admin only |
| `news` | No backend reader found | News is gated by env `NEWS_ENABLED`, not this flag |
| `nse_symbol_fill` | No backend reader found | The fill job is gated by env `NSE_SYMBOL_FILL_ENABLED` |

`/auth/me` returns only an allow-list of flags to the front end (`mfcentral`, `vault_forwarding`, `gold`, `real_estate`).

## 10. Secrets: rules, key generation, rotation

Never commit a real `.env`, a key, a token or a password. Never paste secret values into documents, tickets or logs.

| Secret | Format and strength | Must differ from |
|---|---|---|
| `PAN_ENCRYPTION_KEY`, `PAN_LOOKUP_PEPPER`, `VAULT_MASTER_KEY`, `VAULT_HMAC_PEPPER`, `UNSUBSCRIBE_SECRET` | Base64 of exactly 32 random bytes (for example `openssl rand -base64 32`) | The Vault master key must differ from the PAN key and the Vault pepper |
| `ADMIN_HASH_PEPPER`, `ADMIN_WORKER_TOKEN`, `EXPORT_PASS_SECRET` | At least 32 characters with at least 8 distinct, random | Each must differ from every other string setting |
| `AUTH_GUARD_SECRET` | Long random string (`openssl rand -hex 32`) | Rotating it only resets the counters (harmless) |
| `DB_PASSWORD`, object-storage keys, `AWS_*` SES keys | Provider-issued | Object-storage keys are kept apart from the SES `AWS_*` keys |

Rotation notes:

- **Vault master key:** set the new key as `VAULT_MASTER_KEY` with a higher `VAULT_MASTER_KEY_VERSION`; put the old key in `VAULT_MASTER_KEY_PREVIOUS` with its version in
  `VAULT_MASTER_KEY_PREVIOUS_VERSION`; then run `backend/scripts/jobs/vault_rewrap_keys.py` to re-wrap documents; remove the previous key only when the job reports nothing left (verify in
  the script before relying on this).
- **PAN key and pepper:** no rotation tool exists in the code (verified by search); changing them makes stored PANs unreadable. Treat them as fixed.
- **Admin pepper:** changing it invalidates outstanding admin sign-in codes only.
- Keep an offline copy of `VAULT_MASTER_KEY` and the PAN keys; losing them loses the data they protect.
- The Caddy container receives only the three domain variables, never the secrets.
- Staging holds real household data, so the strict checks (export secret, admin config) run in every environment except local development.

## 11. Per-environment matrix

| Item | development | staging (LeapSwitch VM) | production |
|---|---|---|---|
| `ENVIRONMENT` | `development` (default) | `staging` | `production` |
| Database | SQLite file by default; Postgres for gate tests | PostgreSQL 16 in Compose | PostgreSQL (not yet deployed as a separate environment: see section 13) |
| OTP and email delivery | `stub` allowed (code echoed) | `EMAIL_DELIVERY_MODE=ses`; phone OTP stays `stub` (no SMS provider) | `stub` refused |
| API docs | on | off | off |
| `/dev/*` routes | on | on | 404 |
| PAN, Vault, unsubscribe keys | optional | required | required |
| `VAULT_STORAGE_BACKEND` | `local` ok | `s3` required | `s3` required |
| Admin settings (`ADMIN_*`) | optional | required | required |
| `EXPORT_PASS_SECRET`, `EXPORT_API_ORIGIN` | optional | required (https) | required (https) |
| `AUTH_GUARD_SECRET` | optional | required in practice | required (start-up refuses without) |
| CAS storage | `local` | `s3` recommended; `local` only warns | `s3` |
| `NEWS_ENABLED` | off | set `true` | set per decision |
| Feature flags | read per environment column | staging column | production column (Owner approval) |

## 12. Not built / deferred

- No real SMS provider: `OTP_DELIVERY_MODE` has only `stub`.
- No Content-Security-Policy header yet (Caddyfile comment).
- Vault email forwarding is optional and off until the inbound bucket, queue and domain are set (`vault_forwarding` flag plus the three `VAULT_INBOUND*` / `VAULT_INBOX_DOMAIN` variables).
- No rotation tool for the PAN key and pepper.
- No Admin editor for the gold, real-estate and reminder keys in section 8.2.
- No separate production environment configuration exists in the repository (no production `.env` template or Compose file); only the LeapSwitch staging stack and the earlier AWS staging Terraform are present.

## 13. Open questions and code-versus-doc conflicts

| # | Finding | Evidence | Action |
|---|---|---|---|
| 1 | Comments in `config.py` still describe AWS (Secrets Manager, ECS Fargate, "S3-backed FileStorage not built"). The S3 backend exists (`S3FileStorage`) and staging runs on the VM | `backend/app/config.py`, `app/main.py` (`_warn_if_local_file_storage_in_non_dev` message) | Comment clean-up in code (not done in this lane) |
| 2 | Flags `tutorial_links`, `monthly_reminder_email`, `news`, `nse_symbol_fill` are listed in Admin but no backend code reads them; the real gates are env variables or none | grep of `backend/app` | Owner to confirm whether to remove or wire them |
| 3 | `gold.*`, `re.*`, `metal.rate_chain`, `assets.*`, `reminders.family_weekly_cap`, `reminders.sgb_maturity_days`, `reminders.loan_balance_months`, `facts.stale_months` have read-time defaults but no Admin spec, so cannot be changed from the Settings page | `services/settings.py` vs `services/admin/settings_admin.py` | Owner to confirm whether they should be Admin-editable |
| 4 | `infra/modules/backend` task definition lacks the Vault, admin, export, unsubscribe and auth-guard variables the app now requires | `infra/modules/backend/main.tf` | Treat the AWS stack as stale unless revived |
| 5 | `.env.example` omits several optional variables (section 5.1) | `deploy/leapswitch/.env.example` | Add when the deploy docs lane updates it |
| 6 | The admin host name `admin.unifolio.in` is hard-coded in the Caddyfile, while other hosts use variables | `deploy/leapswitch/Caddyfile` | Note only |
| 7 | Where production will run, and its `.env`, is not recorded in the repository | none found | Owner |
| 8 | Vault key re-wrap procedure steps are inferred from the config checks and the job name; the script was not read end to end | `scripts/jobs/vault_rewrap_keys.py` | Verify before a real rotation |
