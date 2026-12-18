# ADR-022: Tunable values live in versioned, approved database settings; features are switched by per-environment flags

**Status:** Accepted and built (migration 0055; Admin editing from 0060 and 0064). Replaces the 6 Oct 2026 interim rule "admin-configurable values: DB-backed tables, no admin UI".
**Date decided:** 6 Oct 2026 (DB-backed, no UI), 1 Dec 2026 (Admin owns edits, draft and approve), 10 Dec 2026 (reuse `app_settings` and feature flags for Gold and Real Estate; no new `app_config` table).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
Thresholds (freshness bands, reminder days, Vault size limits, gold-rate quality gates, Explore depth) and release switches (Scorer visibility, MF Central, Gold, Real Estate) change over time and must not need a code deploy.

## Decision
1. **`app_settings`** (`backend/app/models/app_settings.py`): append-only versioned rows `(key, value JSON, effective_from, set_by, approved_by, reason)`. `get_setting(db, key, default, on=...)` returns the newest approved row effective on the date (Asia/Kolkata), cached 60 seconds, converted to the type of the code default. A change is **proposed, then approved** by a different permission (`settings.draft`, `settings.approve`; Admin module), can be rejected, and can be rolled back by writing a new row.
2. **Known keys and defaults live in code** (`KNOWN_SETTING_KEYS` in `backend/app/services/settings.py`) so the system works with an empty table; modules register extra specs through `register_setting_spec` and `register_setting_family` (used by debt, Scorer V2, Gold and Real Estate).
3. **`feature_flags`**: append-only rows per `(key, environment)` with `on` and an `allow_list`. Known keys include `mfcentral`, `vault_forwarding`, `scenario_hypotheticals`, `gold`, `real_estate`, `assets.minors_enabled`; Explore uses settings-style switches (`explore.score_visible`, `explore.rank_visible.*`, `explore.backfill_min_depth`). `flags.edit_staging` and `flags.edit_production` are separate permissions.
4. **Environment variables** are for secrets and infrastructure only (database, keys, hostnames); see the configuration reference.
5. Policy values printed in mockups are not hard-coded in copy; they live in settings (for example the freshness band 30/35 days).

## Consequences
- A flag flip or setting is data, so it is carried by the database, not by a deploy; restoring a backup restores flags too.
- Some scenario hypotheticals are still guarded by an environment default (`scenario_hypotheticals_enabled=False` in `config.py`) in addition to a flag key; both exist.
- Admin-edited exit-load lists use `app_settings` keys `exit_load.<scheme_id>` (no table).

## Evidence
`backend/app/models/app_settings.py`, `backend/app/services/settings.py`, `backend/app/services/admin/settings_admin.py`, `settings_catalog.py`; migration 0055; `decisions.md` 6 Oct, 1 Dec, 10 Dec 2026; `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md` D10, D11.
