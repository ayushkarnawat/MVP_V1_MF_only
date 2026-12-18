---
artifact: database-schema
version: "3.0"
created: 2026-07-22
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic head 0099)"
product: Unifolio
target: "PostgreSQL 16 on the LeapSwitch VM (ADR-009); SQLite for local dev only"
---

# Database Schema: Unifolio

> **Status: Current (v3.0, 18 Dec 2026).** Verified against code at `36a7d8f1` (`qa-fixes-rc2`), Alembic head **0099**.
>
> **How this document is organised**
> - **Part A** (Purpose to Data Classification, below): principles and rules that still hold. Read these first.
> - **Part B** (Entity Definitions): the original v2.0 design notes for the core MF tables (`users` to `sessions`). They carry the *reasons* behind the design. Their column lists were written in Jul to Nov 2026 and **may lag the code**; for exact columns use Part C.
> - **Part C** (end of document): the authoritative, generated catalogue of **all 118 tables** (32 model modules), covering every module added since v2.0: gold and real estate, Explore, Fund Scorer V2, Vault, Tax, Journal, notifications, folio health, contacts, admin console, runtime settings.
>
> **What changed since v2.0 (the document used to describe about 22 tables for an MF-only MVP)**
> - The system now has **118 tables** and **98 Alembic migration files** (`backend/alembic/versions/`, numbered `0001` to `0099`; one number is unused). Schema changes go through Alembic only.
> - Target database is PostgreSQL on a single LeapSwitch VM (ADR-009), not AWS RDS; AWS Terraform in `infra/` is the earlier staging path and is historical.
> - PAN is never stored in plain text. It is held encrypted (AES-256-GCM) per household member, with an HMAC lookup hash used only for matching (ADR-004 as reopened on 2026-09-18). The source CAS PDF is kept 30 days, then expired by a job.
> - `transactions` and `nav_history` remain yearly range-partitioned on Postgres (ADR-016); 2027 and 2028 partitions were added by migration `0072`. **The next partition set (2029 onward) is not created yet: it is a recurring operational duty.**
> - The composite ranking tables were dropped (`0048`); Fund Scorer V2 stores results in `fund_score_v2` (ADR-018).
> - Analytics results are stored per user and scope in `analytics_sections` and refreshed off-request (ADR-014).
> - Consent is append-only in `consent_records` (ADR-013). Runtime settings and feature flags live in `app_settings` and `feature_flags` (ADR-022).
> - Money, units and NAV are `Numeric` columns and `Decimal` in code, never float (ADR-015).

## Purpose (Part A)

Consolidates every data requirement from PRDs 1–4 and ADRs 1–4 into one schema,
targeting PostgreSQL per ADR-003. This is the last document before the TDD — the TDD
assumes this schema rather than re-deriving it.

## Design Principles (carried from upstream documents)

1. **Two clearly separated data domains**: *user data* (household members, folios,
   transactions, imports — private, per-user) and *reference data* (scheme master, NAV
   history, TER, AAUM, benchmark indices, ARN directory — public, shared platform-wide,
   never duplicated per user). This distinction was implicit across PRD-01/03/04 and made
   explicit here because it directly shapes table design: reference tables have no
   user/household foreign key at all.
2. **Imports are repeatable events, not a one-time onboarding artifact** — per PRD-01's
   Ongoing Data Addition and PRD-03's Add Data entry point (ADR discussion), the schema
   models `imports` as a table a household member can have many of, not a flag on the
   member record.
3. Raw CAS PDF and PAN are retained in bounded, encrypted form only — the
   source PDF for 30 days (outside the primary DB, deleted after), and PAN
   as `household_members.pan_encrypted` (AES-256-GCM) plus
   `household_members.pan_lookup_hash` (HMAC-SHA256, for matching only).
   Reopened from the original "never persisted" decision — see ADR-004 and
   `Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md`.
4. **`NUMERIC`, never `FLOAT`, for all money/units/NAV fields** — per PRD-01's Decimal-
   math constraint, carried through literally into column types.
5. **Family aggregate default (App Flow v1.1) is computed, not stored** — whether a
   household member's dashboard defaults to family-aggregate or per-member view
   depends on whether other household members exist, which is derivable from a simple
   count query. No `default_view` column is needed and one is deliberately not included,
   to avoid a piece of stored state silently going stale relative to the actual family
   composition.

## Entity Relationship Diagram

```mermaid
%% Core relationships only — full column lists are in the Entity Definitions section below
erDiagram
    USERS ||--o{ HOUSEHOLD_MEMBERS : "owns"
    USERS ||--o{ SESSIONS : "has"
    USERS ||--o{ AUTH_IDENTITIES : "has"
    HOUSEHOLD_MEMBERS ||--o{ IMPORTS : "has"
    HOUSEHOLD_MEMBERS ||--o{ FOLIOS : "holds"
    IMPORTS ||--o{ TRANSACTIONS : "introduces"
    FOLIOS ||--o{ TRANSACTIONS : "contains"
    IMPORTS ||--o{ TRANSACTION_IMPORTS : "linked to every row it contained"
    TRANSACTIONS ||--o{ TRANSACTION_IMPORTS : "linked from"
    SCHEMES ||--o{ FOLIOS : "held via"
    SCHEMES ||--o{ NAV_HISTORY : "has"
    SCHEMES ||--o{ SCHEME_TER : "has"
    SCHEMES ||--o{ SCHEME_AAUM : "has"
    SCHEMES ||--o{ FUND_SCORES : "has"
    ARN_DIRECTORY ||--o{ FOLIOS : "resolves name for"
    HOUSEHOLD_MEMBERS ||--o{ PORTFOLIO_SNAPSHOTS : "has monthly"
```

*Note: `OTP_REQUESTS` and `PENDING_IDENTITY_VERIFICATIONS` are standalone, transient tables
keyed on phone number or token hash, not yet tied to a `USERS` row at creation time. `SCHEMES`,
`NAV_HISTORY`, `SCHEME_TER`, `SCHEME_AAUM`, `BENCHMARK_INDEX_HISTORY`, `ARN_DIRECTORY`,
and `FUND_SCORES` are reference data — no household/user foreign key, shared
platform-wide, per Design Principle 1.*

## Entity Definitions (Part B: original core-table design notes; see Part C for exact columns)

> **Part B reconciliation (18 Dec 2026, done mechanically).** Every documented column below was compared with the models. No column documented here is missing from the code, with two exceptions listed first. The columns **the code has that Part B does not describe** are listed per table; their types and rules are in Part C.
>
> | Table | Reconciliation |
> |---|---|
> | `fund_scores` (section below) | **Dropped** by migration `0097` (Scorer V1 retired, ADR-018). Scores now live in `fund_score_v2`. Read the section as history. |
> | `pending_identity_verifications` | Part B documents `used_at`; the model has no such column. Code adds `consent_snapshot`. |
> | `users` | Adds `contact_suggestions_dismissed`, `deletion_scheduled_at`, `pending_deletion`. |
> | `household_members` | Adds `email`, `phone_number`, `is_head`, `reminders_off_at`. |
> | `household_member_name_changes` | Adds `new_name`. |
> | `household_member_merges` | Adds `removed_member_id`, `transactions_dropped`. |
> | `schemes` | Adds `family_key`, `option_kind`, `search_key`, `tax_class`, `tax_class_override`, `ter_link_source`, `ter_linked_at`, `ter_scheme_code`. |
> | `folios` | Adds `fix_marked_at`, `last_seen_as_of`, `last_seen_import_id`, `last_seen_source`, `missing_dismissed_at`, `units_check`, `units_check_diff`, `units_check_on`. |
> | `transactions` | Adds `external_ref`, `stamp_duty`. |
> | `benchmark_index_history` | Adds `return_type`. |
> | `arn_directory` | Adds `address`, `city`, `details_checked_at`, `email`, `euin`, `phone`, `pin`, `valid_till`. |
> | `otp_requests` | Adds `browser_family`, `browser_version`, `consent_snapshot`, `device_id`, `device_type`, `ip_address`, `os_family`, `os_version`, `purpose`, `user_agent`. |
> | `imports`, `transaction_imports`, `nav_history`, `scheme_ter`, `scheme_aaum`, `portfolio_snapshots`, `auth_identities`, `sessions` | No column differences. |

### `users`
The account holder — phone-number-authenticated, per PRD-02's auth decision.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `phone_number` | `VARCHAR` UNIQUE NOT NULL | Mandatory verified phone, per PRD-02 FR-2 (login resolution source of truth is `auth_identities`) |
| `email` | `VARCHAR` NULLABLE | Denormalized highest-precedence email claim (Google > Email) per PRD-02 |
| `created_at` | `TIMESTAMPTZ` | |
| `onboarding_step` | `VARCHAR` NULLABLE | For resume, per PRD-02 FR-8; null once complete |
| `onboarding_completed_at` | `TIMESTAMPTZ` NULLABLE | |
| `investor_type` | `ENUM('self_directed','advisor_assisted','mixed','beginner')` NULLABLE | Q2 answer, PRD-02 FR-4 — personalization only, never advice input |
| `primary_goals` | `JSONB` (Postgres) / `JSON` (SQLite) NULLABLE, CHECK `ck_users_primary_goals_allowed` (Postgres: array of 1–6 items, each one of `wealth_creation`, `retirement`, `childrens_education`, `buy_home`, `financial_freedom`, `tax_planning`) | Q3 answers, multi-select (migration 0019, 2026-09-30); six life goals since migration 0053 (2026-11-03: every saved list was cleared, no old goal maps to a new one). The old single `primary_goal` column and its enum type `primarygoal` were dropped by 0053 |

### `household_members`
One row per person whose portfolio is tracked — **including the primary account holder**
(`relationship = 'self'`), so aggregation logic treats every member uniformly rather than
special-casing the account owner. This directly supports the App Flow's computed
family-aggregate-default logic (Design Principle 5).

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `user_id` | `UUID` FK → `users.id` NOT NULL | Household owner (who's logged in) |
| `name` | `VARCHAR` NOT NULL | |
| `relationship` | `ENUM('self','spouse','parent','child','sibling','other')` NULLABLE | Made nullable by migration 0018 (a detected person has no relationship until the user adds one in the Complete profile popup; the old CHECK `ck_member_relationship_when_complete` was dropped by 0023). Previously NOT NULL.  Fixed enum, not free text — keeps family-grouping/analytics consistent (no "Wife" vs "spouse" vs "Spouse" fragmentation). `'self'` for the account holder. |
| `relationship_other_label` | `VARCHAR` NULLABLE | Free-text only when `relationship = 'other'` — covers real cases (grandparent, in-law, etc.) without the enum sprawling |
| `created_at` | `TIMESTAMPTZ` | |
| `pan_encrypted` | `VARCHAR` NULLABLE | Added migration 0015 — AES-256-GCM envelope-encrypted PAN (nonce + ciphertext, base64), written at upload time by the first import whose parsed CAS carries this member's PAN (pending until Confirm, see `pan_pending_until`). Never returned by any API. See ADR-004 (reopened 2026-09-18) |
| `pan_lookup_hash` | `VARCHAR` NULLABLE | Added migration 0015 — HMAC-SHA256 of the normalized PAN (one-way, deterministic), used only for equality matching during attribution so the app never needs to decrypt another household's PAN to check for a collision |
| `origin` | `ENUM('onboarding','manual','cas_detected')` NOT NULL DEFAULT `'manual'` | Added migration 0018 — how the member row came to exist |
| `name_source` | `ENUM('user_entered','cas','user_edited')` NOT NULL DEFAULT `'user_entered'` | Added migration 0018; `user_edited` added by 0023 (name changed in the Complete profile popup; a later CAS applies the normal CAS-name rules to it, unlike `user_entered`, which a CAS replaces silently). `name_source` is the provenance of `name`; a name only ever gets more complete (I9) |
| `name_updated_at` | `TIMESTAMPTZ` NULLABLE | Added migration 0018 |
| `pan_source` | `ENUM('cas','user_entered')` NULLABLE | Added migration 0018 — provenance of the stored PAN; a user-typed PAN stays `user_entered` / unverified |
| `pan_verified_at` | `TIMESTAMPTZ` NULLABLE | Added migration 0018 |
| `detected_pan_encrypted` | `VARCHAR` NULLABLE | Added migration 0018 — since 0023 used **only for a PAN another Unifolio account already holds** (same encryption as `pan_encrypted`); a detected member's own PAN is stored in `pan_encrypted` like Self's. Released into `pan_encrypted` when the other account lets go |
| `detected_pan_hash` | `VARCHAR` NULLABLE | Added migration 0018 — lookup hash of the above; CHECK `ck_member_detected_pan_pair` keeps the two columns null together. Non-unique index `ix_member_user_detected_pan_hash (user_id, detected_pan_hash)` |
| `pan_conflict` | `ENUM('other_account')` NULLABLE | Added migration 0023 — set when the detected PAN is held by another account (kept in `detected_pan_*`); CHECK `ck_member_pan_conflict_has_pan` requires the detected PAN pair. The PAN never counts toward profile completion; refreshed on `GET /household-members` |
| `detected_from_import_id` | `UUID` FK → `imports.id` ON DELETE SET NULL, NULLABLE | Added migration 0018 |
| `pan_pending_until` | `TIMESTAMPTZ` NULLABLE | Added migration 0016 — non-null = the PAN above is a pending upload-time claim (finalized on Confirm Import, released on discard or after 65 minutes). NULL with a PAN set = permanent. See `app/services/import_/pan_claims.py` |

**Migration 0018 CHECK constraints and trigger** (CAS member detection): `ck_member_relationship_when_complete` (`relationship IS NOT NULL OR details_completed_at IS NULL`), `ck_member_other_label`, `ck_member_lock_reason` (locked iff `lock_reason` set), `ck_member_detected_pan_pair`. Trigger `trg_member_never_relock` (SQLite `BEFORE UPDATE`; Postgres function `member_never_relock()`) aborts with `member_already_unlocked` on any update that would re-lock an unlocked member.

**Migration 0023 (2026-10-01, member profile completion):** dropped `ck_member_relationship_when_complete`, `ck_member_lock_reason` and trigger `trg_member_never_relock` together with `details_completed_at` / `lock_reason`. `ck_member_other_label` and `ck_member_detected_pan_pair` remain; `ck_member_pan_conflict_has_pan` added.

Partial unique index on `(user_id) WHERE relationship = 'self'` (migration 0011) enforces
at most one account-holder row per user; `create_household_member` also pre-checks this
and returns 409 rather than surfacing a raw constraint violation.

### `household_member_name_changes` (audit)
Added migration 0018. One row per change to a member's name.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `household_member_id` | `UUID` FK → `household_members.id` ON DELETE CASCADE NOT NULL | |
| `old_name` / `new_name` | `VARCHAR` NOT NULL | |
| `reason` | `ENUM('cas_variant','user_corrected_to_cas','user_edit')` NOT NULL | |
| `import_id` | `UUID` FK → `imports.id` ON DELETE SET NULL, NULLABLE | |
| `changed_at` | `TIMESTAMPTZ` NOT NULL | |

### `household_member_merges` (audit)
Added migration 0018. One row per merge of a name-only detected member into another (M11). Deliberately no FKs to the two member ids so the record survives the removed member's deletion.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `user_id` | `UUID` FK → `users.id` NOT NULL | |
| `kept_member_id` / `removed_member_id` | `UUID` NOT NULL | |
| `removed_member_name` | `VARCHAR` NOT NULL | |
| `folios_moved` / `transactions_dropped` | `INTEGER` NOT NULL | |
| `merged_at` | `TIMESTAMPTZ` NOT NULL | |

### `imports`
A single CAS upload-and-confirm event — repeatable per member, per PRD-01's Ongoing
Data Addition requirement.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `household_member_id` | `UUID` FK → `household_members.id` NOT NULL | |
| `status` | `ENUM('pending','confirmed','failed','not_started','requesting_cas','waiting_for_user','upload_started','password_required','validation_failed','processing','retry_pending','import_successful','import_failed','expired','previewing')` NOT NULL | Widened from the original 3-value set (migration 0003) to the full lifecycle-state machine (Updated-CAS-PRD FR-5); `pending`/`confirmed`/`failed` remain as legacy values, not removed — Postgres enums can't cheaply drop a value. `previewing` added migration 0029 (`ALTER TYPE importstatus ADD VALUE`): an in-progress review session persisted as a transient `imports` row; `processing` (already in the set) doubles as the claimed-for-confirm state of such a row. Migration 0029's downgrade deletes `previewing` rows but Postgres keeps the enum value |
| `source_cas_type` | `ENUM('cams','kfintech')` NULLABLE | Set once parsing succeeds |
| `raw_parser_output` | `JSONB` NULLABLE | Full `casparser` output, per PRD-01 FR-4, for debugging — not the source PDF |
| `error_type` | `ENUM('wrong_password','scanned_pdf','wrong_cas_type','generic')` NULLABLE | Populated on failure, drives PRD-01 FR-12–14's specific messaging |
| `error_code` | `VARCHAR` NULLABLE | Added migration 0003 — machine-readable failure code alongside `error_type`, for lifecycle-state error surfacing |
| `error_message` | `VARCHAR` NULLABLE | Added migration 0003 — human-readable failure detail |
| `source_tab` | `VARCHAR` NULLABLE | Added migration 0003 — which CAS-request UI tab/flow this import originated from |
| `statement_from_date` | `DATE` NULLABLE | Added migration 0003 — CAS statement period start. Written at Confirm and backfilled for older rows since migration 0020 (2026-09-30); before that nothing wrote it |
| `statement_to_date` | `DATE` NULLABLE | Added migration 0003 — CAS statement period end |
| `expires_at` | `TIMESTAMPTZ` NULLABLE | Added migration 0003 — lifecycle-state expiry (e.g. an unconfirmed CAS request going stale) |
| `new_transactions_count` | `INTEGER` NULLABLE | Populated on confirm, PRD-01 FR-9 |
| `duplicate_transactions_count` | `INTEGER` NULLABLE | Populated on confirm, PRD-01 FR-9 |
| `uploaded_at` | `TIMESTAMPTZ` NOT NULL | |
| `confirmed_at` | `TIMESTAMPTZ` NULLABLE | |
| `file_reference` | `VARCHAR` NULLABLE | Added migration 0015 — opaque storage key for the retained source CAS PDF (local-disk path in dev; S3 object key in production); `NULL` once expired/deleted |
| `upload_group_id` | `UUID` NULLABLE, indexed (`ix_imports_upload_group_id`) | Added migration 0018 — shared by every per-person `imports` row created from one multi-person upload; drives grouped Import History and group-scope delete |
| `file_expires_at` | `TIMESTAMPTZ` NULLABLE | Added migration 0015 — set to upload time + 30 days on store; the expiry sweep (see `app/services/import_/file_storage.py::expire_stored_files`) deletes the underlying file and nulls both this and `file_reference` once past this timestamp |
| `preview_state` | `TEXT` NULLABLE | Added migration 0029 — encrypted (`encrypt_bytes`, same envelope as PAN) JSON of the in-progress review session while `status` is `previewing`/`processing`; written through by `app/services/import_/preview_store.py` so a review survives a deploy, crash or the nightly stop. `expires_at` carries the session TTL. `NULL` on every real (confirmed/failed) import |

**Note on PAN**: the CAS PDF password is the user's PAN, but per PRD-01's constraint the
*password itself* is never stored. The investor-info PAN parsed *from inside* the CAS
(FR-2) is now persisted — encrypted, per household member, on `household_members.pan_encrypted`
— per ADR-004, reopened 2026-09-18 (this is a reversal of the schema's original transient-only
resolution; see Open Questions below and `Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md`).

### `schemes` (reference data)
Master scheme list — the AMFI `NAVAll` master (refreshed daily by `scripts/jobs/refresh_scheme_master_daily.py`, `app/services/analytics/scheme_master.py`), shared across all users, not duplicated per household. Funds that appear on a CAS but not in the AMFI master (closed/merged) get a `cas_only` row so folios never orphan.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `amfi_code` | `VARCHAR` UNIQUE NULLABLE | Nullable since migration 0028 — `cas_only` (closed-fund) schemes have no AMFI code; the UNIQUE constraint stays (multiple NULLs allowed). Migration 0028's downgrade refuses to run while any NULL row exists |
| `isin` | `VARCHAR` NULLABLE, indexed (`ix_schemes_isin`) | Not all schemes have one uniformly populated; index added migration 0028 |
| `isin_reinvest` | `VARCHAR` NULLABLE, indexed (`ix_schemes_isin_reinvest`) | Added migration 0028 — the AMFI master's second ISIN (dividend reinvestment), so a CAS printing either ISIN identifies the scheme |
| `base_name` | `VARCHAR` NULLABLE | Added migration 0028 — scheme name with plan/option words stripped; with `amc_name` forms `ix_schemes_amc_base` (sibling-plan lookup for direct/regular classification) |
| `name` | `VARCHAR` NOT NULL | |
| `amc_name` | `VARCHAR` NOT NULL | PRD-04 FR-1 (AMC allocation) |
| `sebi_category` | `VARCHAR` NOT NULL | PRD-04 FR-2/FR-3 (category allocation, ranking) |
| `plan_name_variant` | `ENUM('direct','regular','unresolved')` NULLABLE | Scheme-name-pattern signal feeding PRD-01 FR-5, distinct from the per-folio classification below |
| `plan_type` | `ENUM('direct','regular')` NULLABLE | Added migration 0028 (Postgres type `schemeplantype`; `VARCHAR(16)` on SQLite) — plan from the AMFI master's plan column, else the scheme name; authoritative input to `identify.classify_plan` |
| `is_active` | `BOOLEAN` NOT NULL DEFAULT `true` | Added migration 0028 — `false` once a scheme drops out of the daily AMFI master (history and CAS-only identities are preserved, never deleted) |
| `source` | `ENUM('amfi','casparser','cas_only')` NOT NULL DEFAULT `'amfi'` | Added migration 0028 (Postgres type `schemesource`) — where the row came from |

### `folios`
A specific holding: one household member's position in one scheme, via one folio
number (a scheme can have multiple folios per member if bought through different
distributors — see PRD-03 FR-11).

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `household_member_id` | `UUID` FK → `household_members.id` NOT NULL | |
| `scheme_id` | `UUID` FK → `schemes.id` NOT NULL | |
| `folio_number` | `VARCHAR` NOT NULL | |
| `arn_code` | `VARCHAR` NULLABLE | PRD-01 FR-7/FR-8 — captured per folio, not collapsed across folios |
| `folio_key` | `VARCHAR` NOT NULL | Added migration 0027 — `folio_number` with all whitespace stripped (CAMS and KFintech print one folio with and without spaces around "/"). Python default derives it from `folio_number`; migration 0027 backfilled it and merged same-member/scheme/key duplicate folios (most rows kept; twin rows' import links moved) |
| `plan_type` | `ENUM('direct','regular','unclassified')` NOT NULL DEFAULT `'unclassified'` | Resolved per PRD-01 FR-5/FR-6, combining `schemes.plan_name_variant` and this folio's `arn_code` presence. Since the CAS-import fixes, import-time classification comes from the scheme (`schemes.plan_type`, else name) via `identify.classify_plan` and is no longer left `unclassified` |
| `plan_verified` | `BOOLEAN` NOT NULL DEFAULT `false` | Added migration 0028 — whether the plan was established from the AMFI master/name (or NAV check) rather than guessed |
| `has_coverage_gap` | `BOOLEAN` NOT NULL DEFAULT `false` | Added migration 0003 — flags a folio with a detected transaction-history coverage gap (Updated-CAS-PRD FR-7) |
| `coverage_gap_details` | `JSONB` NULLABLE | Added migration 0003 — detail payload for the flagged gap |
| UNIQUE | `(household_member_id, scheme_id, folio_key)` (`uq_folio_member_scheme_key`) | Prevents duplicate folio rows on re-import. Replaced `uq_folio_member_scheme_number` on `folio_number` in migration 0027 so spacing differences can no longer create a second folio |

### `transactions`
Every parsed transaction line — the ledger everything else (holdings, XIRR, cash flow,
SIP detection) is computed from. **Partitioned by `RANGE (date)`, yearly**, from MVP
launch — not deferred. Postgres requires the partition key in every unique constraint on
a partitioned table, which is why `id` alone can no longer be the sole primary key (see
below); the dedupe constraint already includes `date` so it partitions cleanly as-is.
Since migration 0027 every import that contained a row is also recorded in `transaction_imports`; `import_id` below is only the first writer.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` | Generated, not globally unique alone once partitioned — see composite PK |
| `folio_id` | `UUID` FK → `folios.id` NOT NULL | |
| `import_id` | `UUID` FK → `imports.id` NOT NULL | Which import introduced this row — enables audit/debugging without needing the source PDF |
| `type` | `ENUM('purchase','purchase_sip','redemption','switch_in','switch_out','dividend_payout','dividend_reinvest','segregation','stt','stamp_duty','misc','opening_balance','reversal','gift_in','gift_out','bonus')` NOT NULL | Per PRD-01 FR-3; `reversal`, `gift_in`, `gift_out`, `bonus` added migration 0026 (the CHECK was rebuilt on Postgres; the native `transactiontype` type, if present, gets `ADD VALUE`). `segregation` already existed; `opening_balance` added migration 0003 (Updated-CAS-PRD FR-7's coverage-gap opening-balance row). On Postgres this column is `VARCHAR` + `CHECK (type IN (...))`, not a native enum type — migration 0001's `_create_transactions_postgres()` deliberately avoids a separate `CREATE TYPE` lifecycle for the partitioned table; the CHECK constraint was widened for `opening_balance` by migration 0010, not 0003 (0003's own attempted `ALTER TYPE` for this column was dead code, since no native type ever existed here) |
| `date` | `DATE` NOT NULL | Partition key |
| `amount` | `NUMERIC(14,2)` NOT NULL | |
| `units` | `NUMERIC(14,3)` NOT NULL | |
| `nav` | `NUMERIC(10,4)` NOT NULL | |
| `raw_description` | `VARCHAR` NULLABLE | Preserves original text for `misc`-typed rows, per PRD-01 FR-3 |
| `origin` | `VARCHAR(16)` NOT NULL DEFAULT `'cas_row'`, CHECK `IN ('cas_row','cas_opening','manual')` | Added migration 0025 — `cas_opening` is the opening-balance row synthesised from a CAS's opening units; `manual` is the user-entered OpeningBalanceModal row (migration 0025 marked every pre-existing `opening_balance` row `manual`). The earliest-statement rule replaces only `cas_opening` rows, never `manual` ones |
| `cost_source` | `VARCHAR(16)` NULLABLE, CHECK `IS NULL OR IN ('cas_cost','nav_on_start','manual')` | Added migration 0025 — how an opening-balance row's cost was derived (CAS valuation cost, NAV on the statement start date, or user-entered); `NULL` for ordinary rows |
| `balance_units` | `NUMERIC(18,3)` NULLABLE | Added migration 0026 — the CAS's running unit balance printed after this row; `NULL` for legacy rows and rows without one. Used by confirm's balance/occurrence matcher to tell genuine identical same-day rows from overlap duplicates (existing rows are healed on overlap) |
| `occurrence` | `SMALLINT` NOT NULL DEFAULT `1` | Added migration 0026 — 1-based index separating genuinely identical same-day rows (twins) inside the dedupe key |
| PRIMARY KEY | `(id, date)` | Composite because `date` (the partition key) must be part of every unique index on a partitioned table — `id` alone remains the practical row identifier for foreign-key references from elsewhere if ever needed |
| UNIQUE | `(folio_id, date, amount, units, type, occurrence)` (`uq_transactions_folio_date_amount_units_type_occ`) | **The dedupe key** — PRD-01 FR-9, PRD-03's re-upload edge case. Already includes `date`, so it partitions cleanly with no redesign needed. (`type` added v1.2: `amount`/`units` are stored as positive magnitudes, so a same-day purchase and redemption of equal size would otherwise collide and one be dropped as a false duplicate. `occurrence` added v1.9, migration 0026: two genuine identical same-day rows no longer collapse into one. Replaced `uq_transactions_folio_date_amount_units_type`) |
| Partitions | `transactions_2020` ... `transactions_2026`, `transactions_default` | Yearly range partitions; a `DEFAULT` partition catches anything outside the defined ranges (e.g., a very old transaction from a long-held fund) rather than failing the insert — new yearly partitions get added routinely as time passes, a small recurring ops task rather than a redesign |

### `transaction_imports`
Link table: every import whose statement contained a given transaction row. `transactions.import_id` keeps only the *first* writer (NOT NULL), so without this table deleting one of two overlapping imports would either drop rows the other still needs or leave rows behind. Deleting an import removes only the rows no other import holds (`app/services/import_/deletion.py`), then `opening_restore.py` rebuilds opening balances from the remaining statements. Added migration 0027.

| Column | Type | Notes |
|---|---|---|
| `transaction_id` | `UUID` NOT NULL | Part of the composite FK to `transactions` |
| `transaction_date` | `DATE` NOT NULL | Partition key — the FK to `transactions(id, date)` must be composite because `transactions` is `RANGE`-partitioned on Postgres (FKs to partitioned tables need Postgres 12+; staging runs 16). `ON DELETE CASCADE` |
| `import_id` | `UUID` FK → `imports.id` NOT NULL, `ON DELETE CASCADE` | |
| PRIMARY KEY | `(transaction_id, import_id)` | |
| INDEX | `ix_transaction_imports_import_id` on `(import_id)` | Supports "which rows does this import hold" during delete |

Migration 0027 seeded one link per existing row (its `import_id`) and then added links for every `cas_row` row inside an import's statement period for folios listed in that import's stored `raw_parser_output`.

### `nav_history` (reference data)
NAV per scheme per date — covers the *full scheme universe*, not just what any user
holds, per PRD-04's category-ranking requirement (FR-3/FR-4) and PRD-03's monthly
snapshot backfill (FR-8). **Partitioned by `RANGE (date)`, yearly, from MVP launch** —
this is genuinely the largest table in the schema even before any real users exist,
since it's reference data spanning the entire scheme universe (thousands of schemes ×
years of daily NAV), not something that grows only with adoption.

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | `UUID` FK → `schemes.id` | |
| `date` | `DATE` | Partition key |
| `nav` | `NUMERIC(10,4)` NOT NULL | |
| PRIMARY KEY | `(scheme_id, date)` | Already includes the partition key, partitions cleanly with no redesign |
| Partitions | `nav_history_2015` ... `nav_history_2026`, `nav_history_default` | Same yearly-range approach as `transactions`; a wider historical range here since `mfapi.in`'s backfill (PRD-03 FR-8) reaches further back than any user's transaction history |

### `scheme_ter` (reference data)
| Column | Type | Notes |
|---|---|---|
| `scheme_id` | `UUID` FK → `schemes.id` | |
| `reference_period` | `DATE` | Month the TER applies to, per AMFI's disclosure cadence (PRD-04 Research) |
| `ter_value` | `NUMERIC(5,2)` NULLABLE | Percentage. Made nullable migration 0009 — `NULL` means "checked this scheme against this period's AMFI feed, found no usable TER" (e.g. a matured FMP no longer in AMFI's feed), distinct from no row at all ("never checked"); avoids re-triggering a full AMFI rescan forever for a scheme that will never match |
| PRIMARY KEY | `(scheme_id, reference_period)` | |

### `scheme_aaum` (reference data)
| Column | Type | Notes |
|---|---|---|
| `scheme_id` | `UUID` FK → `schemes.id` | |
| `reference_period` | `DATE` | Quarterly per PRD-04's AAUM research finding |
| `aaum_value` | `NUMERIC(18,2)` NOT NULL | |
| PRIMARY KEY | `(scheme_id, reference_period)` | |

### `benchmark_index_history` (reference data)
| Column | Type | Notes |
|---|---|---|
| `index_name` | `ENUM('nifty_50','nifty_500','nifty_largemidcap_250','nifty_midcap_150')` | Per PRD-04's confirmed index mapping |
| `date` | `DATE` | |
| `value` | `NUMERIC(12,2)` NOT NULL | |
| PRIMARY KEY | `(index_name, date)` | |

### `arn_directory` (reference data)
| Column | Type | Notes |
|---|---|---|
| `arn_code` | `VARCHAR` PK | |
| `distributor_name` | `VARCHAR` NULLABLE | Null until resolved, per PRD-03 FR-11b's graceful fallback |
| `status` | `ENUM('active','suspended','invalid','unresolved')` NOT NULL DEFAULT `'unresolved'` | Per PRD-03 FR-11c |
| `last_checked_at` | `TIMESTAMPTZ` NULLABLE | |

### `portfolio_snapshots`
Month-end value per household member — backfillable from `transactions` + `nav_history`
per PRD-03 FR-8, so this table can be populated retroactively, not just going forward.

| Column | Type | Notes |
|---|---|---|
| `household_member_id` | `UUID` FK → `household_members.id` | |
| `snapshot_month` | `DATE` | Stored as the month's last day |
| `total_value` | `NUMERIC(18,2)` NOT NULL | |
| `computed_at` | `TIMESTAMPTZ` | |
| `invested_value` | `NUMERIC(18,2)` NULLABLE | Added migration 0029 — FIFO cost of the units held at month end; `NULL` on rows written before 0029 |
| `is_partial` | `BOOLEAN` NOT NULL DEFAULT `false` | Added migration 0029 — `true` when at least one held scheme had no NAV on or before the month end, so `total_value` omits it; partial months are recomputed on the next read |
| `missing_scheme_ids` | `JSONB` NULLABLE (generic `JSON` on SQLite) | Added migration 0029 — list of `schemes.id` (as strings) missing a NAV that month; `NULL` when complete. Resolved to names at read time |
| `data_version` | `BIGINT` NOT NULL DEFAULT `0` | Added migration 0029 — epoch milliseconds of the member's latest confirmed import `confirmed_at` at compute time; a snapshot older than the current version is stale and rebuilt |
| PRIMARY KEY | `(household_member_id, snapshot_month)` | |

### `fund_scores` (reference data — fund-level, not per-user)
The scorer (PRD-04 FR-5–FR-7) is computed per scheme within its category, not per user
— a fund's score is the same for every user who holds it. Portfolio-level scores (FR-6)
are an AUM-weighted roll-up computed on read from a member's holdings plus this table,
not separately stored, since they'd otherwise go stale independently of the underlying
fund scores.

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | `UUID` FK → `schemes.id` | |
| `computed_at` | `TIMESTAMPTZ` | |
| `risk_adjusted_tier` | `INTEGER` NOT NULL | 1–5, per PRD-04 FR-5a's percentile bucketing |
| `cost_adjustment` | `NUMERIC(3,2)` NOT NULL | Signed nudge value, per FR-5b |
| `final_score` | `NUMERIC(5,2)` NOT NULL | |
| PRIMARY KEY | `(scheme_id, computed_at)` | Keeps score history rather than overwriting, allowing "score changed over time" to be answerable later without a design change |

### `auth_identities`
Stores one row per linked authentication identity per user (Phone OTP, Email OTP, Google). Login resolution matches on `(provider, provider_subject)`.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `user_id` | `UUID` FK → `users.id` NOT NULL | |
| `provider` | `ENUM('phone_otp','email_otp','google','email_password')` NOT NULL | `email_password` kept in the enum but unused going forward (Postgres can't cheaply drop an enum value) — password-based auth was removed migration 0008; every live identity today is `phone_otp`, `email_otp`, or `google` |
| `provider_subject` | `VARCHAR` NOT NULL | Method-specific subject (normalized phone, normalized email, or Google `sub`) |
| `email` | `VARCHAR` NULLABLE | Verified email associated with this identity (if any) |
| `identifier_verified_at` | `TIMESTAMPTZ` NOT NULL | When ownership of this identifier was proven |
| `last_used_at` | `TIMESTAMPTZ` NOT NULL | Updated on each login |
| `created_at` | `TIMESTAMPTZ` NOT NULL | |
| UNIQUE | `(provider, provider_subject)` | Prevents duplicate identity claims across accounts |

`password_hash` and `email_confirmed_at` (present in v1.3) were dropped by migration 0008
when password-based auth was removed in favor of email+OTP — see
`Docs/orchestration/remove-password-auth-handoff.md`.

### `pending_identity_verifications`
Holds an independently-verified identity temporarily during the mandatory phone-gate signup or step-up account-linking flow.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `token_hash` | `VARCHAR` UNIQUE NOT NULL | SHA-256 hash of the bearer token returned in `phone_required` / `link_required` |
| `provider` | `ENUM('phone_otp','email_otp','google','email_password')` NOT NULL | Never `phone_otp` in practice — a phone-first verification completes signup on its own, without a pending record |
| `provider_subject` | `VARCHAR` NOT NULL | |
| `email` | `VARCHAR` NULLABLE | |
| `email_verified` | `BOOLEAN` NOT NULL | True only if provider proved email ownership |
| `matched_user_id` | `UUID` FK → `users.id` NULLABLE | Non-null for step-up linking to existing account |
| `expires_at` | `TIMESTAMPTZ` NOT NULL | 10-minute TTL |
| `used_at` | `TIMESTAMPTZ` NULLABLE | |
| `created_at` | `TIMESTAMPTZ` NOT NULL | |

`password_hash` (present in v1.3) was dropped by migration 0008 alongside password auth.

`password_reset_tokens` and `email_confirmation_tokens` (both present in v1.3) no longer
exist — `email_confirmation_tokens` was dropped outright by migration 0007 when email+OTP
replaced link-based email confirmation, and `password_reset_tokens` was dropped by
migration 0008 when password auth was removed entirely (both tables backed a mechanism
that was deleted, not toggled off).

### `otp_requests`
Foundational schema for PRD-02's phone+OTP auth (FR-2) and the email+OTP signup flow
(migration 0007) — transient, short-lived records, not a full auth/security spec
(rate-limiting policy, lockout rules, etc. remain a future Auth/Security PRD per PRD-02's
FR-2a note).

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `phone_number` | `VARCHAR` NULLABLE | Not yet necessarily tied to a `users` row — OTP is requested before an account is confirmed to exist |
| `email` | `VARCHAR` NULLABLE | Added migration 0007, for the email+OTP signup flow's inline confirmation step |
| CHECK | exactly one of `phone_number`/`email` set | `ck_otp_requests_exactly_one_identifier`, migration 0007 — phone and email OTPs share this one table |
| `otp_hash` | `VARCHAR` NOT NULL | Hashed, never the raw OTP |
| `expires_at` | `TIMESTAMPTZ` NOT NULL | Short-lived (5 min), per standard OTP practice |
| `verified_at` | `TIMESTAMPTZ` NULLABLE | |
| `attempt_count` | `INTEGER` NOT NULL DEFAULT `0` | Rate-limiting tracker |
| `created_at` | `TIMESTAMPTZ` NOT NULL | |

### `sessions`
Foundational session record following successful auth verification.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID` PK | |
| `user_id` | `UUID` FK → `users.id` NOT NULL | |
| `session_token_hash` | `VARCHAR` NOT NULL | Hashed, never the raw token |
| `auth_method` | `ENUM('phone_otp','email_otp','google','email_password')` NOT NULL | Method that established this session |
| `created_at` | `TIMESTAMPTZ` NOT NULL | |
| `expires_at` | `TIMESTAMPTZ` NOT NULL | 30-day sliding TTL |
| `last_active_at` | `TIMESTAMPTZ` NOT NULL | |
| `device_info` | `VARCHAR` NULLABLE | Foundational only — full device-management UX is future Auth/Security PRD scope |

## Data Classification & Security

| Data | Classification | Handling |
|---|---|---|
| `transactions`, `folios`, `portfolio_snapshots` | Sensitive (financial) | Encryption at rest per host disk/volume policy (see `Docs/Operations-and-Deployment.md`); no special masking needed, these are the user's own numbers |
| Parsed PAN | Highly sensitive | Persisted on `household_members.pan_encrypted` (AES-256-GCM, application-level envelope encryption) plus `pan_lookup_hash` (HMAC-SHA256, one-way, used only for equality matching). Never returned by any API — masked display (`ABCDE****F`) only. See ADR-004 (reopened 2026-09-18). |
| `phone_number` | Sensitive (PII, also the auth credential) | Standard encryption at rest; rate-limit any lookup path |
| Reference tables (`schemes`, `nav_history`, `scheme_ter`, etc.) | Public data | No special handling — this is all already-public AMFI/NSE data |
| CAS PDF | Highly sensitive | Retained 30 days from upload for dispute/re-parse support, then deleted by the `expire_cas_files` job. Stored by `CAS_FILE_STORAGE_BACKEND`: `local` directory in development, an S3-compatible bucket (`CAS_FILES_BUCKET_NAME`, LeapSwitch object storage) on servers with real data. See `Docs/Configuration-Reference.md` and ADR-004. |

## Indexing Notes

- `transactions(folio_id, date)` — supports the holdings-table and XIRR queries that
  dominate PRD-03/04's read patterns.
- `nav_history(scheme_id, date)` — supports both current-NAV lookups and the historical
  range scans PRD-03's monthly snapshot backfill needs.
- `household_members(user_id)` — supports the family-aggregate query (Design
  Principle 5's computed default) with a simple existence/count check.
- `household_members(user_id) WHERE relationship = 'self'` (unique, migration 0011) —
  enforces one account-holder row per user; doubles as the existence check the
  application-layer 409 guard also performs before insert.
- `ix_household_members_pan_lookup_hash` on `household_members(pan_lookup_hash)` (unique,
  migration 0015) — supports the attribution lookup ("has any household member,
  anywhere, already claimed this PAN?") and enforces the system-wide "one PAN, one
  member" invariant at the database level; unique on a nullable column so the many
  members with no PAN backfilled yet (`NULL`) don't collide with each other, while any
  two non-null hashes are still guaranteed distinct.
- `ix_transaction_imports_import_id` on `transaction_imports(import_id)` (migration 0027) — import delete/restore lookups.
- `ix_schemes_isin`, `ix_schemes_isin_reinvest`, `ix_schemes_amc_base` on `schemes` (migration 0028) — fund identification by either ISIN and sibling-plan lookup.

## What This Document Doesn't Cover

- **Full auth/security policy** (rate-limiting rules, lockout thresholds, session-expiry
  policy specifics, device-management UX) — `otp_requests` and `sessions` above are the
  foundational tables so login works at MVP, but the policy layer on top of them remains
  the future Auth/Security PRD's job, per PRD-02's FR-2a note.
- Caching layer design (e.g., Redis) on top of this schema for hot read paths — an
  implementation detail for the TDD, not a schema-level decision.
- Ongoing partition maintenance (adding next year's partitions ahead of time). Not automated: 2027 and 2028 exist (migration `0072`); the 2029 set must be added by a new migration before 1 Jan 2029 (ADR-016, `Docs/Operations-and-Deployment.md`).

## Open Questions

Both items from the initial draft are resolved:
- **PAN persistence**: not stored anywhere — confirmed transient-only, discarded like the
  source PDF (see Data Classification & Security).
- **`relationship` field shape**: fixed enum (`self`/`spouse`/`parent`/`child`/`sibling`/`other`)
  plus a free-text fallback label for `'other'` — structured enough for consistent
  family-grouping logic, flexible enough not to force awkward edge cases into the wrong
  bucket.

**Reopened 2026-09-18:** the "PAN persistence: not stored anywhere" resolution above was itself reopened — see ADR-004's 2026-09-18 update and `Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md`. PAN is now stored, encrypted, per household member.

None remaining from this pass.

## Part C: Table catalogue (generated from the models)

**Status:** Authoritative column catalogue. **Last verified against code:** 2026-12-18 (`36a7d8f1`, `qa-fixes-rc2`, Alembic head 0099). Generated mechanically from `backend/app/models/*.py` (118 tables in 32 model modules), so names, types, nullability, keys and constraints match the code at that commit. Types are the SQLAlchemy types as written in the models (`Numeric` columns hold money, units and NAV; `Decimal` in Python, never float). Where Part B (design notes) and this catalogue disagree, this catalogue wins. To regenerate after a migration, re-read the model files; the migration list is `backend/alembic/versions/`.

Notes that apply to the whole catalogue:

- Ids are UUIDs unless a column says `BigInteger`/`Integer`. Timestamps are timezone-aware (`DateTime(timezone=True)`).
- `transactions` and `nav_history` are `PARTITION BY RANGE (date)` on PostgreSQL (hand-written DDL in `0001_initial_schema.py`, extended by later migrations; ADR-016). The ORM model describes the logical table; SQLite (dev only) is unpartitioned.
- Reference tables (schemes, NAV, TER, AAUM, benchmarks, holdings, stocks, rates) have no user foreign key by design (Part A, principle 1).
- Tables that a later migration dropped (for example the composite ranking tables, removed in `0048`) are not listed.

### Module `account_deletion.py`

Account-deletion exit survey (DPDP erasure flow).

#### `account_deletion_surveys` (`AccountDeletionSurvey`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `reason` | String | NOT NULL |
| `feedback` | Text |  |
| `created_at` | DateTime(timezone=True) | NOT NULL |

### Module `admin.py`

Admin console: admin users, sign-in sources, sessions, tamper-evident audit log, job registry and job executions.

#### `admin_users` (`AdminUser`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `email` | String | UNIQUE |
| `name` | String |  |
| `role` | String |  |
| `status` | String | default "invited" |
| `failed_attempts` | Integer | default "0" |
| `locked_until` | DateTime(timezone=True) |  |
| `last_sign_in_at` | DateTime(timezone=True) |  |
| `invited_at` | DateTime(timezone=True) |  |
| `invited_by` | ForeignKey("admin_users.id") |  |
| `created_at` | DateTime(timezone=True) | default _now |
| `deactivated_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "role IN ('owner','ops','support','reviewer')", name="ck_admin_users_role"`; `CheckConstraint: "status IN ('invited','active','deactivated')", name="ck_admin_users_status"`; `CheckConstraint: "email = lower(email)", name="ck_admin_users_email_lower"`

#### `admin_signin_sources` (`AdminSigninSource`)

| Column | Type | Notes |
|---|---|---|
| `admin_id` | ForeignKey("admin_users.id") | PK |
| `ip_hash` | String(64) | PK |
| `failed_attempts` | Integer | default "0" |
| `locked_until` | DateTime(timezone=True) |  |

#### `admin_sessions` (`AdminSession`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `admin_id` | ForeignKey("admin_users.id") |  |
| `token_hash` | String(64) | UNIQUE |
| `stage` | String | default "email" |
| `code_hash` | String(64) |  |
| `code_expires_at` | DateTime(timezone=True) |  |
| `code_attempts` | Integer | default "0" |
| `last_code_sent_at` | DateTime(timezone=True) |  |
| `created_at` | DateTime(timezone=True) | default _now |
| `last_seen_at` | DateTime(timezone=True) | default _now |
| `expires_at` | DateTime(timezone=True) |  |
| `ended_at` | DateTime(timezone=True) |  |
| `end_reason` | String |  |
| `ip_hash` | String(64) |  |
| `user_agent` | Text |  |

Constraints and indexes: `CheckConstraint: "stage IN ('email','active')", name="ck_admin_sessions_stage"`

#### `admin_audit_log` (`AdminAuditLog`)

| Column | Type | Notes |
|---|---|---|
| `id` | _bigint | PK |
| `actor_id` | ForeignKey("admin_users.id") |  |
| `actor_label` | String |  |
| `action` | String |  |
| `target` | String |  |
| `before` | _json |  |
| `after` | _json |  |
| `reason` | Text |  |
| `at` | DateTime(timezone=True) | default _now |
| `prev_hash` | String(64) |  |
| `hash` | String(64) |  |

#### `admin_audit_verifications` (`AdminAuditVerification`)

| Column | Type | Notes |
|---|---|---|
| `id` | _bigint | PK |
| `at` | DateTime(timezone=True) | default _now |
| `head_id` | _bigint |  |
| `head_hash` | String(64) |  |
| `ok` | Boolean |  |

#### `job_registry` (`JobRegistry`)

| Column | Type | Notes |
|---|---|---|
| `name` | String | PK |
| `group` | String |  |
| `display_name` | String |  |
| `schedule` | String |  |
| `owner` | String |  |
| `expected_minutes` | Integer |  |
| `late_after_minutes` | Integer |  |
| `recorded` | Boolean | default text("false") |
| `enabled` | Boolean | default text("true") |
| `created_at` | DateTime(timezone=True) | NOT NULL; default func.now() |

#### `job_executions` (`JobExecution`)

| Column | Type | Notes |
|---|---|---|
| `id` | _bigint | PK |
| `job` | ForeignKey("job_registry.name") |  |
| `started_at` | DateTime(timezone=True) | default _now |
| `ended_at` | DateTime(timezone=True) |  |
| `status` | String | default "running" |
| `exit_code` | Integer |  |
| `counts` | _json | default text("'{}'") |
| `warnings` | _json | default text("'[]'") |
| `log_excerpt` | Text | default "" |
| `triggered_by` | String |  |
| `expected_at` | DateTime(timezone=True) |  |
| `params` | _json | default text("'{}'") |
| `dry_run` | Boolean | default text("false") |

Constraints and indexes: `CheckConstraint: "status IN ('running','ok','attention','failed','missed')", name="ck_job_executions_status"`; `Index: "ix_job_executions_job_started_at", "job", "started_at"`; `Index: "ix_job_executions_status_started_at", "status", "started_at"`; `Index: "uq_job_executions_missed_slot", "job", "expected_at", unique=True, sqlite_where=text("status = 'missed'"), postgresql_where=text("status = 'missed'")`

### Module `admin_modules.py`

Admin modules: support notes, versioned content (consent text, tutorials, e-mail templates), privacy requests, e-mail provider events, site banners.

#### `admin_notes` (`AdminNote`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `account_id` | ForeignKey("users.id") |  |
| `note` | String(2000) |  |
| `by_admin_id` | ForeignKey("admin_users.id") |  |
| `at` | DateTime(timezone=True) | default _now |

Constraints and indexes: `CheckConstraint: "length(note) <= 2000", name="ck_admin_notes_length"`

#### `content_versions` (`ContentVersion`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `kind` | String |  |
| `key` | String |  |
| `version` | Integer |  |
| `body` | _json | NOT NULL |
| `status` | String | default "draft" |
| `needs_legal_ok` | Boolean | default text("false") |
| `effective_from` | Date |  |
| `created_by` | ForeignKey("admin_users.id") |  |
| `approved_by` | ForeignKey("admin_users.id") |  |
| `published_at` | DateTime(timezone=True) |  |

Constraints and indexes: `UniqueConstraint: "kind", "key", "version", name="uq_content_versions_kind_key_version"`; `CheckConstraint: "kind IN ('consent','tutorial','email_template','registrar_steps')", name="ck_content_versions_kind"`; `CheckConstraint: "status IN ('draft','approved','published','retired')", name="ck_content_versions_status"`

#### `privacy_requests` (`PrivacyRequest`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `account_id` | Uuid |  |
| `account_label` | String |  |
| `kind` | String |  |
| `detail` | String |  |
| `received_at` | DateTime(timezone=True) |  |
| `due_at` | DateTime(timezone=True) |  |
| `status` | String | default "open" |
| `closed_at` | DateTime(timezone=True) |  |
| `record` | _json | default text("'{}'") |

Constraints and indexes: `CheckConstraint: "kind IN ('access','correction','erasure','consent_withdrawal','grievance')", name="ck_privacy_requests_kind"`; `CheckConstraint: "status IN ('open','export_ready','in_grace','done','rejected')", name="ck_privacy_requests_status"`

#### `email_events` (`EmailEvent`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `provider_id` | String |  |
| `delivery_id` | ForeignKey("notification_deliveries.id") |  |
| `kind` | String |  |
| `permanent` | Boolean | default text("false") |
| `at` | DateTime(timezone=True) |  |

Constraints and indexes: `UniqueConstraint: "provider_id", "kind", "at", name="uq_email_events_provider_kind_at"`; `CheckConstraint: "kind IN ('delivered','bounce','complaint')", name="ck_email_events_kind"`

#### `site_banners` (`SiteBanner`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `text` | String(300) |  |
| `tone` | String |  |
| `starts_at` | DateTime(timezone=True) |  |
| `ends_at` | DateTime(timezone=True) |  |
| `created_by` | ForeignKey("admin_users.id") |  |
| `ended_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "length(text) <= 300", name="ck_site_banners_length"`; `CheckConstraint: "tone IN ('info','warn')", name="ck_site_banners_tone"`

### Module `admin_reminders.py`

Owner/ops reminder queue managed in the admin console.

#### `admin_reminders` (`AdminReminder`)

| Column | Type | Notes |
|---|---|---|
| `id` | BigInteger().with_variant(Integer, "sqli | PK |
| `key` | Text | UNIQUE |
| `message` | Text |  |
| `earliest_date` | Date |  |
| `condition_key` | Text |  |
| `recipient` | Text |  |
| `sent_at` | DateTime(timezone=True) |  |
| `created_at` | DateTime(timezone=True) | default func.now() |

### Module `analytics.py`

Stored analytics results per user and scope, plus the recompute watermark (ADR-014).

#### `analytics_sections` (`AnalyticsSection`)

| Column | Type | Notes |
|---|---|---|
| `user_id` | ForeignKey("users.id") | PK |
| `scope_key` | String | PK |
| `section` | String | PK |
| `household_member_id` | ForeignKey("household_members.id") |  |
| `payload` | JSON().with_variant(postgresql.JSONB(),  | NOT NULL |
| `computed_at` | DateTime(timezone=True) | NOT NULL |
| `failed_at` | DateTime(timezone=True) |  |

#### `analytics_recompute_status` (`AnalyticsRecomputeStatus`)

| Column | Type | Notes |
|---|---|---|
| `user_id` | ForeignKey("users.id") | PK |
| `started_at` | DateTime(timezone=True) |  |
| `generation` | Integer | NOT NULL; default 0 |

### Module `app_settings.py`

Runtime settings with effective dates, and feature flags (ADR-022).

#### `app_settings` (`AppSetting`)

| Column | Type | Notes |
|---|---|---|
| `id` | Integer | PK |
| `key` | String(100) | NOT NULL |
| `value` | JSON | NOT NULL |
| `effective_from` | Date | NOT NULL |
| `set_by` | String |  |
| `approved_by` | String |  |
| `reason` | Text |  |
| `created_at` | DateTime(timezone=True) | NOT NULL; default func.now() |

Constraints and indexes: `Index: "ix_app_settings_key_effective_from", "key", "effective_from"`

#### `feature_flags` (`FeatureFlag`)

| Column | Type | Notes |
|---|---|---|
| `id` | Integer | PK |
| `key` | String(100) | NOT NULL |
| `environment` | String(32) | NOT NULL |
| `on` | Boolean | NOT NULL; default False |
| `allow_list` | JSON | NOT NULL; default list |
| `set_by` | String |  |
| `approved_by` | String |  |
| `at` | DateTime(timezone=True) | NOT NULL; default func.now() |

Constraints and indexes: `Index: "ix_feature_flags_key_environment_at", "key", "environment", "at"`

### Module `assets.py`

Gold, real-estate and other non-MF assets, their owners, valuations, cash flows, liabilities and reminder state (PRD-07, PRD-08).

#### `assets` (`Asset`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | Uuid | NOT NULL; FK → `users.id` |
| `asset_class` | String | NOT NULL |
| `subtype` | String | NOT NULL |
| `name` | String | NOT NULL |
| `status` | String | NOT NULL |
| `acquired_on` | Date |  |
| `acquired_on_precision` | String | NOT NULL |
| `cost_basis_kind` | String | NOT NULL |
| `entry_precision` | String | NOT NULL |
| `source` | String | NOT NULL |
| `created_at` | DateTime(timezone=True) | NOT NULL; default text("CURRENT_TIMESTAMP") |
| `updated_at` | DateTime(timezone=True) | NOT NULL; default text("CURRENT_TIMESTAMP") |

Constraints and indexes: `CheckConstraint: "\"asset_class\" IN ('gold', 'real_estate')", name="ck_assets_asset_class"`; `CheckConstraint: "\"status\" IN ('active', 'past')", name="ck_assets_status"`; `CheckConstraint: "\"acquired_on_precision\" IN ('day', 'month', 'year')", name="ck_assets_acquired_on_precision"`; `CheckConstraint: "\"cost_basis_kind\" IN ('purchase', 'estimated_from_rate', 'gift_or_inheritance', 'unknown')", name="ck_assets_cost_basis_kind"`; `CheckConstraint: "\"entry_precision\" IN ('exact', 'rough')", name="ck_assets_entry_precision"`; `CheckConstraint: "\"source\" IN ('manual', 'import', 'mf_link', 'quick_capture')", name="ck_assets_source"`

#### `asset_owners` (`AssetOwner`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `asset_id` | Uuid | NOT NULL; FK → `assets.id` |
| `household_member_id` | Uuid | FK → `household_members.id` |
| `external_label` | String |  |
| `share_pct` | Numeric(7, 4) | NOT NULL |

Constraints and indexes: `UniqueConstraint: "asset_id", "household_member_id", name="uq_asset_owners_member"`; `CheckConstraint: "share_pct > 0 AND share_pct <= 100", name="ck_asset_owners_share"`; `CheckConstraint: "household_member_id IS NOT NULL OR (external_label IS NOT NULL AND length(trim(external_label)) > 0)", name="ck_asset_owners_identity"`

#### `asset_cash_flows` (`AssetCashFlow`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `asset_id` | Uuid | NOT NULL; FK → `assets.id` |
| `flow_date` | Date | NOT NULL |
| `kind` | String | NOT NULL |
| `item_label` | String |  |
| `quantity` | Numeric(18, 4) |  |
| `unit_price` | Numeric(18, 4) |  |
| `amount` | Numeric(18, 2) | NOT NULL |
| `charges` | Numeric(18, 2) |  |
| `source` | String | NOT NULL |
| `is_estimate` | Boolean | NOT NULL; default text("false") |
| `note` | String |  |

Constraints and indexes: `CheckConstraint: "\"kind\" IN ('purchase', 'sale', 'income', 'capital_cost', 'charge', 'redemption', 'exchange_out', 'exchange_in')", name="ck_asset_cash_flows_kind"`; `CheckConstraint: "\"source\" IN ('manual', 'import', 'schedule', 'rbi_notice', 'rent_ledger', 'estimate')", name="ck_asset_cash_flows_source"`; `Index: "ix_asset_cash_flows_asset_date", "asset_id", "flow_date"`

#### `asset_valuations` (`AssetValuation`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `asset_id` | Uuid | NOT NULL; FK → `assets.id` |
| `as_of` | Date | NOT NULL |
| `value` | Numeric(18, 2) | NOT NULL |
| `source` | String | NOT NULL |
| `note` | String |  |
| `entered_by` | Uuid | FK → `users.id` |
| `created_at` | DateTime(timezone=True) | NOT NULL; default text("CURRENT_TIMESTAMP") |

Constraints and indexes: `CheckConstraint: "\"source\" IN ('purchase', 'self', 'broker', 'valuation_report', 'ready_reckoner', 'index_estimate_accepted', 'rate_per_sqft', 'jeweller_quote', 'manual_override')", nam`

#### `asset_liabilities` (`AssetLiability`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `asset_id` | Uuid | NOT NULL; FK → `assets.id` |
| `borrower_share_pct` | Numeric(7, 4) |  |
| `lender` | String |  |
| `original_amount` | Numeric(18, 2) |  |
| `start_date` | Date |  |
| `rate_pct` | Numeric(9, 6) |  |
| `tenure_months` | Integer |  |
| `emi` | Numeric(18, 2) |  |
| `kind` | String | NOT NULL |
| `closed_on` | Date |  |

Constraints and indexes: `CheckConstraint: "\"kind\" IN ('home_loan', 'top_up', 'lap', 'gold_loan')", name="ck_asset_liabilities_kind"`; `CheckConstraint: "borrower_share_pct >= 0 AND borrower_share_pct <= 100", name="ck_asset_liabilities_borrower_share"`

#### `liability_balances` (`LiabilityBalance`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `liability_id` | Uuid | NOT NULL; FK → `asset_liabilities.id` |
| `as_on` | Date | NOT NULL |
| `outstanding` | Numeric(18, 2) | NOT NULL |
| `source` | String | NOT NULL |

Constraints and indexes: `CheckConstraint: "\"source\" IN ('manual', 'estimate', 'certificate', 'bank_feed')", name="ck_liability_balances_source"`

#### `gold_details` (`GoldDetail`)

| Column | Type | Notes |
|---|---|---|
| `asset_id` | Uuid | PK; FK → `assets.id` |
| `gold_type` | String | NOT NULL |
| `scheme_id` | Uuid | FK → `schemes.id` |
| `isin` | String |  |
| `sgb_series_id` | Uuid | FK → `sgb_series.id` |
| `held_in` | String |  |
| `form` | String |  |
| `purity_code` | String |  |
| `gross_weight_g` | Numeric(18, 4) |  |
| `fine_weight_g` | Numeric(18, 4) |  |
| `making_charges` | Numeric(18, 2) |  |
| `huid` | String |  |
| `item_preset` | String |  |
| `bought_online_discount` | Boolean | NOT NULL; default text("false") |
| `pledged` | Boolean | NOT NULL; default text("false") |
| `joint_note` | String |  |

Constraints and indexes: `CheckConstraint: "\"held_in\" IN ('demat', 'rbi_retail_direct', 'bank', 'mf_folio', 'locker_home', 'bank_locker')", name="ck_gold_details_held_in"`; `CheckConstraint: "\"form\" IN ('jewellery', 'coin', 'bar', 'mixed')", name="ck_gold_details_form"`; `CheckConstraint: "\"purity_code\" IN ('24k', '22k', '18k', '14k')", name="ck_gold_details_purity_code"`

#### `property_details` (`PropertyDetail`)

| Column | Type | Notes |
|---|---|---|
| `asset_id` | Uuid | PK; FK → `assets.id` |
| `group` | String |  |
| `type` | String |  |
| `occupancy` | String |  |
| `pin` | String |  |
| `locality` | String |  |
| `city` | String |  |
| `district` | String |  |
| `state_code` | String |  |
| `area_sqft` | Numeric(18, 4) |  |
| `area_basis` | String |  |
| `display_unit` | String |  |
| `possession_status` | String |  |
| `tenure` | String |  |
| `rr_zone_ref` | Uuid | FK → `rr_rates.id` |
| `value_mode` | String |  |

Constraints and indexes: `CheckConstraint: "\"area_basis\" IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_property_details_area_basis"`; `CheckConstraint: "\"tenure\" IN ('freehold', 'leasehold')", name="ck_property_details_tenure"`; `CheckConstraint: "\"value_mode\" IN ('follow_index', 'fixed')", name="ck_property_details_value_mode"`

#### `property_recurring_items` (`PropertyRecurringItem`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `asset_id` | Uuid | NOT NULL; FK → `assets.id` |
| `kind` | String | NOT NULL |
| `amount` | Numeric(18, 2) | NOT NULL |
| `frequency` | String | NOT NULL |
| `from_date` | Date | NOT NULL |
| `to_date` | Date |  |
| `deposit` | Numeric(18, 2) |  |
| `escalation_pct` | Numeric(9, 6) |  |
| `renewal_months` | Integer | NOT NULL; default "11" |
| `vacancy_months_per_year` | Integer | NOT NULL; default "0" |

Constraints and indexes: `CheckConstraint: "\"kind\" IN ('rent', 'maintenance', 'property_tax', 'insurance', 'repairs')", name="ck_property_recurring_items_kind"`; `CheckConstraint: "\"frequency\" IN ('monthly', 'annual')", name="ck_property_recurring_items_frequency"`

#### `property_reference_values` (`PropertyReferenceValue`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `asset_id` | Uuid | NOT NULL; FK → `assets.id` |
| `rate` | Numeric(18, 2) | NOT NULL |
| `unit` | String | NOT NULL |
| `area_basis` | String | NOT NULL |
| `year` | Integer | NOT NULL |
| `zone_label` | String |  |
| `source_label` | String |  |

Constraints and indexes: `CheckConstraint: "\"area_basis\" IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_property_reference_values_area_basis"`

#### `asset_reminder_state` (`AssetReminderState`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | Uuid | NOT NULL; FK → `users.id` |
| `asset_id` | Uuid | NOT NULL; FK → `assets.id` |
| `kind` | String | NOT NULL |
| `value_date` | Date |  |
| `created_at` | DateTime(timezone=True) | NOT NULL; default text("CURRENT_TIMESTAMP") |

Constraints and indexes: `CheckConstraint: "kind IN ('redemption_asked', 'sgb_early_exit_opt_in', 'snooze')", name="ck_asset_reminder_state_kind"`; `UniqueConstraint: "asset_id", "kind", name="uq_asset_reminder_state_asset_kind"`

### Module `auth.py`

Identities, pending identity verifications, OTP requests, sessions, the request guard, head-of-family change requests and contact-change events (PRD-05, ADR-010, ADR-012).

#### `otp_requests` (`OtpRequest`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `phone_number` | String |  |
| `email` | String |  |
| `otp_hash` | String | NOT NULL |
| `expires_at` | DateTime(timezone=True) | NOT NULL |
| `verified_at` | DateTime(timezone=True) |  |
| `attempt_count` | Integer | NOT NULL; default 0 |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `ip_address` | String(45) |  |
| `user_agent` | Text |  |
| `device_type` | String |  |
| `os_family` | String |  |
| `os_version` | String |  |
| `browser_family` | String |  |
| `browser_version` | String |  |
| `device_id` | String |  |
| `consent_snapshot` | JSON(none_as_null=True).with_variant(JSO |  |
| `purpose` | String |  |

#### `auth_request_guard` (`AuthRequestGuard`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `ip_hash` | String(64) | NOT NULL |
| `identifier_hash` | String(64) | NOT NULL |
| `route` | String | NOT NULL |
| `outcome` | String | NOT NULL |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `code_at` | DateTime(timezone=True) |  |

Constraints and indexes: `Index: "ix_auth_request_guard_ip_hash_created_at", "ip_hash", "created_at"`; `UniqueConstraint: "ip_hash", "identifier_hash", name="uq_auth_request_guard_ip_identifier"`

#### `head_change_requests` (`HeadChangeRequest`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE | NOT NULL |
| `from_member_id` | ForeignKey("household_members.id", ondel | NOT NULL |
| `to_member_id` | ForeignKey("household_members.id", ondel | NOT NULL |
| `current_email_verified_at` | DateTime(timezone=True) |  |
| `current_phone_verified_at` | DateTime(timezone=True) |  |
| `new_email_verified_at` | DateTime(timezone=True) |  |
| `new_phone_verified_at` | DateTime(timezone=True) |  |
| `status` | String | NOT NULL; default "pending" |
| `expires_at` | DateTime(timezone=True) | NOT NULL |
| `undo_token_hash` | String |  |
| `undo_expires_at` | DateTime(timezone=True) |  |
| `snapshot` | JSON(none_as_null=True).with_variant(JSO |  |

Constraints and indexes: `Index:  "ix_head_change_requests_one_pending_per_user", "user_id", unique=True, sqlite_where=text("status = 'pending'"), postgresql_where=text("status = 'pending'"), `

#### `auth_identities` (`AuthIdentity`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id") | NOT NULL |
| `provider` | enum_column(AuthIdentityProvider) | NOT NULL |
| `provider_subject` | String | NOT NULL |
| `email` | String |  |
| `identifier_verified_at` | DateTime(timezone=True) | NOT NULL |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `last_used_at` | DateTime(timezone=True) | NOT NULL |

Constraints and indexes: `UniqueConstraint: "provider", "provider_subject", name="uq_auth_identities_provider_subject"`

#### `pending_identity_verifications` (`PendingIdentityVerification`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `provider` | enum_column(AuthIdentityProvider) | NOT NULL |
| `provider_subject` | String | NOT NULL |
| `email` | String |  |
| `email_verified` | ? | NOT NULL |
| `matched_user_id` | ForeignKey("users.id") |  |
| `token_hash` | String | NOT NULL |
| `expires_at` | DateTime(timezone=True) | NOT NULL |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `consent_snapshot` | JSON(none_as_null=True).with_variant(JSO |  |

#### `sessions` (`Session`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id") | NOT NULL |
| `session_token_hash` | String | NOT NULL |
| `auth_method` | enum_column(AuthIdentityProvider) | NOT NULL |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `expires_at` | DateTime(timezone=True) | NOT NULL |
| `last_active_at` | DateTime(timezone=True) | NOT NULL |
| `device_info` | String |  |

#### `contact_change_events` (`ContactChangeEvent`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE | NOT NULL |
| `channel` | String | NOT NULL |
| `old_value` | String |  |
| `new_value` | String | NOT NULL |
| `token_hash` | String | NOT NULL; UNIQUE |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `expires_at` | DateTime(timezone=True) | NOT NULL |
| `reversed_at` | DateTime(timezone=True) |  |

### Module `consent.py`

Append-only consent records (ADR-013).

#### `consent_records` (`ConsentRecord`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | Uuid | NOT NULL |
| `action` | enum_column(ConsentAction) | NOT NULL |
| `purpose_code` | enum_column(ConsentPurpose) | NOT NULL |
| `document_type` | enum_column(ConsentDocumentType) | NOT NULL |
| `document_version` | String | NOT NULL |
| `document_sha256` | String(64) | NOT NULL |
| `recorded_at` | DateTime(timezone=True) | NOT NULL |
| `surface` | String | NOT NULL |
| `ip_truncated` | String |  |
| `ip_hmac` | String(64) |  |
| `user_agent` | Text |  |
| `device_id` | String |  |
| `related_import_id` | Uuid |  |
| `related_file_sha256` | String(64) |  |

Constraints and indexes: `Index: "ix_consent_records_user_purpose_recorded", "user_id", "purpose_code", "recorded_at"`

### Module `contacts.py`

Contacts, the intermediary register and the escalation directory (PRD-17).

#### `contacts` (`Contact`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id") | NOT NULL |
| `household_member_id` | ForeignKey("household_members.id") |  |
| `role` | String | NOT NULL |
| `name` | String | NOT NULL |
| `firm` | String |  |
| `phone_encrypted` | Text |  |
| `phone_hash` | String(64) |  |
| `whatsapp_encrypted` | Text |  |
| `whatsapp_hash` | String(64) |  |
| `email_encrypted` | Text |  |
| `email_hash` | String(64) |  |
| `office_address` | Text |  |
| `registration_id` | String |  |
| `escalation_id` | ForeignKey("escalation_directory.id") |  |
| `grievance_email_encrypted` | Text |  |
| `grievance_email_hash` | String(64) |  |
| `notes` | Text |  |
| `source` | String | NOT NULL; default "manual" |
| `created_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |
| `updated_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |
| `deleted_at` | DateTime(timezone=True) |  |

Constraints and indexes: `Index: "ix_contacts_user_id_deleted_at", "user_id", "deleted_at"`

#### `intermediary_register` (`IntermediaryRegister`)

| Column | Type | Notes |
|---|---|---|
| `reg_no` | String | PK |
| `kind` | String | NOT NULL |
| `name` | String | NOT NULL |
| `email` | String |  |
| `phone` | String |  |
| `address` | Text |  |
| `contact_person` | String |  |
| `valid_from` | Date |  |
| `valid_to` | Date |  |
| `synced_at` | DateTime(timezone=True) | NOT NULL |

#### `escalation_directory` (`EscalationEntry`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `kind` | String | NOT NULL |
| `ref_key` | String | NOT NULL |
| `name` | String | NOT NULL |
| `email` | String |  |
| `phone` | String |  |
| `url` | Text |  |
| `source_url` | Text | NOT NULL |
| `status` | String | NOT NULL; default "draft" |
| `fetched_value` | JSON(none_as_null=True) |  |
| `fetched_at` | DateTime(timezone=True) |  |
| `verified_by` | String |  |
| `verified_on` | Date |  |

Constraints and indexes: `UniqueConstraint: "kind", "ref_key", name="uq_escalation_directory_kind_ref_key"`

### Module `folio.py`

Folios per household member.

#### `folios` (`Folio`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `household_member_id` | ForeignKey("household_members.id") | NOT NULL |
| `scheme_id` | ForeignKey("schemes.id") | NOT NULL |
| `folio_number` | String | NOT NULL |
| `folio_key` | String | NOT NULL; default _default_folio_key |
| `arn_code` | String |  |
| `plan_type` | enum_column(PlanType) | NOT NULL; default PlanType.UNCLASSIFIED |
| `plan_verified` | Boolean | NOT NULL; default false() |
| `has_coverage_gap` | Boolean | NOT NULL; default False |
| `coverage_gap_details` | JSON().with_variant(postgresql.JSONB(),  |  |
| `last_seen_as_of` | Date |  |
| `last_seen_source` | String |  |
| `units_check` | String | NOT NULL; default "not_checked" |
| `units_check_diff` | Numeric(14, 3) |  |
| `units_check_on` | Date |  |
| `fix_marked_at` | DateTime(timezone=True) |  |
| `last_seen_import_id` | ForeignKey("imports.id", ondelete="SET N |  |
| `missing_dismissed_at` | DateTime(timezone=True) |  |

Constraints and indexes: `UniqueConstraint: "household_member_id", "scheme_id", "folio_key", name="uq_folio_member_scheme_key"`

### Module `folio_fact.py`

Folio facts and their history (folio health, PRD-17).

#### `folio_facts` (`FolioFact`)

| Column | Type | Notes |
|---|---|---|
| `folio_id` | ForeignKey("folios.id") | PK |
| `fact` | String | PK |
| `state` | String | NOT NULL |
| `value` | JSON(none_as_null=True).with_variant(JSO |  |
| `value_encrypted` | Text |  |
| `value_hash` | String(64) |  |
| `reason` | String |  |
| `source` | String | NOT NULL |
| `as_of` | Date | NOT NULL |
| `import_id` | ForeignKey("imports.id") |  |
| `updated_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

#### `folio_fact_history` (`FolioFactHistory`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `folio_id` | ForeignKey("folios.id") | NOT NULL |
| `fact` | String | NOT NULL |
| `state` | String | NOT NULL |
| `value` | JSON(none_as_null=True).with_variant(JSO |  |
| `value_encrypted` | Text |  |
| `value_hash` | String(64) |  |
| `reason` | String |  |
| `source` | String | NOT NULL |
| `as_of` | Date | NOT NULL |
| `import_id` | ForeignKey("imports.id") |  |
| `superseded_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

### Module `imports.py`

CAS import events (`imports`).

#### `imports` (`Import`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `household_member_id` | ForeignKey("household_members.id") | NOT NULL |
| `status` | enum_column(ImportStatus) | NOT NULL |
| `source_cas_type` | enum_column(SourceCasType) |  |
| `raw_parser_output` | JSON().with_variant(postgresql.JSONB(),  |  |
| `error_type` | enum_column(ImportErrorType) |  |
| `error_code` | String |  |
| `error_message` | String |  |
| `source_tab` | String |  |
| `statement_from_date` | Date |  |
| `statement_to_date` | Date |  |
| `new_transactions_count` | Integer |  |
| `duplicate_transactions_count` | Integer |  |
| `uploaded_at` | DateTime(timezone=True) | NOT NULL |
| `confirmed_at` | DateTime(timezone=True) |  |
| `expires_at` | DateTime(timezone=True) |  |
| `file_reference` | String |  |
| `file_expires_at` | DateTime(timezone=True) |  |
| `upload_group_id` | Uuid |  |
| `preview_state` | Text |  |

### Module `journal.py`

Journal notes, note types, links, versions, collections, attachments, and portfolio events (PRD-14).

#### `journal_note_types` (`JournalNoteType`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `name` | String(200) |  |
| `colour` | String(32) |  |
| `template` | JSON_TYPE | default dict |
| `archived_at` | DateTime(timezone=True) |  |

Constraints and indexes: `UniqueConstraint: "user_id", "name", name="uq_journal_type_user_name"`

#### `journal_notes` (`JournalNote`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `type` | String(32) |  |
| `custom_type_id` | ForeignKey("journal_note_types.id", onde |  |
| `title` | String(200) |  |
| `body_json` | JSON_TYPE |  |
| `body_text` | Text |  |
| `note_date` | Date |  |
| `tags` | JSON_TYPE | default "[]" |
| `pinned` | Boolean | default text("false") |
| `review_on` | Date |  |
| `snapshots` | JSON_TYPE |  |
| `version` | Integer | default "1" |
| `created_at` | DateTime(timezone=True) | default text("CURRENT_TIMESTAMP") |
| `updated_at` | DateTime(timezone=True) | default text("CURRENT_TIMESTAMP") |
| `deleted_at` | DateTime(timezone=True) |  |

Constraints and indexes: `Index: "ix_journal_notes_user_deleted_date", "user_id", "deleted_at", "note_date"`; `CheckConstraint: "version >= 1", name="ck_journal_note_version"`; `Index("ix_journal_notes_fts", text(FTS_EXPRESSION), postgresql_using="gin").ddl_if: dialect="postgresql"`

#### `journal_note_links` (`JournalNoteLink`)

| Column | Type | Notes |
|---|---|---|
| `note_id` | ForeignKey("journal_notes.id", ondelete= | PK |
| `kind` | String(32) | PK |
| `target_id` | String(64) | PK |
| `is_explicit` | Boolean | default text("true") |

Constraints and indexes: `Index: "ix_journal_links_kind_target", "kind", "target_id"`; `CheckConstraint: "kind IN (" + ",".join(repr(k) for k in LINK_KINDS) + ")", name="ck_journal_link_kind"`

#### `journal_note_versions` (`JournalNoteVersion`)

| Column | Type | Notes |
|---|---|---|
| `note_id` | ForeignKey("journal_notes.id", ondelete= | PK |
| `version` | Integer | PK |
| `title` | String(200) |  |
| `body_json` | JSON_TYPE |  |
| `saved_at` | DateTime(timezone=True) | default text("CURRENT_TIMESTAMP") |

#### `journal_collections` (`JournalCollection`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `name` | String(200) |  |
| `filter` | JSON_TYPE |  |
| `position` | Integer | default "0" |

#### `journal_attachments` (`JournalAttachment`)

| Column | Type | Notes |
|---|---|---|
| `note_id` | ForeignKey("journal_notes.id", ondelete= | PK |
| `stored_object_id` | ForeignKey("stored_objects.id") | PK |
| `kind` | String(32) |  |
| `name` | String |  |
| `bytes` | BigInteger |  |

#### `portfolio_events` (`PortfolioEvent`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `member_id` | ForeignKey("household_members.id", ondel |  |
| `kind` | String(64) |  |
| `subject` | String |  |
| `occurred_on` | Date |  |
| `facts` | JSON_TYPE |  |
| `dedupe_key` | String |  |
| `from_history` | Boolean | default text("false") |
| `dismissed_at` | DateTime(timezone=True) |  |
| `noted_by_note_id` | ForeignKey("journal_notes.id", ondelete= |  |
| `created_at` | DateTime(timezone=True) | default text("CURRENT_TIMESTAMP") |

Constraints and indexes: `UniqueConstraint: "dedupe_key", name="uq_portfolio_event_dedupe_key"`; `Index: "ix_portfolio_events_user_history_dismissed_date", "user_id", "from_history", "dismissed_at", "occurred_on"`

### Module `member_coverage.py`

Per-member data coverage, and folio sightings.

#### `member_coverage` (`MemberCoverage`)

| Column | Type | Notes |
|---|---|---|
| `member_id` | ForeignKey("household_members.id") | PK |
| `source` | String | PK |
| `first_date` | Date |  |
| `covered_to` | Date |  |
| `last_import_id` | ForeignKey("imports.id") |  |
| `folios_seen` | Integer | NOT NULL; default "0" |
| `updated_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

#### `folio_sightings` (`FolioSighting`)

| Column | Type | Notes |
|---|---|---|
| `folio_id` | ForeignKey("folios.id") | PK |
| `source` | String | PK |
| `as_of` | Date | NOT NULL |
| `import_id` | ForeignKey("imports.id") | NOT NULL |

### Module `member_history.py`

Household-member name-change and merge audit rows.

#### `household_member_name_changes` (`HouseholdMemberNameChange`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `household_member_id` | ForeignKey("household_members.id", ondel | NOT NULL |
| `old_name` | String | NOT NULL |
| `new_name` | String | NOT NULL |
| `reason` | enum_column(NameChangeReason) | NOT NULL |
| `import_id` | ForeignKey("imports.id", ondelete="SET N |  |
| `changed_at` | DateTime(timezone=True) | NOT NULL |

#### `household_member_merges` (`HouseholdMemberMerge`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id") | NOT NULL |
| `kept_member_id` | Uuid | NOT NULL |
| `removed_member_id` | Uuid | NOT NULL |
| `removed_member_name` | String | NOT NULL |
| `folios_moved` | Integer | NOT NULL |
| `transactions_dropped` | Integer | NOT NULL |
| `merged_at` | DateTime(timezone=True) | NOT NULL |

### Module `metals.py`

Metal rates, anchors, ETF backing, calibrations, the SGB series, and scheme corporate actions (gold pricing, PRD-07).

#### `metal_rates` (`MetalRate`)

| Column | Type | Notes |
|---|---|---|
| `rate_date` | Date | PK |
| `metal` | String | PK |
| `purity_code` | String | PK |
| `method` | String | PK |
| `price_per_g` | Numeric(12, 4) |  |
| `inputs_count` | Integer |  |
| `spread_pct` | Numeric(12, 6) |  |
| `computed_at` | DateTime(timezone=True) | default lambda: datetime.now(timezone. |

Constraints and indexes: `CheckConstraint: "metal IN ('gold','silver')", name='ck_metal_rates_metal'`; `CheckConstraint: "purity_code IN ('24k','22k','18k','14k')", name='ck_metal_rates_purity'`; `CheckConstraint: "method IN ('etf_nav_derived','ibja','admin_manual')", name='ck_metal_rates_method'`

#### `metal_rate_anchors` (`MetalRateAnchor`)

| Column | Type | Notes |
|---|---|---|
| `anchor_date` | Date | PK |
| `window_start` | Date | PK |
| `window_end` | Date | PK |
| `metal` | String | PK |
| `price_per_g_999` | Numeric(12, 4) | PK |
| `kind` | String | PK |
| `window_partial` | Boolean | default False |
| `sgb_series_id` | Uuid |  |
| `source_url` | String |  |

Constraints and indexes: `CheckConstraint: "metal IN ('gold','silver')", name='ck_metal_anchors_metal'`; `CheckConstraint: "kind IN ('sgb_issue','sgb_premature_redemption','sgb_final_redemption','rbi_statistics','ibja_licensed')", name='ck_metal_anchors_kind'`

#### `gold_etf_backing` (`GoldEtfBacking`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey('schemes.id') | PK |
| `as_of_date` | Date | PK |
| `kind` | String | PK |
| `grams_held` | Numeric(20, 4) |  |
| `fineness` | Numeric(8, 4) |  |
| `gold_value` | Numeric(20, 4) |  |
| `nav_on_date` | Numeric(14, 4) |  |
| `ratio` | Numeric(20, 8) |  |
| `disclosure_batch_id` | ForeignKey('disclosure_batches.id', onde |  |

Constraints and indexes: `CheckConstraint: "kind IN ('rbi_anchor','disclosure_check')", name='ck_gold_backing_kind'`

#### `metal_rate_calibrations` (`MetalRateCalibration`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `as_of` | Date |  |
| `drift` | Numeric(20, 12) |  |
| `fit_inputs` | JSON().with_variant(JSONB(), 'postgresql |  |

#### `sgb_series` (`SgbSeries`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `name` | String |  |
| `tranche_code` | String | UNIQUE |
| `isin` | String(12) | UNIQUE |
| `subscription_from` | Date |  |
| `subscription_to` | Date |  |
| `issue_date` | Date |  |
| `issue_date_derived` | Boolean | default text("false") |
| `issue_price` | Numeric(12, 4) |  |
| `online_price` | Numeric(12, 4) |  |
| `rate_pct` | Numeric(9, 6) |  |
| `maturity_date` | Date |  |
| `first_premature_date` | Date |  |
| `interest_dates` | JSON().with_variant(JSONB(), "postgresql |  |
| `source_url` | String |  |
| `is_active` | Boolean | default text("true") |

Constraints and indexes: `CheckConstraint: "issue_price > 0 AND (online_price IS NULL OR online_price > 0)", name="ck_sgb_series_prices"`; `CheckConstraint: "rate_pct > 0", name="ck_sgb_series_rate"`; `CheckConstraint: "subscription_from <= subscription_to AND subscription_to < issue_date", name="ck_sgb_series_subscription"`; `CheckConstraint: "issue_date < first_premature_date AND first_premature_date < maturity_date", name="ck_sgb_series_dates"`

#### `scheme_corporate_actions` (`SchemeCorporateAction`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `scheme_id` | Uuid | NOT NULL; FK → `schemes.id` |
| `action_date` | Date | NOT NULL |
| `kind` | String | NOT NULL; default "split" |
| `ratio_num` | Integer | NOT NULL |
| `ratio_den` | Integer | NOT NULL |
| `detected_by` | String | NOT NULL |
| `confirmed_by` | Uuid | FK → `admin_users.id` |
| `confirmed_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "kind = 'split'", name="ck_scheme_actions_kind"`; `CheckConstraint: "ratio_num > 0 AND ratio_den > 0 AND ratio_num <> ratio_den", name="ck_scheme_actions_ratio"`; `UniqueConstraint: "scheme_id", "action_date", "kind", name="uq_scheme_actions_date_kind"`; `CheckConstraint: "(confirmed_by IS NULL) = (confirmed_at IS NULL)", name="ck_scheme_actions_confirmation"`

### Module `mfc_hit.py`

MF Central call log (quota accounting).

#### `mfc_hits` (`MfcHit`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `member_id` | ForeignKey("household_members.id") | NOT NULL |
| `user_id` | ForeignKey("users.id") | NOT NULL |
| `request_ref` | String | NOT NULL |
| `reserved_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

Constraints and indexes: `UniqueConstraint: "member_id", "request_ref", name="uq_mfc_hits_member_request_ref"`

### Module `news.py`

News items, fund-news links, and `job_runs` (the older job-run log).

#### `news_items` (`NewsItem`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `source` | String | NOT NULL |
| `title` | String | NOT NULL |
| `url` | String | NOT NULL |
| `published_at` | DateTime(timezone=True) | NOT NULL |
| `ingested_at` | DateTime(timezone=True) | NOT NULL |
| `language` | String(8) | NOT NULL; default "en" |
| `entity_tags` | JSON().with_variant(postgresql.JSONB(ast | NOT NULL; default "[]" |
| `tier` | Integer | NOT NULL |

Constraints and indexes: `UniqueConstraint: "url", name="uq_news_items_url"`; `CheckConstraint: "tier BETWEEN 1 AND 7", name="ck_news_items_tier_range"`; `Index: "ix_news_items_published_at", "published_at"`

#### `job_runs` (`JobRun`)

| Column | Type | Notes |
|---|---|---|
| `job_name` | String(64) | PK |
| `last_success_at` | DateTime(timezone=True) | NOT NULL |

#### `fund_news_items` (`FundNewsItem`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK |
| `family_key` | Text | NOT NULL |
| `url` | Text | NOT NULL |
| `title` | Text | NOT NULL |
| `source` | Text | NOT NULL |
| `published_at` | DateTime(timezone=True) | NOT NULL |
| `ingested_at` | DateTime(timezone=True) | NOT NULL |
| `matched_by` | Text | NOT NULL |

Constraints and indexes: `UniqueConstraint: "family_key", "url", name="uq_fund_news_items_family_url"`; `CheckConstraint: "matched_by IN ('fund_name', 'house_and_manager')", name="ck_fund_news_items_matched_by"`; `Index: "ix_fund_news_items_family_published", "family_key", "published_at"`

### Module `notifications.py`

Notification kinds, preferences, notifications and deliveries (PRD-17).

#### `notification_kinds` (`NotificationKind`)

| Column | Type | Notes |
|---|---|---|
| `key` | String(100) | PK |
| `label` | String | NOT NULL |
| `channels` | JSON | NOT NULL |
| `default_on` | JSON | NOT NULL |
| `can_turn_off` | Boolean | NOT NULL |
| `email_mode` | String(20) | NOT NULL |
| `template_key` | String(100) | NOT NULL |
| `sort_order` | Integer | NOT NULL |

#### `notifications` (`Notification`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `account_id` | ForeignKey("users.id") | NOT NULL |
| `kind` | ForeignKey("notification_kinds.key") | NOT NULL |
| `title` | String | NOT NULL |
| `body` | String | NOT NULL |
| `link` | String |  |
| `facts` | JSON | NOT NULL; default dict |
| `dedupe_key` | String | NOT NULL |
| `show_in_app` | Boolean | NOT NULL; default True |
| `created_at` | _UTCDateTime() | NOT NULL; default func.now() |
| `read_at` | _UTCDateTime() |  |

Constraints and indexes: `UniqueConstraint: "account_id", "dedupe_key", name="uq_notifications_account_dedupe"`

#### `notification_deliveries` (`NotificationDelivery`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `notification_id` | ForeignKey("notifications.id") |  |
| `account_id` | ForeignKey("users.id") |  |
| `kind` | ForeignKey("notification_kinds.key") | NOT NULL |
| `channel` | String | NOT NULL |
| `status` | String | NOT NULL; default "pending" |
| `attempts` | Integer | NOT NULL; default 0 |
| `next_attempt_at` | _UTCDateTime() |  |
| `send_after` | _UTCDateTime() |  |
| `provider_id` | String |  |
| `sent_at` | _UTCDateTime() |  |
| `error` | String |  |
| `to_hash` | String(64) |  |
| `to_masked` | String |  |
| `dedupe_key` | String | NOT NULL |
| `created_at` | _UTCDateTime() | NOT NULL; default func.now() |

Constraints and indexes: `Index: "ix_notification_deliveries_status_next_attempt", "status", "next_attempt_at"`

#### `notification_preferences` (`NotificationPreference`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `account_id` | ForeignKey("users.id") | NOT NULL |
| `kind` | String(100) | NOT NULL |
| `channel` | String | NOT NULL |
| `on` | Boolean | NOT NULL; default True |
| `member_id` | ForeignKey("household_members.id") |  |
| `snooze_until` | _UTCDateTime() |  |

Constraints and indexes: `UniqueConstraint: "account_id", "kind", "channel", "member_id", name="uq_notification_preferences_scope"`; `Index: "uq_notification_preferences_account_scope", "account_id", "kind", "channel", unique=True, sqlite_where=text("member_id IS NULL"), postgresql_where=text("member_id IS NUL`

#### `email_suppressions` (`EmailSuppression`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `address_hash` | String(64) | NOT NULL; UNIQUE |
| `address_masked` | String | NOT NULL |
| `reason` | String | NOT NULL |
| `first_seen_at` | _UTCDateTime() | NOT NULL; default func.now() |
| `source_provider_id` | String |  |

### Module `price_index.py`

Price index series (PRD-08).

#### `price_index_series` (`PriceIndexSeries`)

| Column | Type | Notes |
|---|---|---|
| `index_code` | String(40) | PK |
| `geo_code` | String(40) | PK |
| `period_end` | Date | PK |
| `vintage` | Date | PK |
| `geo_name` | String(100) | NOT NULL |
| `geo_level` | String(20) | NOT NULL |
| `value` | Numeric(24, 10) | NOT NULL |
| `base_period` | String(20) | NOT NULL |
| `is_provisional` | Boolean | NOT NULL; default False |
| `source_url` | Text | NOT NULL |
| `raw_payload` | JSON().with_variant(JSONB(), "postgresql | NOT NULL |
| `loaded_at` | DateTime(timezone=True) | NOT NULL; default func.now() |

Constraints and indexes: `CheckConstraint: "geo_level IN ('city', 'all_india')", name="ck_price_index_geo_level"`; `CheckConstraint: "value > 0", name="ck_price_index_positive_value"`

### Module `real_estate_ref.py`

Real-estate reference data: PIN directory, stamp-duty rules, ready-reckoner (circle) rates (PRD-08).

#### `pin_directory` (`PinDirectory`)

| Column | Type | Notes |
|---|---|---|
| `pin` | String(6) | PK |
| `office_name` | String | PK |
| `office_type` | String | NOT NULL |
| `district` | String | NOT NULL |
| `state_code` | String(2) | NOT NULL |
| `lat` | Numeric(10, 7) |  |
| `lng` | Numeric(10, 7) |  |
| `lgd_district_code` | String |  |
| `lgd_subdistrict_code` | String |  |
| `index_geo_code` | String |  |

#### `stamp_duty_rules` (`StampDutyRule`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid4 |
| `state_code` | String(2) | NOT NULL |
| `property_kind` | String | NOT NULL |
| `area_kind` | String | NOT NULL |
| `buyer_kind` | String | NOT NULL |
| `effective_from` | Date | NOT NULL |
| `duty_pct` | Numeric(9, 6) | NOT NULL |
| `cess_pct` | Numeric(9, 6) | NOT NULL |
| `registration_pct` | Numeric(9, 6) | NOT NULL |
| `registration_cap` | Numeric(20, 4) |  |
| `source_notification_url` | Text |  |
| `needs_signoff` | Boolean | NOT NULL; default false() |
| `source_kind` | Text | NOT NULL; default "third_party" |
| `note` | Text | NOT NULL; default "" |

Constraints and indexes: `UniqueConstraint: "state_code", "property_kind", "area_kind", "buyer_kind", "effective_from", name="uq_stamp_duty_rule_key"`; `CheckConstraint: "property_kind IN ('residential', 'commercial', 'land')", name="ck_stamp_duty_property_kind"`; `CheckConstraint: "area_kind IN ('urban', 'rural', 'metro_cess')", name="ck_stamp_duty_area_kind"`; `CheckConstraint: "buyer_kind IN ('male', 'female', 'joint')", name="ck_stamp_duty_buyer_kind"`; `CheckConstraint: "duty_pct >= 0 AND cess_pct >= 0 AND registration_pct >= 0 AND (registration_cap IS NULL OR registration_cap >= 0)", name="ck_stamp_duty_nonnegative"`

#### `rr_rates` (`RrRate`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid4 |
| `state_code` | String(2) | NOT NULL |
| `fy` | String(9) | NOT NULL |
| `district` | String | NOT NULL |
| `zone_code` | String | NOT NULL |
| `zone_label` | String | NOT NULL |
| `property_kind` | String | NOT NULL |
| `rate` | Numeric(20, 4) | NOT NULL |
| `unit` | String | NOT NULL |
| `area_basis` | String | NOT NULL |
| `adjustments_json` | JSON().with_variant(JSONB(), "postgresql | NOT NULL; default dict |
| `source_url` | Text | NOT NULL |
| `source_note` | Text | NOT NULL |

Constraints and indexes: `UniqueConstraint: "state_code", "fy", "district", "zone_code", "property_kind", name="uq_rr_rate_key"`; `CheckConstraint: "property_kind IN ('residential', 'commercial', 'land')", name="ck_rr_property_kind"`; `CheckConstraint: "unit IN ('sqft', 'sqm', 'sqyd', 'acre', 'guntha')", name="ck_rr_unit"`; `CheckConstraint: "area_basis IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_rr_area_basis"`; `CheckConstraint: "rate > 0", name="ck_rr_positive_rate"`

### Module `reference.py`

Reference data shared by all users: schemes, NAV history, TER, AAUM, benchmarks, ARN directory, holdings and holdings history, stock master and valuation series, fund managers, market-cap classification, disclosure batches, Explore metrics, Fund Scorer V2 scores, debt peer stats and classification log, scenario tables.

#### `sector_map` (`SectorMap`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `raw_sector` | Text | NOT NULL; UNIQUE |
| `canonical_sector` | Text | NOT NULL |
| `status` | Text | NOT NULL; default "unmapped" |

#### `schemes` (`Scheme`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `amfi_code` | String | UNIQUE |
| `isin` | String |  |
| `isin_reinvest` | String |  |
| `base_name` | String |  |
| `option_kind` | String |  |
| `family_key` | String |  |
| `search_key` | String |  |
| `name` | String | NOT NULL |
| `amc_name` | String | NOT NULL |
| `sebi_category` | String | NOT NULL |
| `plan_name_variant` | enum_column(PlanNameVariant) |  |
| `plan_type` | enum_column(SchemePlanType) |  |
| `is_active` | Boolean | NOT NULL; default true() |
| `source` | enum_column(SchemeSource) | NOT NULL; default "amfi" |
| `tax_class` | String(32) |  |
| `tax_class_override` | String(32) |  |
| `ter_scheme_code` | String |  |
| `ter_link_source` | String |  |
| `ter_linked_at` | DateTime(timezone=True) |  |

Constraints and indexes: `Index: "ix_schemes_amc_base", "amc_name", "base_name"`; `Index: "ix_schemes_search_key", "search_key", postgresql_ops={"search_key": "text_pattern_ops"}`; `CheckConstraint: "option_kind IN ('growth', 'idcw_payout', 'idcw_reinvest', 'bonus', 'other')", name="ck_schemes_option_kind"`

#### `explore_fund_metrics` (`ExploreFundMetrics`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `name` | Text | NOT NULL |
| `base_name` | Text |  |
| `amc_name` | Text | NOT NULL |
| `category_key` | Text |  |
| `category_raw` | Text |  |
| `plan_type` | Text |  |
| `option_kind` | Text |  |
| `idcw_frequency` | Text |  |
| `isin` | Text |  |
| `isin_reinvest` | Text |  |
| `amfi_code` | Text |  |
| `search_key` | Text |  |
| `family_key` | Text |  |
| `is_live` | Boolean | NOT NULL; default text("false") |
| `is_index_fund` | Boolean | NOT NULL; default text("false") |
| `eligibility` | Text | NOT NULL |
| `nav` | Numeric(14, 4) |  |
| `nav_date` | Date |  |
| `first_nav_date` | Date |  |
| `history_days` | Integer |  |
| `nav_stale_days` | Integer |  |
| `ret_1d` | Numeric(12, 6) |  |
| `ret_1m` | Numeric(12, 6) |  |
| `ret_3m` | Numeric(12, 6) |  |
| `ret_6m` | Numeric(12, 6) |  |
| `ret_1y` | Numeric(12, 6) |  |
| `ret_3y` | Numeric(12, 6) |  |
| `ret_5y` | Numeric(12, 6) |  |
| `ret_since_inception` | Numeric(12, 6) |  |
| `anchor_1m` | Date |  |
| `anchor_3m` | Date |  |
| `anchor_6m` | Date |  |
| `anchor_1y` | Date |  |
| `anchor_3y` | Date |  |
| `anchor_5y` | Date |  |
| `anchor_since_inception` | Date |  |
| `volatility_3y` | Numeric(12, 6) |  |
| `max_drawdown_3y` | Numeric(12, 6) |  |
| `sharpe_3y` | Numeric(12, 6) |  |
| `beta_3y` | Numeric(12, 6) |  |
| `downside_dev` | Numeric(12, 6) |  |
| `risk_window_start` | Date |  |
| `risk_window_end` | Date |  |
| `risk_points` | Integer |  |
| `risk_free_rate` | Numeric(12, 6) |  |
| `ter` | Numeric(20, 4) |  |
| `ter_period` | Date |  |
| `ter_gap_bps` | Numeric(10, 2) |  |
| `aum` | Numeric(20, 4) |  |
| `aum_period` | Date |  |
| `score` | Numeric(12, 6) |  |
| `band` | Text |  |
| `return_percentile` | Numeric(12, 6) |  |
| `consistency_percentile` | Numeric(12, 6) |  |
| `downside_risk_percentile` | Numeric(12, 6) |  |
| `risk_adjusted_percentile` | Numeric(12, 6) |  |
| `upside_participation_percentile` | Numeric(12, 6) |  |
| `valuation_percentile` | Numeric(12, 6) |  |
| `cost_efficiency_percentile` | Numeric(12, 6) |  |
| `flags` | JSON |  |
| `score_as_of` | Date |  |
| `not_scored_reason` | Text |  |
| `cat_rank` | Integer |  |
| `cat_size` | Integer |  |
| `rank_1y` | Integer |  |
| `rank_3y` | Integer |  |
| `rank_5y` | Integer |  |
| `rank_1y_total` | Integer |  |
| `rank_3y_total` | Integer |  |
| `rank_5y_total` | Integer |  |
| `peer_flag` | Text |  |
| `manager_names` | JSON |  |
| `manager_since` | Date |  |
| `manager_count` | Integer |  |
| `longest_tenure_years` | Numeric(12, 6) |  |
| `manager_ref_period` | Date |  |
| `holdings_as_of` | Date |  |
| `stock_count` | Integer |  |
| `top10_weight` | Numeric(12, 6) |  |
| `equity_pct` | Numeric(12, 6) |  |
| `large_cap_pct` | Numeric(12, 6) |  |
| `mid_cap_pct` | Numeric(12, 6) |  |
| `small_cap_pct` | Numeric(12, 6) |  |
| `pe` | Numeric(12, 6) |  |
| `pb` | Numeric(12, 6) |  |
| `pe_basis` | Text |  |
| `pb_basis` | Text |  |
| `missing_inputs` | JSON |  |
| `benchmark_key` | Text |  |
| `similar_ids` | JSON |  |
| `computed_at` | DateTime(timezone=True) | NOT NULL |
| `source_nav_date` | Date |  |
| `formula_version` | Text | NOT NULL |

Constraints and indexes: `Index: "ix_explore_fund_metrics_category_plan", "category_key", "plan_type", postgresql_where=text("is_live AND eligibility = 'ok'"), sqlite_where=text("is_live AND eligibility `; `Index: "ix_explore_fund_metrics_amc_plan", "amc_name", "plan_type"`; `Index("ix_explore_fund_metrics_search_key_trgm", "search_key",
              postgresql_using="gin", postgresql_ops={"search_key": "gin_trgm_ops"}).ddl_if: dialect="postgresql"`; `Index("ix_explore_fund_metrics_search_key_prefix", "search_key",
              postgresql_ops={"search_key": "text_pattern_ops"}).ddl_if: dialect="postgresql"`

#### `fund_score_v2` (`FundScoreV2`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `as_of` | Date | PK |
| `amfi_code` | String | NOT NULL |
| `plan_type` | String | NOT NULL |
| `sebi_category` | String | NOT NULL |
| `tier` | Text | NOT NULL |
| `median` | Numeric(14, 6) |  |
| `hit` | Numeric(14, 6) |  |
| `capture` | Numeric(14, 6) |  |
| `ir` | Numeric(14, 6) |  |
| `sortino` | Numeric(14, 6) |  |
| `relpe` | Numeric(14, 6) |  |
| `ter` | Numeric(14, 6) |  |
| `p_median` | Numeric(14, 6) |  |
| `p_hit` | Numeric(14, 6) |  |
| `p_capture` | Numeric(14, 6) |  |
| `p_ir` | Numeric(14, 6) |  |
| `p_sortino` | Numeric(14, 6) |  |
| `s_pe` | Numeric(14, 6) |  |
| `p_ter` | Numeric(14, 6) |  |
| `score` | Numeric(14, 6) |  |
| `band` | Text |  |
| `rank` | Integer |  |
| `peer_count` | Integer |  |
| `flags` | JSON | NOT NULL; default "[]" |
| `display_only` | JSON | NOT NULL; default "{}" |
| `status` | Text | NOT NULL; default "DRAFT" |
| `held_reason` | Text |  |
| `published_at` | DateTime(timezone=True) |  |
| `methodology_version` | Text | NOT NULL |
| `computed_at` | DateTime(timezone=True) | NOT NULL; default text("CURRENT_TIMESTAMP") |

Constraints and indexes: `CheckConstraint: "status IN ('DRAFT', 'PUBLISHED', 'HELD')", name="ck_fund_score_v2_status"`; `CheckConstraint: "tier IN ('FULL', 'PROVISIONAL')", name="ck_fund_score_v2_tier"`

#### `scheme_facts` (`SchemeFacts`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `launch_date` | Date |  |
| `objective` | Text |  |
| `min_lumpsum` | Numeric(18, 2) |  |
| `min_sip` | Numeric(18, 2) |  |
| `lock_in_months` | Integer |  |
| `exit_load` | JSON |  |
| `redemption_days` | Integer |  |
| `riskometer` | Text |  |
| `benchmark_name` | Text |  |
| `manager_quals` | JSON |  |
| `source_url` | Text |  |
| `as_of` | Date |  |
| `extraction_status` | Text | NOT NULL; default "no_source" |

#### `nav_history` (`NavHistory`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `date` | ? | PK |
| `nav` | Numeric(14, 4) | NOT NULL |

#### `debt_peer_stats` (`DebtPeerStats`)

| Column | Type | Notes |
|---|---|---|
| `debt_type` | Text | PK |
| `plan_type` | Text | PK |
| `metric` | Text | PK |
| `p33` | Numeric(14, 6) | NOT NULL |
| `p67` | Numeric(14, 6) | NOT NULL |
| `funds` | Integer | NOT NULL |
| `as_of` | Date | NOT NULL |

#### `fund_class_log` (`FundClassLog`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `scheme_id` | ForeignKey("schemes.id") | NOT NULL |
| `asset_class` | Text | NOT NULL |
| `debt_type` | Text |  |
| `tax_class` | Text | NOT NULL |
| `source` | Text | NOT NULL |
| `seen_on` | Date | NOT NULL |
| `seen_at` | DateTime(timezone=True) |  |

Constraints and indexes: `Index: "ix_fund_class_log_scheme_id_seen_on", "scheme_id", "seen_on"`

#### `scheme_ter` (`SchemeTer`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `reference_period` | ? | PK |
| `ter_value` | Numeric(5, 2) |  |

#### `scheme_aaum` (`SchemeAaum`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `reference_period` | ? | PK |
| `aaum_value` | Numeric(18, 2) | NOT NULL |

#### `benchmark_index_master` (`BenchmarkIndexMaster`)

| Column | Type | Notes |
|---|---|---|
| `key` | Text | PK |
| `nse_name` | Text | NOT NULL |
| `family` | Text | NOT NULL |
| `source` | Text | NOT NULL |
| `return_type` | Text | NOT NULL; default "tri" |
| `active` | Boolean | NOT NULL; default "false" |

Constraints and indexes: `CheckConstraint: "source IN ('tri_endpoint', 'price_endpoint_verified')", name="ck_benchmark_index_source"`; `CheckConstraint: "return_type = 'tri'", name="ck_benchmark_index_return_type"`

#### `scheme_benchmark` (`SchemeBenchmark`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `declared_benchmark_name` | Text | NOT NULL |
| `tier2_benchmark_name` | Text |  |
| `additional_benchmark_name` | Text |  |
| `mapped_index_key` | Text |  |
| `tracked_index_key` | Text |  |
| `tracked_match_quality` | Text |  |
| `match_quality` | Text | NOT NULL; default "none" |
| `source` | Text | NOT NULL; default "factsheet" |
| `verified_on` | Date | NOT NULL |
| `printed_return_1y` | Numeric(12, 6) |  |
| `printed_return_3y` | Numeric(12, 6) |  |
| `printed_return_5y` | Numeric(12, 6) |  |
| `printed_as_of` | Date |  |
| `price_only_as_tri` | Boolean | NOT NULL; default "false" |

Constraints and indexes: `CheckConstraint: "match_quality IN ('exact', 'proxy', 'none')", name="ck_scheme_benchmark_quality"`; `CheckConstraint: "source IN ('factsheet', 'document', 'category_fallback')", name="ck_scheme_benchmark_source"`

#### `benchmark_index_history` (`BenchmarkIndexHistory`)

| Column | Type | Notes |
|---|---|---|
| `index_name` | Text | PK |
| `date` | ? | PK |
| `return_type` | enum_column(BenchmarkReturnType) | PK; default "price" |
| `value` | Numeric(18, 6) | NOT NULL |

#### `arn_directory` (`ArnDirectory`)

| Column | Type | Notes |
|---|---|---|
| `arn_code` | String | PK |
| `distributor_name` | String |  |
| `status` | enum_column(ArnStatus) | NOT NULL; default ArnStatus.UNRESOLVED |
| `last_checked_at` | DateTime(timezone=True) |  |
| `address` | Text |  |
| `city` | String |  |
| `pin` | String |  |
| `phone` | String |  |
| `email` | String |  |
| `valid_till` | Date |  |
| `euin` | String |  |
| `details_checked_at` | DateTime(timezone=True) |  |

#### `scheme_fund_managers` (`SchemeFundManager`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `scheme_id` | ForeignKey("schemes.id") | NOT NULL |
| `manager_name` | String | NOT NULL |
| `role` | String |  |
| `sequence_order` | Integer | NOT NULL; default 0 |
| `managing_since_raw` | String |  |
| `managing_since` | Date |  |
| `reference_period` | ? | NOT NULL |
| `match_method` | String | NOT NULL |
| `match_confidence` | Numeric(4, 3) |  |

Constraints and indexes: `UniqueConstraint:  "scheme_id", "manager_name", "reference_period", name="uq_scheme_fund_managers_scheme_manager_period", `

#### `scheme_reported_valuation` (`SchemeReportedValuation`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `scheme_id` | ForeignKey("schemes.id") | NOT NULL |
| `reference_period` | Date | NOT NULL |
| `metric` | Text | NOT NULL |
| `value` | Numeric(14, 4) | NOT NULL |
| `basis` | Text | NOT NULL |
| `method` | Text | NOT NULL |
| `source_file` | Text | NOT NULL |
| `page` | Integer | NOT NULL |
| `parsed_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

Constraints and indexes: `UniqueConstraint: "scheme_id", "reference_period", "metric", name="uq_scheme_reported_valuation_scheme_period_metric"`; `CheckConstraint:  "metric IN ('pe', 'pb', 'portfolio_ytm', 'modified_duration', " "'macaulay_duration', 'average_maturity', 'prc_rate_class', 'prc_credit_class', 'riskometer')", name="ck_`; `CheckConstraint: "basis IN ('trailing', 'forward', 'not_stated')", name="ck_scheme_reported_valuation_basis"`; `CheckConstraint: "method IN ('harmonic', 'weighted_average', 'not_stated', 'file_footer', 'factsheet', 'computed')", name="ck_scheme_reported_valuation_method"`; `Index: "ix_scheme_reported_valuation_reference_period", "reference_period"`

#### `scenarios` (`Scenario`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `name` | String | NOT NULL |
| `description` | String | NOT NULL |
| `start_date` | Date |  |
| `end_date` | Date |  |
| `scenario_type` | String | NOT NULL; default "CRASH" |
| `is_ongoing` | Boolean | NOT NULL; default False |
| `display_rank` | Integer |  |
| `parent_scenario_id` | ForeignKey("scenarios.id") |  |
| `phase_label` | String |  |
| `phase_order` | Integer |  |
| `had_redemption_freeze_schemes` | JSON().with_variant(postgresql.ARRAY(Tex |  |
| `quick_market_pct` | Numeric(8, 2) |  |
| `quick_equity_pct` | Numeric(8, 2) |  |
| `quick_debt_pct` | Numeric(8, 2) |  |
| `quick_weight_quarter` | Date |  |

Constraints and indexes: `CheckConstraint:  "scenario_type IN ('CRASH', 'BULL_RUN', 'POLICY_RATE', 'HYPOTHETICAL')", name="ck_scenarios_type", `; `Index:  "uq_scenarios_top_level_name", "name", unique=True, postgresql_where=text("parent_scenario_id IS NULL"), sqlite_where=text("parent_scenario_id IS NULL"), `

#### `scenario_scheme_results` (`ScenarioSchemeResult`)

| Column | Type | Notes |
|---|---|---|
| `scenario_id` | ForeignKey("scenarios.id") | PK |
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `pct_change` | Numeric(10, 2) |  |
| `is_proxied` | Boolean | NOT NULL; default False |
| `proxy_basis` | String |  |
| `computed_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

Constraints and indexes: `Index: "ix_scenario_scheme_results_scheme_id", "scheme_id"`

#### `scenario_category_averages` (`ScenarioCategoryAverage`)

| Column | Type | Notes |
|---|---|---|
| `scenario_id` | ForeignKey("scenarios.id") | PK |
| `sebi_category` | String | PK |
| `avg_pct_change` | Numeric(10, 2) | NOT NULL |
| `scheme_count` | Integer | NOT NULL |

#### `scenario_hypothetical_assumptions` (`ScenarioHypotheticalAssumption`)

| Column | Type | Notes |
|---|---|---|
| `scenario_id` | ForeignKey("scenarios.id") | PK |
| `asset_class` | String | PK |
| `assumed_pct_change` | Numeric(6, 2) | NOT NULL |
| `assumption_note` | String | NOT NULL |

Constraints and indexes: `CheckConstraint:  "asset_class IN ('Equity', 'Index/ETF', 'Gold', 'Silver', 'Overseas', " "'Debt-short', 'Debt-long', 'Hybrid', 'Other')", name="ck_scenario_hypothetical_assumptions_asset`

#### `market_cap_classifications` (`MarketCapClassification`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `isin` | String(12) | NOT NULL |
| `rank` | Integer | NOT NULL |
| `bucket` | enum_column(MarketCapBucket) | NOT NULL |
| `effective_date` | Date | NOT NULL |
| `source_period` | Date | NOT NULL |

Constraints and indexes: `UniqueConstraint: "isin", "effective_date", name="uq_market_cap_isin_date"`

#### `disclosure_batches` (`DisclosureBatch`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `scheme_id` | ForeignKey("schemes.id") | NOT NULL |
| `as_of_date` | Date | NOT NULL |
| `amc_name` | String | NOT NULL |
| `status` | enum_column(DisclosureBatchStatus) | NOT NULL; default DisclosureBatchStatus.PENDING |
| `source_url` | String |  |
| `raw_file_reference` | String |  |
| `match_method` | String |  |
| `match_confidence` | Numeric(4, 3) |  |
| `parse_errors` | JSON().with_variant(postgresql.JSONB(ast |  |
| `fetched_at` | DateTime(timezone=True) |  |
| `written_at` | DateTime(timezone=True) |  |

Constraints and indexes: `UniqueConstraint: "scheme_id", "as_of_date", name="uq_disclosure_batches_scheme_date"`

#### `scheme_holdings` (`SchemeHolding`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `batch_id` | ForeignKey("disclosure_batches.id") | NOT NULL |
| `instrument_name` | String | NOT NULL |
| `isin` | String |  |
| `sector_raw` | String |  |
| `asset_type` | enum_column(AssetType) | NOT NULL |
| `quantity` | Numeric(20, 4) |  |
| `market_value` | Numeric(20, 2) | NOT NULL |
| `pct_to_nav` | Numeric(6, 3) | NOT NULL |
| `rating_raw` | Text |  |
| `rating_bucket` | Text |  |
| `ytm` | Numeric(8, 4) |  |
| `maturity_date` | Date |  |
| `instrument_kind` | Text |  |

Constraints and indexes: `Index: "ix_scheme_holdings_batch", "batch_id"`; `Index: "ix_scheme_holdings_isin", "isin"`

#### `scheme_holdings_history` (`SchemeHoldingHistory`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `scheme_id` | ForeignKey("schemes.id") | NOT NULL |
| `month` | Date | NOT NULL |
| `isin` | String |  |
| `name` | String | NOT NULL |
| `sector` | String |  |
| `weight_pct` | Numeric(6, 3) | NOT NULL |
| `shares` | Numeric(20, 4) |  |
| `market_value` | Numeric(20, 2) | NOT NULL |
| `rating_raw` | Text |  |
| `rating_bucket` | Text |  |
| `ytm` | Numeric(8, 4) |  |
| `maturity_date` | Date |  |
| `instrument_kind` | Text |  |
| `run_id` | Uuid |  |

Constraints and indexes: `Index: "ix_scheme_holdings_history_scheme_month", "scheme_id", "month"`; `Index: "ix_scheme_holdings_history_run_id", "run_id", postgresql_where=text("run_id IS NOT NULL"), sqlite_where=text("run_id IS NOT NULL")`; `UniqueConstraint: "scheme_id", "month", "isin", "name", name="uq_scheme_holdings_history_row"`

#### `stock_master` (`StockMaster`)

| Column | Type | Notes |
|---|---|---|
| `isin` | String(12) | PK |
| `name` | String | NOT NULL |
| `sector` | String |  |
| `pe_ratio` | Numeric(18, 6) |  |
| `pb_ratio` | Numeric(18, 6) |  |
| `as_of_date` | Date | NOT NULL |
| `source` | String | NOT NULL |
| `pb_source` | String |  |
| `footnote` | Text |  |
| `nse_symbol` | String(32) |  |
| `bse_scrip_code` | String |  |
| `pe_as_of` | Date |  |
| `pb_as_of` | Date |  |
| `pe_source` | String |  |
| `book_value_per_share` | Numeric(18, 6) |  |
| `book_value_as_of` | Date |  |
| `book_value_filing_ref` | Text |  |
| `book_value_basis` | String |  |

#### `stock_valuation_monthly` (`StockValuationMonthly`)

| Column | Type | Notes |
|---|---|---|
| `isin` | String(12) | PK |
| `month` | Date | PK |
| `pe` | Numeric(18, 6) |  |
| `source` | Text | NOT NULL |
| `as_of_date` | Date |  |
| `computed_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "pe IS NULL OR pe > 0", name="ck_stock_valuation_monthly_pe"`; `Index: "ix_stock_valuation_monthly_month", "month"`

#### `fund_pe_monthly` (`FundPeMonthly`)

| Column | Type | Notes |
|---|---|---|
| `scheme_id` | Uuid | PK; FK → `schemes.id` |
| `month` | Date | PK |
| `pe` | Numeric(18, 6) |  |
| `coverage_pct` | Numeric(10, 6) | NOT NULL |
| `basis` | Text | NOT NULL; default "computed" |
| `computed_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "pe IS NULL OR pe > 0", name="ck_fund_pe_monthly_pe"`; `CheckConstraint: "coverage_pct >= 0 AND coverage_pct <= 100", name="ck_fund_pe_monthly_coverage"`; `CheckConstraint: "basis = 'computed'", name="ck_fund_pe_monthly_basis"`; `Index: "ix_fund_pe_monthly_month", "month"`

#### `index_pe_monthly` (`IndexPeMonthly`)

| Column | Type | Notes |
|---|---|---|
| `index_key` | Text | PK |
| `month` | Date | PK |
| `pe` | Numeric(18, 6) |  |
| `source` | Text | NOT NULL |
| `as_of_date` | Date |  |
| `computed_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "pe IS NULL OR pe > 0", name="ck_index_pe_monthly_pe"`; `Index: "ix_index_pe_monthly_month", "month"`

### Module `snapshot.py`

Portfolio snapshots.

#### `portfolio_snapshots` (`PortfolioSnapshot`)

| Column | Type | Notes |
|---|---|---|
| `household_member_id` | ForeignKey("household_members.id") | PK |
| `snapshot_month` | ? | PK |
| `total_value` | Numeric(18, 2) | NOT NULL |
| `computed_at` | DateTime(timezone=True) | NOT NULL |
| `invested_value` | Numeric(18, 2) |  |
| `is_partial` | Boolean | NOT NULL; default false() |
| `missing_scheme_ids` | JSON().with_variant(postgresql.JSONB(),  |  |
| `data_version` | BigInteger | NOT NULL; default "0" |

### Module `source_checks.py`

Source-watch checks of external reference sources.

#### `source_checks` (`SourceCheck`)

| Column | Type | Notes |
|---|---|---|
| `id` | Integer | PK |
| `source_name` | String(100) | NOT NULL |
| `state` | String(16) | NOT NULL; default "ok" |
| `reason` | String |  |
| `last_status` | Integer |  |
| `last_host` | String |  |
| `last_kind` | String |  |
| `failures_in_a_row` | Integer | NOT NULL; default 0 |
| `first_seen_at` | DateTime(timezone=True) |  |
| `last_checked_at` | DateTime(timezone=True) | NOT NULL |
| `last_ok_at` | DateTime(timezone=True) |  |
| `last_emailed_at` | DateTime(timezone=True) |  |
| `reminder_sent_on` | Date |  |
| `registry_fingerprint` | String(64) | NOT NULL |

Constraints and indexes: `UniqueConstraint: "source_name", name="uq_source_checks_source_name"`

### Module `source_difference.py`

Differences found between sources.

#### `source_differences` (`SourceDifference`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `member_id` | ForeignKey("household_members.id") | NOT NULL |
| `folio_id` | ForeignKey("folios.id") |  |
| `import_id` | ForeignKey("imports.id") |  |
| `kind` | String | NOT NULL |
| `row_hash` | String(64) |  |
| `detail` | JSON().with_variant(JSONB(), "postgresql | NOT NULL |
| `created_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |
| `resolved_at` | DateTime(timezone=True) |  |
| `resolution` | String |  |

Constraints and indexes: `Index:  "uq_source_differences_folio_kind_row_hash", "folio_id", "kind", "row_hash", unique=True, sqlite_where=text("row_hash IS NOT NULL"), postgresql_where=text("row_hash IS N`

### Module `stored_objects.py`

Stored object (file) metadata for exports and similar.

#### `stored_objects` (`StoredObject`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `owner_user_id` | ForeignKey("users.id", ondelete="CASCADE | NOT NULL |
| `member_id` | ForeignKey("household_members.id", ondel |  |
| `kind` | String(32) | NOT NULL |
| `name` | String | NOT NULL |
| `mime` | String | NOT NULL |
| `size_bytes` | BigInteger | NOT NULL |
| `storage_ref` | String |  |
| `wrapped_key` | LargeBinary |  |
| `key_version` | Integer | NOT NULL |
| `nonce` | LargeBinary |  |
| `content_hmac` | String(64) |  |
| `created_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |
| `deleted_at` | DateTime(timezone=True) |  |

Constraints and indexes: `Index: "ix_stored_objects_owner_user_id", "owner_user_id"`; `Index: "ix_stored_objects_owner_kind_deleted", "owner_user_id", "kind", "deleted_at"`; `Index: "ix_stored_objects_owner_content_hmac", "owner_user_id", "content_hmac"`; `CheckConstraint: "kind IN ('vault_document', 'journal_attachment', 'report')", name="ck_stored_objects_kind"`; `CheckConstraint: "size_bytes >= 0", name="ck_stored_objects_size"`

### Module `tax.py`

Tax rules and member tax profiles (PRD-13).

#### `tax_rules` (`TaxRuleRow`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `tax_class` | String(32) | NOT NULL |
| `tax_year` | String(9) | NOT NULL |
| `version_no` | Integer | NOT NULL |
| `version_label` | String(32) | NOT NULL |
| `effective_from` | ? | NOT NULL |
| `stcg_rate` | Numeric(9, 6) |  |
| `ltcg_rate` | Numeric(9, 6) |  |
| `exemption_amount` | Numeric(18, 2) |  |
| `surcharge_cap` | Numeric(9, 6) |  |
| `cess` | Numeric(9, 6) |  |
| `stt_rate` | Numeric(9, 6) |  |
| `stamp_duty_rate` | Numeric(9, 6) |  |
| `stcg_section` | String(32) |  |
| `ltcg_section` | String(32) |  |
| `surcharge_bands` | JSON |  |
| `slab_choices` | JSON |  |
| `status` | Enum(TaxRuleStatus, native_enum=False, c | NOT NULL |
| `drafted_by` | ForeignKey("admin_users.id") |  |
| `approved_by` | ForeignKey("admin_users.id") |  |
| `approved_on` | DateTime(timezone=True) |  |
| `approval_note` | String |  |
| `send_back_note` | String |  |
| `activated_by` | ForeignKey("admin_users.id") |  |
| `activated_on` | DateTime(timezone=True) |  |
| `created_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

Constraints and indexes: `CheckConstraint: "tax_class IN ('equity_oriented','specified','other_debt','hybrid','fof','gold','international','other','income')", name="ck_tax_rules_class"`; `CheckConstraint: "effective_to IS NULL OR effective_to >= effective_from", name="ck_tax_rules_dates"`; `CheckConstraint: "bought_before IS NULL OR bought_from IS NULL OR bought_before > bought_from", name="ck_tax_rules_purchase_dates"`

#### `member_tax_profiles` (`MemberTaxProfile`)

| Column | Type | Notes |
|---|---|---|
| `member_id` | ForeignKey("household_members.id", ondel | PK |
| `regime` | String(3) |  |
| `slab_rate` | Numeric(9, 6) |  |
| `income_band` | String(16) |  |
| `residency` | String(8) |  |
| `updated_at` | DateTime(timezone=True) | NOT NULL; default lambda: datetime.now(timezone. |

Constraints and indexes: `CheckConstraint: "regime IN ('new','old')", name="ck_tax_profiles_regime"`; `CheckConstraint: "income_band IN ('up_to_50l','50l_1cr','1cr_2cr','2cr_5cr','above_5cr')", name="ck_tax_profiles_band"`; `CheckConstraint: "residency IN ('resident','nri')", name="ck_tax_profiles_residency"`

### Module `transaction.py`

Transactions (range-partitioned by year on Postgres, ADR-016).

#### `transactions` (`Transaction`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | default uuid.uuid4 |
| `folio_id` | ForeignKey("folios.id") | NOT NULL |
| `import_id` | ForeignKey("imports.id") | NOT NULL |
| `type` | enum_column(TransactionType) | NOT NULL |
| `date` | ? | NOT NULL |
| `amount` | Numeric(14, 2) | NOT NULL |
| `units` | Numeric(14, 3) | NOT NULL |
| `nav` | Numeric(10, 4) | NOT NULL |
| `stamp_duty` | Numeric(14, 2) |  |
| `raw_description` | String |  |
| `external_ref` | String |  |
| `origin` | enum_column(TransactionOrigin) | NOT NULL; default TransactionOrigin.CAS_ROW.valu |
| `cost_source` | enum_column(CostSource) |  |
| `balance_units` | Numeric(18, 3) |  |
| `occurrence` | SmallInteger | NOT NULL; default "1" |

Constraints and indexes: `PrimaryKeyConstraint: "id", "date"`; `UniqueConstraint:  "folio_id", "date", "amount", "units", "type", "occurrence", name="uq_transactions_folio_date_amount_units_type_occ", `; `Index: "uq_transactions_folio_external_ref", "folio_id", "external_ref", "date", unique=True, sqlite_where=text("external_ref IS NOT NULL"), postgresql_where=text("external_ref `

### Module `transaction_import.py`

Link rows between imports and transactions.

#### `transaction_imports` (`TransactionImport`)

| Column | Type | Notes |
|---|---|---|
| `transaction_id` | Uuid | NOT NULL |
| `transaction_date` | ? | NOT NULL |
| `import_id` | ForeignKey("imports.id", ondelete="CASCA | NOT NULL |

Constraints and indexes: `PrimaryKeyConstraint: "transaction_id", "import_id"`; `ForeignKeyConstraint:  ["transaction_id", "transaction_date"], ["transactions.id", "transactions.date"], ondelete="CASCADE", `; `Index: "ix_transaction_imports_import_id", "import_id"`

### Module `user.py`

Users, the user watchlist, and household members.

#### `users` (`User`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `phone_number` | String | NOT NULL; UNIQUE |
| `email` | String |  |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `onboarding_step` | String |  |
| `onboarding_completed_at` | DateTime(timezone=True) |  |
| `investor_type` | enum_column(InvestorType) |  |
| `primary_goals` | JSON(none_as_null=True).with_variant(JSO |  |
| `pending_deletion` | Boolean | NOT NULL; default False |
| `deletion_scheduled_at` | DateTime(timezone=True) |  |
| `contact_suggestions_dismissed` | JSON(none_as_null=True) | default "[]" |

Constraints and indexes: `Index: "ix_users_deletion_scheduled_at", "deletion_scheduled_at"`

#### `user_watchlist` (`UserWatchlist`)

| Column | Type | Notes |
|---|---|---|
| `user_id` | ForeignKey("users.id", ondelete="CASCADE | PK |
| `scheme_id` | ForeignKey("schemes.id") | PK |
| `added_at` | DateTime(timezone=True) | NOT NULL; default text("CURRENT_TIMESTAMP") |
| `alerts` | Boolean | NOT NULL; default text("false") |

Constraints and indexes: `Index: "ix_user_watchlist_scheme_id", "scheme_id"`

#### `household_members` (`HouseholdMember`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id") | NOT NULL |
| `name` | String | NOT NULL |
| `relationship` | enum_column(Relationship) |  |
| `relationship_other_label` | String |  |
| `phone_number` | String |  |
| `email` | String |  |
| `created_at` | DateTime(timezone=True) | NOT NULL |
| `pan_encrypted` | String |  |
| `pan_lookup_hash` | String |  |
| `pan_pending_until` | DateTime(timezone=True) |  |
| `origin` | enum_column(MemberOrigin) | NOT NULL; default MemberOrigin.MANUAL.value |
| `name_source` | enum_column(MemberNameSource) | NOT NULL; default MemberNameSource.USER_ENTERED. |
| `name_updated_at` | DateTime(timezone=True) |  |
| `detected_from_import_id` | ForeignKey( "imports.id", ondelete="SET  |  |
| `pan_source` | enum_column(MemberPanSource) |  |
| `pan_verified_at` | DateTime(timezone=True) |  |
| `detected_pan_encrypted` | String |  |
| `detected_pan_hash` | String |  |
| `pan_conflict` | enum_column(MemberPanConflict) |  |
| `reminders_off_at` | DateTime(timezone=True) |  |
| `is_head` | Boolean | NOT NULL; default false() |

Constraints and indexes: `Index: "ix_household_members_pan_lookup_hash", "pan_lookup_hash", unique=True`; `CheckConstraint:  "relationship IS NULL OR relationship <> 'other' OR relationship_other_label IS NOT NULL", name="ck_member_other_label", `; `CheckConstraint:  "(detected_pan_encrypted IS NULL) = (detected_pan_hash IS NULL)", name="ck_member_detected_pan_pair", `; `CheckConstraint:  "pan_conflict IS NULL OR detected_pan_hash IS NOT NULL", name="ck_member_pan_conflict_has_pan", `; `Index: "ix_member_user_detected_pan_hash", "user_id", "detected_pan_hash"`; `Index:  "ix_household_members_one_head_per_user", "user_id", unique=True, sqlite_where=text("is_head"), postgresql_where=text("is_head"), `

### Module `vault.py`

Vault documents, statement requests, statement inboxes and items, statement passwords (PRD-12, ADR-020).

#### `vault_documents` (`VaultDocument`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `scope` | String(8) | default "mf" |
| `member_id` | ForeignKey("household_members.id", ondel |  |
| `member_ids` | JSON().with_variant(JSONB(), "postgresql | default list |
| `folio_id` | ForeignKey("folios.id", ondelete="SET NU |  |
| `scheme_id` | ForeignKey("schemes.id", ondelete="SET N |  |
| `stored_object_id` | ForeignKey("stored_objects.id") | UNIQUE |
| `kind` | String(24) |  |
| `report_kind` | String(16) |  |
| `report_params` | JSON().with_variant(JSONB(), "postgresql |  |
| `source` | String(16) |  |
| `issuer` | String |  |
| `title` | String |  |
| `period_from` | Date |  |
| `period_to` | Date |  |
| `size` | Integer |  |
| `pages` | Integer |  |
| `status` | String(24) | default "filed" |
| `inbox_item_id` | ForeignKey("statement_inbox_items.id", o |  |
| `created_at` | DateTime(timezone=True) | default now |
| `deleted_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "kind IN ('soa','gains','confirmation','form','kyc_ack','nomination_ack','other','report')", name="ck_vault_document_kind"`; `CheckConstraint: "source IN ('forward','request','upload','created')", name="ck_vault_document_source"`; `CheckConstraint: "status IN ('filed','needs_password','needs_owner','rejected')", name="ck_vault_document_status"`; `CheckConstraint: "scope = 'mf'", name="ck_vault_document_scope"`; `CheckConstraint: "report_kind IS NULL OR report_kind IN ('tax','journal','what_if')", name="ck_vault_report_kind"`

#### `statement_requests` (`StatementRequest`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `member_id` | ForeignKey("household_members.id", ondel |  |
| `registrar` | String(16) |  |
| `folio_ids` | JSON().with_variant(JSONB(), "postgresql |  |
| `period_from` | Date |  |
| `period_to` | Date |  |
| `status` | String(16) | default "waiting" |
| `requested_at` | DateTime(timezone=True) | default now |
| `overdue_notified_at` | DateTime(timezone=True) |  |
| `closed_at` | DateTime(timezone=True) |  |
| `closed_by_document_id` | ForeignKey("vault_documents.id", ondelet |  |

Constraints and indexes: `CheckConstraint: "registrar IN ('cams','kfintech')", name="ck_statement_request_registrar"`; `CheckConstraint: "status IN ('waiting','overdue','arrived','expired','cancelled')", name="ck_statement_request_status"`

#### `statement_inboxes` (`StatementInbox`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `token` | String(10) | UNIQUE |
| `status` | String(16) | default "active" |
| `created_at` | DateTime(timezone=True) | default now |
| `revoked_at` | DateTime(timezone=True) |  |
| `last_received_at` | DateTime(timezone=True) |  |
| `gmail_code_enc` | String |  |
| `gmail_code_at` | DateTime(timezone=True) |  |
| `notify_attention` | Boolean | default "true" |

Constraints and indexes: `CheckConstraint: "status IN ('active','paused','revoked')", name="ck_statement_inbox_status"`

#### `statement_inbox_items` (`StatementInboxItem`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `inbox_id` | ForeignKey("statement_inboxes.id", ondel |  |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `received_at` | DateTime(timezone=True) | default now |
| `sender_domain` | String |  |
| `sender_masked` | String |  |
| `subject` | String(200) |  |
| `attachment_name` | String |  |
| `outcome` | String(24) |  |
| `reasons` | JSON().with_variant(JSONB(), "postgresql | default list |
| `document_id` | ForeignKey("vault_documents.id", ondelet |  |
| `held_object_id` | ForeignKey("stored_objects.id", ondelete |  |
| `held_until` | DateTime(timezone=True) |  |
| `name_enc` | String |  |
| `dismissed_at` | DateTime(timezone=True) |  |

Constraints and indexes: `CheckConstraint: "outcome IN ('filed','needs_password','needs_owner','cas_not_kept','rejected','storage_full','gmail_code')", name="ck_statement_inbox_item_outcome"`

#### `statement_passwords` (`StatementPassword`)

| Column | Type | Notes |
|---|---|---|
| `id` | Uuid | PK; default uuid.uuid4 |
| `user_id` | ForeignKey("users.id", ondelete="CASCADE |  |
| `member_id` | ForeignKey("household_members.id", ondel |  |
| `registrar` | String(16) |  |
| `sender_domain` | String |  |
| `password_enc` | String |  |
| `created_at` | DateTime(timezone=True) | default now |
| `last_used_at` | DateTime(timezone=True) |  |

Constraints and indexes: `UniqueConstraint: "member_id", "registrar", name="uq_statement_password_member_registrar"`; `CheckConstraint: "registrar IN ('cams','kfintech')", name="ck_statement_password_registrar"`

## Appendix

### Related Documents
- PRD-01, PRD-02, PRD-03, PRD-04 — source of every column and constraint above
- ADR-003 (RDS/PostgreSQL), ADR-004 (S3 scope, no PDF storage)
- App Flow: Unifolio — source of the computed-default-view design principle

### Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-07-22 | Claude (PM partner) | Initial draft |
| 1.1 | 2026-07-22 | Claude (PM partner) | PAN confirmed never persisted; `relationship` changed to structured enum + other-label fallback; `transactions` and `nav_history` now partitioned by `RANGE(date)`, yearly, from MVP launch (not deferred); added foundational `otp_requests` and `sessions` tables for PRD-02's phone+OTP auth |
| 1.2 | 2026-08-06 | Claude (PM partner) | `transactions` dedupe key widened to `(folio_id, date, amount, units, type)` — with amounts/units normalized to positive magnitudes, equal-magnitude same-day purchase+redemption pairs were no longer sign-distinguishable and collided under the 4-column key; matches migration 0002 |
| 1.3 | 2026-08-17 | Claude (PM partner) | Updated for multi-method auth (migrations 0004-0006): added `auth_identities`, `pending_identity_verifications`, `password_reset_tokens`, `email_confirmation_tokens`; added `sessions.auth_method`; narrowed `otp_requests` back to phone-only; updated `users.phone_number` and ERD to reflect `auth_identities` as auth source of truth |
| 1.4 | 2026-09-02 | Claude (PM partner) | Reconciled against migrations 0003, 0007-0010 (this doc had gone stale by 3-4 migrations, caught by the sqlite-postgres-migration-compliance-audit): `imports.status` widened to the full 14-value lifecycle enum, added `imports.error_code`/`error_message`/`source_tab`/`statement_from_date`/`statement_to_date`/`expires_at`; added `folios.has_coverage_gap`/`coverage_gap_details`; `transactions.type` gained `opening_balance` (and noted it's a `VARCHAR`+CHECK column on Postgres, never a native enum type); `scheme_ter.ter_value` made nullable with a documented meaning; dropped `password_reset_tokens` and `email_confirmation_tokens` entirely (removed by migrations 0007/0008) and `password_hash`/`email_confirmed_at` from `auth_identities`/`pending_identity_verifications` (removed by 0008); documented `otp_requests.email` and its exactly-one-identifier CHECK (added back by 0007) |
| 1.5 | 2026-09-02 | Claude (PM partner) | F3 (compliance audit): `household_members` gained a partial unique index on `(user_id) WHERE relationship = 'self'` (migration 0011), enforcing one account-holder row per user — a gap this doc had never specified even before the code caught up; documented in both the `household_members` entity and Indexing Notes |
| 1.6 | 2026-09-29 | Claude | CAS member detection (migration 0018): `household_members` gained `origin`, `name_source`, `name_updated_at`, `details_completed_at`, `lock_reason`, `pan_source`, `pan_verified_at`, `detected_pan_encrypted`, `detected_pan_hash`, `detected_from_import_id`, and `relationship` became nullable; 4 CHECK constraints and the never-relock trigger; `imports.upload_group_id`; new audit tables `household_member_name_changes` and `household_member_merges`. Postgres enum type names follow the codebase convention (`memberorigin`, `membernamesource`, `memberpansource`, `memberlockreason`, `namechangereason`), not the spec's snake_case. Also supersedes the migration-0016 sync note: doc is current through 0018. |
| 1.7 | 2026-09-30 | Claude | Staging QA fixes: `users.primary_goals` (0019, JSONB + CHECK on Postgres; `primary_goal` deprecated, dropped by the pending 0021); `imports.statement_from_date`/`statement_to_date` are now written at Confirm and backfilled by data migration 0020. No other schema change: the duplicate-member fixes reuse `household_members.detected_pan_*` and `household_member_merges`. Current through 0020. |
| 1.8 | 2026-10-01 | Claude | Member profile completion (migration 0023): `household_members` lost `details_completed_at` / `lock_reason` (detected-member lock removed); gained `pan_conflict`; `name_source` gained `user_edited`; `detected_pan_*` now holds only a PAN another account holds |
| 1.9 | 2026-10-06 | Claude | CAS import fixes (migrations 0025-0029): `transactions` gained `origin`, `cost_source` (0025), `balance_units`, `occurrence` and four type values `reversal`/`gift_in`/`gift_out`/`bonus`, dedupe key now includes `occurrence` (0026); `folios.folio_key` with new unique key `(household_member_id, scheme_id, folio_key)` and new `transaction_imports` link table (0027); `schemes` master columns `isin_reinvest`, `base_name`, `plan_type`, `is_active`, `source`, nullable `amfi_code`, plus `folios.plan_verified` (0028); `portfolio_snapshots.invested_value`/`is_partial`/`missing_scheme_ids`/`data_version`, `imports.preview_state` and `imports.status` value `previewing` (0029). Current through 0029 (0024 is reserved for the deferred `users.primary_goal` drop; 0025 chains from 0023). |
| 2.0 | 2026-11-04 | Claude | UI round 2, six life goals (migration 0053, `down_revision` 0052): `users.primary_goals` CHECK now allows 1–6 items from the six life-goal codes; `users.primary_goal` and the Postgres enum type `primarygoal` dropped (this also completes the old deferred "drop `users.primary_goal`" item that was reserved as 0021, then 0023, then 0024). Saved goals were set to NULL by the migration. **This document describes the schema through 0029 only; migrations 0030 to 0052 are recorded in `database.md` and are not yet merged into the tables above.** |
