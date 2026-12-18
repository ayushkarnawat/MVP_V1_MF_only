---
artifact: prd
version: "1.0"
created: 2026-12-18
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic 0099)"
product: Unifolio
module: Admin console
type: retrospective
---

# PRD-15: Admin console

> **Retrospective PRD (written 18 Dec 2026 from the built system).** This module was built from decision documents and plans before a PRD of this number existed. This file records what is built and the rules it follows, and points to the original design material. It does not invent requirements; anything not confirmed in code is listed under Open questions.

## Purpose
Give the owner and staff a safe way to run operations that used to need a database tunnel: job control, data quality, privacy requests, tax-rule approval, feature flags, support lookups, content and e-mail.

## Users
Staff with roles `owner`, `ops`, `support`, `reviewer` (`backend/app/services/admin/roles.py`). Invited by an Owner. Customers never see it.

## Scope (built)
A separate admin SPA (`frontend/admin.html`, `src/admin/`, host `admin.unifolio.in`) over `/admin/api/*` (94 routes). Modules: Today, Jobs and job history, Results, Quality, Sources, Settings, Flags, Tax rules, Reference data, Users (accounts), Privacy requests, Content versions (consent text, tutorials, e-mail templates), E-mail events, Scorer review, MF Central, Audit, Admins, Search, site banner. Screens registered in `frontend/src/admin/AdminApp.tsx` (verified): Today, Jobs (and history), Audit, Admins, Results, Quality (route `imports`), Sources, Settings (drawer), Tax rules, Reference data (tabs), Flags, Users (and a user detail view), Privacy, E-mail, MF Central, System, Content, Scorer review (only with permission `scorer.review`). **`pipelines` renders an "unbuilt module" page.** Settings and tax-rule screens use a reason field for sensitive changes.

## Out of scope / deferred
Authenticator-app (TOTP) second factor: not built (the second step is the e-mail code). Opening Vault files from admin: deliberately impossible (ADR-020). Production IP allow-list: supported (`ADMIN_IP_ALLOWLIST`), recommended, not confirmed set.

## User flows
Sign in by e-mailed one-time code, cookie `__Host-admin_session` (Secure, HttpOnly, SameSite=Strict); per-IP failed-attempt locks return 423 with Retry-After. Break-glass: support or ops request time-boxed access to one account with a reason; an Owner approves; every grant is audited.

## Functional requirements
FR-1 fixed permission sets per role (for example `settings.approve`, `taxrules.activate`, `breakglass.grant` Owner only; `taxrules.approve` Reviewer only). FR-2 sensitive actions need a reason. FR-3 settings and flags changes take effect from an effective date (ADR-022). FR-4 job registry and executions are visible, with "missed" detection.

## Business rules
Audit log is hash-chained (`admin_audit_log`); a daily job `admin-audit-verify-daily` (02:20 IST) verifies the chain and writes `admin_audit_verifications`. Secrets and sensitive keys are scrubbed from log entries.

## Data
`admin_users`, `admin_signin_sources`, `admin_sessions`, `admin_audit_log`, `admin_audit_verifications`, `job_registry`, `job_executions`, `admin_notes`, `content_versions`, `privacy_requests`, `email_events`, `site_banners`, `admin_reminders`, `app_settings`, `feature_flags` (Database Schema Part C). Routes: `Docs/API-Reference.md` (`admin`).

## Edge cases
Locked admin; expired code; Owner removal; flag with a future effective date; break-glass expiry.

## Non-functional notes
Own origin; requests must come from `ADMIN_ORIGIN`. Audit trigger SQL in `backend/app/db/admin_audit_trigger_sql.py` (migrations 0060, 0061).

## Code map
`backend/app/api/admin/`, `backend/app/services/admin/`, `backend/app/models/admin*.py`, `frontend/src/admin/`, `frontend/vite.admin.config.ts`.

## Test coverage pointers
Admin tests under `backend/tests/` and `frontend/src/admin/**.test.tsx`; see `Docs/Testing-Strategy.md`.

## Open questions
Whether each registered screen is feature complete beyond being routed (only `pipelines` is explicitly marked unbuilt). Whether `ADMIN_IP_ALLOWLIST` is set on staging. Admin flags `tutorial_links`, `monthly_reminder_email`, `news`, `nse_symbol_fill` have no backend reader (`Docs/doc-refresh/L3-config-notes.md`).

## References
`Docs/adr/ADR-021-Admin-Console.md`, `ADR-022`, `ADR-013`, `ADR-020`.
