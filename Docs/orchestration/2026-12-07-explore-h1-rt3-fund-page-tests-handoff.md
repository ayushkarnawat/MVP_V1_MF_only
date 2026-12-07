# Handoff: explore-h1-rt3-fund-page-tests (H1-RT3: red tests for the fund page cards X1-17, X1-18, X1-19 and X1-21)
**Status:** OPEN (7 Dec 2026, round 5). **Parent:** the four packet drafts `Docs/orchestration/2026-12-07-explore-x1-17-fund-packet.md`, `...x1-18-calc-packet.md`, `...x1-19-fit-packet.md`, `...x1-21-states-packet.md` (sections 3 to 6, 9 and 10 of each are your specification; card X1-20 is blocked on a backend field and is NOT in this handoff); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-rt3` (new worktree, branch `batch/x1-rt3`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builder:** Antigravity, who gets your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, the four packets above, then what is already in your base: `frontend/src/features/explore/` (copy, format, hooks, `api.ts`, `types.ts`, `fixtures/`, `calc/replay.ts` and its golden, `fundTabs.ts`, `components/`), `frontend/src/features/individual-fund/FundPageFrame.tsx` (explore mode) and `overview/StatBand.tsx`.

## Your task queue
Write the **red tests, type-only prop files and fixtures** for four cards, in this order. You write **no component implementation**. Front end only; you cannot run the front-end checks, so list the exact commands under "For Claude to run:" and finish as DONE.

1. **X1-21 states first** (it also adds strings): add to `exploreCopy.ts` the strings the S8 b, c, d, e, f mockups show (read them with `python Docs/orchestration/explore-mockups/packet_ref.py S8 <state>`), exact text, with an exact-match test in `exploreCopy.test.ts` for each. Then prop files and tests for `StaleNotice`, `SectionUnavailable`, `LimitedDataTip`, `FundTooNewNote` (props as in the packet's section 5).
2. **X1-19 fit:** prop files and tests for `PortfolioFitCard` and `OverlapChip`; add the OD-6 consent line and the three caveat sentences to `exploreCopy.ts` only if they are not there (copy them exactly from `Docs/orchestration/2026-12-07-explore-od4-od6-drafts-for-owner.md`); fixtures for every reason code (`consent_required`, `no_portfolio`, `no_lookthrough`, `no_disclosure`) and a `partial: true` case, hand-written to the payload shape of `fixtures/portfolio_fit.json`.
3. **X1-18 calc:** prop files and tests for `CalculatorCard`, `CalcResultChart`, `CalcTile`; numbers from `calc/replay.golden.json`; the fetch-count test (no network call after the first series load) and the 50 ms slider test.
4. **X1-17 fund page:** prop files and tests for `ExploreFundPage`, `FundHeader`, `FundFactsBand`, `OverviewTab`; a hand-written held summary fixture; the hidden-regions test (no score, rank, report card or what-changed element in the DOM with default flags); the only-ready-tabs test.

## What every test must pin
- One `it` per state in the packet's section 6 table, named in plain words; strings by **import from `exploreCopy.ts`**, never literals; test ids exactly as the packet's section 5.
- Prop files (`<Component>.props.ts`) export the props exactly as written in the packet; a prop the packet does not name is not added.
- Components import from their future paths, so the run fails today only because the component files are missing.
- The slots: `OverviewTab` takes `fitSlot` and `calcSlot` as nodes and renders them at `ex-fund-fit-slot` and `ex-fund-calc-slot`; do not import the fit or calculator components into the fund page tests (the cards are built by different workers).

## Decisions already made (so you do not stop to ask)
- Tokens only; no literal colour in any test. The mockup wins over the packet where they differ; note the difference.
- Items the packets list as "not built" are asserted **absent** (for example no riskometer element, no "In simple words" paragraph).
- The route stays a placeholder in the shell; test the page components directly.
- If an existing fund-page hook or type the packets name (`FundSummary`, the summary hook) has another name in the code, use the real one and say so.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:" with the exact vitest command for your files, `npx tsc -b`, and the expected failure; "Decisions"; strings added to `exploreCopy.ts`; drift found). A missing document or a wrong path is yours to work around and report, not a reason to stop.
