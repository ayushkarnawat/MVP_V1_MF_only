# Handoff: explore-h1-10-fund-frame (H1-10: fund page frame mode and the two selectedMember fixes (Task X1-14; front end))
**Status:** OPEN (7 Dec 2026, round 4). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x1-search-fund-page-plan.md` (Task X1-14); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-fe-frame` (new worktree, branch `batch/x1-fe-frame`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X1-14 and the master plan's "Names verified in `debt-rc`". The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X1-14 only. Front end only; you cannot run the front-end checks, so write the tests first, list the exact commands under "For Claude to run:" and finish as DONE.

## Decisions already made (so you do not stop to ask)
- The new fixture `frontend/src/features/individual-fund/fixtures/summary_not_held.json` is a **byte copy** of `backend/tests/golden/fund_page/summary_not_held.json` (already in your base); add a schema-guard test that the fixture parses with the front end's summary type, using the same style as the existing fund-page fixtures.
- `FundPageFrame` gets props `mode: "portfolio" | "explore"` (default `"portfolio"`, so every existing caller and test is untouched) and `basePath`. In explore mode: breadcrumb starts at Explore (`Explore` then the fund), the three-tab portfolio route is unchanged, the tab strip is built from the `fundTabs` descriptor if `features/explore/fundTabs.ts` exists in your base, otherwise keep the existing three tabs and say so (another lane is building it).
- The not-held summary has `held: false` and null personal tiles: the page renders it, never a 404 state. `InvestmentDetails` is hidden in explore mode; `ReturnsModeToggle` offers inception-only in explore mode.
- The two `selectedMember` fixes: `overview/StatBand.tsx` (about line 54) and `overview/InvestmentDetails.tsx` (about line 528) must check the view mode: in family-combined view never say "not held by <first member>"; in a member view say held by the other member. Find the exact lines by the text; the line numbers may have moved.
- Tokens only for any style you touch; no new copy: reuse `fundCopy.ts` strings; a needed new string goes in `fundCopy.ts` with `// TODO(copy)` and under Decisions.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
