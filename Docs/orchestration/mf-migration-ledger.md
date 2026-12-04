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
| Debt P1 | `debt_p1_columns.py` (revision `debt_p1`) | `e7bb37f7` (batch/debt-p1-be-a, Task 2) | at merge, down_revision `0069` | nullable debt columns on `scheme_holdings` (rating, yield, maturity, instrument kind and one more); widened valuation metric and method CHECKs; downgrade refuses to drop stored debt metrics | passed (Claude, 4 Dec: migration tests; `test_p1_c3_migration_is_additive_on_sqlite` also fails on the base, environment) |
| Debt P3 | `debt_p3_peer_stats_class_log.py` | `43cde23e` (batch/debt-p3-be, Task 5) | at merge, down_revision `0069` | new `debt_peer_stats`, `fund_class_log` | passed (Claude, 4 Dec) |
Note: each lane edits `backend/tests/test_migrations.py`'s head literal to its own unnumbered revision; Claude rewrites it once at each numbering.

## Postgres-only tests (owner, 1 Dec: run on staging, not locally)
No local Postgres. Every test marked for Postgres (`TEST_DATABASE_URL`) is listed here when a lane commits it, and run on staging before the release QA round; the Admin Opus gate (P1-ad-1) waits for item 1.
1. P1-ad-1 `backend/tests/models/test_admin_models.py::test_postgres_update_and_delete_blocked_by_trigger` (762affbc)
2. P1-ad-1 `backend/tests/functional_postgres/test_audit_chain_pg.py` (2 tests: concurrent writers, UPDATE/DELETE rejection) (d2eabe33)
3. P1-0b `backend/tests/functional_postgres/test_mfc_quota_concurrency.py` (3 race cases) (0312729d)
4. Debt P1 `backend/tests/functional_postgres/test_debt_p1_columns_pg.py` (e7bb37f7, batch/debt-p1-be-a)
5. Debt P3 `backend/tests/functional_postgres/test_debt_p3_migration.py` (43cde23e, batch/debt-p3-be)
