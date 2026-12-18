# ADR-017: Scheduled jobs run from VM cron through `run-job.sh`, recorded in a job catalogue and watched for missed runs

**Status:** Accepted. Supersedes the mechanism of ADR-006 (EventBridge Scheduler + ECS Fargate `RunTask`) for the running environment; the job modules themselves are unchanged and still runnable as one-off tasks.
**Date decided:** 15 to 16 Oct 2026 (cron on the VM); 1 to 4 Dec 2026 (job recording, catalogue, missed-run watcher, Admin Jobs module).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
CloudPe has no managed scheduler or alarm service. AWS used 11 EventBridge schedules (`infra/modules/scheduler/main.tf`, IST timezone) plus a night-stop schedule. The VM needed the same behaviour, with failures visible to the owner.

## Decision
1. **Cron on the VM** (`deploy/leapswitch/crontab.leapswitch`, `CRON_TZ=Asia/Kolkata`). The file lists 45 active `$RUN` job lines (136 lines in all, Dec 2026) covering NAV (06:00 with 10:30 and 14:00 held-fund retries), scheme master, benchmark, TER, fund managers, portfolio disclosures, stock fundamentals, market cap, AAUM, the 06:30 analytics recompute, expired-account deletion, CAS file expiry, auth-guard cleanup, Vault hourly cleanup, notifications outbox (every 5 minutes), monthly reminders, source checks, Explore metrics and freshness, Scorer V2 monthly (22nd), valuation monthly, T-bill and peer-median series, gold rate, SGB notices, asset reminders, PIN directory, contacts and others. A schedule change is a change to this file followed by `crontab` install on the VM.
2. **Every job is wrapped by `scripts/run-job.sh`**: one run of a job at a time, runs the job with `docker compose run`, emails failures (and successful runs that print a listed attention token) through SES (ADR-011), and records a start and end through `lib-record.sh` and `record-wrap.sh` into `job_executions`.
3. **Job catalogue** (`backend/app/services/admin/job_catalog.py`, `job_registry`/`job_executions`, migration 0064, `job_runs` from 0046 kept as a table) names each job, schedule, expected duration and group. A watcher job `watch-missed-runs` runs every 15 minutes and alerts on a job that did not run. A job whose enabling setting is empty (for example the Vault inbox worker) is marked unrecorded so it is not flagged.
4. **The Admin console shows and can run jobs** (permissions `jobs.view`, `jobs.run`; ADR-021).
5. Job modules live in `backend/scripts/jobs/`; each prints a summary line (`scripts/job_summary.py`).
6. **ARN resolution** stays on-demand rather than scheduled, as ADR-006 said (not re-verified in code in this pass).
7. The 2027 yearly partitions (ADR-016) have no job.

## Consequences
- Cron on one VM has no retry or failover; a missed run is detected after the fact (15-minute watcher) and recomputed by hand through Admin or a script.
- Some jobs exit 0 even when they log `success=False` (existing pattern; accepted 8 Oct 2026). The `ter-daily` job logs success when AMFI returns 429 (follow-up recorded 17 Dec 2026).
- The staging AWS schedules remain in `infra/modules/scheduler` as the earlier path.

## Evidence
`deploy/leapswitch/crontab.leapswitch`, `scripts/run-job.sh`, `scripts/lib-record.sh`; `backend/app/services/admin/{job_catalog,job_recording,watcher}.py`; `backend/scripts/jobs/watch_missed_runs.py`; migrations 0046, 0064; `Docs/orchestration/adr006-*.md` (AWS handoffs); `decisions.md` 8 Oct, 17 Dec 2026; `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md` A3.
