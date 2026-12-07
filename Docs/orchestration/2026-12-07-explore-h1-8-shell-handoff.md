# Handoff: explore-h1-8-shell (H1-8: the Explore shell row and routes (Task X1-12; frontend, both reviewers))
**Status:** DRAFT (written 7 Dec 2026 during round 1; becomes OPEN when Claude has merged round 1 and cut this worktree). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-shell` (new worktree, branch `batch/x1-shell`, cut from `batch/explore-candidate` **after round 1 is merged**). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md` (read its last bullet: no skills, no sandbox git), `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (your task, and "Names verified in `debt-rc`" in the master plan).

## Your task queue
Task X1-12 only. Front end only; you cannot run the front-end checks, Claude runs `Docs/orchestration/wave-fe-check.sh`.

## What the plan leaves to you (decisions made here)
- Existing pattern: `frontend/src/shell/routes/liabilities.route.tsx` (a `ShellRoute` with `id`, `path`, `label`, `icon`, `section`, `order`, `layout`, `scope`, `status`, `title`, `page`). Read the registry (`frontend/src/shell/registry/`) and `nav/paths.ts` and their tests first. The Explore row sits between Portfolio and Liabilities: find how `order` is used and renumber only what is needed; the registry test's exact URL map and the main-row labels change only as the plan says.
- Icon: `Compass` from `lucide-react` (confirm it is in the installed version; if not, report).
- Hidden child routes: `explore-search` and `explore-fund` (`/explore/funds/:schemeId`); the pages are lazy placeholders (`PlaceholderPage`) in this task; the real pages arrive with their cards. No visible copy beyond the row label "Explore".
- The sidebar must stay in main mode under `/explore/...` (a red test).
- Shell files need both reviewers (Ayush and Aditi): Claude arranges that; you only build.
- Exact module values and the order shift (Liabilities 3 to 4, Planning 4 to 5) are in `Docs/orchestration/2026-12-07-nav-shell-contract-v1.9-explore-note.md`; follow it. The contract is at v1.8 today, this is v1.9.
- Do not touch any other route file, the theme or the layout; the contract note (v1.7 to v1.8) is Claude's (Task M1 step 4).

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed (from your own edits; git may be unavailable), tests written and run (or BLOCKED with the one-line error), Postgres-only tests for the ledger, open questions, drift found.

## Added after the first report (7 Dec 2026)
- `frontend/src/shell/nav/paths.test.ts` is in your allowed files: its exhaustive coverage test needs the Explore cases added (`paths.explore.root()`, search, fund). Decided by Claude; the plan's Files list is updated.
- `Compass` is confirmed in the installed lucide-react (0.475.0): `dist/esm/icons/compass.js` exists.
- If any other test file outside the list fails only because the registry grew, fix that test and list it under Decisions; that is DONE, not BLOCKED.
