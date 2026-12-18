# Background Jobs Reference

**Status:** Current
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Scope:** every scheduled, manual and helper job that runs outside a web request: what runs, when, what it reads and writes, how it fails, how to run it by hand.

Related documents: `Docs/Operations-and-Deployment.md` (how the VM is built and deployed), `Docs/Configuration-Reference.md` (every setting named below), `Docs/PRDs/Database-Schema-Unifolio.md` (tables), `Docs/PRDs/PRD-15-*.md` (Admin console), `DEFERRED_FEATURES.md` (open data-source gaps).

## 1. Counts at a glance

| Item | Count | How counted |
|---|---|---|
| Executable lines in `deploy/leapswitch/crontab.leapswitch` | 52 | Lines that are neither comments, blank, nor `NAME=value` |
| of which run through `run-job.sh` (`$RUN`) | 45 | Each is a Python job inside the `backend` container |
| of which run through `record-wrap.sh` (`$RECORD_WRAP`) | 2 | `backup`, `host-stats` |
| of which plain shell checks | 5 | `snapshot-crontab.sh` (1), `nav-digest.sh` (1), `check-memory.sh` (2 lines), `check-disk.sh` (1) |
| Entries in the Admin job catalogue (`CATALOG` in `backend/app/services/admin/job_catalog.py`) | 52 | Same code is the source of the `job_registry` table |
| Catalogue entries with a cron line | 45 | The 45 `$RUN` jobs |
| Catalogue entries with no cron line | 7 | `analytics-recompute-family`, `close-stuck-cams-requests`, `vault-rewrap-keys` (manual); `backup`, `host-stats` (cron through `record-wrap.sh`, not `$RUN`); `vault-inbox-worker` (cron line commented out); `price-index-quarterly` (manual, unrecorded) |
| Files in `backend/scripts/jobs/` | 47 | 38 have a cron line; 9 do not (section 6) |
| Top-level files in `backend/scripts/` | 63 | Operator tools, gates, reports, fixtures (section 7) |
| `-m app.scripts.*` entry points | 2 | `expire_cas_files`, `clean_auth_guard` |
| Jobs in the earlier AWS EventBridge module `infra/modules/scheduler` | 12 | Not used by the LeapSwitch host (section 8) |

## 2. How job execution works

### 2.1 Where jobs run

The staging host is one LeapSwitch/CloudPe VM running Docker Compose (`deploy/leapswitch/docker-compose.yml`, project name `leapswitch`). Services: `postgres`, `backend` (uvicorn, 3 workers), `worker` (uvicorn on port 8008, internal network only, 3 GB and 1 CPU limit), `caddy`. There is no managed scheduler. Scheduling is the **root crontab of the VM**, installed from `deploy/leapswitch/crontab.leapswitch` with `crontab deploy/leapswitch/crontab.leapswitch`. The file sets `CRON_TZ=Asia/Kolkata`, so **every time in this document is IST** unless marked UTC. (UTC is IST minus 5 h 30 min.)

### 2.2 The path of one scheduled run

```
cron (IST) -> run-job.sh <job-name> <script> [args]
   1. take a per-job file lock (flock -n, /run/lock/unifolio-<job>.lock); if held, exit 0 and record nothing
   2. record_job.py start  -> sync_registry() + INSERT job_executions(status=running, triggered_by=cron)
   3. docker compose run --rm -T backend python <script> [args]   (a fresh container per run)
   4. record_job.py end    -> end_execution(): status, exit code, warnings, counts, log excerpt
   5. exit != 0 -> send_job_failure_alert.py (SES email to OPS_ALERT_EMAIL)
      exit == 0 and output has a job-level *_ALERT token (ATTENTION_PATTERN in run-job.sh) -> "needs attention" email
```

Files: `deploy/leapswitch/scripts/run-job.sh`, `lib-record.sh`, `record-wrap.sh`, `backend/scripts/record_job.py`, `backend/scripts/send_job_failure_alert.py`.

Key behaviours:

- **Recording is best effort.** `record_job.py` swallows every error and always exits 0, so a database outage never stops a job from running. A run that could not be recorded simply has no `job_executions` row.
- **Run status** (`job_executions.status`, check constraint): `running`, `ok`, `attention`, `failed`, `missed`. `failed` = non-zero exit. `attention` = exit 0 but the output contains a token matching `[A-Z][A-Z0-9_]*_ALERT` or `NAV_PROBLEM`. `ok` otherwise. `missed` is written only by the watcher.
- **Counts.** A job may print one line `JOB_SUMMARY {json}` (helper `backend/scripts/job_summary.py`); it is stored in `job_executions.counts`. The last 8,000 characters of output are stored (secrets redacted) in `log_excerpt`.
- **Lock.** One run of a job at a time. A skipped run leaves no row, and the watcher reports the slot as missed. The lock fails open on hosts without `flock`.
- **Email path.** All alert emails use the SES provider (`backend/app/services/auth/email_provider.py`) and need `EMAIL_DELIVERY_MODE=ses` and `OPS_ALERT_EMAIL` (comma-separated). Without them the alert script exits 1 and prints why; nothing else happens.
- **Output files.** Only `nav-daily*` appends to a log file (`/var/log/unifolio-nav.log`, rotated by `deploy/leapswitch/logrotate.unifolio-nav`); `backup` appends to `/var/log/unifolio-backup.log`. Everything else is captured in `job_executions.log_excerpt`.

### 2.3 Job-level alert tokens

`ATTENTION_PATTERN` in `run-job.sh` lists the tokens that email on a successful run: `NOTIFICATION_ALERT`, `ANALYTICS_RECOMPUTE_ALERT`, `STOCK_FUNDAMENTALS_ALERT` (selected reasons), `PORTFOLIO_DISCLOSURE_ALERT amc=ALL`, `FUND_MANAGER_ALERT`, `BENCHMARK_ALERT`, `FILINGS_BOOK_VALUE_ALERT`, `NSE_SYMBOL_FILL_ALERT`, `SEBI_REGISTER_SHORT_ALERT`, `DIRECTORY_CHANGED_ALERT`, `SOURCE_EMPTY_ALERT`, `SOURCE_CHECK_ALERT mail_failed`, `SOURCE_MOVED`, `DEBT_FILE_NO_RATING_COLUMN`, `TBILL_SERIES_STALE`, `EXPLORE_METRICS_ALERT`, `FUND_NEWS_ALERT`, `SCORER_V2_ALERT`, `ASSET_REMINDER_ALERT`, `PRICE_INDEX_ALERT`, `METAL_RATE_LOW_CONFIDENCE`, `SGB_NOTICE_ALERT`. Per-item tokens (one stock, one fund house) stay in the Admin run record only.

### 2.4 Missed-run watcher and drift view

- `watch-missed-runs` (every 15 minutes, `backend/scripts/jobs/watch_missed_runs.py`, logic in `backend/app/services/admin/watcher.py`) compares each recorded catalogue job's schedule (`cron.py`: `fires_between`) with `job_executions`. A slot is **missed** if no non-dry run started within the window `[slot - 2 min, slot + late_after + expected_minutes]`. It looks back at most 2 hours (`LOOKBACK_CAP`), writes one `status=missed` row per slot (unique index `uq_job_executions_missed_slot`), and emails one summary through SES. It holds Postgres advisory lock 7006.
- `snapshot-crontab.sh` (09:00) copies `crontab -l` to `/var/lib/unifolio/crontab.snapshot`. The Admin **System** page (`backend/app/services/admin/system.py`, `watcher.drift_report`) compares that snapshot with the catalogue and shows jobs missing from the crontab, extra lines and schedule differences. A snapshot older than 26 hours is flagged stale.
- `admin-audit-verify-daily` (02:20) verifies the admin audit hash chain and Owner reminders.

### 2.5 Worker container (`backend/app/worker_server.py`)

A small FastAPI app on port 8008, reachable only on the compose network. It is used only when `ANALYTICS_DISPATCH_MODE=worker_container` and `WORKER_CONTAINER_URL` are set (both are set for the `backend` service in the compose file).

| Endpoint | Auth | Purpose |
|---|---|---|
| `POST /recompute/{user_id}` | None (internal network only) | Queue one household analytics recompute; returns `{"status":"accepted"}` at once. Runs `scripts/run_analytics_recompute.py --household <id>` as a subprocess, 15-minute timeout. |
| `POST /jobs/run` | Header `X-Worker-Token` equal to `ADMIN_WORKER_TOKEN` (constant-time compare) | Run one catalogue job on behalf of the Admin console. Validates the job name, parameters and that a matching `running` execution exists. Returns 202. Timeout = `expected_minutes x 3`. |
| `GET /healthz` | None | Liveness. |

The pool has `MAX_CONCURRENT_RECOMPUTES = 3` threads; a fourth request waits. The container limit (3 GB, 1 CPU) is shared by all concurrent subprocesses, so a combined overrun kills the whole container. `check-memory.sh` watches that.

### 2.6 Analytics recompute (event and nightly)

- **Event-triggered:** a CAS import confirm or an analytics retry claims a slot (`analytics_recompute_status`, `try_claim_recompute`, 15-minute self-heal ceiling) and calls the dispatcher chosen by `ANALYTICS_DISPATCH_MODE` (`backend/app/services/analytics/dispatch.py`): `worker_container` (LeapSwitch, posts to the worker) or `ecs` (default, `EcsRunTaskDispatcher`, the earlier AWS path; degrades to a logged no-op when its settings are empty).
- **Nightly backstop:** `analytics-recompute-all` (06:30) runs `run_analytics_recompute.py --all`, which loops every household in one process.
- **Generation counter:** `analytics_recompute_status.generation` is bumped on deletes and Admin release; a recompute that finds a changed generation discards its results.
- **Admin:** *Rebuild all* queues `analytics-recompute-all` through run-now. *Rebuild family* claims, dispatches and records `analytics-recompute-family`. *Release stuck claim* clears a claim older than 30 minutes (`backend/app/services/admin/results.py`).

### 2.7 Admin "Run now"

`POST /admin/api/jobs/{name}/run` (permission `jobs.run`, reason required, audited) calls `run_now.queue()` (`backend/app/services/admin/run_now.py`): validates the job is in the catalogue with `run_now=True`, validates parameters against the job's `ParamSpec`, takes advisory lock 7002, refuses if the same job has a `running` row younger than 3 x `expected_minutes`, inserts the `running` row, commits, and then POSTs to the worker's `/jobs/run`. A dispatch error keeps the reservation to prevent an immediate duplicate. Dry-run is available only where the catalogue gives a `dry_run_argv` (`news-refresh*` with `--dry-run`; `close-stuck-cams-requests` previews without `--apply`). Eight catalogue jobs cannot be run from the panel (`run_now=False`): `price-index-quarterly`, `pin-directory-monthly`, `host-stats`, `backup`, `analytics-recompute-family`, `delete-expired-accounts-daily`, `cas-file-expiry-daily`, `auth-guard-cleanup`.

### 2.8 Two job-tracking tables

| Table | Introduced | Role |
|---|---|---|
| `job_registry`, `job_executions` | migration `0060_admin_core` | The Admin job record: one registry row per catalogue entry, one execution row per run (or missed slot). Source for the Admin Jobs page. |
| `job_runs` (`job_name`, `last_success_at`) | migration `0046_job_runs` | Older "last success" marker, written only on success by `refresh_news`, `explore_metrics` (via `metrics_job.py`) and `refresh_filings_book_value`. `job_recording.last_success_at()` reads both tables. |

## 3. Master table of scheduled jobs (45 `$RUN` jobs)

Common to every row: the manual command is `cd /opt/unifolio/deploy/leapswitch && ./scripts/run-job.sh <Name> <Script> [args]` (recorded, locked, alerting). To run without recording or alerts: `docker compose run --rm backend python <Script> [args]` from the same folder. Admin "Run now" is available except where section 2.7 says otherwise. A failing run (exit not 0) always emails through `send_job_failure_alert.py`; the "Alerts" column lists the extra alert tokens only. "Idempotent" says whether a re-run on the same day is safe; where the code was not read in enough depth to be sure it says *unverified*.

### 3.1 Prices, NAV and reference data

| Name | Script | Schedule (IST) | Purpose | Reads -> writes | Alerts | Idempotent / gating |
|---|---|---|---|---|---|---|
| `nav-daily` | `scripts/jobs/refresh_nav_daily.py` | `0 6 * * *` | Full NAV refresh: held funds from AMFI's file, then peers and warm-ups, then recompute of `is_ongoing` scenarios and of households holding changed funds | AMFI `NAVAll.txt`, mfapi.in -> `nav_history`, `schemes`, `scenario_*`, `analytics_*` | Prints `NAV_PROBLEM`, `NAV_NOTE`, `PEER_HISTORY failed=n of m`, `NAV_RECOMPUTE`; log `/var/log/unifolio-nav.log` | Yes (upserts). Peers use a 3-day freshness rule, held funds are refreshed every run |
| `nav-daily-retry-1` | same, `--held-only` | `30 10 * * *` | Held-only retry after the 10:00 deadline for funds with overseas holdings | as above (no peers, no scenarios) | as above | Yes |
| `nav-daily-retry-2` | same, `--held-only --alert-if-behind` | `0 14 * * *` | Last retry; exits non-zero on any `NAV_PROBLEM` so the failure email fires | as above | exit 1 on problem | Yes |
| (digest) | `deploy/leapswitch/scripts/nav-digest.sh` | `10 14 * * *` | One email summarising the day's three NAV runs (`OK`, `OK (recovered)` or `ATTENTION`; ATTENTION if fewer than 3 runs logged or the last run still had a problem or 10% or more peer histories failed) | `/var/log/unifolio-nav.log` (+ `.1`) -> email via `send_job_digest.py` | The email itself | Yes. Not in the catalogue, not recorded. The crontab points it at `/opt/unifolio-redesign/...` (see Open questions) |
| `scheme-master-daily` | `scripts/jobs/refresh_scheme_master_daily.py` | `15 6 * * *` | Refresh the AMFI scheme master (new schemes, plan type, search columns) | AMFI `NAVAll.txt` -> `schemes` | none beyond failure | Yes |
| `explore-nav-topup` | `scripts/jobs/explore_nav_topup.py` | `17 6 * * *` | Download AMFI's latest-NAV file once and top up live series for the Explore universe; backfill short histories | AMFI file, mfapi.in -> `nav_history` | exit 1 on failure | Yes. Setting `explore.backfill_min_depth` |
| `benchmark-daily` | `scripts/jobs/refresh_benchmark_daily.py` | `0 6 * * *` | Refresh index levels for the 79-index benchmark registry (87 series: price and total return) | niftyindices.com -> `benchmark_index_history`, `benchmark_index_master` | `BENCHMARK_ALERT` | Yes (upsert). The catalogue notes the job fetches 87 series |
| `ter-daily` | `scripts/jobs/refresh_ter_daily.py` | `20 6 * * *` | Scheme-wise expense ratios from AMFI | amfiindia.com API -> `scheme_ter` (and `plan_name_variants`) | exit 1 on failure | Yes. Fuzzy name match to schemes |
| `tbill-series-daily` | `scripts/jobs/tbill_series_daily.py` | `10 6 * * *` | Load RBI weekly T-bill auction results (risk-free series); warn when stale | rbi.org.in press releases -> `benchmark_index_history` rows for the T-bill series | `TBILL_SERIES_STALE`. Settings `risk_free.series`, `risk_free.max_age_days` | Yes |
| `classify-funds-daily` | `scripts/jobs/classify_funds_daily.py` | `20 6 * * *` | Re-run the shared fund classifier; append a row only when a scheme's class changes | `schemes`, `scheme_holdings`, overrides -> `fund_class_log` | exit 1 on failure | Yes (append on change only) |
| `peer-median-daily` | `scripts/jobs/peer_median_daily.py` | `25 6 * * *` | Rebuild debt peer levels and risk bands from the local NAV store | `nav_history`, `schemes`, `scheme_holdings` -> `debt_peer_stats` | exit 1 on failure | Yes |
| `aaum-quarterly` | `scripts/jobs/refresh_aaum_quarterly.py` | `0 6 1 1,4,7,10 *` | Average AUM per scheme | amfiindia.com AAUM API -> `scheme_aaum` | exit 1 on failure | Yes. Joins on AMFI code |
| `market-cap-half-yearly` | `scripts/jobs/refresh_market_cap_half_yearly.py` | `45 5 1-15 1,7 *` | AMFI large/mid/small cap classification list (published each January and July) | AMFI PDF (URL list in `amfi_market_cap_client.py`) -> `market_cap_classifications` | exit 1 if no success | Yes. Runs daily on days 1-15 of January and July until the file appears |
| `gold-rate-daily` | `scripts/jobs/refresh_metal_rates_daily.py` | `0 7 * * *` | Gold and silver rates derived from AMFI-verified gold ETF NAVs, with calibration against stored RBI anchors | `nav_history`, `schemes`, anchors -> `metal_rates`, `metal_rate_calibrations`, `gold_etf_backing` | `METAL_RATE_LOW_CONFIDENCE`; exit 1 on low-confidence or failure. Gated by the gold feature flag | Yes |
| `sgb-notices-weekly` | `scripts/jobs/load_sgb_notices.py` | `0 7 * * 1` (Mon) | Read RBI Sovereign Gold Bond price notices as reference anchors | rbi.org.in -> `metal_rate_anchors` | `SGB_NOTICE_ALERT`. Exit 1 on failure | Yes (anchors only; redemption of holdings is not done here) |
| `pin-directory-monthly` | `scripts/jobs/refresh_pin_directory_monthly.py` | `0 7 1 * *` | Load the India Post PIN directory from an operator-supplied local CSV (`backend/data/pin_directory.csv.gz`, raw CSV in `Docs/`); never downloads | local file -> `pin_directory` | `PRICE_INDEX_ALERT`-style token is not used; failure exit only | Yes. Not runnable from Admin |
| `valuation-monthly` | `scripts/jobs/valuation_monthly.py` | `15 7 21 * *` | Stage the previous month's NSE P/E, compute fund P/E from stored holdings | NSE/niftyindices, Yahoo, screener.in, BSE -> `stock_valuation_monthly`, `fund_pe_monthly`, `index_pe_monthly` | exit 1 when inputs missing | Yes. Feeds Scorer V2 |

### 3.2 Portfolio disclosures, fund managers, stocks and scoring

| Name | Script | Schedule (IST) | Purpose | Reads -> writes | Alerts | Idempotent / gating |
|---|---|---|---|---|---|---|
| `portfolio-disclosures-daily` | `scripts/jobs/refresh_portfolio_disclosures_daily.py` | `45 5 1-20 * *` | Monthly portfolio disclosure intake per AMC; manual-queue rows; retention prune | AMC disclosure files (registry in `portfolio_disclosure_client.py`) -> `disclosure_batches`, `scheme_holdings`, `scheme_holdings_history`, `scheme_reported_valuation`, `scheme_benchmark` | `PORTFOLIO_DISCLOSURE_ALERT amc=ALL ...` (manual upload pending, monthly zero-batch summary on day 20) | Yes. Houses that block automated access wait for a hand import (section 6) |
| `fund-managers-monthly` | `scripts/jobs/refresh_fund_managers_monthly.py` | `0 6 10 * *` | Fund-manager allocation from each AMC's monthly factsheet | AMC factsheets (resolver registry `fund_manager_resolvers.py`) -> `scheme_fund_managers`, `scheme_facts`, `scheme_benchmark`, `scheme_reported_valuation` | `FUND_MANAGER_ALERT` | Yes. 10 houses are MANUAL (hand import), 5 publish nothing usable (`DEFERRED_FEATURES.md`) |
| `manual-factsheets-check` | `scripts/jobs/check_manual_factsheets.py` | `0 6 15 * *` | Alert when a hand-import house has no import this month | `scheme_fund_managers` | `FUND_MANAGER_ALERT ... manual_import_missing`; exit 1 when overdue | Yes (read-only) |
| `scheme-facts-extract` | `scripts/jobs/scheme_facts_extract.py` | `0 3 * * 0` (Sun) | Extract scheme facts from retained documents | retained CAS/factsheet files -> `scheme_facts` | exit 1 on failure | Yes (unverified) |
| `stock-fundamentals-daily` | `scripts/jobs/refresh_stock_fundamentals_daily.py` | `55 5 * * *` (moved from 05:45 to avoid the disclosures job) | Stock P/E, P/B, prices for stocks held by funds and index P/E | NSE `PE_*.csv`, BSE bhavcopy, NSE security files, niftyindices, Yahoo (fallback), screener.in -> `stock_master`, `benchmark_index_history` | `STOCK_FUNDAMENTALS_ALERT` (selected reasons); exit 1 on stock failure | Yes |
| `filings-book-value` | `scripts/jobs/refresh_filings_book_value.py` | `30 4 * * 0` (Sun) | Book value per share from NSE integrated-filing XBRL for held stocks (about 19 minutes first run, 2 s between requests; stops on 401/403/429) | NSE filings -> `stock_master`; marker in `job_runs` | `FILINGS_BOOK_VALUE_ALERT`; exit 1/2 on failure | Yes. Needs an Indian IP (NSE blocks AWS) |
| `nse-symbol-fill` | `scripts/jobs/fill_nse_symbols.py` | `20 5 * * 0` (Sun) | Fill NULL `stock_master.nse_symbol` from NSE's equity list | nsearchives `EQUITY_L.csv` -> `stock_master.nse_symbol` | `NSE_SYMBOL_FILL_ALERT`. Needs `NSE_SYMBOL_FILL_ENABLED=true`, otherwise a no-op exiting 0 | Yes (NULL-only) |
| `explore-metrics` | `scripts/jobs/explore_metrics.py` | `45 6 * * *` | Materialise Explore fund metrics for every category pool; option `--pool CATEGORY:PLAN` re-runs one pool | `nav_history`, `scheme_holdings`, `scheme_ter`, `scheme_aaum`, benchmarks -> `explore_fund_metrics`; marker in `job_runs` | `EXPLORE_METRICS_ALERT`; exit code from the report; on a fatal error records a failed night | Yes. Expected run time 90 min |
| `explore-freshness` | `scripts/jobs/explore_freshness_check.py` | `30 8 * * *` | Alert when Explore data is stale | `explore_fund_metrics`, disclosures, managers | exit 1 with reasons | Yes (read-only) |
| `scorer-v2-monthly` | `scripts/jobs/scorer_v2_monthly.py` | `0 8 22 * *` | Compute monthly Scorer V2 scores after disclosure inputs arrive | `nav_history`, `scheme_holdings*`, `scheme_ter`, `fund_pe_monthly`, `explore_fund_metrics` -> `fund_score_v2` | `SCORER_V2_ALERT`; exit 1 on failure | Yes (month-keyed). Admin review of scores is a separate screen (`/admin/api/scorer-v2`) |
| `analytics-recompute-all` | `scripts/run_analytics_recompute.py --all` | `30 6 * * *` | Nightly rebuild of stored analytics results for every household | holdings, NAV, rankings -> `analytics_sections`, `analytics_recompute_status` | `ANALYTICS_RECOMPUTE_ALERT` | Yes. Runs after the 06:00 to 06:25 price jobs |
| `news-refresh` | `scripts/jobs/refresh_news.py --hours 5` | `15 7,10,13,16,19,22 * * *` | Ingest GDELT news, tag to funds and stocks, store, purge old items | data.gdeltproject.org -> `news_items`, `fund_news_items`; marker in `job_runs` | `FUND_NEWS_ALERT`. No-op unless `NEWS_ENABLED=true`; `NEWS_DISABLED_SOURCES` filters domains; optional `HEALTHCHECK_NEWS_URL` ping | Yes. `--dry-run` allowed from Admin; `--hours` 1 to 168 |
| `news-refresh-catchup` | `scripts/jobs/refresh_news.py --hours 26` | `30 23 * * *` | 26-hour catch-up if a run was missed | as above | as above | Yes |

### 3.3 Accounts, notifications, journal, vault, contacts

| Name | Script | Schedule (IST) | Purpose | Reads -> writes | Alerts | Idempotent / gating |
|---|---|---|---|---|---|---|
| `delete-expired-accounts-daily` | `scripts/jobs/delete_expired_accounts_daily.py` | `0 8 * * *` | Hard-delete accounts past the grace period; prepare erasure; close completed erasure requests | `users` (pending deletion) and every user-owned table | exit 1 on failure | Yes (acts only on rows past their date). Not runnable from Admin |
| `cas-file-expiry-daily` | `-m app.scripts.expire_cas_files` | `0 19 * * *` | Delete retained CAS files past 30 days; expire abandoned CAMS requests | `imports`, object storage / local store | exit 1 on failure | Yes. Not runnable from Admin |
| `auth-guard-cleanup` | `-m app.scripts.clean_auth_guard` | `15 3 * * *` | Purge sign-in guard rows older than 24 hours | `auth_request_guard` | exit 1 on failure | Yes. Not runnable from Admin |
| `journal-nightly` | `scripts/jobs/journal_nightly.py` | `30 2 * * *` | Refresh portfolio events, purge expired trash, deliver review reminders | `portfolio_events`, `journal_*`, holdings -> `portfolio_events`, `notifications` | exit 1 on failure | Yes (unverified for repeat sends within a day) |
| `tax-lot-reminders` | `scripts/tax_nightly.py` | `15 3 * * *` | Notify when lots are about to turn long-term | `transactions`, `schemes` -> `notifications` | prints `TAX_NIGHTLY notified=n` | Yes (unverified) |
| `notification-outbox` | `scripts/jobs/send_notifications.py` | `*/5 * * * *` | Send one batch (100) from the notification outbox by email | `notification_deliveries`, preferences, suppression list -> `notification_deliveries` | `NOTIFICATION_ALERT`. Expected 1 min, late after 10 | Yes (rows are marked sent) |
| `notifications-purge-daily` | `scripts/jobs/purge_notifications.py` | `30 3 * * *` | Purge notifications and deliveries older than 90 days | `notifications*` | exit 1 on failure | Yes |
| `monthly-reminders` | `scripts/jobs/send_monthly_reminders.py` | `0 10 * * *` | Monthly "update your statements" reminder. Runs daily; sends only on the day set by setting `reminders.day_of_month` (default 10). Flags `--force`, `--day` | `imports`, `household_members` -> `notifications` | prints `MONTHLY_REMINDER_ALERT failed=n` (see Open questions) | Yes (failed accounts are retried next run) |
| `vault-hourly` | `scripts/jobs/vault_hourly.py` | `10 * * * *` | Tick statement requests (overdue, expired), purge held inbound files, erase vaults 30 days after consent withdrawal | `statement_requests`, `statement_inbox*`, `vault_documents`, `stored_objects` | exit 1 on failure | Yes |
| `sebi-register-weekly` | `scripts/jobs/sebi_register_weekly.py` | `0 2 * * 0` (Sun) | Copy the SEBI intermediary register | sebi.gov.in -> `intermediary_register` | `SEBI_REGISTER_SHORT_ALERT` | Yes |
| `directory-builder-monthly` | `scripts/jobs/directory_builder_monthly.py` | `30 2 1 * *` | Draft escalation-directory entries from AMFI, IRDAI and SEBI lists for admin review | portal.amfiindia.com, irdai.gov.in, sebi.gov.in -> `escalation_directory` | `DIRECTORY_CHANGED_ALERT` | Yes (drafts) |
| `asset-reminders-daily` | `scripts/jobs/asset_reminders_daily.py` | `0 8 * * *` | Gold and Real Estate reminders: SGB maturity, stale asset value, rent renewal, loan balance | `assets`, `asset_*`, `gold_details`, `property_*` -> `asset_reminder_state`, `notifications` | `ASSET_REMINDER_ALERT`; exit 1 if any account failed | Yes (state table prevents repeats). Gated by the asset feature flags |

### 3.4 Operations and platform

| Name | Script | Schedule (IST) | Purpose | Reads -> writes | Alerts | Idempotent / gating |
|---|---|---|---|---|---|---|
| `watch-missed-runs` | `scripts/jobs/watch_missed_runs.py` | `*/15 * * * *` | Missed-run watcher (section 2.4) | `job_registry`, `job_executions` -> missed rows, email | email summary | Yes (one row per slot) |
| `admin-audit-verify-daily` | `scripts/jobs/verify_admin_audit.py` | `20 2 * * *` | Verify the admin audit chain; Owner reminders | `admin_audit_log` -> `admin_audit_verifications`, `admin_reminders` | exit 1 when the chain is broken | Yes |
| `check-sources-daily` | `scripts/jobs/check_sources_daily.py` | `0 3 * * *` | Probe every registered outside source (registry `services/source_watch/registry.py`), compare against stored state, send one aggregated email | ~40 public hosts -> `source_checks`, `source_differences` | `SOURCE_EMPTY_ALERT`, `SOURCE_MOVED`, `SOURCE_CHECK_ALERT mail_failed`. No-op when `SOURCE_CHECK_ENABLED=false` | Yes |
| `partition-guard-yearly` | `scripts/jobs/partition_guard.py` | `30 7 * 12 *` (daily in December) | Alert if next year's `nav_history_<year>` and `transactions_<year>` partitions are missing | Postgres catalog | `BENCHMARK_ALERT PARTITIONS_MISSING ...`; expected 120 min | Yes (read-only) |
| `vault-inbox-worker` | `scripts/jobs/vault_inbox_worker.py` | **Commented out** (`* * * * *` when on) | Poll the Vault inbound mail queue | SQS queue (`VAULT_INBOUND_QUEUE_URL`) -> `statement_inbox*`, `vault_documents` | none | No-op while the queue URL is empty. The catalogue marks it unrecorded while the setting is empty (`requires_setting`); restore the cron line when the URL is set |

### 3.5 Host jobs outside `run-job.sh`

| Name | Script | Schedule (IST) | Purpose | Notes |
|---|---|---|---|---|
| `backup` (`$RECORD_WRAP backup $BACKUP`) | `deploy/leapswitch/scripts/backup.sh` | `0 1 * * *` | Nightly `pg_dump` uploaded to CloudPe object storage with a named `aws` CLI profile `cloudpe`; emails on any failed step. Output `/var/log/unifolio-backup.log`. Restore with `restore.sh` | Recorded; not runnable from Admin. Needs a single-PUT upload (multipart fails on CloudPe) |
| `host-stats` (`$RECORD_WRAP host-stats sh $HOST_STATS`) | `deploy/leapswitch/scripts/host-stats.sh` | `*/15 * * * *` | Records disk %, memory %, git version and Alembic revision as `JOB_SUMMARY` for the Admin System page | A repeated failure emails once, then stays quiet until recovery (marker directory) |
| snapshot | `deploy/leapswitch/scripts/snapshot-crontab.sh` | `0 9 * * *` | Saves the live crontab for drift detection | Not in the catalogue |
| `check-memory.sh` | same folder | `40,45,50,55 5 * * *` and `0,5,...,35 6 * * *` | Email if available memory is below 1000 MB during the tightest batch window | Not in the catalogue |
| `check-disk.sh` | same folder | `0 9,18 * * *` | Email at 80% disk used (29 Oct 2026 incident) | Not in the catalogue |

### 3.6 Daily timeline (IST)

| Time | Jobs |
|---|---|
| 01:00 | backup |
| 02:00 to 03:30 | sebi (Sun), admin-audit-verify 02:20, journal-nightly 02:30, directory-builder (1st) 02:30, check-sources 03:00, scheme-facts (Sun) 03:00, auth-guard-cleanup and tax-lot-reminders 03:15, notifications-purge 03:30 |
| 04:30 | filings-book-value (Sun) |
| 05:20 to 05:55 | nse-symbol-fill (Sun), disclosures 05:45 (days 1-20), market-cap 05:45 (Jan/Jul 1-15), stock-fundamentals 05:55; memory checks 05:40 onward |
| 06:00 to 06:45 | nav-daily and benchmark-daily 06:00, fund-managers (10th) and aaum (quarterly) 06:00, tbill 06:10, scheme-master 06:15, explore-nav-topup 06:17, ter-daily and classify-funds 06:20, peer-median 06:25, analytics-recompute-all 06:30, explore-metrics 06:45 |
| 07:00 to 08:30 | gold-rate 07:00, pin-directory (1st) and sgb-notices (Mon) 07:00, news 07:15, valuation-monthly (21st) 07:15, partition-guard (Dec) 07:30, asset-reminders 08:00, delete-expired-accounts 08:00, scorer-v2 (22nd) 08:00, explore-freshness 08:30 |
| 09:00 to 14:10 | snapshot 09:00, disk checks 09:00 and 18:00, monthly-reminders 10:00, nav retry 10:30, nav retry 14:00, digest 14:10 |
| 19:00 to 23:30 | cas-file-expiry 19:00, news 10, 13, 16, 19, 22 (at :15), news catch-up 23:30 |
| every 5/15 min / hourly | notification-outbox (5), watch-missed-runs and host-stats (15), vault-hourly (:10) |

## 4. External data sources used by jobs

Hosts only; no credentials. "Blocking" is what the repository records; the registry of probes is `backend/app/services/source_watch/registry.py`.

| Source | Host | Used by | Known access issues |
|---|---|---|---|
| AMFI NAV file | `portal.amfiindia.com/spages/NAVAll.txt` | nav-daily*, scheme-master-daily, explore-nav-topup | none recorded |
| mfapi.in price history | `api.mfapi.in` | nav-daily (peers, fallback), explore-nav-topup, backfill | Refuses bursts with HTTP 429; the job limits rate and stops after 20 minutes or 25 refusals in a row (9 and 10 Dec 2026 fixes) |
| AMFI TER, AAUM, market cap | `www.amfiindia.com/api/...`, PDF URLs | ter-daily, aaum-quarterly, market-cap-half-yearly | The half-yearly PDF URL list is maintained by hand in `amfi_market_cap_client.py` |
| NSE indices | `www.niftyindices.com` | benchmark-daily, stock-fundamentals, valuation-monthly | Needs a browser User-Agent |
| NSE archives, filings | `nsearchives.nseindia.com`, `archives.nseindia.com`, `www.nseindia.in` | stock-fundamentals, filings-book-value, nse-symbol-fill | Blocks AWS ranges and some cloud IPs; works from the Indian LeapSwitch VM; filings job stops on 401/403/429 |
| BSE bhavcopy | `www.bseindia.com` | stock-fundamentals | Whole-run alerts if the file is unusable or stale |
| Yahoo Finance, screener.in | `finance.yahoo.com`, `query2.finance.yahoo.com`, `www.screener.in` | stock-fundamentals, valuation-monthly (fallback P/B, P/E) | Fallback sources; unofficial |
| RBI | `www.rbi.org.in` press releases | tbill-series-daily, sgb-notices-weekly | none recorded |
| AMC factsheets and disclosures | about 50 AMC hosts (registry in `fund_manager_resolvers.py` and `portfolio_disclosure_client.py`), AMFI factsheet index, Wayback Machine for history | fund-managers-monthly, portfolio-disclosures-daily | **10 fund houses (689 live funds) need a monthly hand import** (ICICI, Kotak, HDFC, Axis, Bandhan, Invesco, WhiteOak, ITI, JM Financial, Trust) and **5 (33 funds) publish no usable factsheet** (`DEFERRED_FEATURES.md`, Priority 1). As of 28 Oct 2026 HDFC returned 403 and JM 406 even from the VM. The outcome of the 10 Nov run is not recorded in the repository |
| GDELT | `data.gdeltproject.org` | news-refresh* | Off until `NEWS_ENABLED=true` |
| SEBI, IRDAI, AMFI members | `sebi.gov.in`, `irdai.gov.in`, `portal.amfiindia.com/amfiMembers.aspx` | sebi-register-weekly, directory-builder-monthly | none recorded |
| CAMS / KFintech mail-back | `camsonline.com`, `mfs.kfintech.com` | vault-hourly (requests), check-sources | n/a |
| Amazon SES | AWS (email stays on real AWS regardless of host) | every alert, notifications, OTP | Needs `EMAIL_DELIVERY_MODE=ses` |
| CloudPe object storage | `OBJECT_STORAGE_ENDPOINT_URL` | backup, CAS files, Vault | Multipart upload is denied; single PUT only |

## 5. Admin job catalogue and the crontab

`CATALOG` (52 `JobSpec` entries in `backend/app/services/admin/job_catalog.py`) is the single description of every job the Admin console knows about: name, group, display name, schedule (5-field cron in IST, or `@manual`), owner, `expected_minutes`, `late_after_minutes`, argv, optional dry-run argv, parameters, `recorded`, `run_now`, and an optional `requires_setting`.

- `sync_registry(db)` upserts the catalogue into `job_registry`. It runs at app start (`main.py`, `_initialize_admin_registry`), on every recorded job start (`record_job.py start`) and in the watcher.
- `recorded=False` means the watcher ignores it and Admin does not expect it in the crontab (only `price-index-quarterly`, plus `vault-inbox-worker` while `VAULT_INBOUND_QUEUE_URL` is empty).
- Non-default timings: `explore-metrics` 90 min, `explore-freshness` 60, `valuation-monthly` 60, `partition-guard-yearly` 120, `filings-book-value` 20, `classify-funds-daily`, `peer-median-daily`, `tbill-series-daily`, `host-stats`, `close-stuck-cams-requests`, `notifications-purge-daily`, `watch-missed-runs`, `admin-audit-verify-daily` 5, `monthly-reminders` 10, `notification-outbox` and `vault-inbox-worker` 1; `watch-missed-runs` is late after 20 min, `notification-outbox` after 10, `vault-inbox-worker` after 5; all others 30 and 15.
- The catalogue schedule strings were compared line by line with the crontab on 2026-12-18: **no schedule differs** for the 45 jobs that have a cron line.
- Admin routes (`backend/app/api/admin/jobs.py`): `GET /admin/api/jobs`, `GET /admin/api/jobs/{name}/runs`, `GET /admin/api/job-runs`, `POST /admin/api/jobs/{name}/run`; `GET /admin/api/today` summarises the day. See `Docs/API-Reference.md`.

## 6. Scripts in `backend/scripts/jobs/` with no cron line (9)

| Script | Use |
|---|---|
| `import_manual_fund_managers.py` | Monthly hand import of factsheet PDFs for MANUAL fund houses: `python scripts/jobs/import_manual_fund_managers.py --amc "<House>" --pdf <file> [--pdf <file>]`; prints `matched=N` to compare with last month. Rows are marked MANUAL |
| `import_manual_portfolio_disclosures.py` | Import disclosure workbooks an operator downloaded; no network |
| `backfill_scheme_nav_history.py` | One-time, resumable full-history NAV backfill for the scheme master; rare top-ups for new schemes |
| `recalibrate_gold.py` | Recompute gold ETF calibration over a date range after bad inputs; `--fill-nav-gap`, `--dry-run`, `--from`, `--to`; never scheduled |
| `load_price_index.py` | Append-only NHB price-index snapshots (catalogue name `price-index-quarterly`, `@manual`, unrecorded) |
| `load_rr_delhi.py` | Owner-approved Delhi land rates only |
| `load_sgb_series.py` | Seed reviewed SGB tranches from the frozen RBI/NSE CSV; no network |
| `vault_rewrap_keys.py` | Re-wrap stored Vault data keys after a master-key rotation (catalogue `vault-rewrap-keys`, manual, audited) |
| `vault_inbox_worker.py` | Cron line commented out (section 3.4) |

Also manual in the catalogue: `close-stuck-cams-requests` (`scripts/close_stuck_cams_requests.py`, counts stuck CAMS imports, `--apply` closes up to 200 per call) and `analytics-recompute-family` (one household, Admin only).

## 7. Other scripts in `backend/scripts/` (63 files; not scheduled)

| Group | Scripts |
|---|---|
| Operator tools | `admin_bootstrap.py` (create the first Owner), `close_stuck_cams_requests.py`, `reclassify_folio_plans.py`, `backfill_holdings_history.py`, `backfill_scheme_search_columns.py` (also used by scheme-master-daily), `backfill_source_layer.py`, `backfill_stock_pe.py`, `backfill_tds.py`, `tbill_backfill.py`, `compute_all_scenarios.py`, `dedupe_scenarios.py`, `diagnose_duplicate_scenarios.py`, `check_grandfather_navs.py`, `seed_dev_household_member.py`, `run_server.py` (local dev server) |
| Job plumbing | `record_job.py`, `job_summary.py`, `send_job_failure_alert.py`, `send_job_digest.py`, `run_analytics_recompute.py` |
| Read-only reports and diagnostics | `benchmark_diff_report.py`, `benchmark_none_report.py`, `benchmark_series_check.py`, `category_average_diff_report.py`, `category_pool_before_after.py`, `recount_category_pool.py`, `rk4_reconcile_real_pools.py`, `classification_report.py`, `consent_trail.py`, `diagnose_export_pipeline.py`, `diagnose_home_benchmark_line.py`, `report_onboarding_goals.py`, `review_news_matches.py`, `news_calibration.py`, `scorer_v2_input_check.py`, `xirr_caller_audit.py`, `propose_sector_map.py` |
| Exports | `export_ca_fund_metrics.py`, `export_category_average_excel.py`, `export_rank_reference_workbook.py`, `export_look_gate.py`, `workbook_common.py`, `preview_emails.py` |
| Timing checks (staging) | `measure_benchmark_matrix.py`, `measure_export_staging.py`, `measure_fund_page_staging.py`, `measure_home_staging.py`, `measure_month_detail.py`, `measure_planning_staging.py` |
| Gates and fixtures | `fund_synthetic_gate.py`, `home_synthetic_gate.py`, `portfolio_synthetic_gate.py`, `verify_gre_goldens.py`, `check_wire.py`, `dump_wire_samples.py`, `write_*_fixtures.py` (6), `write_classification_golden.py`, `write_news_fixtures.py` |
| Subfolders | `audit_disclosures/` (`run_audit.py`, `queries.sql`), `audit_pipelines/status.py`, `dev/` (2 fixture builders), `perf/seed_explore_synthetic.py` |

## 8. AWS path (earlier staging, not the current host)

`infra/modules/scheduler/main.tf` defines 12 EventBridge Scheduler entries (timezone `Asia/Kolkata`) that start ECS Fargate tasks: nav-daily, scheme-master-daily, benchmark-daily, ter-daily, fund-managers-monthly, portfolio-disclosures-daily, stock-fundamentals-daily, market-cap-half-yearly, aaum-quarterly, analytics-recompute-all, delete-expired-accounts-daily, cas-file-expiry-daily; plus seven night stop/start schedules for the RDS, backend, NAT and bastion, and CloudWatch alarms for fund-manager and disclosure alerts. `infra/envs/staging/main.tf` still instantiates the module. This is the **earlier AWS staging path**. The crontab header calls it replaced ("AWS's 11 EventBridge Scheduler entries"; the module now holds 12). The LeapSwitch VM runs only the crontab. Whether the AWS stack is still deployed or has been shut down is not recorded in code (see Open questions). Jobs added after the move (about 33 of the 45) exist only in the crontab and catalogue, not in the Terraform module. The `ecs` recompute dispatcher in `dispatch.py` and the "ECS Fargate RunTask" wording in `run_analytics_recompute.py` and `app/scripts/expire_cas_files.py` are leftovers of that path.

## 9. Not built / deferred

- No alert for a skipped month of hand imports except `manual-factsheets-check` (15th); an Admin upload screen for hand imports is not built (`DEFERRED_FEATURES.md`).
- No managed scheduler, queue or retry service: a missed slot is detected only by the watcher (2-hour look-back) and is never replayed automatically.
- No shared job log shipping: logs live in `job_executions.log_excerpt` (last 8,000 characters) and two log files.
- `vault-inbox-worker` polling is off until an inbound queue exists.
- `price-index-quarterly`, `pin-directory-monthly` input files and Delhi rates are loaded by hand from operator-supplied files; nothing is downloaded automatically.
- Production (non-staging) scheduling is not defined in this repository.

## 10. Open questions

1. `monthly-reminders` prints `MONTHLY_REMINDER_ALERT failed=n` but that token is not in `ATTENTION_PATTERN` in `run-job.sh`, so a run with failed accounts exits 0 and shows as "attention" in Admin without an email. Intended?
2. The crontab points `nav-digest.sh` at `/opt/unifolio-redesign/...` and says to repoint it after the branch merge. Has that been done on the VM?
3. Is the AWS staging stack (section 8) still running, or retired? The Terraform module and the three code comments still describe it.
4. Outcome of the 10 Nov 2026 `fund-managers-monthly` run and the current hand-import routine are not recorded in the repository.
5. Idempotence of `journal-nightly`, `tax-lot-reminders` and `scheme-facts-extract` on a same-day re-run was not verified in code.
6. Where will production jobs run, and with which scheduler? Not decided in code.
