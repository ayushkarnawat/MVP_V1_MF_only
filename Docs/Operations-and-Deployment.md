# Operations and Deployment

**Status:** Current. **Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic head 0099).
**Sources:** `deploy/leapswitch/` (compose, Caddyfile, crontab, scripts), `backend/app/config.py`,
`backend/app/main.py`, `.github/workflows/ci.yml`, the dated deploy guides and records in `Docs/orchestration/`.
Related references: `Docs/Configuration-Reference.md` (every setting), `Docs/Background-Jobs-Reference.md`
(every job), `Docs/Testing-Strategy.md`, `deploy/leapswitch/README.md` (file-by-file reference).

> No production environment has been built or deployed. The only live environment is **staging**, on one
> LeapSwitch/CloudPe VM. "Production readiness" (IP allow-list, SMS vendor, penetration test, backup encryption,
> go-live date) is an open item list in `Docs/orchestration/2026-12-15-everything-left.md`.

## 1. Environments

| Environment | Where | Serves | State |
|---|---|---|---|
| Local development | Developer laptop; SQLite (`backend/unifolio_dev.db`) or Docker Postgres; `ENVIRONMENT=development` | `npm run dev` (Vite), `uvicorn app.main:app --reload`. API docs (`/docs`) exist only here. | Current |
| CI | GitHub Actions `ci.yml` (on pull requests and pushes to `main`) | Two jobs: `backend-fast` (`pytest -m "not postgres"`) and `backend-postgres` (`pytest -m postgres` against a Postgres 16 service). No front-end job. | Current |
| **Staging** (the only deployed environment) | One CloudPe VM `a.gp1.16g` (host `unifolio-staging-1`), Docker Compose | See section 2 | Live, runs tag `qa-fixes-rc2` |
| Earlier AWS staging | `ap-south-1` ECS Fargate + RDS + ALB + EventBridge, Terraform in `infra/` | Historical. Cost-reduced 1 Oct 2026, then replaced by the VM. Whether any resource still runs is unverified. | Historical |
| Production | Not built | The branch name `production` exists on origin; nothing is deployed from it | Not started |

Decision history for the move from AWS to the VM: `decisions.md` (Oct 2026 entries), `Docs/orchestration/leapswitch-staging-plan.html`.

## 2. Staging hosts, DNS and routing

| Host name | What it serves | Notes |
|---|---|---|
| `ls-redesign.unifolio.in` | The web app (static bundle `frontend/dist`) | The link testers use. `FRONTEND_BASE_URL` points here. `noindex`. |
| `ls-staging-api.unifolio.in` | The API (Caddy to `backend:8000`) | `VITE_API_BASE_URL` of both bundles. Request body limit 30 MB. |
| `admin.unifolio.in` | The Admin console (separate bundle `frontend/dist-admin`, `admin.html`); `/admin/api/*` proxied to the backend | `noindex`, framing denied. |
| `ls-staging.unifolio.in` | Formerly the main link | No longer answers (404, owner decision). |

DNS: the `unifolio.in` zone was put in Route 53 during the AWS phase (whether it is still there is unverified); the host names point at the VM's
floating IP. TLS is automatic Let's Encrypt via Caddy. The VM's public interface and IP changed once
(9 Nov 2026 incident); always SSH by **host name**, from WSL, never by IP: `Docs/orchestration/2026-11-09-runbook-staging-network-and-access.md`.
A timeout (not "refused") on SSH while HTTPS works means the CloudPe Security Group IP allow-list is missing your address.

## 3. VM layout and Docker Compose

Compose project `leapswitch` (`deploy/leapswitch/docker-compose.yml`):

| Service | Image | Role | Limits |
|---|---|---|---|
| `postgres` | `postgres:16-alpine` | Primary database, volume `pgdata`, `shm_size: 1gb` (needed for parallel queries in the Explore metrics job) | `shared_buffers=768MB`, `work_mem=16MB` |
| `backend` | `leapswitch-backend:latest` (built from `backend/Dockerfile`) | FastAPI, `uvicorn --workers 3`, runs the startup registry sync | none |
| `worker` | same image | `app.worker_server`: receives analytics-recompute dispatches from the backend over the compose network (`ANALYTICS_DISPATCH_MODE=worker_container`) and runs them as subprocesses | 3 GB, 1 CPU, 3 concurrent recomputes |
| `caddy` | `caddy:2-alpine` | HTTPS, static hosting of three bundles (main, redesign, admin), reverse proxy | none |

On the VM: main clone `/opt/unifolio`; deploy worktree `/opt/unifolio-redesign` (all deploys run from here); `.env` in
`deploy/leapswitch/` (root-only); `/var/lib/unifolio` (file store, read-only in containers); `/var/lib/unifolio-deploy`
(deploy record); data disk `/srv/data`; 4 GB swap. Disk is the tight resource (about 29 GB, 8 to 12 GB free after a release);
a deploy needs 10 GB free for a backend rebuild and refuses below that. Resize runbook: `Docs/orchestration/2026-10-29-vm-disk-resize-runbook.md`.

## 4. The deploy flow (what the scripts do)

Every release is deployed from a **tag**, by the manager's Claude, following a dated deploy guide. Scripts, in order of use:

1. `backup.sh`: database backup before anything else (this is the database rollback).
2. In `/opt/unifolio-redesign`: create a bookmark branch (`before-<release>`), check out the tag, tag the running image `leapswitch-backend:before-<release>`.
3. If the release has migrations: rehearse on a copy of the staging database, then `sudo docker compose run --rm -T backend alembic upgrade head </dev/null`.
4. `deploy-redesign.sh --full` (backend, worker, both bundles, Caddy as needed). It builds the backend only when `backend/` changed, tags the previous image `:previous`, builds the bundles, runs `docker compose up -d`, prunes build cache.
5. Checks: `/health` 200 on the API, app and admin 200, no tracebacks in the backend log, `alembic current` equals the expected head, then the release-specific data jobs and checks in the guide.
6. A deploy record is written to `Docs/orchestration/<date>-staging-deploy-record-<release>.md` listing exactly what differed from the guide.

The registry sync at start-up (`_initialize_admin_registry` in `backend/app/main.py`) writes the job catalogue and the
watcher rows into the database, so a new job appears in the Admin console without a hand-written SQL step.

Rules that every guide carries (from `Docs/orchestration/deploy-guide-standing-lessons.md`, 20+ lessons): one command at a time,
`sudo docker compose` with `</dev/null` on `run` and `exec`, never print `.env` values, never delete or move `/opt/unifolio`,
never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked, mask e-mail addresses in pasted output, stop (do not loop) on
a repeated 429 from an outside source, and re-check expected counts and the AMFI cache after loading data.

## 5. Migrations procedure

- Alembic lives in `backend/alembic/` (head **0099** `stamp_duty_rule_source`). Linear history; numbers are assigned at merge time, never in plans.
- Local: `alembic upgrade head` from `backend/`. New migration: `alembic revision --autogenerate -m "<message>"` then read the result by hand.
- Staging: always after a backup; rehearse on a throw-away copy first (upgrade, downgrade one step, upgrade again must all exit 0). Postgres-only tests run first (section 8).
- The old image keeps running against the new schema only for the seconds between the migration and the container swap; guides stop old tasks or accept that window explicitly. Destructive migrations (for example 0053 dropping `users.primary_goal`, 0097 dropping `fund_scores`) ship one release after the code stops using the column or table.
- Partitioned tables (`transactions`, `price` history, NAV history): next year's partitions must exist by January; the job `partition-guard-yearly` runs daily in December and alerts if they are missing.

## 6. Secrets and configuration (names only)

Secrets live in the VM `deploy/leapswitch/.env` (root-only, `chmod 600`), never in git. The authoritative list is
`deploy/leapswitch/.env.example`; meanings and defaults are in `Docs/Configuration-Reference.md`. Groups:

| Group | Names |
|---|---|
| Database | `DB_USERNAME`, `DB_PASSWORD`, `DB_NAME` |
| Hosts and bundles | `LS_FRONTEND_DOMAIN`, `LS_API_DOMAIN`, `LS_REDESIGN_DOMAIN`, `MAIN_/REDESIGN_/ADMIN_FRONTEND_DIST`, `FRONTEND_BASE_URL`, `ALLOWED_ORIGINS`, `ENVIRONMENT` |
| Admin | `ADMIN_ORIGIN`, `ADMIN_HASH_PEPPER`, `ADMIN_WORKER_TOKEN`, `ADMIN_IP_ALLOWLIST` |
| Encryption and signing | `PAN_ENCRYPTION_KEY`, `PAN_LOOKUP_PEPPER`, `VAULT_MASTER_KEY` (+ `_VERSION`), `VAULT_HMAC_PEPPER`, `UNSUBSCRIBE_SECRET`, `AUTH_GUARD_SECRET`, `EXPORT_PASS_SECRET`, `EXPORT_API_ORIGIN` |
| Sign-in | `GOOGLE_OAUTH_CLIENT_ID` |
| E-mail | `EMAIL_DELIVERY_MODE` (`ses`), `SES_FROM_EMAIL`, `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` (SES-only credentials), `OPS_ALERT_EMAIL` |
| Object storage (CloudPe) | `OBJECT_STORAGE_ENDPOINT_URL`, `_REGION`, `_ACCESS_KEY`, `_SECRET_KEY`, `_FORCE_PATH_STYLE`; bucket names `CAS_FILES_BUCKET_NAME`, `VAULT_STORAGE_BUCKET_NAME`, `BACKUP_BUCKET_NAME`; backends `CAS_FILE_STORAGE_BACKEND`, `VAULT_STORAGE_BACKEND` |

Start-up refuses to run (outside `development`) without `EXPORT_PASS_SECRET` (at least 32 characters, 8 distinct) and
`EXPORT_API_ORIGIN`, and requires `FRONTEND_BASE_URL` to be HTTPS. Phone OTP delivery is still `stub` (`OTP_DELIVERY_MODE`): no
SMS provider is wired. Handling of the secrets file on the owner's machine: `Docs/orchestration/2026-12-16-secrets-protection-step-by-step.md`.
Security status and plan: `Docs/orchestration/2026-12-14-security-status-and-plan.md`.

## 7. Scheduled jobs, cron and monitoring

- **Scheduler:** plain VM cron (root crontab, `CRON_TZ=Asia/Kolkata`) installed from `deploy/leapswitch/crontab.leapswitch` (52 active lines, 47 of them application jobs through `run-job.sh`). It replaced the 11 AWS EventBridge schedules. The five-job daily batch window is 05:40 to 06:35 IST; analytics recompute runs at 06:30. `vault-inbox-worker` is commented out while `VAULT_INBOUND_QUEUE_URL` is empty. The full job list with schedules, owners and alert tokens: `Docs/Background-Jobs-Reference.md`.
- **Run record:** every job run is written to the job-run tables (`job_registry`, run rows) by `record_job.py` / `record-wrap.sh`; the catalogue is `backend/app/services/admin/job_catalog.py`. The job `watch-missed-runs` (every 15 minutes) compares expected against recorded runs and e-mails when a job did not run or ran late.
- **Alerts:** `run-job.sh` e-mails `OPS_ALERT_EMAIL` on non-zero exit and when output contains a job-level `*_ALERT` token (list inside the script; a new token must be added there). `check-memory.sh` (batch window), `check-disk.sh` (80% used, 09:00 and 18:00) and `backup.sh` failure use the same SES path.
- **Digests:** `nav-digest.sh` mails the day's NAV lines at 14:10 IST. NAV log: `/var/log/unifolio-nav.log` (rotated).
- **Admin console** (`admin.unifolio.in`): Today, Jobs (run history, drift between the installed crontab and the repo's), System (host stats every 15 minutes: disk, memory, deployed commit), Quality, Sources, Reference data, Users, Audit (hash-chained; `admin-audit-verify-daily` checks the chain at 02:20), E-mail log, Settings and flags. Operating guide: `Docs/orchestration/2026-12-14-admin-owner-guide.md`; product spec: `Docs/PRDs/PRD-15-*.md`.
- **Health:** `GET /health` on the API (also `Docs/API-Reference.md`).

## 8. Backups, restore and disaster recovery

| Item | Fact |
|---|---|
| What is backed up | The Postgres database, as a gzip `pg_dump` (about 200 to 215 MB in Dec 2026) |
| When | 01:00 IST nightly (`backup.sh` through `record-wrap.sh`), plus by hand before every deploy |
| Where | CloudPe object-storage bucket `BACKUP_BUCKET_NAME`, prefix `postgres/`, file `unifolio-<UTC timestamp>.sql.gz` |
| Retention | 7 days (older dumps are deleted by the same script) |
| Restore | `sudo ./scripts/restore.sh <dump.sql.gz>`: drops and recreates every table. Owner's yes only. |
| Not covered | Block-volume snapshots (CloudPe scheduling unconfirmed), Vault and CAS file buckets (object storage, not dumped), `.env` (kept by the owner), backup encryption (open item) |
| Recovery point | Up to 24 hours (nightly) unless a pre-deploy backup is newer |
| Recovery time | Not measured end to end; a restore test was run in Phase 6 of the staging plan (unverified outcome here) |
| Full rebuild | `bootstrap-vm.sh`, clone, `.env`, `deploy.sh`, restore a dump, `alembic upgrade head` if the dump is older than the code, `crontab crontab.leapswitch` |
| Code rollback | `rollback.sh` (backend image only) or `git checkout` of the previous tag plus a front-end rebuild |
| Database rollback | `alembic downgrade <previous head>` where the migration allows it; otherwise restore the pre-deploy dump |

## 9. E-mail, storage and outside services

- **E-mail:** Amazon SES (`EMAIL_DELIVERY_MODE=ses`); Postmark was used briefly and removed. Bounce feedback arrives through an SNS topic (`SES_FEEDBACK_TOPIC_ARN`). All operational mail goes to `OPS_ALERT_EMAIL`.
- **Object storage:** CloudPe S3-compatible storage with path-style addressing; multipart upload is refused by the provider, so upload tools must use single PUT (`backup.sh` sets this). Buckets: backups, Vault documents, CAS files (CAS PDFs kept 30 days then expired by `cas-file-expiry-daily`), and a disclosure archive (`Docs/orchestration/2026-12-14-disclosure-archive-bucket-steps.md`). Whether Vault and CAS storage are switched to the bucket or still `local` on staging is per-`.env` (not recorded in the repo).
- **Outside data sources** (AMFI, NSE, mfapi.in, RBI, AMC factsheets and disclosures, news): see `Docs/Background-Jobs-Reference.md`. AMFI throttles the VM (HTTP 429) on the expense-ratio pull; fix is scheduled for the next release.
- **Export printing:** PDF reports are rendered by a headless Chromium inside the backend container (`backend/app/services/export/`); it needs `EXPORT_API_ORIGIN` reachable from the container and enough `/dev/shm`. A diagnosis script exists (`backend/scripts/diagnose_export_pipeline.py`).

## 10. Runbooks index

| Need | Document |
|---|---|
| First deploy on the VM, step by step | `Docs/orchestration/leapswitch-staging-deploy-guide.md` |
| VM plan, sizing, decisions, AWS fallback | `Docs/orchestration/leapswitch-staging-plan.html` |
| Day-to-day staging runbook | `Docs/orchestration/2026-10-15-leapswitch-staging-runbook.md` |
| SSH, network, access pre-flight | `Docs/orchestration/2026-11-09-runbook-staging-network-and-access.md` |
| Disk resize | `Docs/orchestration/2026-10-29-vm-disk-resize-runbook.md` |
| Lessons every deploy guide must carry | `Docs/orchestration/deploy-guide-standing-lessons.md` |
| Latest deploy guide and record | `Docs/orchestration/2026-12-17-staging-deploy-guide-qa-round2.md`, `2026-12-17-staging-deploy-record-qa-fixes.md` |
| Fund-house factsheets imported by hand | `Docs/orchestration/2026-11-19-by-hand-imports-runbook.md` |
| CA Excel export | `Docs/orchestration/2026-11-02-ca-excel-runbook.md` |
| Fidelity harness (screen comparison) | `Docs/orchestration/2026-12-01-fidelity-harness-runbook.md` |
| Admin console operation | `Docs/orchestration/2026-12-14-admin-owner-guide.md` |
| Secrets handling, security | `2026-12-16-secrets-protection-step-by-step.md`, `2026-12-14-security-status-and-plan.md` |
| Historical AWS path | `Docs/orchestration/ses-terraform-deploy-runbook.md`, `aws-phase3/4-*` handoffs, `AWS Readiness/` (all Historical) |

## 11. Release tagging convention and tag list

Releases are frozen as **annotated git tags named `<line>-rc[<n>]`** ("release candidate"). A tag is the unit that is tested,
reviewed and deployed; a fix after a deploy gets the next number. A deploy guide names the tag and its full hash and stops if the hash differs.
Alembic head at a tag is read from `backend/alembic/versions` at that tag.

| Tag(s) | Date | Alembic | Meaning |
|---|---|---|---|
| `cr-run-1-done` .. | 31 Oct 2026 | 0052 | Change-requests release runs (13 change requests: Head of Family, 79-index benchmark registry, valuation rule, book value from NSE filings) |
| `ui-s0-done` .. `ui-s6-done` | 3 Nov | 0053 | UI round 2 stages S0 to S6 (six life goals, add-as-family, benchmark label) |
| `m1-rc` | 19 Nov | 0054 | Milestone 1: sign-up/sign-in journey (Batch B, auth guard), holdings hygiene (C), audit script (L) |
| `m2-rc`, `m2b-rc` | 20 Nov | 0054 | Milestone 2: number fixes (A), benchmark checklist and graph (D) |
| `m3-rc` | 23 Nov | 0054 | Milestone 3: shell, Batches K, F, E |
| `m4-rc` | 24 Nov | 0054 | Milestone 4: PDF export (Batch I) and floating CAMS checklist |
| `xr-rc`, `qa-rc`, `qa4-rc`, `qa5-rc` | 25-26 Nov | 0054 | QA-round patches (visual pass, Head of Family B/C/D, look gate); exact per-tag split in `Docs/orchestration/2026-11-26-staging-deploy-record-qa5.md` |
| `mf-rc`, `mf-rc2` .. `mf-rc6` | 3-14 Dec | 0069 (rc6: 0071) | MF new-features release (Vault, Tax, Journal, Admin console, reminders, contacts, notifications, folio health); rc3 to rc6 add fixes and debt |
| `debt-rc`, `debt-rc2`, `debt-rc3` | 5-10 Dec | 0071 | Debt Explorer |
| `explore-rc` .. `explore-rc5`, `explore-data-rc4`, `explore-history-rc4`, `explore-perf-rc4` | 8-15 Dec | 0083 | Explore (fund search, lists, screener, compare, watchlist), index archives, holdings history reader, speed fix |
| `sv2-rc` .. `sv2-rc5` | 9-15 Dec | 0084 | Fund Scorer V2 (monthly job on the 22nd) |
| `sv2-retire-rc` .. `sv2-retire-rc4` | 9-15 Dec | 0097 | Retirement of Scorer V1 (migration 0085 in the first, 0097 drops `fund_scores` in the last) |
| `gre-rc` .. `gre-rc5`, `gre-notices-rc4` | 11-15 Dec | 0096 | Gold and Real Estate (migrations 0085 to 0096), RBI notices parser fix |
| `admin-rc7` | 15 Dec | 0083 | Admin console fixes (ad-blocker class rename, search, Settings buttons) |
| `gold-spread-rc6`, `gold-dispersion-rc7` | 15-16 Dec | 0097 | Gold rate engine fixes |
| `vault-withdraw-rc7`, `tax-d3d4-rc7`, `tests-clean-rc7` | 16 Dec | 0097 | Vault consent withdrawal, Tax rules admin page and partial totals, test clean-up |
| `staging-rc8` | 16 Dec | 0097 | Merge of rc7 lines; deployed 16 Dec |
| `qa-fixes-rc1` | 17 Dec | 0099 | QA round-1 fixes (migrations 0098 admin reminders, 0099 Maharashtra stamp-duty rule source); deployed 17 Dec |
| **`qa-fixes-rc2`** = `36a7d8f1` | 17 Dec (deployed 18 Dec) | **0099** | QA round-2 fixes, 22 items, PIN directory data. **Current staging.** No migration. |

## 12. Open operations items (from the latest records)

- Expense-ratio (TER) pull blocked by AMFI 429 from the VM; the November and December ratios are still the 1 Oct figures; Scorer rankings rebuild waits on it.
- Fund-house factsheet access: ten houses need a monthly hand import; no alert existed for a skipped month before Run 2 (see `DEFERRED_FEATURES.md`, item 1).
- Holdings-history backfill: dry runs done for 51 fund houses, no committed run yet.
- Backup encryption, IP allow-list, SMS provider, penetration test, go-live date: not done.
- Postgres-only test run on staging data after Debt and Scorer: six known failures were cleared; 117 of 117 Postgres tests passed on 18 Dec.
- Whether AWS resources from the earlier path still exist or cost money: unverified.
