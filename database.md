# Database Changelog

> Running changelog of database/schema changes only — tables/columns added or changed, migrations, index/constraint changes. Distinct from `Docs/PRDs/Database-Schema-Unifolio.md`, which stays the current schema as it stands today, not a change history. This file records changes that have actually been migrated, not designed/planned changes still awaiting implementation — see `backend.md`/`decisions.md` for in-progress schema work not yet landed. Backfilled 2026-08-14; append new entries at the bottom, dated, never rewrite past ones.

## 2026-08-04 — Migration 0001: initial schema

`0001_initial_schema` — every table from the Database Schema doc's v1.1: `users`, `household_members`, `imports`, `schemes`, `folios`, `transactions` (partitioned by `RANGE(date)`, yearly), `nav_history` (partitioned, yearly), `scheme_ter`, `scheme_aaum`, `benchmark_index_history`, `arn_directory`, `portfolio_snapshots`, `fund_scores`, `otp_requests`, `sessions`. `users.phone_number`: `UNIQUE NOT NULL` from day one. All money/units/NAV columns `NUMERIC`, never `FLOAT`. PAN is now persisted on `household_members.pan_encrypted`/`pan_lookup_hash` (migration `0015`); the raw CAS PDF is retained 30 days then deleted, outside the primary DB. ADR-004 reopened 2026-09-18 — see Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md.

## 2026-08-06 — Migration 0002: transaction dedupe constraint widened

`0002_transaction_dedupe_includes_type` — `transactions`' dedupe unique constraint widened from `(folio_id, date, amount, units)` to `(folio_id, date, amount, units, type)`. No data transformation; existing rows untouched, only the duplicate-detection rule going forward changes. Dialect-aware migration (SQLite batch-mode table recreation vs. Postgres `DROP`/`ADD CONSTRAINT`).

## 2026-08-1X — Migration 0003: CAS import lifecycle and coverage gaps

`0003_cas_import_lifecycle_and_coverage_gaps` — `imports` gains `error_code`, `error_message`, `source_tab`, `statement_from_date`, `statement_to_date`, `expires_at` (all nullable). `folios` gains `has_coverage_gap` (`BOOLEAN NOT NULL`, default false) and `coverage_gap_details` (JSON — Postgres `JSONB`, SQLite generic `JSON`; note this predates the Migration Plan guardrail doc's explicit "no dialect-specific JSON literal" guidance being checked against new work, see `decisions.md`'s 2026-08-14 entry on the multi-method-auth schema being the first design explicitly confirmed compliant). New `TransactionType` enum value: `opening_balance`.

## 2026-08-14 — Migration 0004 landed: multi-method auth schema

Built, tested, and committed as Task 1 of `Docs/superpowers/plans/2026-08-14-multi-method-auth-backend-plan.md` (commit `39db87d`, migration `0004_multi_method_auth_identities`), with an upgrade/downgrade round-trip test. Actual changes:
- New table `auth_identities` — one row per linked auth method (`phone_otp`/`email_otp`/`google`) per user; `UNIQUE(provider, provider_subject)`.
- New table `pending_identity_verifications` — holds a verified-but-not-yet-attached Google/email identity during the mandatory phone-gate or account-linking step-up flow.
- `otp_requests`: `phone_number` becomes nullable, new nullable `email` column, new check constraint enforcing exactly one of the two is set.
- `sessions`: new `auth_method` column (`NOT NULL`, backfilled to `phone_otp` for pre-existing rows).
- `users.phone_number` is explicitly **unchanged** — stays `UNIQUE NOT NULL` as it has been since migration 0001 (an earlier design draft would have loosened this; reversed before implementation — see `decisions.md`).

Landing this migration also removed every OTP/session-related route's old direct-phone-lookup code path (Task 9) — every login now resolves through `auth_identities`. That created a real gap the implementation plan itself missed: **no migration was ever written to backfill existing `users` rows into `auth_identities`.** Flagged as Critical Finding 2 of the final whole-branch review (see `backend.md` and `log.md`'s 2026-08-14 entries) and closed in the same session: migration `0005_backfill_phone_otp_identities.py` now does the one-time backfill (Core-literals-only, re-runnable, documented no-op downgrade), landed as part of commit `2784b61`, independently re-verified clean.

**Local-dev gotcha confirmed 2026-08-15:** a pre-existing `unifolio_dev.db` (SQLite) that predates this feature stays pinned at whatever revision it was last migrated to — starting the backend against it does NOT auto-apply new migrations. This surfaced as a real `/auth/otp/request` failure for the email channel (`otp_requests.email` didn't exist on disk yet, `alembic current` showed `0003` against a `0005` head). Fixed by running `alembic upgrade head`, confirmed directly against the SQLite schema (not just alembic's own bookkeeping) — `otp_requests` gained `email`/lost its `phone_number NOT NULL`, both new tables and `sessions.auth_method` all present. Then confirmed end-to-end against the running server: a genuine pre-2026-08-14 user (created before this feature existed) logged in successfully via phone — direct proof the 0005 backfill correctly protects real, not just synthetic, data — and a fresh email signup correctly triggered `phone_required`. **Why this matters:** anyone picking up `authsetup` fresh with an existing dev DB needs `alembic upgrade head` before testing this feature, not just `pip install`+ run.

## 2026-08-17 — Migration 0006: email+password auth (Superseded)

`0006_email_password_auth` — added `EMAIL_PASSWORD` to enum, `password_hash` columns, and password reset/email confirmation tables. *(Superseded by migrations 0007/0008 below).*

## 2026-08-17/18 — Migration 0007 & 0008: Email-OTP Signup and Full Password Removal

- **`0007_email_otp_signup`**: Widened `otp_requests` check constraint to support both email and phone channels; generalized `otp_requests` for inline email OTP verification.
- **`0008_remove_password_auth`**: Fully dropped `password_reset_tokens` and `email_confirmation_tokens` tables. Dropped `password_hash` and `email_confirmed_at` from `auth_identities` and `pending_identity_verifications`.
- Enum state: `EMAIL_OTP` is active; `EMAIL_PASSWORD` remains defined in the DB enum as an unused benched value (since Postgres cannot cheaply drop enum values).
- Schema is 100% clean, verified with `alembic upgrade head` and 449 passing tests.

## 2026-09-02 — Migrations 0009-0011: compliance-audit fixes (F5/F3), Postgres JSON idiom

- **`0009_scheme_ter_nullable_value`**: no schema-shape change beyond documenting `scheme_ter.ter_value`'s existing nullability as "checked, no match" rather than "not yet checked."
- **`0010_widen_import_and_transaction_enums`**: widens the `importstatus` native Postgres enum and rebuilds the `transactions_type_check` CHECK constraint to include `opening_balance` — closes a real enum-drift gap (migration 0003 added the value to the ORM/SQLite CHECK but never to the Postgres-native enum type).
- **`0011_household_members_one_self_row`**: partial unique index on `household_members(user_id) WHERE relationship = 'self'`, via `sqlite_where=`/`postgresql_where=` on one `op.create_index` call. A read-only check against the dev DB first confirmed zero existing violations, so no data-migration remediation was needed. Paired with a `DuplicateSelfMemberError` → 409 application guard.

## 2026-09-10 — Migrations 0012/0013/0014: Analytics precompute, account deletion, recompute generation tracking

- **`0012_analytics_sections`**: backing tables for the Analytics precompute contract (`GET /analytics/{scope}` replacing the 14 deleted per-section endpoints).
- **`0013_account_deletion_grace_period`**: schema for the investor-batch account-deletion feature (5-day grace period + exit survey + household cascade).
- **`0014_analytics_recompute_generation`**: generation/versioning column(s) so a stale precompute-cache row can be detected and invalidated rather than served forever.

## 2026-09-18/24 — Migrations 0015/0016: PAN persistence, CAS file retention, upload-time PAN claims (ADR-004 reopened)

- **`0015_pan_and_cas_file_storage`**: `household_members` gains `pan_encrypted` (AES-256-GCM envelope-encrypted, base64) and `pan_lookup_hash` (HMAC-SHA256, deterministic, for equality matching without decrypting another household's PAN) — the lookup-hash index was made `UNIQUE` in a same-day review fix (nullable-safe on both dialects; only non-null hashes are constrained distinct). `imports` gains `file_reference` (opaque storage key for the retained CAS PDF; local disk in dev, S3 in production) and `file_expires_at` (30 days from upload, swept by a manual CLI entry point). Supersedes the original ADR-004 "no PAN, no raw file" decision — see `decisions.md`.
- **`0016_pending_pan_claims`**: `household_members.pan_pending_until` — non-null means the PAN above is an upload-time claim not yet finalized by Confirm Import (released on discard or after a 65-minute timeout). Moves the PAN check/claim from Confirm-time to upload-time; see `decisions.md`'s 2026-09-24 entry.

`Database-Schema-Unifolio.md` stays synced through 0016 (checked current as of this pass).

## 2026-09-29 — Migration 0018: CAS member detection (uncommitted at time of writing)

- **`0018_cas_member_detection`**: `household_members` gains `origin`, `name_source` (both NOT NULL with server defaults `manual` / `user_entered`), `name_updated_at`, `details_completed_at`, `lock_reason`, `pan_source`, `pan_verified_at`, `detected_pan_encrypted`, `detected_pan_hash`, `detected_from_import_id` (FK to `imports`, `ON DELETE SET NULL`); `relationship` becomes nullable. Four CHECK constraints (`ck_member_relationship_when_complete`, `ck_member_other_label`, `ck_member_lock_reason`, `ck_member_detected_pan_pair`) and index `ix_member_user_detected_pan_hash (user_id, detected_pan_hash)`. `imports` gains `upload_group_id` (indexed). New audit tables `household_member_name_changes` and `household_member_merges`.
- **Never-relock trigger** `trg_member_never_relock` (SQLite trigger; Postgres function `member_never_relock()` plus trigger) rejects any update that clears `details_completed_at` or sets `lock_reason` on an unlocked member (I15). Created after the batch block because the SQLite batch rebuild drops triggers; SQL is a frozen copy of `app/db/member_trigger_sql.py`.
- **Postgres specifics**: the four `household_members` enum types are created explicitly (`op.add_column` does not emit `CREATE TYPE`) and named by the codebase convention (`memberorigin`, `membernamesource`, `memberpansource`, `memberlockreason`, `namechangereason`), not the spec's snake_case. On SQLite, the nullability change, CHECKs and the FK go through one `batch_alter_table` (plain `add_column` silently skips the FK).
- **No backfill**: the DB is wiped before testing (M20); the CHECKs would reject pre-existing member rows. Downgrade assumes no locked members.
- **Not verified on Postgres**: `tests/functional_postgres` was never run (no Docker in WSL). Run it once against a local Postgres before merge.

`Database-Schema-Unifolio.md` is synced through 0018 (v1.6).


## 2026-09-30 — Migrations 0019, 0020 (staging QA fixes)

- **`0019_user_primary_goals`** (expand phase): `users.primary_goals` — JSONB on Postgres with CHECK `ck_users_primary_goals_allowed` (array of 1–4 items, contained in the four allowed goals; written as a CASE so a scalar fails the CHECK instead of raising), JSON on SQLite. Backfilled from `primary_goal`; `primary_goal` is kept for rolling deploys. **Not run on Postgres** (no TEST_DATABASE_URL).
- **`0020_import_statement_period_backfill`** (data only): fills `imports.statement_from_date` / `statement_to_date` from `raw_parser_output.statement_period` (`from_` or `from`, `DD-Mon-YYYY` or ISO); unreadable rows stay NULL. Downgrade is a no-op.
- ~~**Pending, later release — `0023`** (was reserved as "0021"): re-backfill `primary_goals` from `primary_goal` for rows old tasks wrote during the rollout, then drop `users.primary_goal` and the `primarygoal` enum type.~~ **Done by migration 0053 (2026-11-03), without the re-backfill: the UI round 2 goals change cleared every saved goal because no old goal maps to a new one.**

`Database-Schema-Unifolio.md` synced through 0020 (v1.7).


## 2026-10-01 — Migrations 0021, 0022 (consent, onboarding and profile changes) — uncommitted, awaiting review

- **`0021_member_contact_fields`**: `household_members.phone_number` and `email` (nullable strings; contact info only, unverified — Q8). Self member shows the account phone/email read-only (Q9). No backfill (QE).
- **`0022_consent_records`**: new table `consent_records` (append-only audit trail): `id`, `user_id`, `action` (given/withdrawn), `purpose_code`, `document_type` (tos/privacy/pan_disclaimer), `document_version`, `document_sha256`, `recorded_at`, `surface`, `ip_truncated` (IPv4 /24, IPv6 /48), `ip_hmac` (HMAC-SHA256 under a key derived from `PAN_LOOKUP_PEPPER` with a fixed label; raw IPs are never stored), `user_agent`, `device_id`, `related_import_id`, `related_file_sha256`. Index on `(user_id, purpose_code, recorded_at)`. **Deliberately no foreign keys**, so a user hard-delete neither cascades into nor is blocked by these rows; per Q6 they are kept indefinitely (no retention job).
- **Append-only triggers**: SQLite `trg_consent_no_update` / `trg_consent_no_delete`; Postgres function `consent_records_append_only()` plus trigger `trg_consent_append_only` (BEFORE UPDATE OR DELETE). SQL is a frozen copy of `app/db/consent_trigger_sql.py`. The model also attaches the triggers via `after_create` so `create_all` test DBs get them.
- **`pending_identity_verifications.consent_snapshot`**: the sign-up consent the user accepted is held here until the OTP verifies, then written as `consent_records` rows.
- **Not verified on Postgres**: `tests/functional_postgres` (cascade deletes, trigger test) could not be run — no Postgres available in the session. Run once before merge.
- ~~Pending, now numbered **0023**: drop `users.primary_goal`~~ (done by 0053, see below).

## 2026-10-01 — Migration 0023: member profile completion

`0023_member_profile_completion` (down_revision `0022`) — written and tested on SQLite only; not yet applied anywhere. Postgres paths unverified (`functional_postgres` skipped, no `TEST_DATABASE_URL`): run before deploy.
- `household_members`: drops `details_completed_at`, `lock_reason`, `ck_member_relationship_when_complete`, `ck_member_lock_reason` and the never-relock trigger (SQLite `trg_member_never_relock` / Postgres `member_never_relock()`). Adds `pan_conflict` (`memberpanconflict`, `other_account`) with CHECK `ck_member_pan_conflict_has_pan`. `MemberNameSource` gains `user_edited`.
- **Backfill:** a locked row's `detected_pan_*` is copied into `pan_encrypted` / `pan_lookup_hash` (`pan_source='cas'`, verified now), only for the earliest row per hash and only when no row already holds that hash; rows whose PAN another account holds (and later same-account duplicates) keep `detected_pan_*` and are flagged `pan_conflict='other_account'`.
- Downgrade restores the columns and trigger from a frozen SQL copy.
- ~~The deferred `users.primary_goal` drop is renumbered 0023 -> **0024**~~ (done by 0053, see below).

## 2026-10-06 — Migration 0025: transaction origin and cost source

`0025_transaction_origin_cost_source` (down_revision `0023`; 0024 stays reserved for the deferred `users.primary_goal` drop) — `transactions` gains `origin` (`VARCHAR(16)` NOT NULL DEFAULT `'cas_row'`, CHECK `cas_row`/`cas_opening`/`manual`) and `cost_source` (`VARCHAR(16)` NULLABLE, CHECK `cas_cost`/`nav_on_start`/`manual`). VARCHAR + CHECK on Postgres to match the partitioned table's existing convention (see 0010); `ADD COLUMN` on the parent propagates to every partition. Data step: every existing `opening_balance` row becomes `origin='manual'`, `cost_source='manual'` (only the manual modal wrote them before). Downgrade deletes `cas_opening` rows first. Postgres path unverified here (plan checkpoint: run on staging).

## 2026-10-06 — Migration 0026: twin same-day rows and new row types

`0026_twin_rows_and_row_types` — `transactions` gains `balance_units` (`NUMERIC(18,3)` NULLABLE, the CAS running balance after the row) and `occurrence` (`SMALLINT` NOT NULL DEFAULT 1). Unique key `uq_transactions_folio_date_amount_units_type` replaced by `uq_transactions_folio_date_amount_units_type_occ` on `(folio_id, date, amount, units, type, occurrence)` (still contains partition key `date`). `TransactionType` gains `reversal`, `gift_in`, `gift_out`, `bonus` (`segregation` already existed): the Postgres CHECK is rebuilt, and `ALTER TYPE transactiontype ADD VALUE` runs only if a native type exists. No backfill: existing rows get occurrence 1 and a NULL balance, healed on overlap by confirm's matcher. Downgrade deletes twins (`occurrence > 1`) and new-type rows.

## 2026-10-06 — Migration 0027: folio_key and transaction_imports

`0027_folio_key_and_transaction_imports` — `folios.folio_key` (whitespace-stripped `folio_number`, backfilled, then NOT NULL); unique constraint `uq_folio_member_scheme_number` replaced by `uq_folio_member_scheme_key` on `(household_member_id, scheme_id, folio_key)`. Existing duplicate folios (same member, scheme, key) are merged in the migration: the folio with most rows is kept, rows it already has are dropped with their import links moved, the rest are re-pointed, and each kept folio's CAS opening rows are normalised (earliest only, none when real rows predate it). New table `transaction_imports` `(transaction_id, transaction_date, import_id)`, PK `(transaction_id, import_id)`, composite FK to `transactions(id, date)` (partitioned parent; Postgres 12+), `import_id` FK `ON DELETE CASCADE`, index `ix_transaction_imports_import_id`. Seeded with one link per existing row, then with a `raw_parser_output`-driven backfill (each import gets every `cas_row` row of its listed folios inside its statement period). Helper logic is frozen copies of app code. Downgrade drops the table and restores the old unique key; merged folios stay merged.

## 2026-10-06 — Migration 0028: AMFI scheme master and plan_verified

`0028_scheme_master_and_plan_verified` — `schemes` gains `isin_reinvest`, `base_name`, `plan_type` (`direct`/`regular`, Postgres enum `schemeplantype`, `VARCHAR(16)` on SQLite), `is_active` (BOOLEAN NOT NULL DEFAULT true), `source` (`amfi`/`casparser`/`cas_only`, enum `schemesource`, NOT NULL DEFAULT `amfi`); `schemes.amfi_code` becomes NULLABLE (closed funds seen only on a CAS; UNIQUE kept). New indexes `ix_schemes_isin`, `ix_schemes_isin_reinvest`, `ix_schemes_amc_base (amc_name, base_name)`. `folios.plan_verified` (BOOLEAN NOT NULL DEFAULT false). No data backfill here: the master is populated by the daily `refresh_scheme_master` job. Downgrade raises if any scheme has a NULL `amfi_code`.

## 2026-10-06 — Migration 0029: snapshot history fields and encrypted review sessions

`0029_snapshot_fields_and_preview_sessions` — `portfolio_snapshots` gains `invested_value` (`NUMERIC(18,2)` NULLABLE), `is_partial` (BOOLEAN NOT NULL DEFAULT false), `missing_scheme_ids` (JSONB on Postgres / JSON on SQLite, NULLABLE) and `data_version` (`BIGINT` NOT NULL DEFAULT 0; epoch ms of the member's latest confirmed import). `imports` gains `preview_state` (`TEXT` NULLABLE, encrypted JSON of an in-progress review session) and the `ImportStatus` value `previewing` (`ALTER TYPE importstatus ADD VALUE` on Postgres). No backfill: old snapshots have `data_version` 0 and are rebuilt on next read. Downgrade deletes `previewing` rows; the Postgres enum value stays (0010 precedent).

`Docs/PRDs/Database-Schema-Unifolio.md` synced through 0029 (v1.9). Verified on local Postgres 16 (2026-10-06): 0028↔0029 down/up round-trip clean, `tests/functional_postgres` 14 passed (0025–0028 were round-tripped in Phases 3–5). Not yet run on staging.

## 2026-10-07 — Migration 0030: otp_requests.consent_snapshot

`0030_otp_request_consent_snapshot` — `otp_requests` gains `consent_snapshot` (JSONB on Postgres / JSON on SQLite, NULLABLE): a phone sign-up's T&C + Privacy agreement captured at the "Get OTP" click (same shape as `pending_identity_verifications.consent_snapshot`), copied onto the pending record at verify. Additive, no backfill. Downgrade drops the column. Verified on local Postgres 16 (2026-10-07): 0029→0030→0029→0030 clean, column type `jsonb`. Not yet run on staging. (Also 2026-10-07, no schema change: `users.deletion_scheduled_at` is now set 30 days out instead of 5.)

## 2026-10-08 — Migration 0031: schemes.ter_scheme_code (TER link)

`0031_scheme_ter_link` — `schemes` gains `ter_scheme_code` (SEBI's scheme code from AMFI's TER feed, `NSDLSchemeCode`), `ter_link_source` (`exact_name` / `manual`) and `ter_linked_at`, all NULLABLE, plus an index on `ter_scheme_code`. Set once per scheme by the TER job by exact cleaned name; every month joins by code. Additive, no backfill. Verified on local Postgres 16 (2026-10-08): 0030↔0031 round trip clean. Not yet run on staging. The deploy also clears `scheme_ter` once (the 7 Oct fuzzy TERs).

## 2026-10-08 — Migration 0032: transactions.stamp_duty

`0032_transaction_stamp_duty` — `transactions` gains `stamp_duty NUMERIC(14,2)` NULLABLE: the stamp duty charged on a purchase, SIP, switch-in or dividend reinvestment (0.005% from 1 Jul 2020), NULL for other rows and for rows imported before 0032 (no backfill; staging is wiped). On Postgres a plain `ALTER TABLE` on the partitioned parent reaches every partition; SQLite uses batch mode. Verified on local Postgres 16 (2026-10-08): 0030→0032→0030→0032 clean, the column on the parent and all 8 partitions, 43 Postgres/migration tests pass. Not yet run on staging.

## 2026-10-09 — Migration 0035: scheme_fund_managers

`0035_scheme_fund_managers` — new table `scheme_fund_managers` (attribute 04): `scheme_id` FK → `schemes`, `manager_name`, `role`, `sequence_order`, `managing_since_raw`, `managing_since` DATE NULL ("inception" stays NULL with the raw text kept), `reference_period` DATE (the month), `match_method` (how the fund was matched: ISIN / exact / fuzzy), `match_confidence` NUMERIC(4,3) NULL, unique on (`scheme_id`, `manager_name`, `reference_period`), index on `scheme_id`; FK to `schemes` (no cascade). Written by the monthly job and the manual CLI; read by the analytics section (latest month per scheme, nothing older than 3 months). Additive. Verified on local Postgres 16 (2026-10-09 round trip; 2026-10-10 a full job + 10 manual imports wrote 19,389 rows across 8,898 schemes / 50 AMCs). Not yet run on staging.

## 2026-10-09 — Migration 0033: benchmark_index_history.return_type

`0033_benchmark_return_type` — enum `benchmarkreturntype` (`price`, `tri`); `benchmark_index_history.return_type` NOT NULL default `price`; primary key widened to (`index_name`, `date`, `return_type`). Downgrade deletes TRI rows first. Postgres round trip clean (9 Oct). Not yet run on staging.

## 2026-10-09 — Migration 0034: scheme_rankings, ranking_weights

`0034_scheme_rankings_and_ranking_weights` — `scheme_rankings` (one row per scheme per computation, PK (`scheme_id`, `computed_at`): composite score, category rank/size, percentile, the factor values and their percentiles; a separate table from Scorer v1's `fund_scores` on purpose) and `ranking_weights` (singleton row, `id = true` check, seeded 25/25/20/15/15; an empty table falls back to the same defaults). Postgres round trip clean. Not yet run on staging.

## 2026-10-10 — Migrations 0036/0037: scenario simulator

`0036_scenarios_and_scenario_results` — `scenarios` (window, type, `is_ongoing`, `display_rank`, `parent_scenario_id` for phases, quick stats NUMERIC(8,2), `had_redemption_freeze_schemes` text[] on Postgres / JSON on SQLite), `scenario_scheme_results` (`pct_change` NUMERIC(10,2), `is_proxied`, `proxy_basis`), `scenario_category_averages` (`avg_pct_change` NUMERIC(10,2), `scheme_count`), `scenario_hypothetical_assumptions`. `0037_seed_scenario_library` — 34 scenarios (31 top-level, 8 curated) and 45 hypothetical assumptions with Python-generated ids. Postgres round trips clean (10 Oct). Not yet run on staging.

## 2026-10-10 — Migration 0038: nav_history.nav NUMERIC(14,4)

`0038_nav_history_wider_nav` — `nav_history.nav` NUMERIC(10,4) → NUMERIC(14,4): IL&FS infrastructure-debt units (₹10 lakh face value) overflowed and aborted the NAV backfill. No table rewrite on Postgres; no-op on SQLite; downgrade deletes NAVs ≥ 1,000,000 first. Postgres round trip clean (10 Oct). Not yet run on staging.

## 2026-10-20 — Migrations 0042/0043: scenario phase dates and unique top-level names

`0042_us_iran_phase_end_dates` — data only: sets `end_date` 2026-04-01 on the "US-Iran war -- Shock" phase and 2026-07-07 on "US-Iran war -- Partial recovery" (matched by name where `parent_scenario_id IS NOT NULL`); downgrade restores 2026-04-02 / 2026-07-08. Phase results are not recomputed by the migration (run `scripts/compute_all_scenarios.py`). `0043_scenarios_unique_top_level_name` — partial unique index `uq_scenarios_top_level_name` on `scenarios(name) WHERE parent_scenario_id IS NULL` (same index on the `Scenario` model); raises while duplicate top-level names exist (clean them first with `scripts/dedupe_scenarios.py`). No other schema change in the analytics UX fixes: the History month detail is computed on click and `scheme_rankings` is untouched. **Not run on PostgreSQL locally** (Docker access denied in the build environment): the Postgres roundtrip test `test_0043_postgres_unique_top_level_name_roundtrip` must run before deploy.

## 2026-10-26 — Migration 0044: news_items table, stock_master.nse_symbol (chains after 0045)

`0044_news_items_and_nse_symbol` — new table `news_items` (GDELT feed, Home News backend, ui-redesign NB1): `id` (Uuid PK), `source`, `title`, `url` (`UNIQUE uq_news_items_url`), `published_at`/`ingested_at` (`DateTime(timezone=True)`), `language` (default `en`), `entity_tags` (JSON/JSONB list of tag dicts, default `[]`), `tier` (Integer, `CHECK (tier BETWEEN 1 AND 7)`), index `ix_news_items_published_at`. `stock_master` gains a nullable `nse_symbol` (String(32)) — stays NULL until a later job fills it (deferred, O5), used by the news tagger only when present. **Revision chain note:** 0045 (benchmark enum widening) was already the head when this revision was written, so 0044's `down_revision` is `0045`, not `0043` — the chain is `0043 -> 0045 -> 0044` and `alembic heads` now prints `0044 (head)`. SQLite round trip clean (upgrade head, downgrade 0045, downgrade 0043, upgrade head). Postgres roundtrip test (`tests/functional_postgres/test_news_migration_0044.py`) written but not run here (no local `TEST_DATABASE_URL`) — must run before deploy.


## 2026-10-27 — Migration 0046: job_runs table (chains after 0044)

`0046_job_runs` — new additive table `job_runs`: `job_name` (String(64) PK), `last_success_at` (`DateTime(timezone=True)`, NOT NULL). One row per batch job, written only on a successful run. First user: `refresh_news`, so the Home news route reports `feed_as_of` as the last successful refresh rather than the newest inserted article (a healthy run that finds only duplicates inserts nothing). Chain is now `0043 -> 0045 -> 0044 -> 0046`; `alembic heads` prints `0046 (head)`. SQLite round trip covered in `tests/test_migrations.py`; real Postgres round trip (`tests/functional_postgres/test_job_runs_migration_0046.py`) run against a throwaway `postgres:16-alpine` container: upgrade, insert, downgrade to 0044, upgrade, passed.



## 2026-10-28 — Individual Fund routes and the ledger `scheme_id`: no migration, head stays 0046

The Individual Fund page routes (PR #31) and the optional `scheme_id` on ledger entries (PR #35) read existing tables only and add no table, column or index. `alembic heads` still prints `0046 (head)`; the next migration number is `0047`.
## 2026-11-02/03 — Migrations 0047 to 0052 (the change requests release; head goes 0046 to 0052)

- **0047** — `scheme_reported_valuation` (fund-factsheet P/E and P/B as printed, with `as_of`, basis and method) and new `stock_master` columns `bse_scrip_code`, `pe_as_of`, `pb_as_of`, `pe_source` (BSE price file and the per-stock ratio dates).
- **0048** — drops the composite ranking tables (`scheme_rankings`, `ranking_weights` from 0034) because Performance Ranking replaces Fund Ranking; the downgrade recreates them (verified identical to 0034). Check `Docs/orchestration/2026-10-23-home-functionality-backend-spec.md` for any reader of `scheme_rankings` before the deploy.
- **0049** — benchmark registry: `benchmark_index_history.index_name` from an enum to text, new `benchmark_index_master` (23 rows seeded; further indices are one `IndexSpec` row in `benchmark_registry.py`, no migration: 79 now) and `scheme_benchmark` (declared name, mapped and tracked index key, match quality). Its downgrade refuses once new text index keys exist.
- **0050** — Head of Family: `household_members.is_head` (BOOLEAN, partial unique index one head per user, backfilled from the Self row), `head_change_requests` (status, four verified-at stamps, snapshot JSON, `undo_token_hash`, `undo_expires_at`, partial unique index one pending request per user, FKs cascade on user and member delete) and `otp_requests.purpose` (NULL means sign-in).
- **0051** — `contact_change_events` (`user_id` FK cascade, `channel`, `old_value`, `new_value`, unique `token_hash`, `created_at`, `expires_at`, `reversed_at`): the "this was not me" link (7 days) and the 7-day cooling-off.
- **0052** — `stock_master.book_value_per_share` NUMERIC(18,6), `book_value_as_of` DATE, `book_value_filing_ref` TEXT, `book_value_basis` VARCHAR (all nullable): book value read from NSE filings (T2.12 Step B).
Up, down, up was run on Postgres for 0050, 0051 and 0052. The next free number is `0053` (reserved by the UI round 2 plan for its goals migration; its `down_revision` must be `"0052"`).

## 2026-11-03/04 — Migration 0053 (UI round 2, the six life goals; head goes 0052 to 0053)

- **`0053_primary_goals_life_goals`** (`down_revision` `"0052"`; file `backend/alembic/versions/0053_primary_goals_life_goals.py`):
  - **Upgrade:** `UPDATE users SET primary_goals = NULL` (no old goal maps to a new one, so saved goals are cleared, not converted); on Postgres drop and recreate the CHECK `ck_users_primary_goals_allowed` as `primary_goals IS NULL OR` an array of **1 to 6** items all contained in `["wealth_creation","retirement","childrens_education","buy_home","financial_freedom","tax_planning"]` (the same `CASE WHEN jsonb_typeof(...) = 'array'` form as 0019); drop column `users.primary_goal`; on Postgres `DROP TYPE IF EXISTS primarygoal`. The column is dropped, not altered, because Postgres cannot remove values from an enum.
  - **Downgrade:** clear goals, drop the new CHECK, recreate the `primarygoal` type (the four old values) and the `primary_goal` column, restore the old four-code 1 to 4 CHECK.
  - **Verified:** up, down, up on Postgres 16; a row seeded with an old code before 0053 is NULL after; the CHECK refuses a bad value, an empty list, seven items, an old code and a scalar and accepts one and six; `\d users` has no `primary_goal`, `pg_type` has no `primarygoal`; the SQLite round trip in `tests/test_migrations.py`; `tests/functional_postgres` 46 passed.
  - **Release note:** old code on the new schema fails every `users` query (the old model selects the dropped column); new code on the old schema works except saving the new goal codes. The deploy guide therefore stops the backend and worker, starts the new code and migrates at once (`Docs/orchestration/2026-11-04-staging-deploy-guide-ui-round-2.md`).
- This completes the old deferred "drop `users.primary_goal`" item (reserved as 0021, then 0023, then 0024).
- `alembic heads` prints exactly `0053 (head)` on the merge of the change-requests release into UI round 2 (commit `1aad77c2`); the release itself ends at `0052`. The next free number is `0054`; the manager asks the owner before taking it (`Docs/orchestration/2026-11-03-release-branch-model.md`).

## 2026-12-10/11 - Migrations 0085 to 0096 (Gold and Real Estate program; head goes 0084 to 0096)

- `0085_gre_spine`: asset spine tables and gold/property detail tables (see `backend.md`). `0086_gre_metals`: `metal_rates`, `metal_rate_anchors`, `gold_etf_backing`, `metal_rate_calibrations`. `0087_gre_plumbing`: seeds feature flags `gold` and `real_estate` (off, three environments) and four notification kinds; no table. `0088_gre_consent_purpose` and `0091_gre_consent_document_type`: `asset_tracking` added to the consent enums (Postgres `ALTER TYPE`). `0089_gre_price_index`: `price_index_series`. `0090_gre_re_reference`: `pin_directory`, `stamp_duty_rules`. `0092_gre_rr`: `rr_rates` and `property_details.rr_zone_ref` foreign key (SET NULL). `0093_gre_sgb`: `sgb_series` and `gold_details.sgb_series_id` foreign key (RESTRICT). `0094_gre_borrower_share`: nullable `borrower_share_pct` on loans. `0095_gre_gold_splits`: `scheme_corporate_actions`. `0096_gre_reminder_state`: `asset_reminder_state`.
- All additive. `sv2-retire-rc` also uses 0085 and is left out until staging. Numbering ledger: `Docs/orchestration/mf-migration-ledger.md`.

---

## Catch-up entry, 18 Dec 2026: migrations 0054 to 0099 (one-line summaries)

*Added by the documentation refresh. This journal previously stopped at 0053. The summaries below are the first line of each migration's own docstring (`backend/alembic/versions/`, code truth `36a7d8f1`); they are a map, not the full per-migration detail that earlier entries carry. Table and column detail is in `Docs/PRDs/Database-Schema-Unifolio.md` Part C. Head is 0099; one number in the sequence is unused.*

| No. | File | What it does |
|---|---|---|
| 0054 | `auth_request_guard` | Store short-lived, keyed hashes for the auth request guard. Revision ID: 0054 Revises: 0053 Create Date: 2026-11-18 |
| 0055 | `settings_flags` | Add effective-dated settings and environment-scoped feature flags. |
| 0056 | `source_checks` | Add the outside-source check state table. |
| 0057 | `notifications` | Add notification catalogue, records, deliveries, preferences and suppressions. |
| 0058 | `stored_objects` | Add the encrypted object store. |
| 0059 | `source_layer` | Add the shared CAS and MF Central source layer. |
| 0060 | `admin_core` | Add the email-only admin foundation and job recording tables. |
| 0061 | `admin_security_fixes` | Harden Admin sign-in sources (additive security review fixes). |
| 0062 | `contacts` | Add contact directory models and extend the shared ARN cache. |
| 0063 | `folio_health_and_reminder_columns` | Add nullable folio health and member reminder columns. |
| 0064 | `admin_modules` | Add five tables for the admin modules. |
| 0065 | `journal` | Add Journal tables. |
| 0066 | `tax_tables` | Add tax rules, profiles, scheme class storage and TDS. |
| 0067 | `tax_rules_seed_2026_27` | Seed v2026.1. D6 inputs remain marked CA placeholders, not approvals. |
| 0068 | `vault` | Add Vault tables. |
| 0069 | `vault_consent_wording` | Add updated Vault consent drafts without changing historical versions. Owner approved the wording on 3 Dec 2026; the existing approval/publication workflow stil |
| 0070 | `debt_p1_columns` | Nullable bond attributes and additional reported debt metrics. |
| 0071 | `debt_p3_peer_stats_class_log` | Debt peer thresholds and fund classification history. Revision ID: 0071 Revises: 0070 |
| 0072 | `x0_partitions` | Add the 2027 and 2028 NAV and transaction partitions. |
| 0073 | `x0_holdings_history` | Archive holdings independently of retained disclosure batches. |
| 0074 | `x0_sector_map` | Sector names and their reviewed canonical mapping. |
| 0075 | `x0_scheme_facts` | Scheme facts extracted from retained reference documents. |
| 0076 | `x1_scheme_search_columns` | Add nullable Explore scheme identity and search columns. |
| 0077 | `x1_fit_consent` | Add the Explore fit purpose and document type without rewriting consent. |
| 0078 | `x2_explore_fund_metrics` | Create the empty reference-data Explore metrics table. |
| 0079 | `x2_fund_score_v2` | Empty monthly Scorer V2 reference table; Explore has no writer. |
| 0080 | `x2_user_watchlist` | Account watchlist and switchable notification categories. |
| 0081 | `x4_valuation_tables` | Monthly reference valuations; writers normalise months to their first day. |
| 0082 | `x4_fund_news_items` | Retain fund-matched news separately from the Home feed. |
| 0083 | `fixbe_user_watchlist_scheme_index` | Index fund-level watchlist alert lookups. |
| 0084 | `sv2_score_hold_columns` | Add the Scorer V2 review reason and publication timestamp. |
| 0085 | `gre_spine` | Shared gold and real estate spine. |
| 0086 | `gre_metals` | Gold rate inputs and derived reference prices. |
| 0087 | `gre_plumbing` | Seed disabled asset feature flags and shared reminder kinds. |
| 0088 | `gre_consent_purpose` | Add the separate asset tracking consent purpose. |
| 0089 | `gre_price_index` | Append-only property price-index reference data. |
| 0090 | `gre_re_reference` | Gold and real estate reference tables and provisional Maharashtra duty seed. |
| 0091 | `gre_consent_document_type` | Add the asset tracking consent document type (the purpose was added in 0088). |
| 0092 | `gre_rr` | Ready Reckoner reference rates and nullable property linkage. |
| 0093 | `gre_sgb` | SGB reference master and the gold holding's restricted series reference. |
| 0094 | `gre_borrower_share` | Persist an optional family borrower share on linked loans. |
| 0095 | `gre_gold_splits` | Add human-confirmed gold scheme split proposals. |
| 0096 | `gre_reminder_state` | Durable per-asset reminder choices and redemption question state. |
| 0097 | `sv2_retire_v1_drop_fund_scores` | Retire V1 scores and cached composite rankings. |
| 0098 | `admin_reminders` | One-off admin reminders for the Scorer insight-line check. |
| 0099 | `stamp_duty_rule_source` | Dated stamp-duty rule provenance and sign-off gate. |
| 0100 | `degraded_parts` | Record of parts of the app that fail quietly, for the daily admin email. |
| 0101 | `january_reminders` | Seven one-off AMC data checks for the operations team. |
| 0102 | `pipeline_intakes` | Stored AMC uploads and Collector devices. |
| 0103 | `page_speed` | Daily, anonymous server timings per page part (`page_speed`: day, part, count, slow_count, total_ms, max_ms); rows older than 90 days are deleted. |
| 0104 | `reg_items` | What the regulators published (address, title, words, areas, dates, text, decision), one row for the known statement reader release, and eight `radar-date-*` rows in `admin_reminders`. |
| 0105 | `mira_core` | Mira: chats, answers, receipts, feedback, daily use. Not on staging yet. |
| 0106 | `mira_preferences` | Mira: language, pop-up, `saved_chats_days` (null: chats are not saved), `remember_facts`, `busy_until` (one question at a time); read explainers. |
| 0107 | `mira_models` | Mira: releases of the model and the checker, one active per kind. Changed in place on 1 January 2027 (not on staging yet). |
| 0108 | `mira_memory` | Mira: memories, watches, reminders, briefings, public events, goals, suggestions, investigations. |
| 0109 | `mira_jobs` | Mira: pitches, promises, jobs and their steps. |
| 0110 | `mira_outgoings` | Mira: outgoings, for the goals. Changed in place on 1 January 2027 (not on staging yet). |
| 0111 | `mira_notices` | Two kinds of notice: a watch that fired, a reminder the person set. |
