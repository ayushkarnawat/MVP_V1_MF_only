# MF new features: migration ledger (master plan Task M2 step 2)

Lanes write migrations unnumbered (`down_revision = "0054"`, comment `# NUMBERED AT MERGE`). Claude numbers them in merge order at merge into `mf-candidate`, checks each is additive, and fills the number here. Other programs (debt, Explore, AMC pipelines, MF Central) take numbers from this same list.

Head on 1 Dec 2026: **0054** (`0054_auth_request_guard.py`).

| Plan | File (unnumbered) | Lane commit | Number | Tables and columns | Additive check |
|---|---|---|---|---|---|
| P1-c3 | `p1_c3_contacts.py` | `e627f132` (batch/p1-c3-be) | at merge | new `contacts`, `intermediary_registers`, `escalation_directory`; nullable `arn_directory` detail columns; `users.contact_suggestions_dismissed` (JSON, default `[]`) | passed (Claude, 1 Dec: 2 migration tests, new NOT NULL only on new tables) |
| P1-ad-1 | `p1ad1_admin_core.py` | (batch/p1-ad-1-be, AD1-2) | at merge | new `admin_users`, `admin_sessions`, `admin_audit_log` (+ append-only triggers), `job_registry`, `job_executions` | passed (Claude, 1 Dec); Postgres trigger test pending a Postgres run |
| P1-0a | `p1_0a_settings_flags.py` | `cec71658` (batch/p1-0a-be, Task 6) | at merge | new `app_settings`, `feature_flags` | passed (Claude, 1 Dec: round-trip test in 35 passed) |
| P1-ad-1 (Opus fixes) | `p1ad1_security_fixes.py` | batch/p1-ad-1-be (round 32) | at merge | additive: admin head-verification records and sign-in scoping | passed (Claude, 2 Dec: SQLite and Postgres checks by Codex; 299 admin tests) |
| P1-b | `p1b_folio_health_and_reminder_columns.py` | batch/p1-b-be (Task 1; uncommitted with Task 2) | at merge | nullable folio and member columns | passed (3 tests) |
| Debt P1 | `0070_debt_p1_columns.py` (revision `0070`, numbered 4 Dec in batch/debt-candidate) | `e7bb37f7` (batch/debt-p1-be-a, Task 2) | **0070**, down_revision `0069` | nullable debt columns on `scheme_holdings` (rating, yield, maturity, instrument kind and one more); widened valuation metric and method CHECKs; downgrade refuses to drop stored debt metrics | passed (Claude, 4 Dec: migration tests; `test_p1_c3_migration_is_additive_on_sqlite` also fails on the base, environment) |
| Debt P3 | `0071_debt_p3_peer_stats_class_log.py` (revision `0071`, numbered 4 Dec in batch/debt-candidate) | `43cde23e` (batch/debt-p3-be, Task 5) | **0071**, down_revision `0070` | new `debt_peer_stats`, `fund_class_log` | passed (Claude, 4 Dec) |
| Explore X0-1 | `0072_x0_partitions.py` (numbered 7 Dec in batch/x0) | `25339f41` (batch/x0-partitions) | **0072**, down_revision `0071` | Postgres-only partitions `nav_history_2027/2028`, `transactions_2027/2028`; no table or column | additive; stops if the default partition holds 2027 rows |
| Explore X0-2 | `0073_x0_holdings_history.py` (numbered 7 Dec in batch/x0) | `5c58ec85` (batch/x0-history) | **0073**, down_revision `0072` | new `scheme_holdings_history` (mirrors `scheme_holdings` incl. 0070 debt columns) | additive |
| Explore X0-6 | `0074_x0_sector_map.py` (numbered 7 Dec in batch/x0) | `9332be89` (batch/x0) | **0074**, down_revision `0073` | new `sector_map` | additive |
| Explore X0-7 | `0075_x0_scheme_facts.py` (numbered 7 Dec in batch/x0) | `92d44f00` (batch/x0) | **0075**, down_revision `0074` | new `scheme_facts` | additive |
| Explore X1-1 | `0076_x1_scheme_search_columns.py` (numbered 7 Dec in batch/x1) | `42ce34bd` (batch/x1) | **0076**, down_revision `0075` | nullable `schemes.option_kind`, `family_key`, `search_key`; Postgres trigram index | additive |
| Explore X1-6 | `0077_x1_fit_consent.py` (numbered 7 Dec in batch/x1) | `03732d53` (batch/x1) | **0077**, down_revision `0076` | `ALTER TYPE consentpurpose` and `consentdocumenttype` ADD VALUE IF NOT EXISTS `explore_portfolio_fit` | additive, Postgres only (no-op on SQLite), no-op downgrade |
| Explore X2-1 | `0078_x2_explore_fund_metrics.py` (numbered 7 Dec in batch/x2) | `51be629e`, fix `10c9d5ca` (batch/x2) | **0078**, down_revision `0077` | new `explore_fund_metrics` (empty; written by J2 later) | additive |
| Explore X2-3 | `0079_x2_fund_score_v2.py` (numbered 7 Dec in batch/x2) | `51be629e` (batch/x2) | **0079**, down_revision `0078` | new `fund_score_v2` (empty, no writer yet) | additive |
| Explore X2-12 | `0080_x2_user_watchlist.py` (numbered 7 Dec in batch/x2) | batch/x2 (merge of batch/x2-watch) | **0080**, down_revision `0079` | new `user_watchlist` (composite key user and scheme, cascade on user) and five notification kinds seeded (sort 15 to 19); downgrade deletes those kinds' deliveries, notifications and preferences, then drops the table (loses watchlist rows) | additive on upgrade; Postgres-only test `test_explore_watchlist_pg.py` still to run on the VM |
| Explore X4-2 | `0081_x4_valuation_tables.py` (numbered 8 Dec in batch/x4-val) | batch/x4 (merge of batch/x4-val) | **0081**, down_revision `0080` | new `stock_valuation_monthly`, `fund_pe_monthly`, `index_pe_monthly` (composite keys, check constraints, month indexes); downgrade drops indexes then tables | additive; Postgres-only test `test_x4_valuation_tables_pg.py` to run on the VM |
| Explore X4-12 | `0082_x4_fund_news_items.py` (numbered 8 Dec in batch/x4-news) | batch/x4 (merge of batch/x4-news) | **0082**, down_revision `0081` | new `fund_news_items` (fund-matched articles kept 365 days; unique and check constraints, index); `news_items` and the Home feed untouched; downgrade drops the table | additive; staging: run refresh_news dry-run then live, check two real funds and unchanged Home news |
| Explore fix-be | `0083_fixbe_user_watchlist_scheme_index.py` (numbered 8 Dec in batch/fix-be) | batch/x4 (merge of batch/fix-be) | **0083**, down_revision `0082` | new index on `user_watchlist(scheme_id)`; no table or column change; downgrade drops the index | additive; staging: run `tests/functional_postgres/test_explore_watchlist_pg.py` and `test_metrics_job_pg.py`, check upgrade head on a copy |
| Scorer V2 SB-1 | `0084_sv2_score_hold_columns.py` (numbered 9 Dec in batch/sv2) | batch/sv2 | **0084**, down_revision `0083` | adds `held_reason` and `published_at` to `fund_score_v2` | additive |
Note: each lane edits `backend/tests/test_migrations.py`'s head literal to its own unnumbered revision; Claude rewrites it once at each numbering. Debt numbering done 4 Dec (candidate `729b2189`): `HEAD_REVISION = "0071"`; the single-chain test now covers 0055 to 0071.

## Postgres-only tests (owner, 1 Dec: run on staging, not locally)
No local Postgres. Every test marked for Postgres (`TEST_DATABASE_URL`) is listed here when a lane commits it, and run on staging before the release QA round; the Admin Opus gate (P1-ad-1) waits for item 1.
1. P1-ad-1 `backend/tests/models/test_admin_models.py::test_postgres_update_and_delete_blocked_by_trigger` (762affbc)
2. P1-ad-1 `backend/tests/functional_postgres/test_audit_chain_pg.py` (2 tests: concurrent writers, UPDATE/DELETE rejection) (d2eabe33)
3. P1-0b `backend/tests/functional_postgres/test_mfc_quota_concurrency.py` (3 race cases) (0312729d)
4. Debt P1 `backend/tests/functional_postgres/test_debt_p1_columns_pg.py` (e7bb37f7, batch/debt-p1-be-a; now refers to `0070_debt_p1_columns`)
5. Debt P3 `backend/tests/functional_postgres/test_debt_p3_migration.py` (43cde23e, batch/debt-p3-be; now refers to `0071_debt_p3_peer_stats_class_log.py`)

## Gold and Real Estate program (batch/gre), numbered 10 Dec 2026
Base head 0084 (sv2-rc). 0085 gre_spine (H-F1), 0086 gre_metals (H-G1), 0087 gre_plumbing and 0088 gre_consent_purpose (H-F2), 0089 gre_price_index (H-R2). **Collision to resolve at staging:** `sv2-retire-rc` also uses 0085 and is deliberately not in this base; when it is merged during the staging run, renumber it after the last GRE migration.

0091 gre_consent_document_type (H-X2: adds `asset_tracking` to the consentdocumenttype enum; the Postgres-only ALTER TYPE runs on the VM). Numbered 10 Dec evening.
0092 gre_rr (H-R6: rr_rates table and the `property_details.rr_zone_ref` foreign key, ON DELETE SET NULL). Numbered 10 Dec evening.
0093 gre_sgb (H-G3: sgb_series master and the `gold_details.sgb_series_id` foreign key, ON DELETE RESTRICT). Numbered 10 Dec evening.
0094 gre_borrower_share (H-R7: nullable borrower_share on loans, 0 to 1 check). Numbered 10 Dec night.
0095 gre_gold_splits (H-G6b: scheme_corporate_actions). Numbered 10 Dec night.
0096 gre_reminder_state (H-G7: asset_reminder_state). Numbered 10 Dec night.

## V1 retirement, renumbered 14 Dec 2026
0097 sv2_retire_v1_drop_fund_scores (SB-16, from `sv2-retire-rc`, where it was 0085 and collided with 0085_gre_spine). Cherry-picked onto `gre-rc3` as `sv2-retire-rc2`; `down_revision = "0096"`; `HEAD_REVISION = "0097"`. Deletes cached composite-score `ranking` rows in `analytics_sections` and drops `fund_scores`; the downgrade recreates an empty `fund_scores` only. Deployed last, after GRE; database rollback is the pre-deploy dump.
