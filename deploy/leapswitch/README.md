# LeapSwitch/CloudPe VM deploy (the current staging host)

**Status:** Current. **Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099).
The operating overview for the whole system is `Docs/Operations-and-Deployment.md`; this file is the
quick reference for the files in this folder.

This folder is the plain-VM stack that runs Unifolio on one `a.gp1.16g` CloudPe VM (16 GB RAM, one
data disk). It is the host that today serves every environment link. The AWS Terraform path in `infra/`
is the earlier staging path and is **historical** (see "AWS" at the bottom). Nothing in this folder touches AWS.

Background and decisions: `Docs/orchestration/leapswitch-staging-plan.html`. Step-by-step first deploy:
`Docs/orchestration/leapswitch-staging-deploy-guide.md`. Lessons from every deploy:
`Docs/orchestration/deploy-guide-standing-lessons.md` (read before writing any new guide).

## Layout of this folder

| Path | What it is |
|---|---|
| `docker-compose.yml` | Compose project `leapswitch`: `postgres` (16-alpine, `shm_size: 1gb`, tuned `shared_buffers=768MB`), `backend` (3 uvicorn workers), `worker` (same image, `app.worker_server`, 3 GB / 1 CPU cap, runs analytics recompute jobs), `caddy` (HTTPS, reverse proxy, static hosting). Volumes: `pgdata`, `caddy_data`, `caddy_config`. |
| `Caddyfile` | Four site blocks: main frontend (`LS_FRONTEND_DOMAIN`), API (`LS_API_DOMAIN`, 30 MB request limit, proxies to `backend:8000`), redesign link (`LS_REDESIGN_DOMAIN`, the link testers use), and `admin.unifolio.in` (own bundle from `/srv/frontend-admin`, proxies `/admin/api/*` to the backend). Security headers (HSTS, nosniff, referrer policy) on every site; `no-cache` on the HTML pages only; `X-Robots-Tag: noindex` on the redesign and admin sites. No Content-Security-Policy yet. |
| `.env.example` | Names of every value the VM `.env` needs (database, host names and bundle paths, admin, Vault, export, PAN keys, auth guard, SES, object storage, backup bucket). Copy to `.env` on the VM, `chmod 600`, root-owned. Never commit the real file. Meaning of each setting: `Docs/Configuration-Reference.md`. |
| `crontab.leapswitch` | The whole job schedule (about 60 lines; IST via `CRON_TZ=Asia/Kolkata`). Jobs run through `run-job.sh`. Full job list: `Docs/Background-Jobs-Reference.md`. |
| `journal-job-registry.sql` | One-off SQL that registered the Journal job in `job_registry` (historical; the registry now syncs itself at start-up from `backend/app/services/admin/job_catalog.py`). |
| `logrotate.unifolio-nav` | Rotation for `/var/log/unifolio-nav.log`. Installed once by hand as root: `cp deploy/leapswitch/logrotate.unifolio-nav /etc/logrotate.d/unifolio-nav`. |
| `scripts/` | See the table below. |
| `tests/test-deploy.sh`, `tests/test-run-job.sh` | Offline shell tests for the deploy helpers and `run-job.sh`. Run: `sh tests/test-deploy.sh` and `sh tests/test-run-job.sh` from this folder. |

## Scripts

| Script | Purpose |
|---|---|
| `bootstrap-vm.sh` | One-shot, re-runnable base setup of a fresh VM as root: mounts the data disk (`/dev/vdb` at `/srv/data`), 4 GB swap, unattended upgrades. Run once before the first deploy. |
| `deploy.sh` | Builds the backend image only when `backend/` changed since the last deployed commit (record: `/var/lib/unifolio-deploy/last-backend-commit`; `--rebuild-backend` forces it). Warns when free disk is low (10 GB needed for a rebuild, 1 GB otherwise; `--force` to continue without a terminal). Tags the image that was running as `leapswitch-backend:previous` before replacing it. Snapshots the crontab, syncs the admin job registry, builds both front-end bundles (`dist`, `dist-admin`) in a `node:20-alpine` container with `VITE_API_BASE_URL` and `VITE_GOOGLE_OAUTH_CLIENT_ID` baked in, runs `docker compose up -d`, then prunes images and build cache (keeps 3 GB). **It does not run Alembic.** Migrations are a separate, explicit step in every deploy guide. |
| `deploy-redesign.sh` | The deploy command in use. Run from the VM worktree `/opt/unifolio-redesign` only. No flag: front end only. `--caddy`: also recreate Caddy (Caddyfile or `.env` domain change). `--full`: backend and worker too (delegates to `deploy.sh`). `--rebuild-backend`, `--force` as above. |
| `lib-deploy.sh`, `lib-record.sh` | Shared helpers (disk check, "did backend change", running-image lookup, deploy-state record). |
| `rollback.sh` | Points `leapswitch-backend:latest` back at `:previous` and restarts backend and worker; refuses when `:previous` equals the running image. Does **not** roll the database or the front-end bundle back. |
| `backup.sh` | Nightly logical `pg_dump` (gzip) to the CloudPe object-storage bucket `BACKUP_BUCKET_NAME`, prefix `postgres/`, through an `aws` CLI profile named `cloudpe` (multipart threshold raised to 5 GB, because CloudPe storage refuses multipart uploads). 7-day retention. Failure emails `OPS_ALERT_EMAIL`. |
| `restore.sh <dump.sql.gz>` | Destructive restore of a dump into the running Postgres. Only with the owner's yes. |
| `clean-db.sh` | Wipes user-domain data, keeps reference/platform data. For fresh-signup test rounds. Only with the owner's yes. |
| `run-job.sh <name> <args>` | Runs one scheduled job with `docker compose run`, one run per job at a time, records the run (`record-wrap.sh`), and emails `OPS_ALERT_EMAIL` on a non-zero exit or when the output contains one of the job-level alert tokens (`*_ALERT` list inside the script). |
| `job-minutes.txt` | Time limits for jobs launched by `run-job.sh`, in `<job name> <minutes>` form. Each is three times the catalogue's `expected_minutes`, including the disabled Vault inbox worker for when it is enabled. Unknown names use 90 minutes. The job runs inside the container as `timeout --kill-after=60 <minutes>m python ...`; recording and alert helper commands keep their existing behaviour. A timeout exits 124 and sends one failure email. |
| `record-wrap.sh` | Records host-level jobs (backup, host stats) in the job registry even when the backend is down. |
| `nav-digest.sh` | 14:10 IST email of the day's `NAV_SUMMARY` / `NAV_PROBLEM` / `NAV_NOTE` lines from `/var/log/unifolio-nav.log` (subject says OK or ATTENTION). |
| `check-memory.sh` | Memory watch during the 05:40 to 06:35 batch window; alerts by email. |
| `check-disk.sh` | Alerts at 80% disk used, 09:00 and 18:00 IST. |
| `host-stats.sh` | Every 15 minutes: host CPU, memory, disk figures for the Admin console. |
| `snapshot-crontab.sh` | Saves a copy of the installed crontab (daily 09:00 and at every deploy) so the Admin drift view can compare installed against `crontab.leapswitch`. |

`OPS_ALERT_EMAIL` accepts comma-separated addresses for job failures, missed runs, source checks and the quietly
failing parts digest. The digest uses active owner admins when the setting is empty. Before Release 2, compare
catalogue `expected_minutes` against the last 30 days of `job_executions` and raise estimates that are too low;
update `scripts/job-minutes.txt` to three times those estimates.

## First-time setup on a new VM

1. Run `scripts/bootstrap-vm.sh` as root.
2. Clone the repo; `cd deploy/leapswitch`; `cp .env.example .env`; fill every value; `chmod 600 .env`.
3. Point DNS (floating IP) at the host names; Caddy fetches Let's Encrypt certificates on first request.
4. `sudo ./scripts/deploy.sh` (or `deploy-redesign.sh --caddy --full` from the worktree).
5. Migrations: `sudo docker compose run --rm -T backend alembic upgrade head </dev/null` (Alembic files are bind-mounted into the backend container, see `docker-compose.yml`).
6. `crontab crontab.leapswitch` after editing the `RUN=` style paths to match the clone location; install the logrotate file.
7. Create the first admin: `backend/scripts/admin_bootstrap.py` (see `Docs/orchestration/2026-12-14-admin-owner-guide.md`).

## VM layout (as deployed)

- Main clone `/opt/unifolio` (branch `feat/leapswitch-staging`) and the **redesign worktree**
  `/opt/unifolio-redesign` (branch `leapswitch-redesign`, reset to the release tag on each deploy).
  `/opt/unifolio-redesign/deploy/leapswitch/.env` is a link to the main clone's `.env`.
- **Never delete or move `/opt/unifolio`** (16 Dec 2026 incident: it is the checkout behind the live
  worktree and the target of the `.env` link; lesson 20 in the standing-lessons file).
- **Rule:** every backend/worker deploy runs from `/opt/unifolio-redesign` (it is a superset of
  staging); never from the main clone, or the Caddyfile loses blocks and the backend loses code.
- Stored files outside Docker: `/var/lib/unifolio` (mounted read-only into backend and worker),
  deploy record `/var/lib/unifolio-deploy`, logs `/var/log/unifolio-*.log`.
- The old link `ls-staging.unifolio.in` no longer answers (404, owner decision); testers use
  `ls-redesign.unifolio.in`; admin is `admin.unifolio.in`; API is `ls-staging-api.unifolio.in`.

## Re-deploying after a code change

Use the release's own staging deploy guide in `Docs/orchestration/` (latest: `2026-12-17-staging-deploy-guide-qa-round2.md`).
Short form, from `/opt/unifolio-redesign/deploy/leapswitch` with `sudo`: take a backup (`backup.sh`), check out the tag,
run Alembic if the release has migrations, `./scripts/deploy-redesign.sh --full`, then health checks.
Roll back code with `rollback.sh` (backend image) and a git checkout of the old tag plus a front-end rebuild.

## Resetting before a real-data test round

`sudo ./scripts/clean-db.sh` (needs the owner's yes). Reference and platform tables stay.

## AWS (historical path)

`infra/` holds the Terraform used for the earlier AWS staging (ECS, RDS, ALB, EventBridge, S3, SES) in
`ap-south-1`. It was cost-reduced on 1 Oct 2026 and then superseded by this VM; no document in the repo
shows it as the serving host after October 2026. `scripts/staging-state.sh minimal` and `scripts/clean-staging-db.sh`
in the repo root's `scripts/` belong to that path. Email still goes through Amazon SES (the AWS keys in `.env`
are SES credentials). Whether any AWS resource still exists or runs is **unverified** (ask the owner).
