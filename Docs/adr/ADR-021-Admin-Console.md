# ADR-021: A separate Admin console (own origin, bundle, sign-in, roles and tamper-evident audit)

**Status:** Accepted and built (MF new features release, staged 4 Dec 2026; first admin Owner created). The authenticator-app second factor decided on 1 Dec was **deferred**; sign-in is email code only.
**Date decided:** 1 Dec 2026 (owner answers A1, A2, A3 of `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md`; Q62 on 1 Dec); hardening 4 Dec 2026.
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
ADR-002 left open whether a Django admin would be added for internal ops. On 6 Oct 2026 no admin role or UI existed anywhere (reference tables were edited through an SSM tunnel and `psql`). The MF release needed job control, data-quality tools, privacy requests, tax-rule approval, feature flags and support lookups.

## Decision
1. **A custom admin inside the existing FastAPI and React codebase** (not Django). Backend: `backend/app/api/admin/` (about 26 route modules) and `backend/app/services/admin/`. Frontend: a second Vite build (`frontend/admin.html`, `vite.admin.config.ts`, `src/admin/`).
2. **Own origin:** `admin.unifolio.in` (option A, owner 1 Dec): a Caddy block serving the admin build and proxying only `/admin/api/*`. Requests must come from `ADMIN_ORIGIN`; an optional `ADMIN_IP_ALLOWLIST` (CIDR list) can restrict access (recommended HIGH on staging in `2026-12-04-owner-action-guide.md`; not confirmed set).
3. **Sign-in is an emailed one-time code only** (`/admin/api/auth/email/request` and `/verify`), cookie `__Host-admin_session`, `Secure`, `HttpOnly`, `SameSite=Strict`, idle and maximum lifetimes from settings, per-IP failed-attempt locks (423 with Retry-After). Admin users are invited by an Owner. The authenticator-app (TOTP) second factor: **not built**; the second step in the sign-in UI is the email code.
4. **Roles** (`services/admin/roles.py`): `owner`, `ops`, `support`, `reviewer`, each a fixed permission set (for example `settings.approve`, `taxrules.activate`, `breakglass.grant` only for Owner; `taxrules.approve` only for Reviewer).
5. **Tamper-evident audit log:** `admin_audit_log` is hash-chained; a daily job `admin-audit-verify-daily` (02:20 IST) verifies the chain and records `admin_audit_verifications`; sensitive keys are scrubbed; a reason is required for sensitive actions (`reason.py`). Database trigger SQL for the log is in `backend/app/db/admin_audit_trigger_sql.py` (migrations 0060, 0061).
6. **Break-glass:** support or ops can request time-boxed access to one account (ticket and reason); an Owner approves; every grant is an audit line.
7. **Modules.** The plan named 16 (decisions.md, 1 Dec). Backend route modules present in `backend/app/api/admin/`: `today`, `system`, `jobs`, `results`, `quality`, `sources`, `startup`, `settings_flags`/`settings_view`/`flags_view`, `tax_rules`, `reference`, `users`, `privacy`, `email`, `content`, `admins`, `audit`, `mf_central`, `scorer_v2`, `search`, `csv`, `me`. Which of these are complete screens in the admin bundle was not audited in this pass.
8. **No admin route opens Vault files** (ADR-020).
9. `job_runs` stayed a table; `job_registry` and `job_executions` were added (A3).

## Alternatives considered
Django admin (ADR-002's "Neutral" option) was not taken up. The records do not state why a custom admin was preferred; rationale not recorded beyond owner answers A1 to A3.

## Consequences
Two frontend bundles and one more public hostname. An unauthenticated caller can learn that an admin address exists after five wrong codes (accepted trade-off, 4 Dec). Admin access should be IP-restricted and the TOTP factor remains a follow-up.

## Evidence
`decisions.md` 6 Oct (no admin existed), 1 Dec, 4 Dec 2026; `Docs/superpowers/plans/2026-12-01-mf-p1-ad-1-admin-core-plan.md`, `mf-p1-ad-2-admin-modules-plan.md`; `Docs/orchestration/2026-12-04-owner-action-guide.md`; `backend/app/api/admin/`, `backend/app/services/admin/{signin,session,roles,audit,breakglass}.py`; `backend/app/models/admin.py`; migrations 0060, 0061, 0064; `deploy/leapswitch/Caddyfile` (`admin.unifolio.in`).
