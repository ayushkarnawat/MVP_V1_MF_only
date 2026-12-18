# ADR-014: Analytics served from stored results, recomputed off the request path

**Status:** Accepted and in use. Extended (not replaced) by later "read stored section, never recompute on page open" rules for Home, Explore and Gold/Real Estate.
**Date decided:** 2 Sep 2026 (design approved in chat), built from 10 Sep 2026; dispatch on the LeapSwitch VM decided 15 Oct 2026.
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
Switching tabs fired batches of seven concurrent analytics requests; abandoned requests kept running (the backend never checks `request.is_disconnected()`), several did multi-minute NAV warming, and the SQLAlchemy pool (15 connections) was exhausted, so even the visible view returned 500. The owner's mandate (2 Sep): the fix is a full precompute architecture, not a pool bump.

## Decision
1. **Read path:** `GET /analytics/{scope}` (scope = `combined` or a member id) returns the stored sections for that scope with one indexed query (`analytics_sections`, migration 0012) plus recompute status. No live computation on this path.
2. **Write path:** `recompute_household_analytics()` (`backend/app/services/analytics/recompute.py`) is the sole writer. It marks the household recomputing, warms NAV once for the union of held schemes and categories, then fans out cheap arithmetic across all scopes and sections, upserting each section as it finishes (so cards reveal early), and clears the in-flight flag in a `finally`. A generation counter (migration 0014) lets a newer recompute supersede an older one; a stuck claim clears after 15 minutes.
3. **Triggers:** after an import confirm, a debounced on-demand dispatch; and a daily backstop `analytics-recompute-all` at 06:30 IST after the 06:00 NAV job.
4. **Dispatch** is a `RecomputeDispatcher` (`dispatch.py`): `EcsRunTaskDispatcher` (AWS) or `WorkerContainerDispatcher` (LeapSwitch worker container, max 3 concurrent; ADR-009). The dispatch counts as success only if the task was actually placed.
5. **Stored results are rebuilt** (a forced all-household recompute) after any release that changes numbers; deploy guides list this as a step (for example "stored results rebuilt after a one-off price job").
6. **Other screens follow the same rule where possible:** Home reads stored prices and stored sections and never starts a recompute (BD1 to BD3, 23 Oct 2026); Explore and Gold/Real Estate use precomputed tables (ADR-024).
7. Fund-quality scores and fund managers are reference data computed by jobs, not by this recompute.

## Alternatives considered
- Queue-backed recompute through a Postgres jobs table with an always-on worker: rejected on 2 Sep (new always-on service pattern; duplicate collapsing is handled by debounce and the in-flight guard).
- Keep the seven endpoints but read stored rows: rejected as primary (7x request volume, 7 loading states), kept as a fallback.

## Consequences
- Numbers shown can be one recompute behind the latest price; screens show "as on" dates (Batch E, Nov 2026).
- A held fund with no obtainable price is excluded from stored totals and listed rather than shown as zero (decisions.md 6 Aug and 20 Nov 2026).
- Process-local caches (holdings NAV cache race) are accepted limitations (13/14 Aug 2026).

## Evidence
`Docs/superpowers/specs/2026-09-02-analytics-precompute-architecture-design.md`; `decisions.md` 13/14 Aug, 23 Oct 2026; `backend/app/services/analytics/{recompute,dispatch}.py`; `backend/app/worker_server.py`; migrations 0012, 0014; `deploy/leapswitch/crontab.leapswitch`.
