# Handoff: explore-h1-9a-fe-foundation (H1-9a: front-end foundation, part a (Task X1-13, no backend needed))
**Status:** OPEN (7 Dec 2026, round 3). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (Task X1-13 (part-a files only)); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-fe-a` (new worktree, branch `batch/x1-fe-a`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X1-13 (part-a files only) and the master plan's "Names verified in `debt-rc`".

## Your task queue
Task X1-13, **part a only**: `exploreCopy.ts`, `exploreFormat.ts`, `useDebouncedValue.ts`, `useExploreSection.ts`, `components/Combobox.tsx`, `components/EmptyState.tsx`, `fundTabs.ts`, each with its test beside it, all under `frontend/src/features/explore/`. Part b (`api.ts`, `types.ts`, `fixtures/`, `calc/replay.ts`) is a later handoff; do not create those files. Front end only; you cannot run the front-end checks, so list the exact commands under "For Claude to run:" and finish as DONE.

## Already in your base (use, do not rebuild)
- `app/services/explore/normalise.py`, `held.py` (`held_scheme_ids(db, user_id)`, `held_by(db, user_id, scheme_ids)`); the not-held fund page (`app/services/fund_page/summary.py`: `_latest_cached_on_or_before`, `_latest_ter_for_scheme`, `_household_holds_scheme`); the Explore router skeleton `app/api/explore.py`; the mockup tool `Docs/orchestration/explore-mockups/packet_ref.py`.
- NOT in your base yet (another lane is building it): `app/services/explore/schemas.py` and `search.py`. **Keep your response models inside your own service module** (or a file named for your task); do not create `schemas.py`.

## Decisions already made (so you do not stop to ask)
- Strings: `exploreCopy.ts` holds only strings that already exist in approved text. Sources: the OD-6 consent line and two caveats in `Docs/orchestration/2026-12-07-explore-od4-od6-drafts-for-owner.md` (copy exactly), and the mockup strings via `python Docs/orchestration/explore-mockups/packet_ref.py <set> <state>` (sets S1, S2, S4, S4b, S22, S25). Include the search placeholder, the group headings, the held badge text, the "type more" hint and the empty states you find in S2 and S22. Do not invent any other string: if you need one, leave a `// TODO(copy)` comment and list it under Decisions. Test by exact match.
- `useExploreSection<T>(path)` wraps the existing `useFundSection` (find it under `frontend/src/features/individual-fund/`); keep its abort, retry and "unavailable" behaviour; do not modify the wrapped hook.
- `Combobox`: props `{ items, onSelect, render, ariaLabel }`, WAI-ARIA combobox pattern (role combobox, listbox, option, `aria-activedescendant`), arrow keys, Enter, Esc, Home and End; focus ring uses the live token `--ui-focus`. Tokens only: read `Docs/orchestration/explore-mockups/token-map.md` and use no literal colour, size, radius or spacing.
- `fundTabs`: `{ key, label, ready }` for the nine tabs in the order of mockup S4 (Overview, Portfolio, Performance, Risk ready; the other five `ready: false`). `exploreFormat.ts`: Indian digit grouping for rupees, percent with a sign, dates in the app's existing format (reuse the app's helpers; do not duplicate).
- No emoji, no new dependency.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found).
