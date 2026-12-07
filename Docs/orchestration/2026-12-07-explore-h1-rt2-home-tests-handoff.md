# Handoff: explore-h1-rt2-home-tests (H1-RT2: red tests for the Explore home packet X1-16)
**Status:** OPEN (7 Dec 2026, round 5). **Parent:** packet draft `Docs/orchestration/2026-12-07-explore-x1-16-home-packet.md` (sections 3 to 6, 9 and 10 are your specification); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-rt2` (new worktree, branch `batch/x1-rt2`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builder:** Antigravity, who gets your tests and must make them pass without editing them.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, the packet draft above, then what is already in your base: `frontend/src/features/explore/` (copy, format, hooks, `components/Combobox.tsx`, `components/EmptyState.tsx`, `api.ts`, `types.ts`, fixtures) and the shell's Explore routes under `frontend/src/shell/routes/`.

## Your task queue
Write the **red tests, the type-only prop files and the fixtures** for the home page. You write **no component implementation**. Front end only; you cannot run the front-end checks, so list the exact commands under "For Claude to run:" and finish as DONE.

1. Prop files, types only, under `frontend/src/features/explore/`: `ExplorePage.props.ts` (the page takes `{ hasPortfolio: boolean }` only if the packet says so; otherwise decide from section 5 how the page learns `hasPortfolio` and say so under Decisions), `components/PortfolioSection.props.ts` `{ summary: PortfolioSummary }`, `components/StatementPrompt.props.ts` `{ onUpload: () => void }`.
2. **Name the existing portfolio summary hook** the portfolio section should use (packet open point 1): find it under `frontend/src` (the Home dashboard's portfolio summary data; grep `PortfolioSummary`), say which hook and type under Decisions, and write the tests against a mock of that hook. Do not create a new endpoint.
3. Tests: `ExplorePage.test.tsx`, `components/PortfolioSection.test.tsx`, `components/StatementPrompt.test.tsx`, each importing the component from its future path so the run fails today only because the file is missing.
4. Fixtures: `fixtures/home.json` hand-written to the payload of the new backend route `GET /explore/home` (being built in another lane, handoff H1-11): `{ fund_houses: number, categories: number, latest_price_date: string | null, as_of: string, computed_at: string }`; add `HomeFacts` to `types.ts` with a runtime guard in the style of the others and extend `fixtures/fixtures.test.ts` for it (add a byte-equals-backend-golden check that is skipped when `backend/tests/golden/explore/home.json` does not exist). Add `getExploreHome(signal?)` to `api.ts` with a test in `api.test.ts` in the existing style (route `/explore/home`, auth header). A portfolio summary fixture for the portfolio section: reuse the Home page's existing fixture if there is one, else hand-write a small one from the real type.

## What the tests must pin (one `it` each, named in plain words)
- Both states in packet section 6: with portfolio (banner, counters, portfolio section, learn links) and no portfolio (banner, counters, the statement prompt directly under the search, learn links, no portfolio section); loading and error states show `SectionState` for the portfolio section only while the banner and counters always render.
- Strings by **import from `exploreCopy.ts`**, never literals; for any home string the packet lists that is not in `exploreCopy.ts` yet, add it there under `// TODO(copy)` ONLY if the mockup text proves it (`python Docs/orchestration/explore-mockups/packet_ref.py S1 1` and `S1b 1`), and list them. The three counters render the numbers from `home.json` and "as of <date>" with the app's date format (`exploreFormat.ts`).
- The search box is the first focus stop; the portfolio region is labelled by its heading (`aria-labelledby`); the statement prompt is a `button` that calls `onUpload` once; learn links render inert (`aria-disabled="true"`, no navigation) per the owner decision.
- Counters while `/explore/home` is pending or has failed: the banner and search still render, the counters show nothing misleading (no zeros); decide the minimal behaviour and name it under Decisions.
- No score, rank or report-card text anywhere on the page.
- Test ids exactly as packet section 5 (`ex-home-page`, `ex-home-banner`, `ex-home-counters`, `ex-home-portfolio`, `ex-home-prompt`, `ex-home-learn-link`).

## Decisions already made (so you do not stop to ask)
- Tokens only; no literal colour in any test. The mockup wins over the packet where they differ; note the difference.
- The route `/explore` is registered in the shell as a placeholder today; **do not touch the shell routes** (Claude flips it live at integration). Test the page component directly.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:" with the exact vitest command for your files, `npx tsc -b`, and the expected failure; "Decisions"; drift found). A missing document or a wrong path is yours to work around and report, not a reason to stop.
