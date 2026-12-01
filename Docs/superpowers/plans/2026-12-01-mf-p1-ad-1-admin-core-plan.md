# P1-ad-1: Admin Panel, Part 1 (the core) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. This program runs the **orchestrator and workers** strategy of M1 to M4: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from very detailed packets.** Read the master plan, the cross-plan contracts and the packet standard first.

**Goal:** Build the core of the Admin panel (item AD): a separate admin address and shell with its own users, two-step sign-in (email code, then authenticator app, with ten recovery codes), short sessions, roles checked on the server, an append-only hash-chained audit log, writers for settings and flags, job recording for every cron line, a 15-minute missed-run watcher, and the first screens: sign-in, **Today**, **Jobs and schedules**, **Audit log** and **Admins**. Modules 3 to 13 and 15 (and 17, 18 of the mockup) are plan P1-ad-2.

**Architecture:** Admin is a second, closed door into the same back end. Routes live under `/admin/api/`; every route is behind `require_admin(permission)`, which reads only the admin cookie and the admin tables (`admin_users`, `admin_sessions`); customer bearer tokens are never accepted and no customer account can become an admin. The admin shell is a separate Vite entry in the same front-end project (`frontend/src/admin/`, its own `admin.html` and build), served on the admin address only; that address's web server also proxies `/admin/api/*` to the back end, so the shell and its API are one origin (cookie `__Host-admin_session`, SameSite Strict, no CORS). The panel never runs shell commands: "Run now" asks the existing worker, which looks the job up in a code catalogue. Every write calls `audit()`; every cron line is recorded by `run-job.sh` through `scripts/record_job.py`.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic (written unnumbered), pyotp (approved, Q62), `cryptography` AES-GCM (already installed), Amazon SES through the existing email provider; React 19, TypeScript, Vite (second entry), react-router, Vitest (`fireEvent`). One new library needs the owner's yes: a QR renderer (decision D3).

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` as committed in `cbcf5189`, item **AD**, lines 1117 to 1190 (your ask, depth check, "best in class", modules 1 to 16, roles and permissions, sign-in Q62, how jobs get recorded, database, backend and front end, the AMC plan note, size). Mockup set `AD` states **1** (sign-in), **2** (Today), **3** (Jobs and schedules), **14** (Audit log with the session-timeout banner) in `Docs/orchestration/mf-mockups/AD/`; the sidebar, top bar and page frame common to states 2 to 18 are the admin shell frame.

## Global Constraints

This plan inherits the master plan's Global Constraints. Values specific to this plan (copied from the spec, the roles table and the mockup):

- **Sign-in (Q62, 1 Dec):** two steps, the email code then a TOTP code from any authenticator app; library `pyotp`; a QR on first sign-in; ten one-time recovery codes. "Five wrong tries lock the account for 15 minutes." "Sessions end after 30 minutes without activity and after 8 hours in all." If pyotp or the QR blocks the build step, the email code ships alone and the app is added before the panel reaches production.
- **Separate address** `admin.…unifolio.in`, separate `admin_users` (no customer account can ever become an admin by a bug), short sessions with an idle timeout, optional IP allow-list, every sign-in logged.
- **Roles (spec table):** Owner, Ops, Support, Reviewer (CA). Cells exactly as the table in Task AD1-4.
- **Audit:** append-only; each line chained to the one before by a hash; "nobody can edit or delete a line, Owners included". Columns: actor, action, target, before, after, reason, at, prev_hash, hash.
- **Jobs:** `run-job.sh` writes a `job_executions` row at start and at end (status, duration, counts, warnings, log excerpt) whatever the job is; no job needs changing to be recorded; a watcher compares schedules with executions every **15 minutes**; `job_runs` (last success only) becomes a view over `job_executions` (see conflict C2); "Run now" queues the job on the existing worker with its concurrency limit and the web process never runs shell commands; the drift check against the VM crontab is read-only.
- **Stays out of the panel on purpose:** deploy, rollback, restore, clean-db, VM bootstrap, freeing disk, migrations, network, cloud.
- Required settings added by this plan (Claude adds them, Task AD1-1): `ADMIN_ORIGIN`, `ADMIN_TOTP_KEY`, `ADMIN_HASH_PEPPER`, `ADMIN_WORKER_TOKEN` (all four required outside development) and `ADMIN_IP_ALLOWLIST` (optional, comma-separated CIDR list, empty means off). The first Owner is created by a script on the VM; that email never enters a repository file.

## Review Focus

1. **A customer becoming an admin, or an admin session leaking to the customer API:** a customer bearer token on an admin route, the admin cookie on a customer route, an admin created for an email that is also a customer, a request to `/admin/api/*` on the customer host. [Task AD1-4: `test_customer_token_rejected_on_admin_routes`, `test_admin_cookie_rejected_on_customer_routes`, `test_admin_routes_404_on_wrong_host`; Task AD1-6: `test_invite_for_customer_email_creates_no_link`]
2. **Sign-in that lets someone half-in act, or that tells a stranger who is an admin:** pending (email-only) sessions accepted by `require_admin`, an unknown email answering differently from a known one, the same TOTP step used twice, a recovery code used twice, five wrong codes not locking, a session id kept across the step change. [Task AD1-5: `test_pending_session_rejected_everywhere`, `test_unknown_and_known_email_answer_identically`, `test_totp_step_cannot_be_replayed`, `test_recovery_code_single_use`, `test_five_wrong_codes_lock_15_minutes`, `test_cookie_rotates_at_each_stage`]
3. **An audit log that can be edited, forked or silently truncated:** an UPDATE or DELETE on a line, two writers at once forking the chain, a changed middle line not detected, secrets written into before or after. [Task AD1-3: `test_update_and_delete_blocked_by_trigger`, `test_concurrent_audit_writes_keep_one_chain`, `test_verify_names_first_bad_line`, `test_audit_scrubs_secret_keys`]
4. **A session that never ends:** the banner's own "what is left" poll keeping the session alive, idle and 8-hour limits, a deactivated admin whose session still works, the Owner's own role change. [Task AD1-4: `test_me_does_not_extend_idle`, `test_idle_and_absolute_limits`, `test_deactivated_admin_session_dies_at_once`; Task AD1-6: `test_last_owner_cannot_be_demoted_or_deactivated`]
5. **A job nobody notices:** a cron run that never started, a recorder that is down making the job itself fail or skip its failure email, a log excerpt carrying a PAN or token, "Run now" running an arbitrary command or twice at once. [Task AD1-8: `test_recorder_failure_never_changes_job_result`, `test_redact_masks_pan_and_tokens`; Task AD1-9: `test_missed_run_alert_once_per_slot`; Task AD1-10: `test_run_now_only_runs_catalogue_commands`, `test_run_now_refused_while_running`]

## Waits for

- **P1-0a merged** (it owns `app_settings`, `feature_flags`, `services/settings.py` readers, `notify`, the N2 `_ALERT` layer in `run-job.sh`, `source_checks`). AD1-7 and AD1-8 start from a branch that contains it; AD1-2 to AD1-6 and AD1-9 to AD1-11 need only the program branch.
- Claude's AD1-1 (config fields) before AD1-2.
- Antigravity screens wait for their `-rt` red tests (AD1-14, AD1-16, AD1-18, AD1-20, AD1-22). No screen waits for P1-ad-2.
- Master Task M0 (mockup reference built) before the first packet; Task M4 Opus security gate before this plan counts as done.

## Branches and folders

Integration branch `batch/p1-ad-1` cut from `mf-candidate`; Codex back-end lane `batch/p1-ad-1-be`; red-test lane `batch/p1-ad-1-rt`; Antigravity clone `ag/ad-core` (folder `C:\Users\Dell\ag-p1-ad-1`). Worktrees `C:\Users\Dell\lanes\unifolio-p1-ad-1`, `...-p1-ad-1-be`, `...-p1-ad-1-rt`. Lane name for `wave-fe-check.sh`: `ad1` (integration) and `ag-ad-core` (clone); Claude adds both `case` lines (Task M1). Lane board: Codex-4 wave 1 (back end), AG-3 (screens). Every worker prompt carries above its code block: worker, project folder to open, branch, new or reuse.

## File Structure

| File | Create / Modify | Responsibility |
|---|---|---|
| `backend/app/models/admin.py` | Create | `AdminUser`, `AdminSession`, `AdminAuditLog`, `JobRegistry`, `JobExecution`. |
| `backend/app/models/__init__.py` | Modify | Import the five models so `create_all` and Alembic see them. |
| `backend/alembic/versions/p1ad1_admin_core.py` | Create | The five tables, indexes, the Postgres and SQLite append-only triggers on `admin_audit_log`. Unnumbered; Claude numbers it at merge. |
| `backend/app/db/admin_audit_trigger_sql.py` | Create | Trigger DDL strings (pattern of `consent_trigger_sql.py`), also used by `after_create` hooks. |
| `backend/app/services/admin/crypto.py` | Create | TOTP secret sealing, code hashing, `redact`, `mask_email`, `mask_ip`. |
| `backend/app/services/admin/audit.py` | Create | `audit`, `audit_system`, `verify_chain`. |
| `backend/app/services/admin/roles.py` | Create | Roles, the permission matrix, `has_permission`. |
| `backend/app/services/admin/session.py` | Create | Pending and active sessions, idle and absolute limits, revoke. |
| `backend/app/services/admin/signin.py` | Create | Email code, TOTP enrol and verify, recovery codes, lock. |
| `backend/app/services/admin/admins.py` | Create | Invite, role change, deactivate, reset second factor, owner emails. |
| `backend/app/services/admin/settings_admin.py` | Create | Writers for `app_settings` and `feature_flags` (maker-checker, two Owners, rollback, kill switch). |
| `backend/app/services/admin/job_catalog.py` | Create | The code catalogue of jobs (name, group, schedule, argv, dry-run argv, params, flags) and `sync_registry`. |
| `backend/app/services/admin/cron.py` | Create | Own cron-expression parser: `fires_between`, `next_fire`, `describe`; crontab text parser and `drift`. |
| `backend/app/services/admin/job_recording.py` | Create | `start_execution`, `end_execution`, `last_success_at` (the `job_runs` seam). |
| `backend/app/services/admin/watcher.py` | Create | Missed-run detection and its alert email. |
| `backend/app/services/admin/today.py` | Create | Provider registry and the `today()` aggregate. |
| `backend/app/api/admin/{__init__,deps,origin,startup,auth,me,admins,audit,jobs,today,settings_flags}.py` | Create | Routes under `/admin/api/`, the dependency, the host and origin guard, the startup check. |
| `backend/scripts/record_job.py`, `backend/scripts/admin_bootstrap.py`, `backend/scripts/jobs/watch_missed_runs.py` | Create | Recorder CLI (`start`, `end`), first-Owner script, the watcher job. |
| `backend/scripts/job_summary.py` | Create | `emit_summary(**counts)`: prints one `JOB_SUMMARY {json}` line that the recorder reads. |
| `backend/app/worker_server.py` | Modify | New `POST /jobs/run`, token-checked, catalogue-only. |
| `backend/app/models/news.py` | Modify (seam only) | `JobRun` stays as is; readers call `last_success_at`. See C2. |
| `backend/app/api/home_news.py` | Modify (one line, ~196) | Read the feed time through `last_success_at(db, "refresh_news")`. |
| `deploy/leapswitch/scripts/run-job.sh`, `lib-record.sh`, `record-wrap.sh`, `snapshot-crontab.sh` | Modify / Create | Recording around every job; generic wrapper (used for `backup`); crontab snapshot for drift. |
| `deploy/leapswitch/crontab.leapswitch`, `docker-compose.yml`, `Caddyfile` | Modify (Claude) | New cron lines (watcher, snapshot, audit verify), snapshot mount, admin address block. |
| `deploy/leapswitch/tests/test-run-job.sh` | Create | Offline shell test for recording (fake docker). |
| `backend/app/main.py`, `backend/app/config.py` | Modify (Claude only) | Router lines, origin guard, startup check, the five settings. |
| `frontend/admin.html`, `frontend/vite.admin.config.ts`, `frontend/package.json` | Create / Modify (Claude) | Second entry, `dev:admin` and `build:admin` scripts, dev proxy for `/admin/api`. |
| `frontend/src/admin/main.tsx`, `AdminApp.tsx` | Create (Claude) | Entry and routes (`/admin/sign-in`, `/admin`, `/admin/jobs`, `/admin/audit`, `/admin/admins`). |
| `frontend/src/admin/lib/{adminApi,adminTypes,permissions,istTime,useDraft,adminNav}.ts`, `guards.test.ts` | Create | Foundation (Codex-RT). |
| `frontend/src/admin/shell/{AdminShell,AdminSidebar,AdminTopBar,SessionBanner}.tsx`, `adminShell.css` | Create | The frame common to states 2 to 18 (Antigravity). |
| `frontend/src/admin/features/{sign-in,today,jobs,audit,admins}/*` | Create | Per screen: page, copy file, api file, fixtures, test. |

## Owner amendments, 1 Dec (win over every task below)

- **Admin address (C1, decided A):** `ADMIN_ORIGIN=https://admin.unifolio.in`, one Caddy block serving the admin build and proxying only `/admin/api/*`. The deploy guide adds the DNS record.
- **Sign-in is the email code only for now (C4, owner chose "email code only, authenticator later"; this defers Q62's second factor).** Changes:
  - AD1-1: four config fields; `admin_totp_key` is not added now.
  - AD1-2: `AdminUser` has no `totp_*`, `last_totp_step` or `recovery_code_hashes` columns now (added later by an additive migration); `AdminSession.stage` is `Literal["email","active"]`.
  - AD1-5: routes `POST /email/request`, `POST /email/verify` (a right code returns `204` and the active-session cookie directly), `POST /sign-out`. No `/totp/*` or recovery-code routes; no `pyotp`, no QR library. Lock rule, audit lines (`signin.ok`, `signin.failed`, `signin.locked`), the per-address limit and `admin_bootstrap.py` stay. Tests for TOTP, enrolment and recovery codes are not written.
  - AD1-14/15: stages `email` and `code` only; components `SignInPage`, `EmailStep`, `CodeStep` (the six `CodeBoxes`); no `TotpStep`, `EnrollStep`, `RecoveryCodesStep`. The card, boxes and button follow AD state 1; its authenticator wording is replaced by email-code wording, flagged new for the owner. States: `stateEmailStep`, `stateCodeStep`, `stateWrongCode`, `stateLocked`.
  - Because email is the only factor: the 30-minute idle limit, 8-hour cap, lock after 5 wrong codes and audit of every sign-in stay; the optional IP allow-list (`ADMIN_IP_ALLOWLIST`) is recommended on for production. The Opus security gate reviews this reduced sign-in.

## Task list

Sizes are working days of effort; lanes run in parallel, so the elapsed time is shorter. The spec sizes the shell, sign-in, roles and audit at 6 to 7 d and jobs, recording, missed-run alerts and run now at 5 to 6 d (11 to 13 d); the Today page and the Admins screen are not itemised there and sit inside those numbers.

| Id | What | Builder | Size | Gate |
|---|---|---|---|---|
| AD1-0 | Lane setup, wave-fe-check cases, baseline | Claude | 0.25 | |
| AD1-1 | Five config fields, startup check call, settings test | Claude | 0.25 | |
| AD1-2 | Models, migration, triggers, crypto helpers, startup check | Codex-BE | 1 | G1 |
| AD1-3 | Audit chain | Codex-BE | 1 | G1, Opus |
| AD1-4 | Roles, sessions, `require_admin`, host and origin guard | Codex-BE | 1.5 | G1, Opus |
| AD1-5 | Sign-in: email code, TOTP, recovery codes, lock, bootstrap | Codex-BE | 2 | G1, Opus |
| AD1-6 | Admins module API | Codex-BE | 1 | G1 |
| AD1-7 | Settings and flags writers | Codex-BE | 1 | G1 |
| AD1-8 | Catalogue, cron parser, recorder, scripts, redaction | Codex-BE | 2 | G1 |
| AD1-9 | Missed-run watcher, alert, drift check, snapshot | Codex-BE | 1 | G1 |
| AD1-10 | Run now (worker endpoint and admin route) | Codex-BE | 1 | G1 |
| AD1-11 | Today, jobs, audit read APIs | Codex-BE | 1 | G1 |
| AD1-12 | Run all API, async and Postgres tests; shell edits; reviews | Claude | 1.5 | M4 Opus gate |
| AD1-13 | Front-end foundation, red tests | Codex-RT | 1 | |
| AD1-14 / 15 | Sign-in screen: red tests and fixtures / UI | Codex-RT / Antigravity | 0.5 / 1 | M3 |
| AD1-16 / 17 | Shell frame and Today | Codex-RT / Antigravity | 0.5 / 1.5 | M3 |
| AD1-18 / 19 | Jobs and schedules | Codex-RT / Antigravity | 0.5 / 1.5 | M3 |
| AD1-20 / 21 | Audit log and session banner | Codex-RT / Antigravity | 0.5 / 1 | M3 |
| AD1-22 / 23 | Admins screen (no mockup, see C6) | Codex-RT / Antigravity | 0.5 / 1 | M3 |
| AD1-24 | Entry, routes, merges, fidelity gate, screenshots | Claude | 1 | M3 |

---

## Task AD1-0: Lane setup (Claude)

- [ ] **Step 1:** cut `batch/p1-ad-1` from `mf-candidate`; create the `-be` and `-rt` branches and worktrees; add `case` lines `ad1)` and `ag-ad-core)` to `Docs/orchestration/wave-fe-check.sh` (before the generic `ag-*)` line); run `wave-fe-check.sh ad1 types` once to prove it.
- [ ] **Step 2:** record the baseline (affected test files: none yet) and the Alembic head in the execution log. Open `deploy/leapswitch/scripts/run-job.sh` as merged by P1-0a before AD1-8 starts.

## Task AD1-1: Config fields (Claude)

**Files:** Modify `backend/app/config.py` (Settings, after `auth_guard_*`), `backend/app/main.py` (lifespan: one call), Test `backend/tests/test_config.py`.

**Interfaces — Produces:** `settings.admin_origin: str = ""`, `settings.admin_totp_key: str = ""` (base64, 32 bytes), `settings.admin_hash_pepper: str = ""`, `settings.admin_worker_token: str = ""`, `settings.admin_ip_allowlist: str = ""`.

- [ ] **Step 1:** test `test_admin_settings_default_empty`: all five default to `""`.
- [ ] **Step 2:** add the fields; run `cd backend && python -m pytest tests/test_config.py -q`; expect PASS.
- [ ] **Step 3:** after AD1-2 lands, add `assert_admin_config(settings)` to the lifespan (next to `_assert_export_pass_secret_configured`) and the three router lines at AD1-12. Commit `backend/app/config.py backend/tests/test_config.py`.

---

## Task AD1-2: Models, migration, triggers, crypto helpers, startup check (Codex-BE)

**Files:** Create `backend/app/models/admin.py`, `backend/app/db/admin_audit_trigger_sql.py`, `backend/alembic/versions/p1ad1_admin_core.py`, `backend/app/services/admin/__init__.py`, `backend/app/services/admin/crypto.py`, `backend/app/api/admin/__init__.py`, `backend/app/api/admin/startup.py`; Modify `backend/app/models/__init__.py`. Tests: `backend/tests/models/test_admin_models.py`, `backend/tests/services/admin/test_crypto.py`, `backend/tests/api/admin/test_startup.py`, `backend/tests/test_migrations.py` (existing; add the unnumbered file to its sweep if it lists files).

**Interfaces — Produces (columns; all new tables, additive):**
- `AdminUser`: `id: uuid`, `email: str` (unique, lower-cased), `name: str`, `role: Literal["owner","ops","support","reviewer"]`, `status: Literal["invited","active","deactivated"]`, `totp_secret_enc: str | None`, `totp_pending_enc: str | None`, `totp_enrolled_at`, `last_totp_step: int | None`, `recovery_code_hashes: JSON` (list of `{h, used_at}`), `failed_attempts: int`, `locked_until`, `last_sign_in_at`, `invited_by: uuid | None`, `created_at`, `deactivated_at`. No foreign key to `users`.
- `AdminSession`: `id: uuid`, `admin_id: uuid`, `token_hash: str` (sha256 of an opaque 32-byte token), `stage: Literal["email","totp","enroll","active"]`, `code_hash`, `code_expires_at`, `code_attempts`, `last_code_sent_at`, `created_at`, `last_seen_at`, `expires_at` (absolute), `ended_at`, `end_reason`, `ip_hash`, `user_agent`.
- `AdminAuditLog`: `id: bigint` (autoincrement), `actor_id: uuid | None`, `actor_label: str` (name and role at the time, or `system`), `action: str` (`<module>.<verb>`), `target: str`, `before: JSON`, `after: JSON`, `reason: str`, `at: datetime(tz)`, `prev_hash: str`, `hash: str`; indexes on `at`, `action`.
- `JobRegistry`: `name` (PK), `group: str`, `display_name: str`, `schedule: str` (5-field cron, IST), `owner: str`, `expected_minutes: int`, `late_after_minutes: int`, `recorded: bool`, `enabled: bool`. (The spec lists name, schedule, owner, expected_minutes, late_after; `group`, `display_name`, `recorded`, `enabled` are additions, see C11.)
- `JobExecution`: `id: bigint`, `job: str`, `started_at`, `ended_at | None`, `status: Literal["running","ok","attention","failed","missed"]`, `exit_code | None`, `counts: JSON`, `warnings: JSON` (list of str), `log_excerpt: str` (last 8,000 characters, redacted), `triggered_by: str` (`cron`, `admin:<id>`, `watcher`), `expected_at | None`, `params: JSON`, `dry_run: bool`; indexes on `(job, started_at)` and `(status, started_at)`; unique `(job, expected_at)` where `status='missed'`.
- `crypto.seal_totp(secret: str, *, admin_id: uuid.UUID) -> str` and `crypto.open_totp(blob: str, *, admin_id: uuid.UUID) -> str` (AES-GCM, key `ADMIN_TOTP_KEY`, the admin id as associated data, so a blob moved to another row will not open); `crypto.hash_code(code: str) -> str` (HMAC-SHA256 hex with `ADMIN_HASH_PEPPER`; used for email codes and recovery codes); `crypto.redact(text: str) -> str`; `crypto.mask_email(email: str) -> str`; `crypto.mask_ip(ip: str) -> str`.
- `startup.assert_admin_config(settings) -> None`: raises `RuntimeError("Refusing to start: ...")` outside development unless `ADMIN_ORIGIN` is an HTTPS origin, `ADMIN_TOTP_KEY` decodes to 32 bytes, `ADMIN_HASH_PEPPER` and `ADMIN_WORKER_TOKEN` have at least 32 characters with at least 8 distinct, and the four values differ from each other and from every other string setting (same strength rule as `_assert_export_pass_secret_configured`). `ADMIN_IP_ALLOWLIST` must parse as CIDRs when set.

- [ ] **Step 1: Write failing tests.**
```python
def test_admin_users_have_no_link_to_users():  # no FK from admin_users or admin_sessions to users
    assert not any(fk.column.table.name == "users" for t in (AdminUser.__table__, AdminSession.__table__) for fk in t.foreign_keys)
def test_seal_totp_round_trip_and_bound_to_row(): ...  # open with a different admin_id raises
def test_hash_code_is_keyed():  # same code, different pepper, different hash; hash is 64 hex chars
def test_redact_masks_pan_and_tokens():
    assert redact("PAN ABCDE1234F ok") == "PAN [pan] ok"
    assert "[token]" in redact("Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123456789ABCD")
    assert redact("mail rahul.sharma@example.com") == "mail r•••@example.com"
def test_mask_email_and_ip(): assert mask_email("asha@example.com") == "a•••@example.com"; assert mask_ip("49.36.12.7") == "49.36.•.•"
def test_startup_rejects_weak_or_equal_secrets(monkeypatch): ...  # each failure mode raises; development returns None
def test_migration_adds_only_new_tables(): ...  # upgrade then the pre-existing tables unchanged (old-link rule)
```
- [ ] **Step 2:** Codex writes the tests, runs once, reports BLOCKED if the sandbox cannot run them; Claude runs `cd backend && python -m pytest tests/models/test_admin_models.py tests/services/admin/test_crypto.py tests/api/admin/test_startup.py -q`; expect FAIL with `ModuleNotFoundError: No module named 'app.models.admin'`.
- [ ] **Step 3: Implement** the models, the migration (named `p1ad1_admin_core`, unnumbered; `down_revision` left for Claude), the trigger DDL (`admin_audit_log` BEFORE UPDATE OR DELETE raises `admin_audit_log_append_only`; Postgres function re-runnable, SQLite triggers, `after_create` hooks), and the helpers. `redact` patterns: PAN `[A-Z]{5}[0-9]{4}[A-Z]`, `Bearer` or `token=` values and any 32-plus-character base64 or hex run to `[token]`, email local parts to first letter plus `•••`.
- [ ] **Step 4:** Claude runs the command again; expect PASS. Claude numbers the migration at merge.
- [ ] **Step 5: Commit** the listed files by path only.

## Task AD1-3: Audit chain (Codex-BE)

**Files:** Create `backend/app/services/admin/audit.py`; Test `backend/tests/services/admin/test_audit_chain.py`, `backend/tests/functional_postgres/test_audit_chain_pg.py`.

**Interfaces — Consumes:** `AdminAuditLog`, `AdminUser`, `crypto.mask_ip`. **Produces (the contract signature is unchanged):**
- `audit(db: Session, actor: AdminUser, action: str, target: str, *, before: Any = None, after: Any = None, reason: str) -> None`. Raises `ValueError` when `reason.strip()` is empty or `action` lacks a dot. Adds the row to the caller's session and flushes; the caller commits, so a rolled-back change leaves no audit line and an audit failure rolls back the change.
- `audit_system(db: Session, action: str, target: str, *, after: Any = None, reason: str) -> None` (new, cross-plan: for lines with no human, such as "Locked after 5 wrong codes"; `actor_label="system"`, `actor_id=None`; the `reason` carries the masked IP).
- `verify_chain(db: Session, *, since_id: int | None = None) -> ChainReport`; `ChainReport(ok: bool, checked: int, first_bad_id: int | None, head_id: int | None, head_hash: str | None)`.
- Hash rule: `hash = sha256(prev_hash + canonical_json({actor_id, actor_label, action, target, before, after, reason, at}))`, canonical JSON with sorted keys, no spaces, `at` as UTC ISO to microseconds; genesis `prev_hash = "0" * 64`. The writer takes `pg_advisory_xact_lock(7001)` on Postgres and `BEGIN IMMEDIATE` semantics on SQLite, reads the newest row's hash, writes the next.
- `scrub(value: Any) -> Any`: replaces the value of any key matching `secret|token|password|totp|recovery|otp|pan` (case-insensitive) with `"[removed]"`, recursively; applied to `before` and `after` before hashing.

- [ ] **Step 1: Write failing tests.**
```python
def test_first_line_has_genesis_prev_hash(): ...   # prev_hash == "0"*64
def test_each_line_chains_to_the_one_before(): ... # row[n].prev_hash == row[n-1].hash
def test_reason_is_required(): with pytest.raises(ValueError): audit(db, owner, "rules.schedule", "xray.change_pct", reason="  ")
def test_update_and_delete_blocked_by_trigger(): ... # raises on UPDATE and on DELETE, SQLite and Postgres
def test_verify_ok_on_untouched_chain(): assert verify_chain(db).ok
def test_verify_names_first_bad_line(): ...        # change a middle row with the trigger dropped in the test; report.first_bad_id == that id
def test_verify_detects_removed_tail_via_head(): ... # head_id/head_hash differ from a stored earlier report
def test_audit_scrubs_secret_keys(): ...           # after={"totp_secret": "x", "note": "y"} stores "[removed]" for the first only
def test_audit_system_has_no_actor(): ...          # actor_id None, actor_label "system"
def test_concurrent_audit_writes_keep_one_chain(): ... # Postgres: 8 threads x 5 writes; verify ok, ids contiguous, no two rows share prev_hash
```
- [ ] **Step 2:** run `cd backend && python -m pytest tests/services/admin/test_audit_chain.py -q` (Claude runs; Postgres test with `-m postgres`); expect FAIL `ImportError: cannot import name 'audit'`.
- [ ] **Step 3: Implement** to the signatures above (the lock and the hash rule are pinned; no further body is needed).
- [ ] **Step 4:** run; expect PASS. **Step 5: Commit** `backend/app/services/admin/audit.py` and the two test files.

## Task AD1-4: Roles, sessions, `require_admin`, host and origin guard (Codex-BE)

**Files:** Create `backend/app/services/admin/roles.py`, `session.py`, `backend/app/api/admin/deps.py`, `origin.py`; Test `backend/tests/services/admin/test_roles.py`, `test_session.py`, `backend/tests/api/admin/test_deps.py`.

**Interfaces — Produces:**
- `roles.PERMISSIONS: dict[str, frozenset[str]]` (role to permission keys) and `roles.has_permission(role: str, permission: str) -> bool`. The matrix, from the spec's table (Yes = granted):

| Permission key | Owner | Ops | Support | Reviewer |
|---|---|---|---|---|
| `today.view`, `system.view`, `jobs.view` | yes | yes | yes | no |
| `jobs.run`, `results.rebuild`, `pipelines.run`, `dataquality.run` | yes | yes | no | no |
| `settings.draft` | yes | yes | no | no |
| `settings.approve` | yes | no | no | no |
| `taxrules.draft` | yes | yes | no | no |
| `taxrules.activate` | yes | no | no | no |
| `taxrules.approve` | no | no | no | yes |
| `refdata.edit` | yes | yes | no | no |
| `refdata.taxclass` | yes | yes | no | yes |
| `flags.edit_staging` | yes | yes | no | no |
| `flags.edit_production` (second Owner needed) | yes | no | no | no |
| `users.support` | yes | yes | yes | no |
| `breakglass.grant` | yes | no | no | no |
| `breakglass.request` (with the Owner's OK) | no | yes | yes | no |
| `privacy.manage` | yes | no | yes | no |
| `admins.manage`, `audit.view`, `audit.export` | yes | no | no | no |

  The constant `ANY_ADMIN = "any"` (new) lets a route require only a signed-in admin (for `/me` and sign-out).
- `session.ADMIN_COOKIE = "__Host-admin_session"`; `session.IDLE_MINUTES_KEY = "admin.session_idle_minutes"` (default 30) and `session.MAX_HOURS_KEY = "admin.session_max_hours"` (default 8), read through `get_setting`; `start_pending(db, admin: AdminUser | None, *, ip: str | None, user_agent: str | None, now: datetime) -> tuple[AdminSession | None, str]` (returns the row and the raw token; a `None` admin returns `(None, random_token)` so a stranger gets a cookie too); `resolve(db, token: str, *, now: datetime, touch: bool) -> AdminSession | None` (returns only a session that is not ended, not past the idle limit measured from `last_seen_at`, not past `expires_at`, whose admin is `active`; `touch=True` slides `last_seen_at`); `promote(db, session: AdminSession, stage: str, *, now: datetime) -> str` (ends the old token and returns a **new** token: no id survives a stage change); `revoke(db, session_id: uuid.UUID, reason: str) -> None`; `revoke_all_for(db, admin_id: uuid.UUID, reason: str) -> int`.
- `deps.require_admin(permission: str, *, touch: bool = True) -> Callable[..., AdminUser]` (contract signature plus one keyword). 401 when there is no cookie, no row, a pending stage, or an expired session; 403 `{"detail": "permission_denied"}` when the role lacks the permission; 403 when `ADMIN_IP_ALLOWLIST` is set and `get_client_ip(request)` is outside it. Sets `request.state.admin_session`.
- `origin.AdminOriginMiddleware`: for paths starting `/admin/api/`, when `settings.admin_origin` is set, answer 404 unless the `Host` equals the admin host, and answer 403 for POST, PUT, PATCH and DELETE whose `Origin` header is not exactly the admin origin; an empty `admin_origin` (development) lets any local origin through.

- [ ] **Step 1: Write failing tests.**
```python
def test_matrix_matches_spec_table():  # the table above as a literal dict, compared whole with PERMISSIONS
def test_reviewer_cannot_see_today(): assert not has_permission("reviewer", "today.view")
def test_customer_token_rejected_on_admin_routes(client, customer_token): assert client.get("/admin/api/me", headers={"Authorization": f"Bearer {customer_token}"}).status_code == 401
def test_admin_cookie_rejected_on_customer_routes(client, admin_cookie): assert client.get("/auth/me", cookies=admin_cookie).status_code == 401
def test_admin_routes_404_on_wrong_host(client, monkeypatch): ... # Host: ls-staging-api.example.test -> 404
def test_unsafe_method_needs_matching_origin(client): ... # POST with Origin https://evil.example.test -> 403
def test_pending_session_rejected_everywhere(): ... # stages email, totp, enroll all 401 on every guarded route
def test_me_does_not_extend_idle(): ... # touch=False leaves last_seen_at unchanged; another route moves it
def test_idle_and_absolute_limits(): ... # 30 min idle -> None; 8 h -> None even when busy; limits read from settings
def test_deactivated_admin_session_dies_at_once(): ...
def test_ip_allowlist_blocks_outside_address(): ... # empty list allows everyone
def test_promote_issues_new_token_and_kills_old(): ...
```
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_roles.py tests/services/admin/test_session.py tests/api/admin/test_deps.py -q`; expect FAIL (`ModuleNotFoundError`).
- [ ] **Step 3: Implement** to the signatures; tokens are `secrets.token_urlsafe(32)` stored as sha256 hex; cookie flags HttpOnly, Secure, SameSite=Strict, Path `/`.
- [ ] **Step 4:** run; expect PASS. **Step 5: Commit** the six source and three test files by path.

## Task AD1-5: Sign-in (Codex-BE)

**Files:** Create `backend/app/services/admin/signin.py`, `backend/app/api/admin/auth.py`, `backend/scripts/admin_bootstrap.py`; Test `backend/tests/services/admin/test_signin.py`, `backend/tests/api/admin/test_auth_routes.py`.

**Interfaces — Consumes:** `session.*`, `crypto.*`, `audit`, `audit_system`, `get_email_provider().send_email(to=, subject=, text=, html=)` from `services/auth/email_provider.py`, `get_client_ip`. **Produces:**
- Routes (all JSON, all under `/admin/api/auth/`):
  - `POST /email/request` body `{email}` -> always `202 {"sent": true}` with a pending-session cookie, whether or not the email is an admin; an email code (6 digits, valid 5 minutes, one resend per 60 s, hashed with `hash_code`) is sent only to an `invited` or `active`, unlocked admin from an allowed address. Unknown emails are counted per address (10 per 10 minutes, then 429) and not written to the audit log.
  - `POST /email/verify` body `{code}` -> `{"stage": "totp" | "enroll", "email_masked": "a•••@unifolio.in"}`; the new token replaces the cookie; five wrong codes lock the admin (below).
  - `POST /totp/enroll/start` -> `{"otpauth_uri", "secret_groups": ["ABCD", ...], "qr_svg": "<svg ...>"}`; the secret is kept sealed in `totp_pending_enc`; allowed only at stage `enroll`.
  - `POST /totp/enroll/confirm` body `{code}` -> `{"recovery_codes": [ten strings like "k7m2-9qxd"]}` shown once; moves the secret to `totp_secret_enc`, stage `active`.
  - `POST /totp/verify` body `{code}` or `{recovery_code}` -> `204` and an active-session cookie. `pyotp.TOTP(secret).verify(code, valid_window=1)` and the matched time step must be greater than `last_totp_step`.
  - `POST /sign-out` -> `204`, ends the session. `POST /recovery-codes/regenerate` body `{code}` (fresh TOTP, stage active) -> ten new codes; the old ones die.
- Lock rule: 5 wrong email or TOTP codes in a row set `locked_until = now + 15 minutes` and write `audit_system("signin.locked", target=email_masked, reason="IP " + mask_ip(ip))`; a locked admin gets the same `202` at the request step and no email.
- Audit lines for every sign-in: `signin.ok`, `signin.failed` (known admins only), `signin.recovery_used` (also emails the admin), `signin.locked`.
- `admin_bootstrap.py create-owner --email <addr> --name <text>` creates the first Owner as `invited` (no email in any repo file); refuses when an Owner already exists unless `--force-second` is passed.

- [ ] **Step 1: Write failing tests** (fixtures: an active Owner "Asha Admin" at `asha.admin@example.test`, `pyotp.TOTP` for the seeded secret, the stub email provider capturing sends):
```python
def test_full_sign_in_email_then_totp_gives_active_session(): ...
def test_first_sign_in_enrols_authenticator_and_shows_ten_recovery_codes(): ...  # len == 10, all distinct, none stored in clear
def test_unknown_and_known_email_answer_identically(): ...  # same status, same JSON, same header names, a Set-Cookie in both
def test_pending_session_rejected_everywhere(): ...         # shared with AD1-4: email, totp and enroll stages cannot call /me
def test_wrong_email_code_five_times_locks(): ...
def test_five_wrong_codes_lock_15_minutes(): ...            # 6th attempt with the right code still refused until now + 15 min; audit line "signin.locked" with "49.36.•.•"
def test_totp_step_cannot_be_replayed(): ...                # same code twice -> second 401
def test_recovery_code_single_use(): ...                    # second use 401; "signin.recovery_used" audited; email sent
def test_recovery_code_wrong_case_and_dash_forgiven(): ...  # "K7M2 9QXD" accepted
def test_cookie_rotates_at_each_stage(): ...                # four stages, four different tokens, old ones dead
def test_email_code_expires_after_5_minutes_and_resend_throttled_60s(): ...
def test_invited_admin_enrols_then_becomes_active(): ...
def test_deactivated_admin_gets_no_code(): ...
def test_customer_account_with_same_email_cannot_sign_in(): ...  # a customer OTP does not satisfy the admin step
def test_bootstrap_creates_one_owner_only(): ...
def test_totp_secret_never_in_a_log_or_response_after_enrolment(caplog): ...
```
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_signin.py tests/api/admin/test_auth_routes.py -q`; expect FAIL (`404` on the routes).
- [ ] **Step 3: Implement** to the routes above. QR: `qr_svg` is produced by the library named in decision D3; until the owner decides, return `qr_svg: null` and the screen shows the key only; the test `test_enrolment_works_without_qr` pins that fallback.
- [ ] **Step 4:** run; expect PASS. **Step 5: Commit** by path.

## Task AD1-6: Admins module API (Codex-BE)

**Files:** Create `backend/app/services/admin/admins.py`, `backend/app/api/admin/admins.py`, `backend/app/api/admin/me.py`; Test `backend/tests/services/admin/test_admins.py`, `backend/tests/api/admin/test_admins_routes.py`.

**Interfaces — Produces:**
- `invite_admin(db, actor: AdminUser, *, email: str, name: str, role: str, reason: str) -> AdminUser`; `change_role(db, actor, admin_id: uuid.UUID, role: str, *, reason: str) -> AdminUser`; `deactivate_admin(db, actor, admin_id, *, reason: str) -> AdminUser` (also `revoke_all_for`); `reset_second_factor(db, actor, admin_id, *, reason: str) -> AdminUser` (clears both TOTP columns and all recovery codes, ends sessions, status back to `invited`, emails the target); every function calls `audit`, and every change that adds an admin or changes a role emails every active Owner (spec: "the Owner is emailed whenever an admin is added or a role changes").
- Routes under `/admin/api/`: `GET /me` (`ANY_ADMIN`, `touch=False`) -> `{id, name, email, role, permissions: [..], environment, idle_seconds_left, session_seconds_left, features: {mfcentral: bool}}`; `POST /session/extend` (`ANY_ADMIN`) slides idle only, never past `expires_at`; `GET /admins` (`admins.manage`) with each admin's role, status, last sign-in, `sessions` (id, started, last seen, masked IP); `POST /admins`, `POST /admins/{id}/role`, `POST /admins/{id}/deactivate`, `POST /admins/{id}/reset-second-factor`, `DELETE /admins/sessions/{id}` (each with a required `reason`, `admins.manage`).
- Rules: an Owner cannot change their own role or deactivate themselves; the last active Owner can never be demoted or deactivated; an admin email is unique case-insensitively; inviting creates no link to any customer account.

- [ ] **Step 1: Write failing tests.**
```python
def test_last_owner_cannot_be_demoted_or_deactivated(): ...
def test_owner_cannot_change_own_role(): ...
def test_every_action_needs_a_reason_and_is_audited(): ...
def test_adding_an_admin_emails_every_active_owner(): ...   # two owners -> two sends, subject names the new role, no TOTP data in body
def test_invite_for_customer_email_creates_no_link(): ...   # a users row with the same email stays untouched; no user id stored
def test_reset_second_factor_forces_reenrolment_and_ends_sessions(): ...
def test_support_role_gets_403_on_admin_management(): ...
def test_me_lists_permissions_for_the_role(): ...
def test_session_extend_cannot_pass_absolute_limit(): ...
def test_me_hides_mfcentral_until_flag_on(): ...            # reads flag_enabled(db, "mfcentral")
```
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_admins.py tests/api/admin/test_admins_routes.py -q`; expect FAIL. **Step 3:** implement. **Step 4:** run; expect PASS. **Step 5:** commit by path.

## Task AD1-7: Settings and flags writers (Codex-BE)

**Files:** Create `backend/app/services/admin/settings_admin.py`, `backend/app/api/admin/settings_flags.py`; Test `backend/tests/services/admin/test_settings_admin.py`, `backend/tests/api/admin/test_settings_flags_routes.py`. **Waits for P1-0a.**

**Interfaces — Consumes (P1-0a, unchanged):** tables `app_settings`, `feature_flags`; `get_setting(db, key, default, *, on=None)`; `flag_enabled(db, key, *, account_id=None)`. **Produces:**
- `SETTING_SPECS: dict[str, SettingSpec]` seeded with the keys the spec fixes (`freshness.amber_days`, `freshness.red_days`, `reminders.day_of_month`, `reminders.weekly_cap`, `overview.small_holding_pct`, `xray.change_pct`, `xray.highlight_pct`, `xray.highlight_sector_pct`, `vault.storage_mb`, `vault.upload_max_mb`, `notify.quiet_from`, `notify.quiet_until`) each with type and range; `register_setting_spec(key: str, spec: SettingSpec) -> None` for P1-ad-2 (`mfc.quota.*`, news sources, risk-free rate). A key with no spec is refused.
- `propose_setting(db, actor, key: str, value: Any, *, effective_from: date, reason: str) -> int` (needs `settings.draft`; an Owner's row is approved at once, an Ops row waits as a draft: `approved_by` null); `approve_setting(db, actor, row_id: int, *, reason: str) -> None` (needs `settings.approve`); `reject_setting(db, actor, row_id, *, reason) -> None`; `rollback_setting(db, actor, key: str, to_row_id: int, *, effective_from: date, reason: str) -> int` (a new row copying the old value; nothing is overwritten or deleted).
- `propose_flag(db, actor, key: str, environment: str, on: bool, allow_list: list[int], *, reason: str) -> int`; `approve_flag(db, actor, row_id: int, *, reason: str) -> None`; `kill_switch(db, actor, key: str, environment: str, *, reason: str) -> int` (off, takes effect at once, one Owner is enough, see C10). Rules: `flags.edit_staging` can switch staging directly; production needs `flags.edit_production` for both the proposal and the approval and the approver must be a **different** Owner.
- All values written as `str(admin.id)` into `set_by` and `approved_by`.

- [ ] **Step 1: Write failing tests.**
```python
def test_ops_draft_is_not_effective_until_owner_approves(): ...      # get_setting returns the old value before, the new after
def test_owner_proposal_effective_from_its_date_only(): ...          # effective_from in the future is ignored until then
def test_unknown_key_and_out_of_range_value_refused(): ...           # xray.change_pct = -1, freshness.amber_days >= red_days
def test_rollback_adds_a_row_and_keeps_history(): ...                # history length grows by one
def test_secret_like_keys_refused(): ...                             # keys containing "secret", "key", "token" or "password"
def test_production_flag_needs_a_second_owner(): ...                 # same owner approving -> 403; other owner -> on
def test_ops_cannot_touch_production_flag_but_can_stage(): ...
def test_flag_reader_ignores_unapproved_rows(): ...                  # uses the real flag_enabled from P1-0a (see C3)
def test_kill_switch_is_immediate_and_audited(): ...
def test_every_writer_audits_with_before_and_after(): ...
```
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_settings_admin.py tests/api/admin/test_settings_flags_routes.py -q`; expect FAIL. **Step 3:** implement; routes are thin (`POST /admin/api/settings`, `/settings/{id}/approve`, `/settings/rollback`, `POST /admin/api/flags`, `/flags/{id}/approve`, `/flags/kill`). **Step 4:** PASS. **Step 5:** commit.

## Task AD1-8: Catalogue, cron parser, recorder, scripts (Codex-BE)

**Files:** Create `backend/app/services/admin/job_catalog.py`, `cron.py`, `job_recording.py`, `backend/scripts/record_job.py`, `backend/scripts/job_summary.py`, `deploy/leapswitch/scripts/lib-record.sh`, `record-wrap.sh`, `deploy/leapswitch/tests/test-run-job.sh`; Modify `deploy/leapswitch/scripts/run-job.sh`, `backend/app/api/home_news.py` (~line 196); Test `backend/tests/services/admin/test_cron.py`, `test_job_catalog.py`, `test_job_recording.py`, `backend/tests/scripts/test_record_job.py`, `backend/tests/api/test_home_news_job_seam.py`.

**Interfaces — Produces:**
- `job_catalog.JobSpec(name: str, group: str, display_name: str, schedule: str, owner: str, expected_minutes: int, late_after_minutes: int, argv: tuple[str, ...], dry_run_argv: tuple[str, ...] | None, params: Mapping[str, ParamSpec], recorded: bool, run_now: bool)`; `ParamSpec(kind: Literal["int","bool","choice"], choices: tuple[str, ...] = (), min: int | None = None, max: int | None = None)`; `CATALOG: tuple[JobSpec, ...]` (one entry for every `$RUN` line of `deploy/leapswitch/crontab.leapswitch`, plus `backup`, which `record-wrap.sh` records; `nav-daily`, `nav-daily-retry-1`, `nav-daily-retry-2` share group `nav-daily`); `sync_registry(db: Session) -> int` (upserts `job_registry` from the catalogue; the argv never goes in the table, so the web cannot edit what runs).
- `cron.fires_between(schedule: str, start: datetime, end: datetime) -> list[datetime]` (5 fields; `*`, lists, ranges, `*/n`, `a-b/n`; day of week 0 or 7 is Sunday; day of month and day of week OR-ed when both are restricted; times in `Asia/Kolkata`); `cron.next_fire(schedule: str, after: datetime) -> datetime`; `cron.describe(schedule: str) -> str` (`"06:00"`, `"05:45, days 1–20"`, `"10th, 06:00"` as the Jobs screen shows); `cron.parse_crontab(text: str) -> list[CronEntry]` (expands `$RUN`, `$BACKUP` style variables, skips comments, `CRON_TZ`); `cron.drift(registry: Sequence[JobRegistry], entries: Sequence[CronEntry]) -> DriftReport(missing_in_crontab: list[str], extra_in_crontab: list[str], schedule_differs: list[tuple[str, str, str]])`.
- `job_recording.start_execution(db, job: str, *, triggered_by: str, expected_at: datetime | None = None, params: Mapping[str, Any] | None = None, dry_run: bool = False, now: datetime | None = None) -> int`; `end_execution(db, execution_id: int, *, exit_code: int, output: str, now: datetime | None = None) -> JobExecution` (status `failed` when `exit_code != 0`, else `attention` when any `*_ALERT` or `NAV_PROBLEM`-style warning line is present, else `ok`; `warnings` = those lines, redacted, at most 50; `counts` from the last `JOB_SUMMARY {json}` line; `log_excerpt = redact(output[-8000:])`); `last_success_at(db, job: str) -> datetime | None` = the later of `job_runs.last_success_at` and the newest `job_executions` row with status `ok` or `attention` for that job (the C2 seam).
- `record_job.py start <job> [--triggered-by cron]` prints the execution id and exits 0 even when the database is down (prints nothing); `record_job.py end <id> --exit-code N` reads the job output on stdin and exits 0 always.
- `run-job.sh`: before the job, `exec_id=$(... record_job.py start ...) || exec_id=""`; after it, if `exec_id` is non-empty, pipe the output to `record_job.py end`; the job's own exit status and the existing failure email (and P1-0a's `_ALERT` layer) are untouched. `record-wrap.sh <job> <command...>` does the same for a host command (used for `backup`). `lib-record.sh` holds the two functions both use.

- [ ] **Step 1: Write failing tests.**
```python
@pytest.mark.parametrize("schedule,start,end,count", [
    ("0 6 10 * *", "2026-11-01", "2026-12-01", 1),            # fund-managers-monthly
    ("15 7,10,13,16,19,22 * * *", "2026-11-30", "2026-12-01", 6),
    ("45 5 1-20 * *", "2026-11-01", "2026-12-01", 20),
    ("0 6 1 1,4,7,10 *", "2026-10-01", "2026-10-02", 1),
    ("30 4 * * 0", "2026-11-23", "2026-12-01", 1),             # Sunday 29 Nov 2026
])
def test_fires_between(schedule, start, end, count): ...
def test_every_run_line_in_crontab_has_a_catalogue_entry_and_back(): ...   # parses the real deploy/leapswitch/crontab.leapswitch
def test_catalogue_schedules_equal_crontab_schedules(): ...
def test_drift_reports_missing_extra_and_changed(): ...
def test_describe_matches_jobs_screen_strings(): assert describe("45 5 1-20 * *") == "05:45, days 1–20"
def test_status_failed_attention_ok(): ...                    # exit 1 -> failed; exit 0 + "PORTFOLIO_ALERT HDFC late" -> attention
def test_counts_read_from_job_summary_line(): ...             # JOB_SUMMARY {"navs": 14812}
def test_redact_masks_pan_and_tokens(): ...                   # log_excerpt and warnings are redacted
def test_log_excerpt_keeps_last_8000_chars(): ...
def test_last_success_at_takes_the_later_source(): ...        # job_runs older than a job_executions ok -> the execution; only job_runs -> job_runs
def test_home_news_reads_feed_time_through_the_seam(): ...    # same value as before when only job_runs has a row
def test_recorder_failure_never_changes_job_result(): ...     # shell test: record_job fails (docker exit 1) -> job exit and failure email unchanged
```
  Shell test `test-run-job.sh` (fake `docker` on PATH, as `test-deploy.sh` does): `start` is called before the job; `end` receives the job's exit code; the script exits with the job's status; with a failing recorder the job still runs once and the failure email still fires; with an empty id `end` is skipped; `record-wrap.sh` records around a plain command.
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_cron.py tests/services/admin/test_job_catalog.py tests/services/admin/test_job_recording.py tests/scripts/test_record_job.py tests/api/test_home_news_job_seam.py -q` and `sh deploy/leapswitch/tests/test-run-job.sh`; expect FAIL (`ModuleNotFoundError`; script missing).
- [ ] **Step 3: Implement** to the signatures. Catalogue flags: `run_now=False` for `delete-expired-accounts-daily`, `cas-file-expiry-daily`, `auth-guard-cleanup`, `backup` (data-deleting or host-level; owner confirms, C10); `recorded=False` for the memory, disk and digest scripts, which are not in the catalogue as jobs.
- [ ] **Step 4:** run; expect PASS. **Step 5: Commit** by path. Claude re-reads the diff of `run-job.sh` against P1-0a's version before merge.

## Task AD1-9: Missed-run watcher, alert, drift check, crontab snapshot (Codex-BE)

**Files:** Create `backend/app/services/admin/watcher.py`, `backend/scripts/jobs/watch_missed_runs.py`, `deploy/leapswitch/scripts/snapshot-crontab.sh`; Test `backend/tests/services/admin/test_watcher.py`, `backend/tests/scripts/test_watch_missed_runs.py`.

**Interfaces — Produces:**
- `watcher.find_missed(db: Session, now: datetime) -> list[MissedRun]` (`MissedRun(job, expected_at)`: for each enabled, recorded registry row, every fire time `t` with `t + late_after_minutes <= now` (looking back 36 hours) with no execution of that job whose `started_at` is within `[t - 2 min, t + late_after_minutes + expected_minutes]`);
- `watcher.record_and_alert(db: Session, missed: Sequence[MissedRun], now: datetime) -> int` (inserts a `job_executions` row `status="missed"`, `triggered_by="watcher"`, `expected_at=t`, one per slot, unique, then emails the ops alert address once per new row through the same SES path `send_job_failure_alert.py` uses; returns the count emailed);
- `watcher.read_crontab_snapshot(path: Path) -> tuple[str, datetime] | None` and `watcher.drift_report(db, path: Path) -> DriftReport | None`;
- job `watch-missed-runs` (cron `*/15 * * * *`, registry row, late after 20 minutes); `snapshot-crontab.sh` writes `crontab -l` plus a timestamp line to `/var/lib/unifolio/crontab.snapshot` (mounted read-only into the backend and worker containers); cron `0 9 * * *` and run once at deploy.

- [ ] **Step 1: Write failing tests.**
```python
def test_missed_run_alert_once_per_slot(): ...            # run twice: one row, one email
def test_late_start_inside_window_is_not_missed(): ...    # started 12 min after a 15-minute allowance
def test_disabled_and_unrecorded_jobs_are_never_missed(): ...
def test_monthly_job_checked_on_its_own_day_only(): ...   # "0 6 10 * *"
def test_watcher_ignores_slots_before_registry_row_existed(): ...  # no alert storm on first deploy: only slots after row.created_at
def test_missed_row_shows_in_job_history_with_expected_time(): ...
def test_drift_none_when_snapshot_absent(): ...           # returns None, the screen says "not checked yet"
def test_snapshot_older_than_26_hours_is_flagged_stale(): ...
```
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_watcher.py tests/scripts/test_watch_missed_runs.py -q`; expect FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5:** commit by path. Claude adds the cron lines, the mount and the registry sync call at AD1-12.

## Task AD1-10: Run now (Codex-BE)

**Files:** Modify `backend/app/worker_server.py` (new endpoint only); Create `backend/app/services/admin/run_now.py`, `backend/app/api/admin/jobs.py` (the run route; read routes arrive in AD1-11); Test `backend/tests/services/admin/test_run_now.py`, `backend/tests/api/admin/test_run_now_routes.py`, `backend/tests/test_worker_server_jobs.py`.

**Interfaces — Consumes:** `CATALOG`, `start_execution`, `end_execution`, `_pool` (the existing three-slot pool). **Produces:**
- `run_now.validate_params(spec: JobSpec, params: Mapping[str, Any]) -> list[str]` (the argv suffix; unknown names, wrong kinds or out-of-range values raise `ValueError`; no free text ever reaches argv);
- `run_now.queue(db, actor: AdminUser, job: str, params: Mapping[str, Any], *, dry_run: bool, reason: str) -> int` (checks `jobs.run`, `spec.run_now`, `dry_run` only when `spec.dry_run_argv`, refuses with `RunConflict` while a `running` execution of the same job started within `expected_minutes * 3`; creates the execution with `triggered_by=f"admin:{actor.id}"`, audits `jobs.run`, then calls the worker through `POST {worker}/jobs/run`);
- worker `POST /jobs/run` body `{job: str, execution_id: int, params: list[str], dry_run: bool}` with header `X-Worker-Token` equal to `ADMIN_WORKER_TOKEN` (401 otherwise); it resolves argv **from the catalogue by name** and ignores any argv sent; submits to `_pool`; the worker runs the subprocess, then calls `end_execution`.
- Route `POST /admin/api/jobs/{name}/run` body `{params: {}, dry_run: bool, reason: str}` -> `202 {"execution_id": int}`; `409` on conflict; `422` on bad params.

- [ ] **Step 1: Write failing tests.**
```python
def test_run_now_only_runs_catalogue_commands(): ...        # worker given {"job": "nav-daily", "argv": ["rm", "-rf", "/"]} runs scripts/jobs/refresh_nav_daily.py only
def test_unknown_job_and_run_now_false_jobs_refused(): ...  # delete-expired-accounts-daily -> 403/422
def test_params_are_whitelisted_and_typed(): ...
def test_dry_run_uses_dry_run_argv_or_is_refused(): ...
def test_run_now_refused_while_running(): ...               # 409, no second execution
def test_run_now_needs_permission_and_reason(): ...         # Support 403; empty reason 422
def test_worker_rejects_missing_or_wrong_token(): ...
def test_worker_marks_execution_failed_on_timeout_and_nonzero_exit(): ...
def test_run_now_is_audited_with_params(): ...
```
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_run_now.py tests/api/admin/test_run_now_routes.py tests/test_worker_server_jobs.py -q`; expect FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5:** commit.

## Task AD1-11: Read APIs: Today, jobs, audit (Codex-BE)

**Files:** Create `backend/app/services/admin/today.py`, `backend/app/api/admin/today.py`, `backend/app/api/admin/audit.py`; Modify `backend/app/api/admin/jobs.py`; Test `backend/tests/services/admin/test_today.py`, `backend/tests/api/admin/test_today_routes.py`, `test_jobs_routes.py`, `test_audit_routes.py`.

**Interfaces — Produces:**
- `today.TodayContribution(tile: TodayTile | None, lines: list[NeedLine], bars: list[DataBar])`; `TodayTile(key: str, label: str, value: str, tone: Literal["neutral","pos","warn","neg"], note: str)`; `NeedLine(kind_label: str, tone: Literal["warn","neg","info","muted"], text: str, link_label: str, link: str)`; `DataBar(label: str, value_text: str, pct: int, tone: Literal["primary","warn"])`; `register_today_provider(key: str, order: int, fn: Callable[[Session, datetime], TodayContribution]) -> None` (duplicate key raises); `today(db, now: datetime) -> TodayPage` (`generated_at`, `tiles`, `needs_a_person` (lines plus count), `data_this_month`, `recent_runs` for 24 hours). A provider that raises yields `TodayTile(key, label, "—", "warn", "Could not be read")` and one need line; the page still returns. The `jobs` provider (this plan) gives the tile "Jobs today" (`"11 of 12"`, note `"1 failed: filings-book-value"`), failed and missed lines (kind labels "Failed job", "Missed run"), and a line "The missed-run watcher has not run for N minutes" when its last execution is older than 45 minutes. Providers for outside sources, factsheets, MF Central hits and emails are registered by the plans that own that data (P1-0a source checks, P1-ad-2); a tile with no provider is simply absent.
- `GET /admin/api/today` (`today.view`); `GET /admin/api/jobs` (`jobs.view`) -> `{summary: {runs_today, failed, warnings, missed}, rows: [{job, group, display_name, schedule_text, last_run_at, took_seconds, status, warnings: [str], next_at, can_run_now: bool, has_dry_run: bool}], drift: {checked_at, ok, missing_in_crontab, extra_in_crontab, schedule_differs} | null}`; `GET /admin/api/jobs/{name}/runs?limit=&before=` (`jobs.view`; includes `log_excerpt` for Owner and Ops only); `GET /admin/api/job-runs?hours=24` (`jobs.view`); `GET /admin/api/audit?person=&module=&since=&until=&cursor=` (`audit.view`) -> rows `{id, at, who, role, module, action_text, before_after, reason}` where `module` is the part of `action` before the dot and `action_text` comes from a label map in code with the raw key as fallback; `GET /admin/api/audit/export.csv` (`audit.export`; itself audited as `audit.export`); `GET /admin/api/audit/verify` (`audit.view`) -> `ChainReport`.
- Rows group by `JobRegistry.group`; status for a group is the worst of its members' newest executions (`failed` > `missed` > `attention` > `ok`).

- [ ] **Step 1: Write failing tests.**
```python
def test_today_survives_a_failing_provider(): ...
def test_providers_ordered_and_duplicate_key_refused(): ...
def test_jobs_tile_counts_failed_and_missed(): ...          # "11 of 12", note names the failed job
def test_watcher_silence_becomes_a_need_line(): ...
def test_jobs_rows_group_nav_daily_three_runs(): ...        # one row "nav-daily", schedule_text "06:00, 10:30, 14:00"
def test_next_at_for_monthly_and_daily_jobs(): ...
def test_log_excerpt_hidden_from_support(): ...
def test_audit_filters_and_pagination_are_stable(): ...
def test_audit_csv_has_all_columns_and_is_audited(): ...
def test_audit_routes_owner_only(): ...                     # Ops and Support 403
def test_today_and_jobs_not_visible_to_reviewer(): ...
```
- [ ] **Step 2:** Claude runs `cd backend && python -m pytest tests/services/admin/test_today.py tests/api/admin -q`; expect FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5:** commit.

## Task AD1-12: Run the hard tests, shell edits, reviews (Claude)

- [ ] **Step 1:** run every API, async and Postgres test of AD1-2 to AD1-11 (`cd backend && python -m pytest tests/models tests/services/admin tests/api/admin tests/scripts tests/test_worker_server_jobs.py -q`, then `-m postgres`); fix back through Codex.
- [ ] **Step 2:** edit `backend/app/main.py` (include the admin routers, add `AdminOriginMiddleware`, call `assert_admin_config`); number the migration and record it in `Docs/orchestration/mf-migration-ledger.md` (five tables, all new); add the crontab lines and registry rows: `watch-missed-runs` (`*/15 * * * *`), `admin-audit-verify-daily` (`20 2 * * *`: runs `verify_chain`, emails the Owner when not ok, records the head in counts), `snapshot-crontab` (`0 9 * * *`, unrecorded); change the backup line to use `record-wrap.sh`; add the compose mount for `/var/lib/unifolio`; add the admin address block to `Caddyfile` (decision D1) and a `sync_registry` call to the deploy script's post-migration step.
- [ ] **Step 3:** G1 review of every Codex task (adversarial); **named Opus security gate (master Task M4)** over AD1-3, AD1-4, AD1-5 and AD1-8's redaction before the plan counts as done; the owner is told first.
- [ ] **Step 4:** list the new required settings for the deploy guide: `ADMIN_ORIGIN`, `ADMIN_TOTP_KEY`, `ADMIN_HASH_PEPPER`, `ADMIN_WORKER_TOKEN`, optional `ADMIN_IP_ALLOWLIST`, DNS name for the admin address, the Caddy block, the `/var/lib/unifolio` directory, `bootstrap create-owner` as a deploy step.

---

## Front end

Common to every screen task: files live under `frontend/src/admin/`; features may not import other features (the admin tree may not import `features/*` and nothing outside `src/admin` imports it except `main.tsx`); every `<button` has `data-clickable` and `data-effect`; no `parseFloat`, `toFixed`, `Intl.`, `console.`, `any`; colours through `--ui-*`, `--shell-*`, `--pos*`, `--neg*`, `--warn*` only (map: `Docs/orchestration/mf-mockups/token-map.md`); a chip is one component with tones `muted`, `warn`, `pos`, `neg`, `info` (the mockup's `k-m`, `k-w`, `k-pos`, `k-n`, `k-i`). The admin guard test `src/admin/guards.test.ts` (Codex-RT, AD1-13) repeats the shell's guards for this tree.

## Task AD1-13: Front-end foundation (Codex-RT)

**Files:** Create `frontend/src/admin/lib/adminTypes.ts`, `adminApi.ts`, `permissions.ts`, `istTime.ts`, `useDraft.ts`, `adminNav.ts`, tests `permissions.test.ts`, `istTime.test.ts`, `useDraft.test.tsx`, `adminApi.test.ts`, `adminNav.test.ts`, `frontend/src/admin/guards.test.ts`.

**Interfaces — Produces:**
- `adminApi.ts`: `adminFetch<T>(path: string, init?: RequestInit): Promise<T>` (always `credentials: "same-origin"`, `cache: "no-store"`, JSON; on 401 throws `AdminAuthError` and calls the registered `onSignedOut`; on 403 `AdminPermissionError`; on 429 `AdminLockedError(retryAfterSeconds)`); `setOnSignedOut(fn: () => void): void`.
- `adminTypes.ts`: `AdminRole = "owner" | "ops" | "support" | "reviewer"`; `AdminMe` (fields of `GET /me`); `JobRow`, `JobsResponse`, `TodayPage`, `TodayTile`, `NeedLine`, `DataBar`, `AuditRow`, `AdminListRow`, `SignInStage = "email" | "totp" | "enroll" | "active"`.
- `permissions.ts`: `can(me: AdminMe, permission: string): boolean` (reads `me.permissions` only).
- `adminNav.ts`: `ADMIN_NAV: readonly {id: string; label: string; route: string; icon: string; permission: string}[]` in the mockup's order (Today, Jobs & schedules, Stored results, Data pipelines, Imports & data quality, Source checks, Rules & settings, Reference data, Feature flags, Users & support, Privacy requests, Email & messages, MF Central, System, Content, Admins & audit) with each label verbatim and routes `/admin`, `/admin/jobs`, `/admin/results`, `/admin/pipelines`, `/admin/imports`, `/admin/sources`, `/admin/settings`, `/admin/reference`, `/admin/flags`, `/admin/users`, `/admin/privacy`, `/admin/email`, `/admin/mf-central`, `/admin/system`, `/admin/content`, `/admin/audit`; `visibleNav(me: AdminMe): typeof ADMIN_NAV[number][]` (drops entries the role cannot open; drops MF Central while `me.features.mfcentral` is false).
- `istTime.ts` (no `Intl`; IST is a fixed +05:30): `formatClock(iso: string): string` (`"07:30"`), `formatStamp(iso: string): string` (`"30 Nov 09:04"`), `relativeDay(iso: string, nowIso: string): string` (`"Today"`, `"Yesterday"`, `"Tomorrow"`, otherwise `"10 Nov"`), `formatTook(seconds: number | null): string` (`"4 m 12 s"`, `"38 s"`, `"11 m"`, `"—"`), `formatLongDate(nowIso: string): string` (`"Monday 30 Nov 2026, 09:12 IST"`).
- `useDraft.ts`: `useDraft(key: string): [string, (v: string) => void, () => void]` (sessionStorage with try/catch, falls back to memory; "Unsaved changes are kept as a draft").

- [ ] **Step 1: Write failing tests** (examples; exact values from the mockup):
```ts
it("formats the Today header", () => expect(formatLongDate("2026-11-30T03:42:00Z")).toBe("Monday 30 Nov 2026, 09:12 IST"))
it("formats job durations", () => { expect(formatTook(252)).toBe("4 m 12 s"); expect(formatTook(38)).toBe("38 s"); expect(formatTook(660)).toBe("11 m"); expect(formatTook(null)).toBe("—") })
it("relative day crosses midnight in IST", () => expect(relativeDay("2026-11-29T20:00:00Z", "2026-11-30T03:42:00Z")).toBe("Today")) // 01:30 IST on the 30th
it("nav lists sixteen modules in order", () => expect(ADMIN_NAV.map(n => n.label)).toEqual([...16 labels...]))
it("support does not see Rules & settings", ...)   // and Reviewer sees only Rules & settings and Reference data
it("MF Central hidden until the flag is on", ...)
it("adminFetch signs out on 401 and never sends a bearer header", ...)
it("useDraft survives a throwing sessionStorage", ...)
```
- [ ] **Step 2:** run `wsl.exe -d Ubuntu -- bash "<ROOT>/Docs/orchestration/wave-fe-check.sh" ad1 test src/admin/lib src/admin/guards.test.ts`; expect FAIL (`Cannot find module './istTime'`). **Step 3:** implement. **Step 4:** run; PASS. **Step 5:** commit by path. The lib test files are then fixed.

---

### Task AD1-14: Sign-in screen: red tests and fixtures (Codex-RT)

**Files:** Create `frontend/src/admin/features/sign-in/signInCopy.ts`, `signInApi.ts`, `fixtures.ts`, `SignInPage.test.tsx`.

**Interfaces — Produces:** `signInApi.ts`: `requestEmailCode(email: string): Promise<void>`, `verifyEmailCode(code: string): Promise<{stage: SignInStage; emailMasked: string}>`, `startEnrolment(): Promise<{otpauthUri: string; secretGroups: string[]; qrSvg: string | null}>`, `confirmEnrolment(code: string): Promise<{recoveryCodes: string[]}>`, `verifyTotp(code: string): Promise<void>`, `verifyRecovery(code: string): Promise<void>`. Fixtures (one named per state): `stateEmailStep` (new), `stateTotpStep` (**state 1**: masked "a•••@unifolio.in", three digits "4","8","1" typed, the fourth box focused), `stateEnroll` (new), `stateRecoveryShown` (new), `stateWrongCode` (new), `stateLocked` (new). **Strings, verbatim from AD state 1:** "Admin" (chip), "staging" (chip), "Sign in to the admin panel", "Only staff accounts with an admin role can sign in here. Investor accounts can't.", step labels "Email code" and "Authenticator", "Email code accepted for" followed by the masked address, "6-digit code from your authenticator app", "Lost your device? An Owner can reset your second factor. Five wrong tries lock the account for 15 minutes.", "Sign in", "Sessions end after 30 minutes without activity and after 8 hours in all. Sign-ins are recorded in the audit log, with the address they came from.", logo "Unifolio". The new strings of the other states are in `signInCopy.ts` under `NEW_` names and listed for the owner (C7).

- [ ] **Step 1: Write failing tests** (`fireEvent` only): `it("shows every state 1 string verbatim")` (each string above by exact match); `it("has six code boxes and the Sign in button is disabled until six digits")` (`mf-ad-signin-code-box` x6; `mf-ad-signin-submit` has `aria-disabled="true"` for three digits, enabled for six); `it("step 1 is marked done and step 2 active")` (`mf-ad-signin-step-email` has `data-state="done"`, `mf-ad-signin-step-totp` `data-state="on"`); `it("typing digits moves focus to the next box and paste fills all six")`; `it("a wrong code shows the retry hint and clears the boxes")`; `it("423 or 429 shows the lock sentence and disables the form")`; `it("investor-account wording appears and no link to the customer app")`; `it("recovery codes are shown once with a Copy button and a required 'I have saved them' check")`.
- [ ] **Step 2:** run `... ad1 test src/admin/features/sign-in`; expect FAIL (`Cannot find module './SignInPage'`). **Step 3:** (no implementation here) commit the red tests and fixtures by path on `batch/p1-ad-1-rt`.

### Task AD1-15: Sign-in screen card (Antigravity)

**Reference:** set `AD`, state 1; `AD/01-sign-in-two-factors.html`, `.png`, `.dark.png`, `.tree.json`. Route `/admin/sign-in` (no shell frame). The mockup wins; if it and an owner decision disagree, stop and report.

**Component tree and files** (create only): `features/sign-in/SignInPage.tsx` (stage switch), `EmailStep.tsx`, `TotpStep.tsx`, `EnrollStep.tsx`, `RecoveryCodesStep.tsx`, `CodeBoxes.tsx`, `signInPage.css`.

**Regions, top to bottom (from the reference markup):** page: full-height flex, centred, background `--ui-card`. Card: width 440 px, padding 32 px, column, gap 18 px, class `cd` look (card colour, 1 px divider border, radius as the app card). Row 1 (flex, centre): logo "U" + "Unifolio" (margin 0, padding 0), chip "Admin" (muted), chip "staging" (warn, `margin-left:auto`). Row 2: heading "Sign in to the admin panel" (`h2` style) and a `sm mu` sentence, 6 px above. Row 3: stepper, gap 8 px: step "Email code" done (check icon 12 px in a 24 px circle, positive tint) then a 1.5 px divider line (flex 1, min-width 24 px), step "Authenticator" on (circle filled accent, white "2"). Row 4: banner (`ban b-p`, positive tint, 16 px check icon, text with the masked address in bold). Row 5: label "6-digit code from your authenticator app" (13 px, weight 600, 6 px below), then six boxes: width 52 px, height 40 px, centred, 20 px, weight 700, gap 8 px; the active box has the focus ring (accent border, 3 px positive halo); hint under (12 px, muted, 5 px above). Row 6: full-width button "Sign in", disabled look until complete. Row 7: `xs mu` footnote.

**Test ids:** `mf-ad-signin-card`, `mf-ad-signin-step-email`, `mf-ad-signin-step-totp`, `mf-ad-signin-banner`, `mf-ad-signin-code-box` (x6), `mf-ad-signin-hint`, `mf-ad-signin-submit`, `mf-ad-signin-footnote`, `mf-ad-signin-stage-badge`.

**States:** `stateTotpStep` = reference state 1 (strings above). `stateEmailStep`, `stateEnroll`, `stateRecoveryShown`, `stateWrongCode`, `stateLocked` have no mockup: build them from the same card with the **new** strings in `signInCopy.ts` (flagged for the owner, C7); no new visual idea beyond the existing banner, input and button.

**Layout:** fixed 440 px card at 1440, 1280 and 1536; below 480 px wide the card takes the width minus a 16 px gutter. Dark reference must pass.
**Accessibility:** boxes are `inputmode="numeric"` with `aria-label="Digit n of 6"`; Backspace moves back; Enter submits; errors in a `role="alert"`; focus lands on the first box at each step.
**Allowed files:** the seven above. **Forbidden:** everything else, `backend/**`, red tests, `shell/**`, `features/**` outside `admin`. **Gate:** master Task M3 at three sizes, light and dark.

---

### Task AD1-16: Shell frame and Today: red tests and fixtures (Codex-RT)

**Files:** Create `frontend/src/admin/features/today/todayCopy.ts`, `todayApi.ts`, `fixtures.ts`, `TodayPage.test.tsx`, `frontend/src/admin/shell/AdminShell.test.tsx`.

**Interfaces — Produces:** `todayApi.ts`: `fetchToday(): Promise<TodayPage>`; shell `fetchMe(): Promise<AdminMe>`, `signOut(): Promise<void>`, `extendSession(): Promise<void>`. Fixtures: `todayAttention` (the mockup's data: tiles "Jobs today" `11 of 12` neg "1 failed: filings-book-value"; "Outside sources" `82 of 84` warn "2 changed since yesterday"; "Factsheets, Nov" `46 of 56` warn "9 by-hand houses due · 1 late"; "MF Central hits" `3,184` "of 12,500 this contract year (25%)"; "Emails sent, 24 h" `1,206` pos "0 bounced · 0 complaints"), needs-a-person lines (chip "Failed job": "filings-book-value stopped: `moved_to:www.nseindia.in`" link "Data pipelines →"; "Source moved": "KFintech SOA request page answers 404 since 05:15" "Source checks →"; "By hand": "9 fund houses' November factsheets are due (ICICI, Kotak, HDFC…)" "Due list →"; "Review": "Tax rules 2026-27 v2 waits for the CA's approval" "Rules & settings →"), data bars (Factsheets (fund managers) `46 / 56` 82; Portfolio disclosures `51 / 56` 91; NAV, daily `Today 07:40` 100; SEBI registers (weekly) `Synced Sun 28 Nov` 100; Escalation directory `212 rows · 9 to verify` 96 warn), runs table rows (nav-daily 07:30 "4 m 12 s" OK "14,812 NAVs"; source-check-daily 05:15 "38 s" Attention "2 changed · email sent once"; portfolio-disclosures-daily 06:00 "11 m" OK "3 new monthly files"; filings-book-value "Sun 04:30" "2 s" Failed "HTTP 301 → www.nseindia.in"; monthly-reminder-email "—" "—" "Next: 10 Dec" "Due list: 318 accounts"), `todayQuiet` (all green, "0 open"), `todayProviderFailed`, `meOwner` (name "Ayush K." initials "AK", role Owner, 24 min left), `meSupport`. Shell strings verbatim: "Unifolio Admin", env chip "staging", "ls-redesign.unifolio.in · read and write", search placeholder "Search users, fund houses, settings…", "Session ends in 24 min", "Every change asks for a reason and is written to the audit log.", "Sign out", the sixteen nav labels; page: "Today", "Monday 30 Nov 2026, 09:12 IST. Everything that needs a person today, on one page.", "Refresh", "Jobs today", "Outside sources", "Factsheets, Nov", "MF Central hits", "Emails sent, 24 h", "Needs a person", "4 open", "Data this month", "Job runs, last 24 hours", "All runs →", table heads "Job", "Started", "Took", "Outcome", "Notes", chips "OK", "Attention", "Failed".

- [ ] **Step 1: Write failing tests:** every string by exact match; `it("shows the five tiles in order with their tones")` (`data-tone` on `mf-ad-today-tile`); `it("Needs a person lists lines with module links")` (`mf-ad-today-need` x4, each link navigates to its route on click); `it("quiet day shows 0 open and no chip colour")`; `it("a failed provider shows 'Could not be read' and the rest still renders")`; shell: `it("highlights the current module and shows only modules the role may open")` (Support: Today, Jobs & schedules, Users & support, Privacy requests); `it("search box is present and opens on '/' (not a bare key inside inputs)")`; `it("Sign out calls the API and returns to /admin/sign-in")`; `it("the session label counts down from the server value and never calls /me more than once a minute")`.
- [ ] **Step 2:** run `... ad1 test src/admin/features/today src/admin/shell`; expect FAIL. **Step 3:** commit red tests by path.

### Task AD1-17: Shell frame and Today card (Antigravity)

**Reference:** set `AD`, state 2; `AD/02-today.html` (+ `.dark.html`, `.png`, `.dark.png`, `.tree.json`). Route `/admin`. The same frame (sidebar 236 px, top bar) appears in states 3 and 14: build it once.

**Tree and files:** `shell/AdminShell.tsx`, `AdminSidebar.tsx`, `AdminTopBar.tsx`, `adminShell.css`, `features/today/TodayPage.tsx`, `TodayTiles.tsx`, `NeedsAPerson.tsx`, `DataThisMonth.tsx`, `RecentRuns.tsx`, `Chip.tsx` (in `features/today` re-exported to the others by Claude into `shell/`), `todayPage.css`.

**Regions (from the reference):** **Sidebar** `aside`, width 236 px, logo row "U Unifolio" + chip "Admin" (font 10.5 px, margin-left 2 px); nav column gap 2 px, each item a 17 px lucide icon + label, active item background `--posbg`, radius 8 px; footer: `xs mu` sentence with `padding:0 10px 8px`, then "Sign out" item. **Top bar** padding `14px 24px`: left group gap 10 px: "Unifolio Admin" (DM Sans 16 px, weight 700), warn chip with a 12 px triangle icon "staging", `xs mu` host text; right group: search input 300 x 36 px, 13 px text, 15 px search icon, placeholder tone; clock icon 14 px + "Session ends in 24 min" (`xs mu`, gap 5 px); avatar (small, coloured, initials) + name (`sm b6`) and role chip (font 10.5 px, padding `0 7px`). **Page header** (`ph`): `h1` "Today", `sub` line, right "Refresh" (outlined small button, 14 px icon). **Tiles:** grid 5 equal columns, margin-bottom 16 px; each card padding 16 px: eyebrow, value (`mid`, tone colour, margin-top 6 px), note (`xs mu`, margin-top 4 px). **Row 2:** grid `1.4fr 1fr`, default gap; left card "Needs a person" (`h3`, count chip warn, margin-bottom 10 px) with rows (`rw`: chip + text on the left, link `lnk sm` on the right; `mono` span for the code); right card "Data this month": five blocks, each label row (`fb sm`, value `mu num`), 6 px below a bar (`bar`, fill `--c1`; the last fill `--c6`), margin-bottom 12 px. **Row 3:** card margin-top 16 px: header row (`h3`, link "All runs →", margin-bottom 6 px), table with the five heads; outcome chips carry a 12 px icon (check, triangle, cross).

**Test ids:** `mf-ad-shell`, `mf-ad-sidebar`, `mf-ad-nav-item` (with `data-module`), `mf-ad-topbar`, `mf-ad-env-chip`, `mf-ad-search`, `mf-ad-session-left`, `mf-ad-user`, `mf-ad-signout`, `mf-ad-today-tile`, `mf-ad-today-need`, `mf-ad-today-need-link`, `mf-ad-today-bar`, `mf-ad-today-runs`, `mf-ad-today-refresh`.

**States:** `todayAttention` = reference; `todayQuiet`, `todayProviderFailed`, `meSupport` (fewer nav items) are fixtures of the same layout; new strings: "Could not be read", empty-needs text, flagged for the owner (C7). **Layout:** content area flexes; sidebar fixed at 236 px; tiles stay 5 columns at 1280 (text wraps, never overflows); the page scrolls inside the main column; sidebar and top bar do not scroll. **Accessibility:** `nav` landmark, `aria-current="page"`, `/` focuses search, session label in a `role="timer"` (not announced each second). **Allowed:** files above. **Forbidden:** `backend/**`, red tests, existing app shell, other features. **Gate:** M3.

---

### Task AD1-18: Jobs and schedules: red tests and fixtures (Codex-RT)

**Files:** Create `frontend/src/admin/features/jobs/jobsCopy.ts`, `jobsApi.ts`, `fixtures.ts`, `JobsPage.test.tsx`, `RunNowDialog.test.tsx`.

**Interfaces — Produces:** `jobsApi.ts`: `fetchJobs(): Promise<JobsResponse>`, `fetchRuns(name: string, before?: number): Promise<{rows: RunRow[]; next: number | null}>`, `runNow(name: string, body: {params: Record<string, string | number | boolean>; dryRun: boolean; reason: string}): Promise<{executionId: number}>` (maps 409 to `RunConflictError`). Fixtures: `jobsMockup` (tiles Runs today `41` "since 00:00 IST"; Failed `1` neg "stock-fundamentals, 05:55"; Warnings `3` "in runs that finished"; Missed `1` neg "benchmark-daily didn't start"; rows exactly: nav-daily / "06:00, 10:30, 14:00" / "Today 10:30" / "4 min" / OK / — / "14:00" / "Run now"; benchmark-daily / "06:00" / "Yesterday 06:00" / — / Missed / — / "Tomorrow 06:00" / "Run now"; stock-fundamentals / "05:55" / "Today 05:55" / "2 min" / Failed / — / "Tomorrow" / "Log" · "Run now"; portfolio-disclosures / "05:45, days 1–20" / "Today 05:45" / "11 min" / Attention / "3 · HDFC late, JM 406, ITI unreadable" / "Tomorrow" / "See warnings"; analytics-recompute-all / "06:30" / "Today 06:30" / "18 min" / OK / — / "Tomorrow" / "Summary"; backup / "01:00" / "Today 01:00" / "6 min" / OK / — / "Tomorrow" / "Log"; fund-managers-monthly / "10th, 06:00" / "10 Nov" / "9 min" / Attention / "2" / "10 Dec" / "See warnings"), `jobsDrift` (a drifted crontab), `jobsNotChecked`, `runNowConflict`, `runNowDryRun`. Strings verbatim: "Jobs & schedules", "Every scheduled job, its last runs, and what is late. A run that should have started and didn't is an alert of its own.", "Refresh", "Runs today", "Failed", "Warnings", "Missed", table heads "Job", "Schedule", "Last run", "Took", "Result", "Warnings", "Next", links "Run now", "Log", "See warnings", "Summary", chips "OK", "Failed", "Missed", "Attention", and the banner `"Run now" queues the job on the worker, with a dry run first where the job has one. The crontab on the VM matches this list (checked 09:00).` (the clock is data).

- [ ] **Step 1: Write failing tests:** every string and cell by exact match from `jobsMockup`; `it("a run-now link is absent for jobs with can_run_now false and for roles without jobs.run")`; `it("Run now opens a dialog with a required reason, a dry-run choice only when the job has one, and the typed parameters only")`; `it("409 shows 'already running' and does not close the dialog")`; `it("See warnings and Log open a side panel with the redacted excerpt")`; `it("drift shows the names that differ, read-only, with no fix button")` (`jobsDrift`); `it("not-checked shows the new sentence")`; `it("Refresh reloads and keeps the row focus")`.
- [ ] **Step 2:** run `... ad1 test src/admin/features/jobs`; expect FAIL. **Step 3:** commit by path.

### Task AD1-19: Jobs and schedules card (Antigravity)

**Reference:** set `AD`, state 3; `AD/03-jobs-schedules.html` (+ dark, png, tree). Route `/admin/jobs`; inside the shell from AD1-17.

**Tree and files:** `features/jobs/JobsPage.tsx`, `JobsSummary.tsx`, `JobsTable.tsx`, `RunNowDialog.tsx`, `RunPanel.tsx`, `DriftBanner.tsx`, `jobsPage.css`.

**Regions:** header (`ph`): `h1` "Jobs & schedules", `sub`, right "Refresh". **Summary:** grid 4 equal columns, gap 12 px, margin-bottom 16 px, cards padding 16 px (eyebrow, `mid` value with tone neg for Failed and Missed, `xs mu` note). **Table card:** padding `8px 20px`; heads as listed; job name bold; result chip with 12 px icon; warnings cell shows the dash or the count and first reasons; last column links (`lnk`) separated by " · ". **Banner** (`ban b-i`, info tint, margin-top 12 px, 16 px icon) with the drift sentence; when drift is present the banner turns warn tone and lists names (new strings, C7).

**Test ids:** `mf-ad-jobs-summary-card`, `mf-ad-jobs-table`, `mf-ad-jobs-row` (`data-job`), `mf-ad-jobs-status`, `mf-ad-jobs-run-now`, `mf-ad-jobs-log`, `mf-ad-jobs-warnings-link`, `mf-ad-jobs-drift`, `mf-ad-runnow-dialog`, `mf-ad-runnow-reason`, `mf-ad-runnow-dry`, `mf-ad-runnow-submit`, `mf-ad-runpanel`.

**States:** `jobsMockup` = reference; `jobsDrift`, `jobsNotChecked`, `runNowConflict`, `runNowDryRun` use the same layout; the dialog, the side panel and the drift banner have no mockup (new strings flagged, C7). **Layout:** table fills the card, columns keep their order at 1280; the warnings cell wraps; horizontal scroll inside the card only below 1100 px. **Accessibility:** dialog `role="dialog"` with focus trap and Esc to close, reason field required, status chips carry text (not colour alone). **Allowed/forbidden/gate** as AD1-17.

---

### Task AD1-20: Audit log and session banner: red tests and fixtures (Codex-RT)

**Files:** Create `frontend/src/admin/features/audit/auditCopy.ts`, `auditApi.ts`, `fixtures.ts`, `AuditPage.test.tsx`, `frontend/src/admin/shell/SessionBanner.test.tsx`.

**Interfaces — Produces:** `auditApi.ts`: `fetchAudit(filter: {person?: string; module?: string; since?: string; until?: string; cursor?: string}): Promise<{rows: AuditRow[]; total: number; next: string | null}>`, `exportAuditCsvUrl(filter): string`, `verifyChain(): Promise<ChainReport>`. Fixtures: `auditMockup` (six rows exactly: "30 Nov 09:04" / "Ayush K." Owner / "Rules" / "Scheduled xray.change_pct" / "0.25 → 0.20 from 1 Jan" / "Fewer tiny changes in X-Ray" (with the quotes); "29 Nov 18:40" / "N. R." Ops / "Data pipelines" / "Committed ICICI Oct factsheet" / "— → 60 schemes" / "Monthly by-hand"; "29 Nov 18:42" / "N. R." Ops / "Data pipelines" / "Undid Kotak Oct portfolio" / "58 rows → removed" / "Wrong month in file"; "29 Nov 11:15" / "S. M." Support / "Users" / "Break-glass, 30 min" / "—" / "SUP-1179 value mismatch"; "28 Nov 16:02" / "Ayush K." Owner / "Flags" / "Tutorial links on (staging)" / "off → on" / "Videos ready for QA"; "28 Nov 08:55" / "— system" / "Sign-in" / "Locked after 5 wrong codes" / "—" / "IP 49.36.•.•"), `auditChainBroken`, `idleWarning` (28 minutes idle, 2 minutes left). Strings verbatim: "Audit log", "Every admin action. Read-only: nobody can edit or delete a line, Owners included.", "Export CSV", filter chips "All people", "All modules", "Last 30 days", "1,284 entries", table heads "When", "Who", "Module", "Action", "Before → after", "Reason"; banner "Your session ends in 2 minutes" + " because nothing has happened for 28 minutes. Unsaved changes are kept as a draft." + button "Stay signed in" (numbers are data).

- [ ] **Step 1: Write failing tests:** every string and cell from `auditMockup`; `it("has no edit or delete control anywhere")` (no `button` other than Export CSV, filters, pagination); `it("the filter chips open pickers and refetch with the chosen value")`; `it("Export CSV is a link to the export URL for the current filter")`; `it("chain broken shows the first bad line number and a plain sentence")`; banner: `it("appears when 120 seconds or less remain, names the idle minutes, and Stay signed in calls extend and hides it")`; `it("polling /me does not count as activity")` (the component calls `fetchMe` only through the passive path); `it("when time runs out the user lands on /admin/sign-in with the draft kept")`.
- [ ] **Step 2:** run `... ad1 test src/admin/features/audit src/admin/shell/SessionBanner.test.tsx`; expect FAIL. **Step 3:** commit by path.

### Task AD1-21: Audit log and session banner card (Antigravity)

**Reference:** set `AD`, state 14; `AD/14-audit-log-session-timeout.html` (+ dark, png, tree). Route `/admin/audit`.

**Tree and files:** `features/audit/AuditPage.tsx`, `AuditFilters.tsx`, `AuditTable.tsx`, `ChainNotice.tsx`, `shell/SessionBanner.tsx`, `auditPage.css`.

**Regions:** **Session banner** (`ban b-w`, warning tint) directly under the top bar and above the page, full width (`border-radius:0; border-left:0; border-right:0`), 16 px icon, text with the bold first sentence (`flex:1`), small button "Stay signed in". **Header:** `h1` "Audit log", `sub`, right outlined small "Export CSV" with icon. **Filter row:** flex gap 8 px, margin-bottom 16 px: three muted chips, right-aligned count (`xs mu`, `margin-left:auto`). **Table card:** padding `8px 12px`; Who cell: name then role chip; Action cell may hold a `mono` key; "— system" row. Pagination control under the table (new, C7).

**Test ids:** `mf-ad-session-banner`, `mf-ad-session-stay`, `mf-ad-audit-export`, `mf-ad-audit-filter` (`data-filter`), `mf-ad-audit-count`, `mf-ad-audit-table`, `mf-ad-audit-row`, `mf-ad-audit-chain-notice`, `mf-ad-audit-more`.

**States:** `auditMockup` + `idleWarning` = reference; `auditChainBroken`, empty and loading are same-layout fixtures (new strings, C7). **Layout:** banner pushes the page down (not an overlay); table columns keep order; long reasons wrap. **Accessibility:** the banner is `role="alert"` once, then silent; filters are real buttons with `aria-haspopup`. **Allowed/forbidden/gate** as AD1-17.

---

### Task AD1-22: Admins screen: red tests and fixtures (Codex-RT)

No mockup exists for module 16's admin list (conflict C6). Build from the spec text ("Invite, change role, deactivate, see sessions; the Owner is emailed whenever an admin is added or a role changes") with the shell's own table, chip, dialog and button components; **every string is new** and listed for the owner.

**Files:** Create `frontend/src/admin/features/admins/adminsCopy.ts`, `adminsApi.ts`, `fixtures.ts`, `AdminsPage.test.tsx`.

**Interfaces — Produces:** `adminsApi.ts`: `fetchAdmins(): Promise<AdminListRow[]>`, `inviteAdmin(b: {email: string; name: string; role: AdminRole; reason: string}): Promise<void>`, `changeRole(id: string, role: AdminRole, reason: string): Promise<void>`, `deactivate(id: string, reason: string): Promise<void>`, `resetSecondFactor(id: string, reason: string): Promise<void>`, `endSession(sessionId: string): Promise<void>`. Fixtures: `adminsList` (Ayush K. Owner, N. R. Ops, S. M. Support, one invited Reviewer, one deactivated), `adminsLastOwner`.

- [ ] **Step 1: Write failing tests:** `it("lists name, role chip, status, last sign-in and sessions with masked addresses")`; `it("every action asks for a reason and refuses an empty one")`; `it("the last Owner row shows no demote or deactivate control")`; `it("your own row has no role control")`; `it("invite shows the sentence that Owners are emailed")`; `it("Support and Ops never see this screen (route guard)")`. Test ids: `mf-ad-admins-table`, `mf-ad-admins-row`, `mf-ad-admins-invite`, `mf-ad-admins-role`, `mf-ad-admins-deactivate`, `mf-ad-admins-reset`, `mf-ad-admins-reason`, `mf-ad-admins-sessions`.
- [ ] **Step 2:** run `... ad1 test src/admin/features/admins`; expect FAIL. **Step 3:** commit by path.

### Task AD1-23: Admins screen card (Antigravity)

**Reference:** none for the list itself; take the frame, table card, chips, outlined and primary buttons, dialog from states 2, 3 and 14 (same files). Route `/admin/admins`, reached from a "Manage admins" link on the Audit log header (new string, C6). **Tree and files:** `features/admins/AdminsPage.tsx`, `AdminsTable.tsx`, `InviteDialog.tsx`, `ReasonDialog.tsx`, `adminsPage.css`. **Regions:** header (`h1` plus `sub`, right primary "Invite admin"), one table card (padding `8px 20px`) in the Jobs table style, role chips as in the Audit table, status chip tones (`active` pos, `invited` info, `deactivated` muted); each action opens one shared reason dialog. **States:** list, empty, last-Owner, dialog open, error. **Layout, accessibility, allowed, forbidden, gate** as AD1-19. The owner approves or replaces this look (C6) before the fidelity gate.

---

## Task AD1-24: Entry, routes, merges, fidelity gate (Claude)

- [ ] **Step 1:** create `frontend/admin.html`, `frontend/vite.admin.config.ts` (second entry, `outDir: dist-admin`, dev proxy `/admin/api` to the back end), `package.json` scripts `dev:admin` and `build:admin`; create `src/admin/main.tsx` and `AdminApp.tsx` (react-router: `/admin/sign-in`, then every route inside `AdminShell`; unbuilt modules route to one "not built in this branch" page, removed when P1-ad-2 merges); a route guard that sends a signed-out visitor to `/admin/sign-in`; nothing outside `src/admin` imports it.
- [ ] **Step 2:** merge each Antigravity clone branch; run the task's tests through `wave-fe-check.sh ad1 test <paths>`, then `types`, `lint`, `build` and `build:admin`; confirm the customer build contains no `admin` chunk.
- [ ] **Step 3:** master Task M3: render states 1, 2, 3, 14 at 1440x810, 1280x600, 1536x730, light and dark, beside the reference PNGs; compare with `.tree.json`; send an exact list back until empty. Bump `features/mutual-funds/guards.test.ts` only if its count changes (it should not).
- [ ] **Step 4:** whole-branch Sonnet review; update the execution log; hand the owner the list of new strings (C7) and the decisions below.

---

## QA rows (for the one QA round)

1. Open the admin address in a private window: the sign-in card matches the plan; an investor's email gets the same "code sent" answer and no code arrives; an admin's email gets a code.
2. First sign-in of a new admin: enter the email code, scan the QR (or type the key), confirm a code, copy the ten recovery codes; sign out; sign in with the app code; sign out; sign in once with a recovery code and see it refused the second time.
3. Enter five wrong app codes: the account locks for 15 minutes; the audit log shows "Locked after 5 wrong codes" with a masked address.
4. Leave the panel alone for 28 minutes: the banner shows two minutes left; "Stay signed in" extends; waiting out the rest lands on the sign-in page. At 8 hours the session ends even when busy.
5. As Support: only Today, Jobs & schedules (view only), Users & support, Privacy requests show; typing an admin URL by hand answers "not allowed". As Reviewer: Today does not open.
6. Today: five tiles, the four "needs a person" lines link to their modules; stop the watcher cron once and see the watcher line appear.
7. Jobs: every cron job appears, the three NAV runs as one row; run a harmless job with Run now and see it queue, finish, and show in history; click Run now twice quickly and see "already running"; try a dry run on a job that has one; the deletion jobs have no Run now.
8. Skip a scheduled job on the VM (comment its cron line for one slot): within 15 minutes after its late allowance a "Missed" row and one email appear, and only one.
9. Drift: change one crontab time on the VM; after the 09:00 snapshot the Jobs banner lists it, read-only.
10. Audit: every action above appears with reason; Export CSV opens with all columns; the verify call says ok; nobody can edit a line.
11. Admins: invite a Reviewer; every Owner gets an email; change a role; try to demote the last Owner (refused); reset a second factor and sign in again.
12. A news feed time still shows on Home (the `job_runs` seam), and the old staging link still works after the migration.

## Conflicts to resolve with the owner (STOP, none resolved silently)

- **C1 (decision D1): how the admin origin is served.** Plan assumes **A: one Caddy block for the admin address** serving the separate admin build and proxying only `/admin/api/*` to the back end, so the cookie is first-party (`__Host-`, SameSite Strict) and there is no CORS. Alternative **B**: admin shell on one name, API on the existing API name with cross-site cookies and CORS (weaker, more to get wrong). Needs the owner's yes, the DNS name (`admin.…unifolio.in` and a staging name), and the manager's Claude for the Caddy edit.
- **C2: `job_runs` "becomes a view".** The spec says the table turns into a view over `job_executions`. Replacing a live table is not additive and the old staging link's `refresh_news` and `refresh_filings_book_value` write it. This plan keeps the table, adds `last_success_at(db, job)` that reads the later of both sources, and points `home_news.py` at it. The real view can follow after the old link is retired. Owner: confirm the deferral.
- **C3: draft and approval rows are invisible to the readers only if P1-0a's readers say so.** The contract does not say `get_setting` and `flag_enabled` skip rows with `approved_by` null, nor the column type of `set_by` and `approved_by` (this plan writes `str(admin.id)`). Claude must confirm with P1-0a before AD1-7; tests `test_flag_reader_ignores_unapproved_rows` fail otherwise.
- **C4 (decision D3): the QR code.** Q62 approved `pyotp` only; drawing the QR needs a small library (suggested `segno`, BSD, no dependencies). Without it the screen shows the key only. Owner: yes or manual key only.
- **C5: mockup string `xray.change_pp`** (Audit state 14) contradicts both the contract key `xray.change_pct` and the "pp is never used" rule. The fixture and test use `xray.change_pct`; a named difference to the reference the owner must accept.
- **C6: no mockup for module 16's Admins screen** (AD states 1 to 18 hold none; "Admins & audit" opens the Audit log). Task AD1-22/23 invent a plain table and dialogs from shell parts with all-new strings and a "Manage admins" link. Owner: approve, or provide a mockup before AD1-23 runs.
- **C7: new strings for the owner** (no mockup shows them): sign-in email step, enrolment (key, QR, recovery codes screen), wrong-code, locked, and the email text itself; Today "Could not be read", empty-needs and watcher-silence lines; Jobs run-now dialog, side panel, drift and "not checked yet"; Audit pagination, empty, loading, chain-broken sentence; the whole Admins screen; the "not built in this branch" page. All sit under `NEW_` names in the copy files.
- **C8: Today's tiles come from other plans.** Outside sources (P1-0a's `source_checks`), factsheets and by-hand houses (AMC pipelines, P1-ad-2), MF Central hits (P1-ad-2) and email counts (P1-ad-2) register providers; this plan ships only the Jobs tile and its lines. Until those merge, Today shows fewer tiles than the mockup. Claude checks the merge order in M2.
- **C9: audit actor and module.** The contract's `audit()` requires an `AdminUser`; the mockup's "— system" sign-in lock needs none, so `audit_system` is added (new cross-plan name). The "Module" column is derived from the `action` prefix, not stored (the spec's column list has no module).
- **C10: run-now and kill-switch policy.** Data-deleting and host-level jobs (`delete-expired-accounts-daily`, `cas-file-expiry-daily`, `auth-guard-cleanup`, `backup`) have no Run now; a kill switch is one Owner even in production (turning off is the safe direction). Owner: confirm both.
- **C11: columns and sessions beyond the spec's list.** `job_registry` gains `group`, `display_name`, `recorded`, `enabled`; `job_executions` gains `exit_code`, `expected_at`, `params`, `dry_run`; the email-code challenge lives in `admin_sessions` (stage `email`) instead of a sixth table. All additive; the ledger entry for P1-ad-1 lists them.
- **C12: `JOB_SUMMARY` and the Notes column.** Notes such as "14,812 NAVs" need a job to print one summary line; this plan ships the helper only. Until jobs adopt it the Notes cell is empty (QA row 6 accepts that). Owner: adopt in the NAV and disclosure jobs in P1-ad-2 or later.
- **C13: mockup job names are examples** (Jobs state 3 abbreviates `stock-fundamentals`, `portfolio-disclosures`; Today state 2 uses the full names). The live screens show registry names; fixtures keep the mockup strings.

**Owner and Claude decisions to carry:** D1 (C1) admin origin serving; D2 the Opus security gate over sign-in, roles and the audit chain (master Task M4) before this plan counts as done; D3 (C4) the QR library; the first Owner's email is typed on the VM at bootstrap, never committed.

## Self-review

- Spec coverage: principles, modules 1, 2, 14 and 16, roles table, sign-in (Q62: email code, pyotp, QR, ten recovery codes, 30-minute idle, 8 hours, 15-minute lock, optional IP allow-list, every sign-in logged), separate `admin_users`, job recording via `run-job.sh` and `record_job.py`, the 15-minute watcher, `job_registry` and `job_executions`, the `job_runs` view (deferred, C2), run now on the worker, the read-only drift check, and the settings and flags writers each map to a task. Modules 3 to 13 and 15 are P1-ad-2 and consume `require_admin`, `audit`, the writers and `register_today_provider`.
- Both ways in: this plan touches no import, folio fact or freshness state; CAS-only, MF Central-only and mixed members are unaffected, and the only member-related surface (Users & support, break-glass) is P1-ad-2's.
- Every type and function used is defined here, in the contracts file (`require_admin`, `audit`, `get_setting`, `flag_enabled`) or flagged as P1-0a's (`app_settings`, `feature_flags`, the `_ALERT` layer of `run-job.sh`). New cross-plan names: `audit_system`, `register_today_provider`, `register_setting_spec`, `last_success_at`, `ANY_ADMIN`, `require_admin(..., touch=)`, `emit_summary`.
- Unverified on purpose: P1-0a's table column types and the shape of its `run-job.sh` change (C3, AD1-8 Step 5); the exact QR library (C4).
