# Backend Changelog

> Running changelog of backend changes only — endpoints added/changed, services touched, migrations run, dependencies added. Distinct from `Docs/PRDs/TDD-Unifolio.md`, which stays the current-state architecture reference, not a change history. Backfilled 2026-08-14 from `session.md` and `Docs/superpowers/plans/`/`specs/`; append new entries at the bottom, dated, never rewrite past ones.

## 2026-08-04 — Phase 0: foundation

Project scaffold, `Decimal`-safe `calc.py`, SQLAlchemy models, `Base`/`SessionLocal` setup, Alembic wired from day one.

## 2026-08-04 — Phase 1: CAS import backend

`casparser` wrapper, `mfapi.in` enrichment client, two-phase parse/confirm API routes (`backend/app/services/import_/`, `backend/app/api/imports.py`). Migration `0001_initial_schema` — full initial schema (all reference + user-data tables per Database Schema doc, including `otp_requests`/`sessions` as foundational auth tables even though Phase 2's auth logic hadn't landed yet).

## 2026-08-05 — Phase 2: Auth + Onboarding backend

`backend/app/services/auth/` (`otp.py`, `session.py`, `schemas.py`), `backend/app/api/auth.py`: `POST /auth/otp/request`, `POST /auth/otp/verify`, `POST /auth/session/refresh`, `GET`/`PATCH /auth/me`. `POST`/`GET /household-members` (owned by Dashboard service per the TDD's API-ownership table, not Auth). Session tokens: opaque bearer, SHA-256-hashed, 30-day TTL refreshed on activity. OTP: 6-digit, SHA-256-hashed, 5-min expiry, dev-stub delivery mode (`otp_delivery_mode` setting) gating whether the raw code is echoed in the API response.

## 2026-08-06 — Phase 3: Main Dashboard backend

Holdings/allocation compute services and routes (FIFO engine, Decimal throughout).

## 2026-08-06 — Migration 0002: transaction dedupe key widened

`0002_transaction_dedupe_includes_type` — dedupe unique constraint widened to `(folio_id, date, amount, units, type)`, fixing a real duplicate-detection bug (see `decisions.md`).

## 2026-08-07 — Distributor comparison (PRD-03 FR-11)

`GET /household-members/{id}/schemes/{scheme_id}/distributor-comparison` and ARN-directory resolution logic.

## 2026-08-10 to 2026-08-13 — Phase 4: Analytics backend, all 5 parts

- **Part 1 (allocation, FR-1/FR-2):** `analytics/allocation.py`, `analytics/schemas.py`; `GET /analytics/household-members/{id}/allocation`, `GET /analytics/household/aggregate/allocation`.
- **Part 2 (TER/AAUM, FR-10/FR-11):** `analytics/amfi_ter_client.py`, `analytics/amfi_aaum_client.py`, `analytics/ter.py`; `GET .../ter`, `.../ter/direct-regular` (+ aggregate variants).
- **Part 3 (NSE benchmark, FR-8/FR-9):** `analytics/nse_indices_client.py`, `analytics/xirr.py` (pure-Decimal Newton-Raphson, no numpy), `analytics/benchmark.py`; `GET .../benchmark`, `.../benchmark/funds` (+ aggregate variants).
- **Part 4 (category ranking, FR-3/FR-4):** `analytics/scheme_universe.py` (AMFI bulk `NAVAll.txt` ingestion), `analytics/category_ranking.py`; `GET .../category-ranking` (+ aggregate variant).
- **Part 5 (Scorer, FR-5/FR-6/FR-7):** `analytics/risk_metrics.py`, `analytics/scorer.py` (composite fund score + portfolio roll-up); `GET /funds/{scheme_id}/score`, `GET /household-members/{id}/score`, `GET /household/aggregate/score`.

Backend suite grew 156 → 357 passing (2 skipped) across all five parts, verified after each.

## 2026-08-1X — CAS Import lifecycle redesign (intern-authored)

`backend/app/services/import_/state_machine.py` — 11-state import lifecycle enforcing legal transitions; a buffer cache, lifecycle service, and member-attribution logic; coverage-gap detection and opening-balance resolution; a CAMS-portal mailback URL generator and pending-request lifecycle. New `OPENING_BALANCE` transaction type. Migration `0003_cas_import_lifecycle_and_coverage_gaps`. **Not yet independently reviewed by Claude Code** against CLAUDE.md's non-negotiables (Decimal-never-float; PAN now persisted encrypted per ADR-004 as reopened 2026-09-18 — see migration 0015 and Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md) — passes the test suite, which is a distinct claim from "reviewed."

## 2026-08-13/14 — Dashboard load-time performance fixes

`backend/app/api/imports.py`'s `confirm_import_route`: background `BackgroundTasks` NAV prefetch on import confirm (Fix A). `backend/app/services/dashboard/nav.py`: new batch function `get_navs_on_or_before`, parallelizing only the pure-network fetch leg via `asyncio.gather` while keeping all DB reads/writes sequential on one `Session` (Fix B); dialect-native `ON CONFLICT DO NOTHING` upsert closing a concurrent-insert race. `backend/app/services/dashboard/holdings.py`: process-local per-day cache for `compute_holdings`, keyed by `(household_member_ids, date.today())`, with a generation-counter + single process-local lock spanning capture/publish/invalidate, and a bounded 15-minute self-healing TTL (Fix D — took 4 review rounds to close correctly, see `decisions.md`/`log.md`). Fix C (the real fix — ADR-006's scheduled recurring NAV-refresh job) remains deferred to deployment phase. Backend suite grew 156 → 326 passing, 2 skipped, across all four rounds.

## 2026-08-14 — Multi-method auth (planned, not yet implemented)

Design finalized (`Docs/superpowers/specs/2026-08-14-multi-method-auth-design.md`) and a full TDD implementation plan written (`Docs/superpowers/plans/2026-08-14-multi-method-auth-backend-plan.md`), covering: new `auth_identities` and `pending_identity_verifications` tables; widened `otp_requests` (nullable `phone_number`/`email`, exactly-one check constraint); new `Session.auth_method` column; a generalized `otp.py` (phone + email channels, one shared code path); a new `EmailProvider` protocol with only a `StubEmailProvider` implementation (Postmark deferred, see `decisions.md`); Google ID-token verification (`google-auth` — new dependency, no client secret needed); an identity/collision-resolution service implementing the account-linking policy and Google > Email > Phone precedence; a mandatory phone-gate signup-completion flow; a new `POST /auth/oauth/google` route; widened `/auth/otp/request`/`/auth/otp/verify` routes; and per-identifier OTP-request throttling. **Not yet executed as of this entry** — this is a plan, not a shipped change; update this entry (or add a new one) once the plan is actually implemented and merged.

## 2026-08-14 — Multi-method auth backend plan: finalized (still unexecuted); five design refinements folded in

The backend implementation plan referenced in the entry above is now complete and self-reviewed (11 tasks) — still not executed as of this entry. Refinements folded into the design before the plan was written: Postmark confirmed as the email provider (SES-vs-Postmark closed, wiring still deferred but now a firm prerequisite before this feature reaches Postgres/production, not open-ended); `pending_identity_verifications` uses one shared ~10-minute TTL for both its triggers; `Session.auth_method` is now a firm part of the plan (Task 4), not an optional follow-up. See `decisions.md` for each "why." The companion frontend implementation plan (`Docs/superpowers/plans/2026-08-14-multi-method-auth-frontend-plan.md`) is also complete — out of this file's backend-only scope, see `log.md`.

## 2026-08-14 — Multi-method auth backend: all 11 tasks implemented via subagent-driven-development

All 11 tasks from the backend plan built via TDD, fresh-subagent-per-task, task-scoped review, on branch `authsetup`: `39db87d` (schema/migration 0004), `0486e64` (`EmailProvider` abstraction, stub-only), `c79757d` (OTP service generalized to email+phone), `c93d0d4` (`Session.auth_method`), `4492202`→`20398d0` (identity resolution + precedence, one fix round for a non-atomic commit bug — see below), `a79ea25`→`cefa32e` (Google ID-token verification, one CRLF fix), `851dab9` (three-way verify-outcome schemas), `332fe6c` (OTP request/verify routes rewrite), `76ee569` (Google OAuth route + dedup), `35781ee` (per-identifier OTP throttling). A small out-of-plan fix (`6165403`, explicitly approved by the user rather than decided unilaterally) updated 3 CAS-import test fixtures still calling the old 2-arg `create_session` signature.

Two review findings worth recording as real bugs, not process noise:
- **Task 6 (identity resolution) — Critical, fixed same-task:** `complete_phone_gate_signup`/`attach_pending_identity` were not atomic — each call inside them independently committed, so a failure partway through could leave a user row without its identity row. Fixed by adding an optional `commit: bool = True` param to `record_identity`/`refresh_denormalized_email` so callers can defer the commit to one outer transaction; verified with a regression test forcing a real unique-constraint failure mid-flow and confirming full rollback.
- **Task 8 (schemas) — a false positive worth remembering:** a reviewer claimed `MeResponse` had been dropped entirely, based on a `git diff -U10` hunk that only *looked* like it omitted the class (limited context window, not actual absence). Verified via direct `git show`/`wc -l` that the class was present all along. Lesson carried into every later reviewer dispatch: never conclude "class X is absent" from a context-limited diff alone — confirm with `git show` first.

**Final whole-branch review** (dispatched on the most capable available model per the skill's model-selection rule) found 2 Critical + 4 Important findings that no single task's review could have caught, since they only emerge across tasks:
- **Critical 1 — unverified-email auto-link laundering:** a Google account with an *unverified* email claim could get that email written into `AuthIdentity.email` during phone-gate completion. Since `resolve_email_collision` treats any matching `AuthIdentity.email` as proof of verified ownership, a later legitimate owner's real email-OTP signup would silently auto-link into the attacker's account instead of creating its own. Fix: gate both write sites in `complete_phone_gate_signup` (and `attach_pending_identity`, extended the same way) on `pending.email_verified`.
- **Critical 2 — no backfill migration for pre-existing users:** the design spec explicitly called for backfilling existing users into `auth_identities` as a one-time migration, flagged there as "planning-phase work, not built here" — but this never actually became a plan task. Combined with Task 9 removing the old direct-phone-lookup path, any pre-existing user would 500 on next login against real data. This is a genuine gap in the plan itself, not an implementer slip — see `database.md`'s 2026-08-14 migration-0004 entry. Fix: new migration `0005_backfill_phone_otp_identities.py`.
- 4 Important findings bundled into the same fix wave: an overly-strict guard in `attach_pending_identity` created a dead end for an existing user's *first* Google sign-in; total absence of email normalization (case/whitespace) defeated the collision-matching system entirely; `create_otp_request` committed the OTP row before attempting the email send, so a provider failure left an orphaned row that self-throttled the user's retry; and 4 of the design spec's own §7 test scenarios had zero actual coverage, contradicting the plan's Final Verification claim.

## 2026-08-14 — Multi-method auth backend: fix wave complete, final review CLEAN, plan done

All 6 findings from the final whole-branch review (2 Critical, 4 Important) fixed in commit `2784b61` (12 files, +1118/-24, 33 net new tests) and independently re-verified twice — once directly by the controller (full suite re-run, direct diff read of every touched file, CRLF check), once by an independent scoped re-review dispatched per the skill's no-second-fix-wave rule. Both passes confirmed all 6 findings genuinely closed, not just claimed closed:
- Critical 1 (unverified-email laundering): every `users.email`/`AuthIdentity.email` write site enumerated and confirmed guarded on `email_verified`.
- Critical 2 (no backfill): new migration `0005_backfill_phone_otp_identities.py` (Core-literals-only, re-runnable, documented no-op downgrade) plus a runtime `find_or_backfill_phone_identity` safety net wired into both phone-channel route lookups.
- The 4 Important findings (dead-end guard, no email normalization, commit-before-send, missing §7 test coverage) all fixed with real, non-vacuous regression tests.
- One additional latent bug found and fixed beyond the 6 findings' literal text: `attach_pending_identity` never flushed before `refresh_denormalized_email` queried for the identity it had just added (both prod and test sessions are `autoflush=False`), so linking silently never updated `users.email` — fixed with an explicit `db.flush()`, which also corrected a second bug where linking a higher-precedence Google identity onto an existing lower-precedence email identity left `users.email` stuck on the old value.

The re-review surfaced 4 new Minor findings in the fix-wave diff itself (a duplicate-pending-token edge case now 500s instead of a clean 401; a narrow check-then-insert race in the new backfill safety net; a real transient email-provider failure would still 500 instead of 503, currently unreachable since Postmark isn't wired up; one cosmetic dead assertion in a new test). All 4 explicitly assessed as not load-bearing and parked with rulings in the SDD ledger rather than triggering a second fix wave, per the skill's process. **Backend suite: 441 passed, 2 skipped, 0 failed, 0 errors.** Full plan (11 tasks + 1 out-of-plan fixture fix + the final review's fix wave) is complete — no further backend work outstanding on this plan. The companion frontend implementation plan remains unexecuted (see `log.md`).

**Clarification confirmed against the frontend plan's assumptions (2026-08-14):** the 503/`NoEmailProviderConfiguredError` path referenced just above is correctly described as "currently unreachable" — verified this is true under the app's actual default config, not just true in principle. `otp_delivery_mode` defaults to `"stub"` and is one setting shared by both channels; in stub mode `create_otp_request` never calls into `EmailProvider` at all (same short-circuit phone's channel already takes), so email's stub behavior is byte-for-byte identical to phone's — OTP generated, stored, and returned in the response's `otp` field, a 200 every time. The 503 only fires if `OTP_DELIVERY_MODE` is deliberately set to a real value (exercised only via explicit test monkeypatching). See `decisions.md`'s matching 2026-08-14 entry for the full trace — the frontend plan needs no special-case error handling for this case as a result.

## 2026-08-17 — `requests` declared as an explicit backend dependency

`backend/app/services/auth/google_oauth.py` imports `google.auth.transport.requests`, which needs the `requests` package — it had only ever been present as `google-auth`'s transitive dependency, never pinned directly in `requirements.txt`. Added `requests>=2.31.0` explicitly (commit `5bb63c3`), verified with a genuinely fresh virtualenv (not the existing dev environment): clean `pip install -r requirements.txt`, then a full `uvicorn` boot with zero `ImportError`s. **Why:** relying on a transitive dependency for something a module directly imports is fragile — a future `google-auth` version could drop or restructure that dependency without warning, silently breaking Google sign-in in a way `pip install` wouldn't catch until runtime.

## 2026-08-17 — Multi-method auth frontend plan: complete, final review clean

All 10 tasks + 1 out-of-plan `App.test.tsx` fix + the final whole-branch review's 1 Critical/6 Important findings, fixed and independently re-verified twice. Full detail in `log.md`'s 2026-08-15–17 entry and `decisions.md`. **Both multi-method-auth plans (backend and frontend) are now fully complete** — the auth remodel started earlier this session is done end to end: Google Sign-In, email+OTP, and phone+OTP all work as equal entry points, backed by the mandatory phone-gate invariant and step-up-only account linking, verified end-to-end against a real running backend with real (pre-existing, non-synthetic) user data.

## 2026-08-17 — Email+password auth backend complete (Superseded)

Replaces email+OTP with email+password (Google and phone+OTP unchanged).
New: `password.py` (bcrypt hashing), `password_reset.py` and
`email_confirmation.py`. Migration `0006_email_password_auth`.
*(Superseded by 2026-08-17/18 reversal below).*

## 2026-08-17/18 — Pure Email-OTP Auth restoration & Password removal

Reversed password auth completely across all backend routes and schema.
Migration `0007_email_otp_signup` and `0008_remove_password_auth`:
- Reactivated `EMAIL_OTP` as the active email auth provider in `AuthIdentity`.
- Removed `password.py`, `password_reset.py`, `email_confirmation.py`, and dropped `password_reset_tokens` / `email_confirmation_tokens` tables.
- Generalized `otp.py` across email and phone channels with SHA-256 hashed 6-digit codes and per-identifier 60s cooldowns.
- Endpoints: `POST /auth/signup/email` (initiates email OTP send), `POST /auth/email-otp/request`, `POST /auth/email-otp/verify` (verifies code, attaches identity or transitions to mandatory phone gate).
- Step-up account linking verified with `peek_pending_matched_user_id` security check against pre-emptive identity takeover.
- Backend suite: 449 passed, 2 skipped, 0 failed.

## 2026-08-19 — CORS Multi-Port Dev Support & Regex Configuration

Updated `backend/app/main.py` `CORSMiddleware`:
- Added `allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"` alongside the standard origin list (`http://localhost:5173`, `http://localhost:5174`, `http://localhost:5175`, `http://localhost:3000`).
- Prevents CORS preflight `OPTIONS` failure when the frontend dev server auto-allocates port 5174 or 5175.
- Automated tests added to `backend/tests/test_health.py` covering multi-port preflight headers.

## 2026-08-24/26 — AMFI TER concurrency lowered to 5; PDF export Allocation section fixed; `commit_off_loop` event-loop fix

`_TER_FETCH_CONCURRENCY` 20→5 (AMFI's TER-page endpoint 429s above that). `AllocationSection.tsx` gained a `printMode` prop (mirroring `BenchmarkSection`'s existing pattern) and `AllocationDonut`/`PieSlice` gained a non-animated static render path, fixing the PDF export's donut/AMC-breakdown bugs. Root-caused a colleague's AMFI TER `ReadTimeout`s to event-loop starvation from a blocking `db.commit()` inside an `async def` (this backend's SQLAlchemy engine is fully synchronous, single worker) — added `commit_off_loop` (`asyncio.to_thread`) and rewired every reachable commit across 8 service files. Full detail: `log.md`.

## 2026-09-02/03 — Compliance-audit remediation: N+1 fix, self-member uniqueness, PAN-based attribution v1

`compute_holdings`'s per-folio `Transaction` query batched into one query across all folios (F7). `DuplicateSelfMemberError` 409 guard added to `create_household_member` (F3, migration 0011). ADR-006's 4 job-entrypoint scripts added (daily NAV refresh, monthly TER, quarterly AAUM, daily benchmark) plus `amfi_aaum_client.refresh_aaum_data` wired to a real caller (F4 piece a — the EventBridge/ECS Terraform itself stays deferred). NAV-unavailable degraded row shipped for holdings/allocation/aggregates (F8) — a held scheme with no obtainable NAV now shows a flagged row instead of silently vanishing. `attribution.py` gained a non-PAN duplicate-person design: same-user cross-household-member dedup via a `(folio_number, amc_name)` signal, plus an advisory-only `detect_cross_account_duplicate` check that never blocks or merges. Round 2 wired this into both parallel import backends (`service.py` and `lifecycle_service.py`) via a shared `enforce_attribution_confirmation` gate.

## 2026-09-10 — Analytics precompute contract; account deletion; import history/delete

`GET /analytics/{scope}` replaces the 14 per-section analytics routes, backed by migrations 0012/0014's precompute-cache tables with cold-start/recompute-generation tracking. Account deletion (5-day grace period, exit survey, household cascade, migration 0013), email/phone change via OTP, import history + delete-import, and several smaller dashboard additions (header XIRR, allocation sort toggle, AMC/asset-class drill-down) shipped as part of the investor 10-item batch.

## 2026-09-12 — Fund Score API fields extended for the card redesign

`FundScoreRow` gained new raw-evidence fields (kept optional/nullable so a stale precompute-cache row missing them entirely — not null — doesn't break the frontend's loose-equality checks). Score itself is unchanged server-side (raw 0-100); the /10 display and reversed tier convention are frontend-only.

## 2026-09-17 — Real email delivery: PostmarkEmailProvider; independent `email_delivery_mode`

First real (non-stub) `EmailProvider` implementation, `PostmarkEmailProvider`, added behind the existing protocol from the 2026-08-14 multi-method-auth design. `email_delivery_mode` split into its own setting, independent of phone/SMS's `otp_delivery_mode` — an autouse test fixture now guards every test against picking up a live local `.env` value for either.

## 2026-09-18 — ADR-004 reopened: PAN persisted encrypted, CAS file retained; attribution rewritten to match by PAN

New `backend/app/services/import_/crypto.py` (AES-256-GCM envelope encryption + HMAC-SHA256 lookup hash for PAN). New local CAS file storage with a 30-day expiry sweep (migration 0015). `ParsedInvestor` now carries the raw PAN through parsing for attribution matching. `attribution.py` rewritten: PAN match within the same household auto-attributes; a PAN already claimed by a different account raises `CrossAccountPanBlockedError`; falls back to folio+AMC matching when the CAS has no PAN; `backfill_pan_if_missing()` captures PAN on first successful match. Wired into both the sync confirm path and the async CAS-upload path. `tests/models/test_no_pan_field.py`'s guard broadened (not removed) to assert PAN only ever lives in the two new encrypted/hashed columns, on every mapped model.

## 2026-09-19 — Cross-account PAN block surfaced as a popup instead of a silent freeze

Family's CAS upload flow previously froze with no explanation when `CrossAccountPanBlockedError` fired; now surfaces an explicit "Import blocked" popup.

## 2026-09-22 — Phone-gate collision fixed; SES email provider added; Postmark's send-failure path hardened

Signup's phone gate no longer silently signs a caller into an unrelated existing account on a phone match — now a 409 "already exists, log in instead," matching email's behavior, checked at `otp/request` time instead of `otp/verify` time. `SesEmailProvider` added behind the existing `EmailProvider` abstraction (IAM-role `boto3` auth, no new secret store). Both Postmark and SES now raise a shared `EmailSendError` on any send failure, caught once per route and mapped to a `502` (was an unhandled `500`); a failed send no longer leaves behind a persisted `OtpRequest` row.

## 2026-09-23 — Postmark provider removed entirely; HTML email templates added

`PostmarkEmailProvider` and its Terraform secrets/variables deleted (SES is now the sole real provider) — a deliberate "don't keep it dormant" simplicity choice, not a cost-driven one (dormant cost would have been $0). Responsive HTML templates added for both the email-OTP-verification and email-OTP-signup emails, with unit tests; a desktop alignment bug in the template fixed the next day.

## 2026-09-24 — PAN attribution moved from Confirm-time to upload-time

`attribution.py` replaced by `backend/app/services/import_/pan_claims.py`. `/imports/parse` now takes `household_member_id` and claims the parsed PAN as *pending* for that member immediately (migration 0016's `pan_pending_until`); conflicts return a 409 (`cross_account_pan_blocked` / `pan_belongs_to_other_member` / `pan_mismatch_for_member`) right after upload rather than at Confirm. `/imports/confirm` only finalizes — no `confirmed_member_override`, no prompts. New `POST /imports/sessions/{id}/discard` releases an abandoned pending claim. `/cas-imports` claims permanently inline. Fix-round findings: the PAN claim was moved to *after* mfapi enrichment so SQLite's write lock isn't held across the network call; a lost unique-index race now retries instead of 500ing. **Known gap, not yet built** (drafted as a plan, no code written): a family CAS statement covering several people is only ever attributed to the *first* folio's PAN holder — `casparser` exposes PAN per-folio but folios carry no holder name, so a multi-person statement silently imports everyone's funds under one member. See `Docs/superpowers/plans/2026-09-24-per-pan-statement-splitting.md`.

## 2026-09-29 — CAS member detection backend (Tasks 1-13; uncommitted at time of writing)

Spec: `Docs/orchestration/cas-member-detection-map.html`. Plan: `Docs/superpowers/plans/2026-09-29-cas-member-detection.md`. Schema: migration `0018` (see `database.md`).

**Import flow changes (`backend/app/api/imports.py`):**
- `POST /imports/parse` now returns a preview listing every person found (`people[]`, `unassigned[]`, name check). Its only write is the pending PAN claim for the self member; `household_member_id` is the upload target. A cross-account PAN can 409 `cross_account_pan_blocked` with the session kept (U7/U8).
- `POST /imports/confirm` accepts `people: [{person_key, name?, include?, scheme_confirmations[], moved_funds[]}]` (plus `session_id`); the old single-member body (`household_member_id` + `scheme_confirmations`) is still accepted for a one-person file. One transaction for the whole file; one recompute claim for the household. An expired/locked session is now 410 `session_expired` (previously 404).
- New session-scoped prompt routes, all plain `def` and returning the refreshed preview: `POST /imports/sessions/{id}/resolve-name`, `/resolve-self`, `/resolve-pan`, `/resolve-same-person`, and `/acknowledge` (a deviation from the spec, see `decisions.md`). `POST /imports/sessions/{id}/discard` unchanged.
- `GET /imports/history` stays a flat list, now with `upload_group_id`, `member_name`, `group_people_count`; the frontend groups by `upload_group_id` (spec deviation F26).
- `DELETE /imports/{import_id}?scope=person|group` (default `person`); response `DeleteImportResponse` gained `removed_member_ids` and `deleted_file`.

**Member routes (`backend/app/api/dashboard.py`):**
- `POST /household-members/{member_id}/details` — unlock (relationship, name, PAN; L1-L8 error codes) and later edits (L9). 409 on PAN conflicts, 422 on validation.
- `POST /household-members/{member_id}/merge-into/{target_id}` — merge a name-only detected member into another; returns `{folios_moved, transactions_dropped}`.
- `DELETE /household-members/{member_id}/portfolio?remove_member=bool` — delete a member's whole portfolio (M17).
- Member-scoped reads and the analytics export/pdf member scope are server-side gated: a locked member answers 403 `member_details_required` (I12).

**`POST /cas-imports`** (`backend/app/api/cas_imports.py`) no longer imports anything; it answers 409 `review_required` so no path skips people detection (M18). Hard-delete file removal lives in the expired-account job `hard_delete_expired_accounts` (via `account_deletion.py`), not in the `/account` route itself; it now also deletes stored CAS files.

**New modules:** `services/import_/{name_match,people,people_resolution,confirm_people,deletion}.py`, `services/dashboard/{member_details,member_merge}.py`, `models/member_history.py`, `db/member_trigger_sql.py`. `pan_claims.py`, `parser.py` (holder-name extraction), `file_storage.py` (group-level PDF sharing/cleanup) and `service.py` extended.

**Verification caveats:** `tests/functional_postgres` never run (no Docker in WSL); holder-name extraction validated only on synthetic CAMS/KFintech lines (no real PDFs on disk).


## 2026-09-30 — Staging QA fixes

- **Auth (`api/auth.py`, `services/auth/schemas.py`):** `OtpRequestBody.flow` ("signup"/"login") and `EmailOtpRequestBody.flow` ("login"). With no `pending_token`, `/auth/otp/request` returns 409 for a registered phone on sign-up and 404 for an unknown phone on login; `/auth/email-otp/request` returns 404 for an unknown email on login. `/auth/otp/verify` with `flow="signup"` and a registered phone is now 409 instead of logging in.
- **`/auth/me`:** `primary_goals: list[PrimaryGoal]` replaces `primary_goal` in `MeResponse` and `UpdateMeBody` (deduped, 1–4 items; **1–6 and the single `primary_goal` removed since 2026-11-03, see the UI round 2 section at the end**); `PATCH` also writes `primary_goal` = first item until migration 0023 (the primary_goal drop).
- **Unlock (`POST /household-members/{id}/details`):** `pan` optional, new `use_detected_pan`; exactly one required, else 422 `invalid_member_details`. `pan_belongs_to_other_member` details gain `source_pan_label`; `can_merge` is also true when the locked source's detected PAN equals the holder's PAN. `merge-into` allows that source too and marks the target's typed PAN verified.
- **People resolution (`people_resolution.py`, `service.py`, `confirm_people.py`):** `find_member_by_exact_name` (PAN-less person → one exact-name member, `PersonPlan.matched_by_name`), `find_name_only_member` + `has_no_pan` (PAN person → name-only member, asked via `SamePersonPrompt` with new `kind` / `member_fund_count` / `statement_name`). `resolve-same-person` "Yes" links a locked name-only member (detected PAN written at Confirm) or claims a pending PAN on an unlocked one. `_resolve_member` repeats the exact-name lookup at Confirm.
- **Parser / confirm:** `ParseResult.statement_from` / `statement_to` from casparser's `statement_period` (`parse_statement_date`); every `Import` row now gets `statement_from_date` / `statement_to_date`.
- **Tests:** the fixture-PDF tests read `UNIFOLIO_QA_FIXTURES` (default `Docs/orchestration/qa-fixtures/synthetic-cas`) and skip when the PDFs aren't on disk.
- **Final-review fixes:** `find_member_by_exact_name` / `find_name_only_member` exclude `relationship = self`; `_advance` lets the upload target replace a `matched_by_name` plan; `_confirm_claimed` raises `ConfirmInvalidError` if a locked member's detected PAN differs from the linked person's PAN; `parse_statement_date` (and 0020's copy) accept ISO datetimes. Four new synthetic route tests cover 5B without the fixture PDFs.


## 2026-10-01 — Consent, onboarding and profile changes (uncommitted, awaiting review)

- **No new secret.** `consent_records.ip_hmac` uses a key derived from `PAN_LOOKUP_PEPPER` (`HMAC-SHA256(pepper, "unifolio/consent-ip-hmac/v1")`, `app/services/legal/consent.py`), so staging needs no Secrets Manager/Terraform change. (An earlier draft used a separate `CONSENT_IP_HMAC_KEY`; dropped 2026-10-01.) Test-only setting `legacy_unflowed_phone_signup`.
- **Legal (`app/services/legal/{registry,consent}.py`, placeholder texts in `documents/*.md`; versions `tos-placeholder-2026-10-01`, `privacy-placeholder-2026-10-01`, `pan-disclaimer-placeholder-2026-10-01`):** `GET /legal/documents`, `POST /legal/consents` (re-consent), `GET /legal/consents/me`.
- **Consent enforcement:** sign-up bodies (phone, email, Google) take `accepted_documents`; missing/stale → 422 `consent_required`. A flow-less phone sign-up is 400 `flow_required` (unless `legacy_unflowed_phone_signup`). Upload takes form field `pan_disclaimer_version` and header `X-Upload-Surface` (`onboarding_upload` / `import_upload` / `mobile_upload`; default `import_upload`); CAMS request body takes `pan_disclaimer_version`; both 422 `consent_required` when stale. `/auth/reactivate` requires `accepted_documents`. Scheduling account deletion writes `withdrawn` rows; consent rows are never updated or deleted by app code.
- **`/auth/me`:** gains `self_name` and `consent_outdated` (documents needing re-consent). Name is saved at the onboarding name step (self member created then; provisional rename on re-submit, replaced by the CAS name later — QA). Frontend `resumeStep` in `OnboardingFlow` decides where an unfinished user resumes.
- **Members — name and PAN come from the CAS:** `POST /household-members/{id}/details` is unlock-only: relationship, plus PAN only when the statement carried none (QC); 422 `field_not_editable` for anything else, name edits included (`name_not_editable` comes only from the people-popup/confirm path). New `PATCH /household-members/{id}` edits relationship/phone/email only. `plan_member_name_update` (`people_resolution.py`) applies the statement name; resolve-name uses the statement name.
- **Scripts:** `backend/scripts/report_onboarding_goals.py` (goal report; "Why choose? All of it." is a UI shortcut that stores all 4 goals — Q7), `backend/scripts/consent_trail.py` (print a user's consent rows).
- **OTP email:** logo removed, green text instead of a highlight.
- **Verification caveats:** `functional_postgres` tests not run (no Postgres); family-CAS fixture-backed tests skip (fixtures absent).

## 2026-10-01 — Member profile completion (replaces the detected-member lock)

Plan `Docs/superpowers/plans/2026-10-01-member-profile-completion.md`; spec `Docs/orchestration/member-profile-completion-map.html`. Built subagent-driven in 10 tasks (Tasks 1-2 committed as `0a0152a`..`3a4852e`; the rest uncommitted at the time of writing).

- **New route:** `PUT /household-members/{id}/profile` (plain `def`, `member_profile.py`: `MemberProfileRequest`, `save_member_profile`). Optional name, PAN, relationship, phone, email. 422 `pan_required` (nothing written) when the member has no PAN of any kind and none is typed; 409 on a duplicate PAN with `can_merge` (merge only for `origin=cas_detected` sources); a PAN another account holds is saved as `pan_conflict`, not rejected. Self: phone/email read-only (from `users`), relationship fixed, only the name editable.
- **Removed:** `POST /household-members/{id}/details` and `PATCH /household-members/{id}` (`member_update.py` deleted, `complete_member_details` and `MemberLockReason` gone); the 403 `member_details_required` read gate (`require_unlocked_member` replaced by `require_member`, 404 only); the import prompts tied to the lock.
- **Response shape:** `HouseholdMemberResponse` drops `lock_reason`, `details_required`, `pan_on_statement`; gains `missing_profile_fields`, `completion_percent` (5 fields x 20%, computed on read, `profile_completion.py`), `pan_editable`, `pan_conflict`, `removed_with_last_import`. `GET /household-members` runs `refresh_pan_conflicts` (promotes a released other-account PAN, survives a lost unique-index race).
- **Import:** Confirm saves each detected member's name and PAN through `store_detected_pan` (same encryption/columns as Self's); no upload-time PAN reservation for non-Self members (Add data included), so an other-account PAN starts the review and becomes `pan_conflict`. A popup-edited name (`name_source=user_edited`) follows the normal CAS name rules on later imports. Deleting a detected member's last import keeps the member once it has profile data.
- **Verification caveats:** migration 0023's Postgres paths unverified (`functional_postgres` skipped, no `TEST_DATABASE_URL`); run before deploy. Not deployed.


## 2026-10-06 — CAS import fixes: backend changes (migrations 0025-0029)

Plan: `Docs/superpowers/plans/2026-10-06-cas-import-fixes-00-index.md` (phases p1-p7); baseline `Docs/orchestration/2026-10-06-cas-import-baseline.md`. Schema detail is in `database.md`; this entry covers services only.

- **Row semantics:** `app/services/lot_rules.py` is the single place saying how each `TransactionType` changes lots (adding/selling/consuming sets; gifts at NAV, bonus and segregation at zero cost; gift-out and reversal consume units without a realised gain). Holdings, opening-balance cost and parse-time conversion cost all replay through it. New types `reversal`, `gift_in`, `gift_out`, `bonus`; `TransactionOrigin` (`cas_row`/`cas_opening`/`manual`) and `CostSource` enums.
- **Import:** `import_/identify.py` identifies each CAS fund against the AMFI master (by ISIN or reinvest ISIN, with NAV verification, sibling-NAV and casparser-code fallbacks; closed funds become `cas_only` schemes) and `classify_plan` sets folio plan and `plan_verified`. `import_/opening_restore.py` rebuilds a folio's CAS opening balance from the remaining confirmed imports after a delete (earliest-statement rule; offline, NAV cache only) and exposes `normalise_cas_openings`. `import_/preview_store.py` persists the review session encrypted in `imports.preview_state` (status `previewing`, claimed as `processing` on confirm) so it survives deploys and the nightly stop; `discard_member_reviews` releases claims when a member is removed. `import_/reconciliation.py` computes, on read and read-only, our units vs the CAS closing units per folio from `raw_parser_output` (Import health, staging only). Confirm matches rows by `balance_units`/`occurrence` (twin same-day rows), folios by `folio_key`, and records every import that held a row in `transaction_imports`; import deletion removes only rows no other import holds.
- **Dashboard:** `dashboard/snapshots.py` builds monthly history in one FIFO pass over bulk-loaded NAV history (not per-month queries), writes `invested_value`, flags `is_partial`/`missing_scheme_ids` when a held scheme has no NAV yet, and tags rows with `data_version` (latest confirmed import `confirmed_at`, epoch ms); `get_snapshots` rebuilds when absent, stale, behind the last completed month, or partial. A 0 NAV is valued as 0. `dashboard/sip.py` works on monthly SIP series keyed by exact amount (twins stay parallel); a series is stopped after more than 3 missed monthly instalments, counted against the folio's latest confirmed statement end (today only as fallback), derived per request.
- **Scheme master:** `analytics/scheme_master.py` + `scripts/jobs/refresh_scheme_master_daily.py` refresh `schemes` from AMFI `NAVAll` daily (insert/update/deactivate; historical and CAS-only identities preserved; aborts via `MasterRefreshAborted` on a bad feed).
- **Backfill:** `scripts/reclassify_folio_plans.py [--dry-run]` (kept-data environments only; staging default is a wipe via `scripts/clean-staging-db.sh`) reclassifies folio plans from the scheme, turns legacy zero-amount `purchase` bonus rows into `bonus`, invalidates snapshots and caches, and lists members needing a re-upload.
- **Not verified on Postgres:** migrations 0025-0029 and the partitioned-table paths need a staging/`functional_postgres` run.

## 2026-10-08 — Analytics speed fix and stamp duty (migrations 0031, 0032)

- **TER:** `analytics/ter.py` and `scorer.py` only read `scheme_ter`. `analytics/amfi_ter_client.py`: `refresh_ter(db, month=None) -> TerRefreshResult` (success, month, schemes, matched, no_match, new_links, seconds) and the bool wrapper `refresh_ter_data`; links each Direct/Regular scheme once to `NSDLSchemeCode` by `_compact_key` (exact, parentheses kept), never relinks a manual link, joins every month by code (latest-dated row per code), clears an unlinked scheme's month row, and rejects a feed with no codes before writing.
- **Jobs:** `scripts/jobs/refresh_ter_daily.py [--month MM-YYYY]` replaces `refresh_ter_monthly.py` (schedule `ter-daily`, 06:20 IST). `refresh_nav_daily.py` also warms every held category's peers (one failing category is rolled back and skipped).
- **Analytics runs:** `_STALE_RECOMPUTE_CEILING = 15 min`, `started_at` refreshed after every section; `nse_indices_client.ensure_index_history_fresh(..., fresh_within=4 days)` (the benchmark job passes `timedelta(0)`); `dashboard/nav.warm_nav_history` skips a peer whose response can't be read.
- **Stamp duty:** `NormalizedTransaction.stamp_duty`, `parser._attach_stamp_duty`, `STAMPED_TYPES`, `STAMP_DUTY_RATE`; `confirm_people` writes it and fills it on a matched row; `opening_restore` carries it; `lot_rules.cost_per_unit()` in holdings, opening balance (×2) and the parser's conversion cost; `lot_rules.paid_amount()` in dashboard XIRR, the benchmark and cash flow.

## 2026-10-10 — Attribute 04: fund-manager allocation

- **Model:** `SchemeFundManager` (`scheme_fund_managers`, migration 0035): one row per scheme × manager × `reference_period` (month), `role`, `sequence_order`, `managing_since_raw` + parsed `managing_since`, `match_method`/`match_confidence`. Job and manual imports write the same rows (the AMC's registry kind says which).
- **Sources:** `analytics/fund_manager_resolvers.py` — `AMC_RESOLVERS` keyed by NAVAll `amc_name`: `ResolverKind` (STATIC_LINK / JSON_API / MANUAL), `layout`, `documents` (several files a month), `as_on_pattern`, `needs_boxes`, `min_schemes`, and a `note` with the evidence. `layout=None` = off.
- **Readers:** `analytics/fund_manager_layouts.py` — `LAYOUTS[layout]` returns `SchemePage(heading, managers, isins, category)` (or a list for multi-scheme pages); word-box readers get `Word = (x0, y0, x1, y1, text)`.
- **Fetch/import:** `analytics/amfi_factsheet_client.py` — `_static_link_candidates` / `_json_api_candidates` (per-AMC branches), `_resolve_and_read`, `looks_like_current_factsheet` (≥ `min_schemes` pages + an "as on" date within 45 days, whole file), `match_scheme_page` / `match_scheme_families`, `import_pages` (merge per fund across pages/files, write once), `upsert_scheme_fund_managers`, `refresh_fund_managers` (one AMC failing logs `FUND_MANAGER_ALERT amc=… reason=… detail=…` and the loop continues). `extract_page_text` / `extract_page_words` close every PDFium handle (10 Oct leak fix).
- **Aggregation:** `analytics/fund_manager_allocation.py` — household cards (one row per fund with the combined value; card role only when all funds agree), latest month per scheme, nothing older than 3 periods; analytics section `fund_manager`.
- **Jobs/scripts:** `scripts/jobs/refresh_fund_managers_monthly.py` (schedule `fund-managers-monthly`, 06:00 IST on the 10th, 2 GB); `scripts/jobs/import_manual_fund_managers.py --amc "…" --pdf … [--pdf …]` (MANUAL AMCs only; refuses a stale/wrong file before writing; prints `matched=`).

## 2026-10-10 — Sub-project 1: attributes 14, 12, 09, 11

- **A14:** `analytics/investment_withdrawal.py` → `InvestmentWithdrawalResult` (buckets by period, SIP summary, `gifts_net`); section `investment_withdrawal`. Frontend `components/ui/charts/bar-chart.tsx` (visx, `MIN_SLOT = 12`).
- **A12:** `BenchmarkReturnType` (`price`/`tri`) on `BenchmarkIndexHistory`; `nse_indices_client._fetch_tri_history`, `ensure_index_history_fresh(..., return_type=...)`, `get_index_level_on_or_before(..., return_type=...)`; `scripts/jobs/refresh_benchmark_daily.py` fetches TRI from 1990 + price for 10 years; benchmark comparisons read TRI only.
- **A09:** `analytics/fund_ranking.py` (`compute_fund_ranking`, `compute_portfolio_ranking`, `get_aggregate_fund_ranking`; weights from the `ranking_weights` singleton); `scheme_universe.canonical_category`, `get_category_peers` (one series per fund), live-fund rule (NAV within 30 days); `GET /analytics/funds/{scheme_id}/ranking`; Scorer scores against the same peer set (`_peer_cache_key`).
- **A11:** `analytics/scenario_asset_class.py` (`underlying_asset_class`: Equity, Index/ETF, Gold, Silver, Overseas, Debt-short, Debt-long, Hybrid, Other), `analytics/scenario_engine.py` (`compute_scenario_results`, serving `get_scenario_result_for_household`, proxies, benchmarks, quick stats), `api/scenarios.py` (`GET /scenarios`, `GET /scenarios/{id}/results`, household-scoped, hypotheticals behind `settings.scenario_hypotheticals_enabled`), `scripts/jobs/backfill_scheme_nav_history.py` (one-off, resumable, batches of 150, aborts over 25% failures), `scripts/compute_all_scenarios.py` (one-off, rerunnable), `refresh_nav_daily.py` recomputes ongoing scenarios.

## 2026-10-20 — Analytics UX fixes (plan `Docs/superpowers/plans/2026-10-19-analytics-ux-fixes-plan.md`)

All new payload fields have defaults, so analytics sections stored before this change still load.
- **Investment & Withdrawal:** `lot_rules.is_conversion_description` (shared with the CAS parser's `_is_conversion`); `analytics/investment_withdrawal.direction_for(txn)` → `opening | reversal | invested | withdrawn | switched_in | switched_out | None` (merger/face-value switches → None; GIFT/BONUS/STT/STAMP_DUTY/MISC/SEGREGATION/DIVIDEND_REINVEST → None); buckets gain `switched_in/switched_out`; result gains `total_switched_in/out`, `switch_count` (max of in/out legs), `opening_holdings`; `total_invested = Σ bucket invested + opening_holdings`.
- **Rankings:** `category_ranking._category_returns_detailed` (shared per-day, 15-minute cache keyed `("peers", category, plan)`; `_category_returns` is a projection of it; Fund Ranking reads the same cache so both sections agree); `PeriodReturn {fund_return, category_avg, peers}`; `CategoryRankRow.periods/plan_type`, `FundRankingRow.horizons/plan_type`; `category_period_averages`. `scheme_rankings` unchanged.
- **Fund managers:** `fund_manager_allocation._split_equally` (shares rounded down to the paisa, remainder to the first manager); each fund's combined value is rounded half-up to the paisa once, before the split; groups by (manager, AMC); `ManagerGroup.amc_name/percentage`; summary `portfolio_value/covered_value/covered_percentage` (denominator is the whole portfolio).
- **TER:** `FundTerRow`; `WeightedTerSummary.cost_1y/3y/5y` (per-fund half-up, 3y/5y = multiples of the rounded yearly cost, totals = sum of rows) and `funds` (portfolio level only).
- **History:** `dashboard/snapshots.py` — `value_month` (shared per-folio valuation; a fund with no price on the month-end adds neither value nor cost), `_prepare_months(..., warm, through)`, `_walk_months`; new read-only endpoints `GET /household-members/{member_id}/snapshots/{month}` and `GET /household/aggregate/snapshots/{month}` returning `MonthDetail` (`change` and `market_movement` nullable; `change = new_money + opening_holdings + switches_net + gifts_net + market_movement`); 404 for a month that is not a month-end / after the last completed month / before the history starts, 422 for a malformed date, ownership checked first. A click never reads, rewrites or warms stored snapshots (months derived from the transactions). Timing: `scripts/measure_month_detail.py`; harness `test_month_detail_timing.py` (46-fund synthetic family, SQLite: aggregate median 879 ms).
- **Scenarios:** migration `0042` (US-Iran Shock ends 2026-04-01, Partial recovery ends 2026-07-07); `scripts/diagnose_duplicate_scenarios.py`, `scripts/dedupe_scenarios.py` (dry run by default; `--apply` refuses a group where a copy to remove holds more phases or assumptions than the kept one); migration `0043` (partial unique index on top-level names; refuses to run while duplicates exist). After `0042`, run `python scripts/compute_all_scenarios.py` (the daily NAV job only recomputes `is_ongoing` scenarios).




## 2026-10-28 — Individual Fund page backend and the ledger `scheme_id` (no migration, head stays 0046)

- **Individual Fund page (PR #31 `bca5298e`, register C177):** 17 read-only GET routes under `/fund-page/{scheme_id}` (Overview, Insights, Overlap and their supporting series), 35 golden fixtures in `backend/tests/fixtures/fund/`, a synthetic gate and a staging measurement mode in `scripts/measure_fund_page_staging.py`. No migration. Review fixes worth knowing: the peer cache key now includes the scheme id for fund-specific kinds (rolling returns, period returns, calendar years, scatter, series 'All', category returns whose since-inception column starts at the scheme's own first NAV), and the cache day and the fund score follow the request date in IST, not the real UTC date. The five-year insight uses the real 5Y return against `category['5Y']`. `GET /summary` keeps its live NAV fetch (decision D2). The Insights text takes its overlap figure from the stored analytics overlap section (`overlap_pairs_from_stored`) while the Overlap tab computes live (`compute_fund_pair_overlap`): a fixture seed difference shows 35% vs 18% in the goldens; to be checked on real staging data (register L23 BA4).
- **BE1 (PR #35 `4cdf12a9`, register C183):** `InvestmentWithdrawalEntry` (in `schemas.py`, built in `investment_withdrawal.py`) gains an optional `scheme_id`, so the Transactions ledger can link a fund name to its fund page. Additive and nullable on the wire, no migration. Tests: ledger 43, api + home + dashboard 1107 passed / 4 skipped, analytics 2464 passed (plus the 5 known pre-existing Bandhan failures). The front-end type carries the field; the Ledger names stay plain text until IF-E2.
## 2026-11-03 — Change requests release: backend additions (no frontend)

- **Head of Family** (`services/auth/head_change.py`, `head_eligibility.py`, `head_labels.py`, `head_change_consent.py`, `contact_change_events.py`; routes in `api/auth.py`): `GET /auth/head-change/eligibility`, `POST start-code | start | verify | resend | cancel | complete`, `GET pending`, `GET preview`, `POST undo` (no session), `POST /auth/contact-change/reverse` (no session); `/auth/me` gains `head_member_id`, `head_change_pending`, `consent_outdated_reason`. `get_data_user` (in `services/auth/session.py`) guards the ten data routers. `create_session(..., presented_identity_id=)` and `require_session_still_active` close the sign-in races. `undo_window_open_until` blocks account deletion during the window; `member_in_recent_head_change` blocks removing or merging a member of a recent change.
- **Analytics:** `valuation.py` (60 percent rule, `unavailable_reason`), `category_ranking.py` (size-weighted average, `weighting`, `funds_without_size`), `performance_ranking.py` (`is_index_fund` in `scheme_universe.py`), benchmark: `benchmark_selection.py` (the one ordered choice with the closest and category tables), `benchmark_registry.py` (79 indices), `benchmark_names.py`, readers for UTI and Groww in `benchmark_layouts.py` and `fund_valuation_layouts.py`.
- **Jobs and scripts:** `scripts/jobs/refresh_filings_book_value.py` (NSE filings, weekly, about 19 minutes first run, stops on 401/403/429), `scripts/benchmark_none_report.py` (read-only counts of funds by benchmark label), the daily benchmark job now fetches 87 series.
- **Tests:** at the last full runs the backend suite had 5,309 passed and 16 failing for unrelated reasons (15 in `tests/scripts/test_refresh_news.py` and one `test_fund_valuation_layouts` case, all also failing on the untouched earlier branch); the whole frontend suite 5,330 passed.

## 2026-11-04 — UI round 2: backend changes (branch `ui-round-2`; Alembic head 0053)

Built test-first, review gates run, all additive for old clients (a response without a new field renders as before). Handoffs and logs: `Docs/orchestration/ui-s*-handoff.md`, `delegation-log.md`, `ui-run-log.md`.

- **Home greeting (task 1.1):** `_display_name(db, user_id, ctx)` in `api/home.py` follows the selected member (the head's first name in the family view).
- **Home allocation funds (2.1):** every live class row gains `funds: [{scheme_id, name, value, share_of_class}]` (`ClassFund` / `ClassFundOut`, default `[]`), largest first. Analytics source: read from the stored `as_disclosed.classes[].funds` (an older stored section without funds returns `[]`, no recompute); dashboard-buckets source: grouped from the scoped holdings. **Partial coverage:** the known funds are rebased only to the disclosed part of their class and `share_of_class` is value / the whole class value (largest-remainder, never above the disclosed percentage or 100.00), so a class's shares can total **less than 100.00**; the remainder is implied (class value minus the funds' sum), never a fund. `covered_value` is quantised to whole cents, rounding down.
- **New funds after an upload (2.3, 2.4):** `services/import_/new_funds.py` (`find_new_funds`: a scheme is new for a member only if none of their other imports holds a transaction of it; `invested_amount` sums purchases, SIPs and switch-ins and is **not** netted for redemptions; the transaction list is capped at 20, newest first; `NewFundOut` / `NewFundTxOut`, amounts as strings, type values lowercase such as `purchase_sip`). `PersonConfirmResult` gains `new_funds` and `created` on each `people[]` item of `POST /imports/confirm`. `GET /imports/{import_id}/new-funds` (404 for another user's import; `[]` for a sign-up import). The upload surface (`x-upload-surface`) is validated at parse and stored in the import session; an onboarding upload returns no new funds and runs no query. A sign-up import is one uploaded before `onboarding_completed_at` (or while onboarding is incomplete). **`Import.uploaded_at` is now the parse-time `session["created_at"]`; `confirmed_at` stays the confirmation time** (so an onboarding upload confirmed after onboarding completes elsewhere is still a sign-up import).
- **Add as family member (3.1, 3.2):** `resolve_add_as_family` and `POST /imports/sessions/{session_id}/resolve-add-as-family` (no body; the same preview or 409 shapes). The account holder (the self member) is never renamed, re-PANed or given the statement's funds; people in the file become new members with `created=true`. **Guard:** if a statement person's PAN is held by the account holder, pending from another open upload or permanently, the choice is refused before confirmation with the existing 409 `pan_belongs_to_other_member` (two messages: pending "Finish or discard the other upload before trying again", permanent "Upload a different file"), checked again in confirmation planning. Production code never reads `household_members.is_head`. `resolve-name` is kept for old clients. A later own-file upload by the account holder matches the self member by name (a variant name gets the automatic name update, because a typed name is provisional, owner decision 2026-11-03).
- **Returns benchmark label (4.1):** `ReturnsResponse.benchmark_label` (the index's plain name, e.g. `Nifty 500`; null when no index is chosen), both modes.
- **Six life goals (5.1, 5.2):** `PrimaryGoal` has six members; `UpdateMeBody.primary_goals` takes 1 to 6 unique codes (`MAX_GOALS = 6`, "Pick between 1 and 6 goals."); an old code or an empty list is 422; a legacy `primary_goal` key in a body is ignored; `null` leaves goals unchanged; `report_onboarding_goals.py` reports `picked_all` instead of `all_four`. Migration 0053 (see `database.md`).
- **Sign-up notice flag (S6, Q71):** `POST /auth/contact-change/verify` emails the "changed" notice only when `onboarding_completed_at` is set; the event, the 7-day cooling-off and the response are unchanged.
- **No new routes for the S6 front end:** every call it makes already existed. A confirmed PDF import is saved with status `confirmed` (not `import_successful`), which the resume rule must count.
- **Checks:** full backend suite with Postgres on the merged head `1aad77c2`: 5755 passed, 5 failed (known, they read an untracked `backend/.cache/amfi_navall/nav_all.txt`), 6 skipped. Synthetic CAS gate 85 of 88: the three failures are older than this round (`Docs/investigations/2026-11-03-p20-opening-cost-convention-gate-failure.md`, parked in `DEFERRED_FEATURES.md`). Home timing within noise of the start commit.

## 2026-11-06 - QA fixes: refusal bodies in India time, new head change email templates (no migration)

- **New helper** `app/core/time_format.py`: `format_ist_date` (`12 Nov 2026`) and `format_ist_datetime` (`6 Nov 2026, 3:33 PM IST`); a naive datetime is read as UTC.
- **Member removal refusal** (`DELETE /household-members/{id}/portfolio?remove_member=true`) is still `409`, now `{code: "member_in_recent_head_change", message, available_after}`. The message names the date the 7-day lock ends in India time. `member_head_change_lock_until(db, member_id)` (in `head_change.py`) returns that moment (UTC, aware) or `None`; `member_in_recent_head_change` is now defined as "that is not None". `MemberRemovalBlockedError(available_after)` carries it.
- **Account deletion refusal** (`POST /auth/account-deletion` during the 24-hour undo window) was a plain string with a UTC time; it is now `409 {code: "head_change_undo_window", message, available_after}` with the close time in IST. Other 409s of that route (already scheduled) are unchanged plain strings.
- **Emails** (`email_templates.py`): `head_changed_email` is replaced by `head_changed_for_new_head_email` and `head_changed_for_old_head_email`; `head_change_undo_email(*, undo_url, valid_until)` now has a green button (inline styles, because the shared header is pinned by a hash test for the sign-in email), the plain link under it and "Valid until ... IST". The old head's notice names the second email. Same three emails, same order, same recipients, same token and link; the link is still only in the undo email, only to the previous head's own addresses.

## 2026-12-10/11 - Gold and Real Estate program (branch `batch/gre`; Alembic 0085 to 0096, head `0096_gre_reminder_state`)

- **New tables** (detail in `database.md`): the asset spine (`assets`, `asset_owners`, `asset_cash_flows`, `asset_valuations`, `asset_liabilities`, `liability_balances`, `gold_details`, `property_details`, `property_recurring_items`, `property_reference_values`), metals (`metal_rates`, `metal_rate_anchors`, `gold_etf_backing`, `metal_rate_calibrations`), `price_index_series`, `pin_directory`, `stamp_duty_rules`, `rr_rates`, `sgb_series`, `scheme_corporate_actions`, `asset_reminder_state`.
- **Routes** (new modules `api/gold.py`, `api/real_estate.py`, `api/assets.py`, `api/metals.py`, `api/places.py`, `api/networth.py`, all mounted in `main.py`): `/gold/*` (dashboard, holdings, price override, payment correction, reminders, past, SGB series, benchmark, quick capture, rough prompts and refine, locker, schemes, splits and admin-only split confirm); `/real-estate/*` (dashboard, estimate, stamp duty, properties, valuations, growth, loan, rent and rent check, Ready Reckoner, reminders, past, duplicates), `/loans/solve`, `/assets/quick-capture`, `/assets/reminder-settings`; `/assets/consent` and `/assets/data-sources`; `/metals/rates`; `/places/pin/{pin}`. Gold and metals routes sit behind the `gold` flag, real-estate and places behind `real_estate` (`services/assets/flag_gate.py`); both flags and `assets.minors_enabled` are sent to the front end through `/me`. Home and Investments gained net worth aggregation (`api/home.py`, `services/home/allocation.py`); gold funds are no longer double counted.
- **Jobs** (`backend/scripts/jobs/`, cron lines in `deploy/leapswitch/crontab.leapswitch`): `refresh_metal_rates_daily.py` (07:00), `asset_reminders_daily.py` (08:00), `load_sgb_notices.py` (weekly, Monday 07:00), `refresh_pin_directory_monthly.py` (1st, 07:00); one-off loaders `load_rr_delhi.py`, `load_sgb_series.py`, `load_price_index.py`. Reference data lives in `backend/data/` (now mounted read-only into the migrate container in `docker-compose.yml`); `clean-db.sh` clears the asset tables first.
- **Other:** four notification kinds (`sgb_maturity`, `asset_value_stale`, `rent_renewal`, `loan_balance_stale`), consent purpose and document type `asset_tracking`, platform-wide reminder cap.

---

## Catch-up entry, 18 Dec 2026: backend surface as of `36a7d8f1`

*Added by the documentation refresh. This file previously stopped around November. Detailed change history after that lives in `log.md`, `decisions.md` and the dated records in `Docs/orchestration/`. Authoritative catalogues: `Docs/API-Reference.md` (routes), `Docs/PRDs/Database-Schema-Unifolio.md` (tables), `Docs/Background-Jobs-Reference.md` (jobs), `Docs/Configuration-Reference.md` (settings).*

- **Service packages** under `backend/app/services/`: `admin`, `analytics`, `assets`, `auth`, `classifier_overrides.py`, `contacts`, `dashboard`, `events`, `explore`, `export`, `folio_health`, `freshness.py`, `freshness_reminders.py`, `freshness_schemas.py`, `fund_classification.py`, `fund_page`, `fund_status.py`, `gold`, `home`, `import_`, `journal`, `legal`, `lot_rules.py`, `metals`, `metrics`, `mfc_quota.py`, `networth`, `news`, `notifications`, `ops`, `places`, `real_estate`, `reports`, `search`, `segregation.py`, `settings.py`, `source_watch`, `stored_objects`, `tax`, `vault`.
- **Routes by router group** (413 total): `admin` 96, `journal` 35, `explore` 34, `vault` 30, `auth` 24, `real_estate` 23, `dashboard` 22, `gold` 18, `fund_page` 16, `contacts` 14, `home` 12, `imports` 12, `cas_imports` 10, `notifications` 9, `reports` 7, `portfolio` 6, `analytics` 5, `assets` 4, `export` 4, `what_if` 4, `folio_health` 3, `legal` 3, `tax_gains` 3, `dev_health` 2, `fund_xray` 2, `home_news` 2, `portfolio_insights` 2, `reminders` 2, `scenarios` 2, `tax_profiles` 2, `freshness` 1, `metals` 1, `places` 1, `search` 1, `site_banner` 1.
- **Added since November** (see the PRD of each): Explore and Debt Explorer, Fund Scorer V2 (V1 retired in 0097), Gold and Real Estate, Vault and statement inboxes, Tax (gains, profiles, rules), Journal, notifications and reminders, folio health and contacts, PDF export and reports, admin console and job registry, runtime settings and flags, stored analytics sections with a recompute worker.

## 2026-12-24 - Load times and stopped SIPs (branch `batch/lt-int`; Alembic head `0103_page_speed`)

- **Prices (LT-1):** Overview, analytics and distributor views read saved prices; only a fund without any saved price is fetched live.
- **XIRR (LT-2):** one calculator, `services/analytics/xirr.py` (`xirr_fast.py` is deleted). Its old answers are kept as fixed samples in `tests/services/analytics/fixtures/xirr_old_answers.json`.
- **Analytics rebuild (LT-4):** index history is read once per rebuild; member totals (LT-5): `GET /household/aggregate/portfolio-summary` gains `member_totals` (`[{id, value}]`, null for one member).
- **Value history (LT-6):** a finished history is reused; a month marked incomplete is worked out again once its price arrives.
- **Page speed (LT-12):** `services/admin/page_speed.py` counts request times per route pattern, in memory, written about once a minute; `GET /admin/api/page-speed`; setting `page_speed_enabled` (default on).
- **SIPs:** `services/dashboard/sip.py` follows each SIP (`sip_streams`, `statement_date`, `is_stopped`); `SipMonthlyRow.expected` is new. The Journal (`services/events/generators.py`) uses the same date and limit.
- **Web server:** `deploy/leapswitch/Caddyfile` compresses API replies and keeps hashed files for a year; a missing file answers 404.

## Rule Radar (26 Dec 2026)

- **Watcher:** `services/reg_watch/` (`sources` pages and links, `read` download and dates, `match` words, `impact_map` areas, `poll`, `mail`, `deadlines`, `admin`, `copy_text`). Jobs `reg-watch-poll` (every 2 hours, 07:05 to 23:05) and `reg-watch-weekly` (Friday). The first run saves everything and mails nothing. A Postgres advisory lock (710401) lets only one run in.
- **Routes:** `GET /admin/api/radar`, `GET /admin/api/radar/{id}`, `POST .../{id}/decision`, `POST /admin/api/radar/check-now`; permissions `radar.view` (owner, ops, support) and `radar.triage` (owner). `/me` gains `counts.radar`.
- **Reminders:** keys `radar-date-*` (eight fixed dates) and `radar-item-<id>-<deadline>-<days>`; the first line of the message is the subject.
- **Jobs that read outside files** (fund size, expense ratios, SGB notices, contacts, fund categories) end with an error when a file has no usable data; expense ratios keep the saved ones when a run would clear more than half. Every job in the catalogue must have a broken-file test or a reason (`tests/scripts/broken_files.py`).
- **Arrived today:** `services/intake/arrivals.py`, job `amc-arrivals-daily` (09:20, days 1 to 25); both AMC jobs record `arrived`.
- **Imports:** stamp duty rate by date from the settings, not fixed in code; the category "Life Cycle" is recognised.

## Mira (being built, off by its flag, 29 Dec 2026)

- **Permission:** `services/mira/status.py`. `GET /mira/consent-texts` gives the published texts in the user's language (body `text`, Hindi `text_hi`, first line = title). `PUT /mira/consent` takes the `version` that was shown and refuses an old one. `offer` in the status lists voice or pictures that are switched on and published but not agreed.
- **Preferences:** `saved_chats_days` (0 switches off and deletes the chats) and `remember_facts`.
- **Jobs:** `services/mira/jobs/` (engine, recipes, encrypted drafts, Undo), routes under `/mira/jobs`. Nothing is saved without a Yes. The import confirm and delete functions take `before_commit`, so that the save and the end of the job are one transaction; the pages call them without it. Slow work after a save runs after the answer (`BackgroundTasks`), each part on its own. `mira-jobs-expire` (every 15 minutes) deletes drafts and files that waited 24 hours.
- **New delete routes, live:** `DELETE /gold/holdings/{id}` and `DELETE /real-estate/properties/{id}`, 204, or 404 for anything not one's own.
- **What leaves my account:** `services/mira/outgoings.py`, sheet `month`, `GET/POST/DELETE /mira/outgoings`; typed payments are encrypted. **Explainers:** content kind `mira_explainer`, only published ones are read (`services/mira/library.py`).
- **Why it moved:** `services/mira/detective/**` and skill `explain.why_moved`; stored prices only, saves nothing. **Money map:** `services/mira/money_map.py`, which holdings a public event touches.
- **Mira, 30 December (off):** `/mira/order-check`, `/mira/pitches`, `/mira/promises`, `/mira/points`, `/mira/voice`, `/mira/speak`; jobs `papers` and `holdings`; container `mira-voice` (compose profile `mira`, internal network only, setting `mira_voice_url`).
- **Mira, 30 December, second part (off):** `/mira/goals`, `/mira/lives` (1,000 lives from stored monthly returns), `/mira/threads`, `/mira/memories`, `/mira/watches` (own reminders too), `/admin/mira` (permissions `mira.view`, `mira.manage`); script `app/scripts/mira_nightly.py`, not scheduled yet. `compute_investment_withdrawal(..., stored_only=True)` reads without fetching prices; `ter.py` can also give the cost gap for regular plans.
- **Notices:** kinds `mira_watch` and `personal_reminder` (migration 0111). The person's own words show in the app, never in an email. Settings lists the two only while Mira is on for the account. `sale_over_holding` of the what-if sale now says which units are locked or pledged.
- **Mira, 31 December (off):** `mira-nightly` runs at 01:45. The day-change watch uses Home's own change without a benchmark; a "below" watch waits while a fund has no price. Goal costs use real time everywhere (`goals.years_until`), dates end 50 years ahead, amounts at one lakh crore. Skills can return `quotes`, which are shown letter for letter and never kept in a receipt.
- **Mira, 31 December, second part (off):** `POST /mira/turns` (answer engine), `/mira/briefing`, `/mira/reactions`. Containers `mira-checker`, `mira-voice`, `mira-llm` only with the compose profile `mira`. New jobs: `mira-briefings` 02:20 and 07:40, `mira-model-stop` 05:30, `mira-model-start` 07:00, `mira-warm` 07:10; without a model file or an approved model they end quietly. `mira-nightly` now has its real time limit in the job catalogue (240 minutes). New small modules `text.py` (one spelling for matching) and `numbers.py` (amounts in words).
- **Mira, 31 December, third part (off):** answer tables show at most two named columns, never an id (`TECHNICAL` in `skills/base.py`). `scope_money.py` counts sectors and funds of exactly the people an answer is about. `/mira/outgoings` POST and DELETE take `member_id` as the view that is open. Training tools share `tools/mira-training/rows.py` and print dropped row numbers; `report.py` needs `--model`.
## 2026-12-31: Mira, runs 5a2, 4c2a, 4c2b, 4g2 (dormant while Mira is off)

- New: `services/mira/own_limits.py` (reads a person's own limits, used by "worth a look", buy and stop) and `services/mira/talk/speech.py` (what Mira may not say in free conversation).
- `talk/facts.py`: `FactSheet.fund_sectors`; "down ₹10,000" has the direction of the change it comes from. `talk/converse.py`: the caller must end its own transaction before the call.
- `resolve.py`: a held fund is found by its full name inside any sentence; "over 3 years", "3 year return" and "3 साल का" are periods.
- `outgoings.py`: the sheet of a month has "Add a payment", "See <month>" and a reminder two days before the heavy day.
- `deploy/leapswitch/mira/checker_server.py` reads the trained ONNX file. No migration, no new route.
## 2026-12-31: Mira, runs 6a to 6d (dormant while Mira is off)

- `skills/base.py::scope_for` leaves a child out for every skill and refuses a question about one (`reason='guard.child'`); lives, outgoings, compare, watches, chart points and free conversation follow the same rule. In SQL always `relationship.is_distinct_from(CHILD)`: `!=` also drops people without a relationship.
- `picture_rows.py` hides mobile numbers in every usual form; a line of private details never joins a fund name.
- `order_check.py` asks direct or regular when a buy or SIP screen does not say; the plan in the fund's name answers it.
- `suggest_buy.py`: every suggestion names a risk (three new sentences, word list 15).
- `backend/tests/mira_checks/`: eight check scripts (T6 step 2), not collected by a normal test run. No migration, no new route.

## 2026-12-31: Mira, the parts connected in the conversation (dormant while Mira is off)

- `asked_inputs.py::read_inputs` gives a skill the word it needs (company, sector, category, filters, term, paper, two funds, amount) or the question to ask first; the open question and what its buttons stand for are kept in `mira_threads.slots['ask']`.
- `understand.py`: `guessed` marks a named fund whose question no pattern knows; the checker is asked, and the fund's facts stand when it is not sure.
- `skill_prompt.py`: the checker sees the person's own words without names, ids and digits; its other answers (advice, distress, other person and so on) lead to approved sentences.
- `talk/converse.py::own_words`: words of the language model after the figures. Needs `mira_model` and exactly one approved file, waits at most 6 seconds, holds no database connection, and any failure leaves the approved answer. The fact sheet is kept in memory (`talk/facts.py::sheet_for`, 50 people) and made after `GET /mira/status`.
- `advise.py`: picks, stop and "what should I look at" behind `mira_suggestions`; Explore's own order ("cheapest index funds") for everyone. `Suggestion.row_id` is the saved row the reactions point to.
- `whose.py`: with the whole family on screen, "my" leads to `ask.whose` with a button per adult and "The whole family"; the original question is read back from the encrypted turn and answered for the picked person. `Slots.whose` keeps that person for follow-ups. `understand.py` treats "Bela's SIPs" like "my SIPs" when no pattern knows the wording.
- `second_you.py`: instalments are matched in order (`_by_slot`), and money one side did not pay in counts as its cash in hand. `briefing.py`: an unseen family clash keeps its place, and the market move behind it is told afterwards.
- `nightly.py`: last part `suggestions_later` (`check_later`), once a month per suggestion, 200 a night.
- No migration, no new route.

## 2027-01-02: Mira, repairs after the review of the whole build and the security review (dormant while Mira is off)

- **The conversation (7a):** `verify.py` refuses a number or an owner it cannot prove, apart from the approved fixed lines. `resolve.py` finds names across both scripts and asks when two fit; `ordinary_words.py` lists words that are no people. `turns.py` remembers the original question while it asks for person, fund or amount.
- **Figures and suggestions (7b, 7b2):** `scope_money.py`, `growth.py` and `worth_a_look.py` read prices in a fixed number of queries. Briefings keep their text with a `stale` mark.
- **Tasks and papers (7c, 7c2):** `jobs/store.py::job_lock` holds a Postgres advisory lock on its own connection (autocommit) for the whole task, so a running task is never taken twice. Private drafts and public summary are sealed apart. An abandoned report becomes failed, every other abandoned task goes back to ready. Weights, rates, one-time codes and promises are read whole or asked.
- **Data, Admin and server (7d):** the model and the checker have releases of their own (`mira_release add`, one active each); a checker without an approved release does not answer. `mira_library` seeds the explainers.
- **Change of the head of the family:** `services/mira/head_change.py`, called inside `complete_head_change` and `undo_head_change`. It withdraws the Mira permissions; the old chats are closed and are deleted when the new head agrees. `own_data_user` guards the lists that work without the permission.
- **Gold and property tasks:** `jobs/asset_guard.py` asks the routes' two questions (switch, asset permission). `auth/session.py::asset_consent_given` is shared with `get_asset_user`, whose behaviour is unchanged.
- **Vault on hold:** the skill `records.vault` and `promises.py` refuse while `withdrawal.on_hold` is true.
- No new migration; 0107 and 0110 were changed in place, because no environment has them yet.
- **Texts and exam:** `mira_library` also loads the six consent texts as drafts (kind `consent`); with `--publish-explainers-as <owner>` it publishes the explainers. Consents are approved by a person. `app/scripts/mira_exam.py` measures the reader on the server with files nobody approved yet, named by fingerprint, and prints totals only (`skill_prompt.py::sort_question`).
- **Language model container:** fixed image version, `--ctx-size 8192`. `POST /mira/turns` streams with `no-transform`, so that Caddy does not collect the steps.
