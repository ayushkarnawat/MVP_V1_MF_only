# Handoff: explore-h1-rt1-search-tests (H1-RT1: red tests for the Explore search packet X1-15)
**Status:** OPEN (7 Dec 2026, round 5). **Parent:** packet draft `Docs/orchestration/2026-12-07-explore-x1-15-search-packet.md` (sections 3 to 6, 9 and 10 are your specification); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-rt1` (new worktree, branch `batch/x1-rt1`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builder:** Antigravity, who gets your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, the packet draft above, then what is already in your base: `frontend/src/features/explore/` (`exploreCopy.ts`, `exploreFormat.ts`, `useDebouncedValue.ts`, `useExploreSection.ts`, `components/Combobox.tsx`, `components/EmptyState.tsx`, `api.ts`, `types.ts`, `fixtures/search.json`).

## Your task queue
Write the **red tests and the type-only prop files** for the four search components. You write **no component implementation**. Front end only; you cannot run the front-end checks, so list the exact commands under "For Claude to run:" and finish as DONE.

1. Prop files, types only, one per component, under `frontend/src/features/explore/components/`: `FundSearchBox.props.ts`, `SearchGroups.props.ts`, `FundResultRow.props.ts`, `HeldBadge.props.ts`, exporting the props exactly as packet section 5 states (`FundSearchBox { initialQuery?, autoFocus?, onNavigate? }`, `SearchGroups { groups: SearchResponse, onSelectFund }`, `FundResultRow { row: FundRow, selected }`, `HeldBadge { held }`). Import `SearchResponse` and `FundRow` from `../types` (if the type names there differ, use the real ones and say so).
2. Tests beside where the components will live, each importing the component from its future path (`./FundSearchBox` and so on), so the run fails today only because the component file is missing: `FundSearchBox.test.tsx`, `SearchGroups.test.tsx`, `FundResultRow.test.tsx`, `HeldBadge.test.tsx`.
3. Fixtures: use `fixtures/search.json` as it is; add `fixtures/search_empty.json`, `search_only_not_held.json` and `search_with_managers_stocks.json`, hand-written to the same shape as the golden (read `types.ts`; the schema guard in `fixtures/fixtures.test.ts` should cover them: extend its list, do not weaken it).

## What the tests must pin (one `it` each, named in plain words)
- Every state in packet section 6: grouped results; no results (the empty text); only a fund not held (no "Your funds" heading); managers and stocks groups present only with that fixture; focused with nothing typed (placeholder only); under two letters shows the `type_more` hint ("Type at least 2 letters to search." is the approved wording, owner decision of 7 Dec; put it in `exploreCopy.ts` only if it is not there already and say so); a failed request shows the error text and a retry control; typing on the home shows the same dropdown.
- Strings by **import from `exploreCopy.ts`**, never as literals in the test, plus one test per string that checks the exported value equals the packet's verbatim text.
- Fetch behaviour (use a mocked `fetch`, as `api.test.ts` does): debounce 250 ms with fake timers; the request carries the typed text; a newer keystroke aborts the earlier request; no request below two letters; the held badge shows for held rows only and uses `held_by` text from the payload (never composed on the client).
- Keyboard and roles (packet section 9): combobox, listbox, option roles; arrow keys move `aria-activedescendant`; Enter on a fund row calls `onNavigate` with the fund route (use `paths.explore.fund(id)` from `shell/routes/paths`); Enter with no row selected navigates to `/explore/search?q=<encoded text>`; Esc closes; fund house, manager and stock rows render but carry `aria-disabled="true"` and never call `onNavigate` (owner decision: inert until X2 and X3).
- Test ids from packet section 5 (`ex-search-` prefix); list the ids you used in your report.
- Nothing about score, rank or report card renders anywhere in the dropdown.

## Decisions already made (so you do not stop to ask)
- Tokens only; no literal colour in any test.
- If the packet and the mockup text disagree, the **mockup wins** (use `python Docs/orchestration/explore-mockups/packet_ref.py S2 1` and S22 1 to read it) and you note the difference.
- A prop the packet does not name is not added; a behaviour the packet leaves open is decided by you, listed under Decisions, and kept minimal.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:" must show the exact vitest command for the four files and `npx tsc -b`, and the expected failure ("cannot find module ./FundSearchBox" and so on); "Decisions"; drift found). A missing document or a wrong path is yours to work around and report, not a reason to stop.
