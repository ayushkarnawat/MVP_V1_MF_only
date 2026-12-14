# Explore X0: Data Fixes Before Explore (G1 holdings history, G2 partitions, early starts)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-07-explore-master-plan.md` first (task cycle, constraints, branch model), then `Docs/orchestration/wave-common-rules.md`. This plan has **no front end**: Codex builds, Sonnet reviews (G1), Opus reviews Task X0-1 once.

**Goal:** Ship, on its own and before 20 Dec 2026 (hard limit 2 Jan 2027, 06:00 IST), the 2027 and 2028 price and transaction partitions with a yearly guard, and stop losing holdings months to the 6-month deletion; start the two slow data jobs (36-month holdings backfill, scheme-facts extraction) early.

**Architecture:** One partition migration (Postgres only) plus one yearly guard job. One slim table `scheme_holdings_history` filled by one set-based `INSERT ... SELECT` inside the transaction `prune_old_batches` already uses, immediately before its `DELETE`. One read helper decides which table a month lives in. Raw files are kept in the bucket that already holds failed files. Everything additive; no user-facing screen changes.

**Tech Stack:** Python 3.14, SQLAlchemy, Alembic, pytest (SQLite for most; Postgres tests under `backend/tests/functional_postgres/`).

**Spec:** Explore plan v4 sections 0F ("Holdings history"), 0G (G1, G2), 8 ("The migration"), 9 (J5, J7). Decisions: archive then delete; keep the 6-month deletion; keep raw files; 36-month backfill through the Admin intake; partitions through 2028 and a December guard that emails ops.

## Global Constraints

Master plan "Global Constraints" apply. Specific to X0: no change to any number a screen shows today (every screen keeps reading the same 6-month tables); the archive step never blocks the prune (a failure aborts the transaction, nothing is deleted); migrations additive with working downgrade (the partition downgrade refuses if a partition holds rows); partitions are Postgres only, SQLite stays a no-op; ids are `uuid.UUID`.

## Review Focus

1. The 2027 partition is created after a row already landed in the default partition: the migration must detect it and stop with a clear message, not fail half-way (test in X0-1).
2. The prune runs twice in one day, or after a partial failure: the history has no duplicates and no month is lost (X0-2).
3. A scheme whose months were pruned before this ships: history starts at the first month archived; the helper says "History from <month>" instead of returning a silent gap (X0-3).
4. A raw file upload fails: the job logs a warning and carries on (X0-4).
5. A sector spelled five ways: one canonical name, the unknown ones listed for the Admin panel, never dropped (X0-6).

## Tasks

| # | Task | Worker | Size |
|---|---|---|---|
| X0-1 | Partitions 2027 and 2028 and the December guard | Codex-BE, **Opus review** | M |
| X0-2 | `scheme_holdings_history` and archive-before-delete | Codex-BE | M |
| X0-3 | One read helper for any month | Codex-BE | S |
| X0-4 | Keep every raw file read successfully | Codex-BE | S |
| X0-5 | 36-month holdings backfill runner | Codex-BE | M |
| X0-6 | Sector normaliser (reference data) | Codex-BE | S |
| X0-7 | `scheme_facts` table and the extraction runner | Codex-BE | M |
| X0-8 | Integration gate and carry-over list | Claude | S |

### Task X0-1: Partitions 2027 and 2028 and the December guard
**Files:** Create `backend/alembic/versions/<unnumbered>_x0_partitions.py` (`# NUMBERED AT MERGE`); `backend/scripts/jobs/partition_guard.py`; `backend/app/services/ops/partition_guard.py`. Modify `backend/app/services/admin/job_catalog.py` (one `_job` line), `deploy/leapswitch/crontab.leapswitch` (one line), `backend/tests/test_migrations.py` (head literal, by Claude at numbering). Tests: `backend/tests/functional_postgres/test_x0_partitions_pg.py`, `backend/tests/services/ops/test_partition_guard.py`.
**Interfaces:**
- Produces: `missing_partitions(db: Session, today: date) -> list[str]` (names such as `"nav_history_2028"` for `today.year + 1`; `[]` on SQLite); alert word `PARTITIONS_MISSING`; job `partition-guard-yearly`, cron `30 7 * 12 *` (daily in December), expected within 2 hours.
- Consumes: migration 0001's naming `nav_history_<year>` and `transactions_<year>`, partitioned by `date`, with `_default` partitions.
- [ ] **Step 1: red tests.** `test_2027_row_lands_in_2027_partition` (insert a `nav_history` row dated 2027-01-02, assert `tableoid::regclass::text == "nav_history_2027"`; same for `transactions`); `test_2028_partitions_exist`; `test_upgrade_stops_when_default_holds_2027_rows` (assert the exception message names the table and the row count, and nothing was created); `test_downgrade_refuses_non_empty_partition`; guard tests `test_guard_lists_missing_next_year` (partitions only to 2027 on 2027-12-01 returns `["nav_history_2028", "transactions_2028"]`), `test_guard_silent_when_present`, `test_guard_returns_empty_on_sqlite`.
- [ ] **Step 2:** run, see them fail. **Step 3:** implement the migration with `CREATE TABLE IF NOT EXISTS nav_history_<y> PARTITION OF nav_history FOR VALUES FROM ('<y>-01-01') TO ('<y+1>-01-01')` for 2027 and 2028, both tables, guarded by `op.get_bind().dialect.name == "postgresql"`, with the pre-check on the default partition; implement `missing_partitions` from `pg_inherits`; the job emails ops through the existing alert path (copy `TBILL_SERIES_STALE`'s wiring). **Step 4:** SQLite tests pass; the Postgres tests are added to the ledger's Postgres-only list and run on the VM (X0-8). **Step 5:** commit.

### Task X0-2: `scheme_holdings_history` and archive-before-delete
**Files:** Create `backend/alembic/versions/<unnumbered>_x0_holdings_history.py`; Modify `backend/app/models/reference.py` (model `SchemeHoldingHistory`), `backend/app/services/analytics/portfolio_disclosure_retention.py` (`prune_old_batches`). Test: `backend/tests/services/analytics/test_portfolio_disclosure_retention.py` (extend), `backend/tests/models/test_holdings_history_model.py`.
**Interfaces:** Produces table `scheme_holdings_history(scheme_id, month, isin, name, sector, weight_pct, shares, market_value` plus every nullable debt column migration 0070 added to `scheme_holdings`, same names and types`)`, one index `(scheme_id, month)`, unique `(scheme_id, month, isin, name)`; no partitioning. `prune_old_batches(db, today) -> int` keeps its signature and return (batches deleted).
- [ ] **Step 1: red tests.** `test_prune_archives_before_delete` (a month 7 batches old with 3 rows: after the prune the main tables hold none, history holds exactly those 3 with equal weights and sector); `test_prune_keeps_newest_six_months_in_main`; `test_prune_is_idempotent` (run twice, history count unchanged, no error); `test_archive_failure_aborts_delete` (force the insert to raise; assert the old batch still exists); `test_debt_columns_copied` (a row with a rating and yield keeps both).
- [ ] **Step 2:** run, fail. **Step 3:** implement: inside the existing transaction, before the `DELETE`, one set-based `INSERT ... SELECT` for the batches about to be deleted with `ON CONFLICT DO NOTHING` (SQLAlchemy `insert().from_select`, dialect branch for SQLite `OR IGNORE`). **Step 4:** pass, plus the SQLite migration round trip. **Step 5:** commit.

### Task X0-3: One read helper for any month
**Files:** Create `backend/app/services/analytics/holdings_history.py`; Test `backend/tests/services/analytics/test_holdings_history.py`.
**Interfaces:** Produces `holdings_for_month(db, scheme_id: UUID, month: date) -> list[HoldingRow] | None` (main tables for the newest 6 months, history before that, `None` when we hold no such month); `months_available(db, scheme_id: UUID) -> list[MonthRef]` newest first with `source: Literal["main", "history"]`; `history_from(db, scheme_id: UUID) -> date | None` (earliest month we hold). `HoldingRow` fields mirror section 12's list: `isin, name, sector, weight_pct: Decimal, shares: Decimal | None, market_value: Decimal | None`.
- [ ] **Step 1: red tests.** `test_recent_month_reads_main`; `test_old_month_reads_history`; `test_missing_month_returns_none`; `test_months_available_merges_sources_without_duplicates`; `test_history_from_returns_earliest`; `test_no_float_in_rows`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit. No existing caller changes in this task.

### Task X0-4: Keep every raw file read successfully
**Files:** Modify the disclosure ingestion path that already uploads failed files (caller of the code at `portfolio_disclosure_retention.py:47`), `backend/.env.example`; Test beside it.
**Interfaces:** Produces `save_raw_disclosure(amc_key: str, month: date, filename: str, content: bytes) -> bool` (best effort; key `portfolio-disclosures/<amc>/<yyyy-mm>/<filename>`; returns False and logs a warning on any failure, never raises).
- [ ] **Step 1: red tests.** `test_success_file_is_saved_under_key`; `test_upload_failure_returns_false_and_logs_warning`; `test_no_bucket_configured_skips_quietly`.
- [ ] **Steps 2 to 5:** run, implement with the existing storage client, document `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` in `.env.example`, commit. (Setting it on the VM is a step in X0-8.)

### Task X0-5: 36-month holdings backfill runner
**Files:** Create `backend/scripts/backfill_holdings_history.py`; Test `backend/tests/scripts/test_backfill_holdings_history.py`.
**Interfaces:** CLI `--amc <key> --months 36 (--dry-run | --commit | --undo <run_id>)`; writes only to `scheme_holdings_history`, each row tagged with `run_id`; reads the fund houses' own monthly archives through the AMC data pipelines intake (`Docs/orchestration/` AMC pipelines plan). If that intake is not built, this task ends at the script with these three modes and records the Admin wiring in the ledger as a follow-up.
- [ ] **Step 1: red tests.** `test_dry_run_writes_nothing_and_prints_counts`; `test_commit_writes_rows_with_run_id`; `test_undo_removes_exactly_that_run`; `test_existing_month_is_skipped`; `test_house_without_archive_is_reported_not_failed`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit.

### Task X0-6: Sector normaliser (reference data)
**Files:** Create migration `<unnumbered>_x0_sector_map.py`, model `SectorMap` in `models/reference.py`, `backend/app/services/explore/sectors.py`; Modify `backend/app/services/admin/reference.py` (a tab, using its `rows(...)` pattern); Test `backend/tests/services/explore/test_sectors.py`.
**Interfaces:** Produces `canonical_sector(db, raw: str) -> str` (mapped name, or the cleaned raw text and an "unmapped" record when unknown); table `sector_map(raw_sector unique, canonical_sector, status)`; the Admin Reference tab lists unmapped rows.
- [ ] **Step 1: red tests.** `test_five_spellings_map_to_one`; `test_unknown_returns_cleaned_text_and_records_it`; `test_admin_tab_lists_unmapped_only`.
- [ ] **Steps 2 to 5:** run, implement, seed the map from the sectors already in `scheme_holdings` (one-off script, reviewed by the owner before commit), commit.

### Task X0-7: `scheme_facts` and the extraction runner
**Files:** Create migration `<unnumbered>_x0_scheme_facts.py`, model `SchemeFacts` in `models/reference.py`, `backend/app/services/explore/scheme_facts_extract.py`, `backend/scripts/jobs/scheme_facts_extract.py`; Modify `job_catalog.py` and `crontab.leapswitch` (job `scheme-facts-extract`, Sunday 03:00); Test `backend/tests/services/explore/test_scheme_facts_extract.py` with three fixture documents (three fund houses, committed text).
**Interfaces:** Produces table `scheme_facts(scheme_id PK, launch_date, objective, min_lumpsum, min_sip, lock_in_months, exit_load JSON, redemption_days, riskometer, benchmark_name, manager_quals JSON, source_url, as_of, extraction_status)`; `extract_facts(doc_text: str, kind: Literal["sid", "kim", "factsheet"]) -> SchemeFacts` (pure; unknown fields stay `None`); `exit_load` is a list of `{"days_max": int | None, "pct": Decimal-string}` slabs with an `effective` date. The runner reads documents from the bucket prefix `scheme-docs/<amc_key>/<kind>/<yyyy-mm>/<filename>` inside the bucket named by `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` (the same storage client as Task X0-4) through a small `DocumentSource` interface (a fake in the tests); a house or fund with no document gets `extraction_status="no_source"`. **Found 7 Dec (Codex-4):** the fund-manager job keeps no files (`amfi_factsheet_client._download_pdf` holds the PDF in memory only), so the plan's earlier "reads the files the job already fetches" was wrong; the retention hook is Task X0-7b.
- [ ] **Step 1: red tests.** `test_exit_load_one_percent_within_a_year` ("1% if redeemed within 1 year" gives `[{"days_max": 365, "pct": "1.00"}]`); `test_nil_exit_load`; `test_launch_date_and_minimums_parsed`; `test_unknown_fields_stay_none_not_guessed`; `test_no_source_status`.
- [ ] **Steps 2 to 5:** run, implement, pass, commit. This task does not touch the by-hand exit-load setting; X4 switches What-If and Tax to read `scheme_facts`.

### Task X0-7b: Keep the factsheet PDFs the monthly job already downloads
**Files:** Modify `backend/app/services/analytics/amfi_factsheet_client.py` (the one place `_download_pdf` returns bytes; about line 515; confirm the path first) with a single best-effort call; reuse the storage helper of Task X0-4; Test beside it.
**Interfaces:** after a PDF passes the size and header checks, call `save_scheme_document(amc_key: str, kind: Literal["factsheet"], month: date, filename: str, content: bytes) -> bool` (same never-raises, skip-when-no-bucket rules as `save_raw_disclosure`; key `scheme-docs/<amc>/factsheet/<yyyy-mm>/<filename>`). No change to what the job parses, stores or commits.
- [ ] **Step 1: red tests.** `test_download_saves_factsheet_under_key`; `test_save_failure_does_not_change_parse_result`; `test_no_bucket_configured_skips_quietly`. **Steps 2 to 5:** run, implement, pass, commit. SID and KIM documents are not fetched by any job; they enter the same prefix by hand (like the ten hand-import houses) and the guide says so. Depends on X0-4 and X0-7 being merged.

### Task X0-8: Integration gate and carry-over list (Claude; nothing is deployed per wave)
**Carry-over to the combined staging guide (from the Opus review of X0-1, 7 Dec):** (a) before deploying, time `SELECT count(*) FROM nav_history_default;` and the same for `transactions_default` with `	iming` (migration 0001 made partitions only from 2015 and 2020, so these hold all older rows: the migration scans them three times under a table lock, seconds to about a minute); (b) run migration 0072 outside 02:00 to 03:30 IST and 05:40 to 07:00 IST, with no `idle in transaction` session in `pg_stat_activity`; (c) the migration sets a 5-second lock timeout: if it fails with "canceling statement due to lock timeout", re-run it, nothing was created; (d) hard deadline for 0072 and the guard cron: before 06:00 IST on 2 Jan 2027; (e) calibrate the scheme-facts extractor on a handful of real SID, KIM and factsheet documents (the fixtures prove logic only; real text mostly has no colon after the label) before trusting exit-load coverage; (f) generate the sector-map proposal CSV from staging data and have the owner review it before applying; (g) the history backfill (X0-5) has no AMC intake yet: wire it or run it by file; (h) `pg_trgm` needs a role allowed to create extensions (X1-1). (i) X0-5 backfill (G1, low): a duplicate `(isin, name)` row in one month is dropped, not summed (intended; a warning is logged); `--commit` with no reader configured exits 0 and only the JSON says `reader_configured: false`, so check the JSON in any scripted run; scheme ids are checked against the house of the first month's schemes, not `--amc`.
- [ ] **Step 1: integration gate on the developer machine, before this wave merges into `batch/explore-candidate`:** migration round trip up, down, up on SQLite; the SQLite no-op of the partition migration; every X0 test green; the archive test shows a pruned month in history; the Opus review of H0-1 is closed.
- [ ] **Step 2: merge.** `--no-ff` into `batch/explore-candidate`; number this wave's migrations from `mf-migration-ledger.md` and check each is additive; run the affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build` and the guards; Sonnet whole-branch review; record in `decisions.md`, `session.md` and the ledger.
- [ ] **Step 3: carried to the one combined staging guide (master plan Task M4, written only when the owner asks; the manager's Claude runs it on the LeapSwitch VM behind `ls-redesign` after everything is built):** the Postgres-only tests of X0-1 and X0-2 (ledger list); a 2027-dated test row lands in `nav_history_2027`; set `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` and show a raw file in the bucket; install the `partition-guard-yearly` and `scheme-facts-extract` crontab lines (diff, then yes); run each job once by hand as cron runs it; the backfill `--dry-run` for one house; migration before code. **Timing: the owner chose one combined deploy (OD-7 C); the partitions must be live before 2 Jan 2027, 06:00 IST, so the guide and the freeze are the critical path, with a tripwire at about 24 Dec (master plan).**

## Self-review record

| Check | Result |
|---|---|
| Spec coverage (G1, G2, raw files, backfill, sector map, facts, guard) | each has a task |
| Type consistency (`HoldingRow`, `MonthRef`, `SchemeFacts` named once, used by X4) | consistent |
| Review Focus tests present | X0-1, X0-2, X0-3, X0-4, X0-6 |
| Proportion | tasks name signatures and tests, no bodies |
