# Explore orchestrator handoff 5 (8 Dec 2026, evening): account switch, read after handoffs 3 and 4

You are the Unifolio Explore orchestrator (Claude). The owner switched accounts because the hourly limit ran out. Same strategy as before: Claude orchestrates and runs every test; Codex writes backend, front-end foundation and red tests (it cannot run async, TestClient, Postgres or node tests); Antigravity builds front-end cards in git clones. One combined staging deploy at the end, run by the owner's manager's Claude. **Write the staging guide, the final commit and the manager prompt ONLY when the owner asks.** Tripwire about 24 Dec 2026; hard limit 2 Jan 2027 06:00 IST. Opus only for named gates. Be token-economical: short messages, Sonnet subagents in the background for heavy reading, no re-reading of files you do not need.

Read first: `AGENTS.md`, then `2026-12-08-explore-orchestrator-handoff-3.md` and `-4.md` (state of the earlier day), then this file.

## 0. Do first
1. `git -C "C:/Users/Dell/Desktop/MVP v1/wt/docs" pull` (docs worktree, branch `leapswitch-redesign`). Check `git status` in `C:\Users\Dell\lanes\unifolio-explore-x4` is clean.
2. Answer the owner's one open question (section 4, item 1: the "as of" scan test) and wait for their word before changing it.
3. Do the "Do next" list in section 5 in order. Subagents: none are running now (all stopped); relaunch only what section 5 says.

## 1. Branch and lane state (all pushed unless marked)
Docs worktree `C:\Users\Dell\Desktop\MVP v1\wt\docs` (branch `leapswitch-redesign`): write docs here, commit, push, then copy to `C:\Users\Dell\lanes\unifolio-explore-candidate` (branch `batch/explore-candidate`) and merge candidate into the integration branch. Chain x0 to x1 to x2 to x3 to x4 (merge `--no-ff`; every merge ends with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`). Antigravity merge = `git fetch <clone> ag/...:ag/... -f` in the integration worktree, then merge.

- `batch/x4` (worktree `C:\Users\Dell\lanes\unifolio-explore-x4`) now contains EVERYTHING built: x2 and x3 chains and these Antigravity cards: X2-16 AMC page, X3-8 screener, X3-10b similar funds, X4-16 overview (ReportCard, ContextNumber, WhatChangedStrip, InSimpleWords, OverviewTab edit), X4-17 holdings, X4-18 sectors/allocation, X4-19 performance (RollingStatsCard, NavRangeChart), X4-20 risk and TermTip, X4-21 AUM (AumChart, FlowsChart), X4-22 expenses (ExpenseHistory, LongRunEffect), X4-23 manager, X4-24 news, X4-25 facts, X4-26 score and methodology page. Also my fix: `ScenarioTable.tsx` now treats a reply with no `rows` list as an error state, and the Performance panel mounts ScenarioTable plus RollingStatsCard without a tab gate (the ScenarioTable test requires that).
- `batch/x3-rt3` (worktree `C:\Users\Dell\lanes\unifolio-explore-x3-rt3`): Codex's H3-RT3 compare-rows red tests, committed `159c513b` (five files: exploreCopy.ts, exploreCopy.test.ts, CompareTable.test.tsx, FundComparePage.test.tsx, fixtures/compareVariants.test.ts). **Run result: red only where expected** (E1, N1 to N7, P2; 14 failures counting per-fixture repeats; copy test and fixtures green). tsc shows 17 `error TS`; I had NOT yet confirmed they are all TS2307 missing-module (check: `... ex-x3-rt3 types | grep "error TS" | grep -v TS2307` should be empty). **Not merged yet:** merge `batch/x3-rt3` into `batch/x3`, then x3 into x4 (exploreCopy.ts and its test are append-only files; if they conflict, keep both sides, see the recipe in handoff 3 section 6).
- Antigravity clones (all committed, all merged): `C:\Users\Dell\ag-explore-x4-<overview|perf|aum|expenses|risk|manager|facts|score|holdings|news|sectors>`, `ag-explore-x2-amc`, `ag-explore-x3-screener`, `ag-explore-x3-similar`.
- **Last full frontend run on x4:** 9639 passed, 1 failed (the scan, section 4 item 1), types 0 errors. Backend was not re-run today after the merges (nothing backend changed on x4 today). Migrations: Alembic head 0082, next free **0083**.
- Pushed today: batch/x2, x3, x4, explore-candidate (see the push step at the end of this file's commit); x3-rt3 is pushed with this handoff.

## 2. Lessons from today (do not repeat)
- My merge loop once committed a merge with conflict markers still in `ExploreFundPage.tsx` (I had chained `git add -A` and `git commit` after a failed resolve). Fixed by hand. Never commit in a loop: resolve, grep for `<<<<<<<`, then commit.
- A generic import-only resolver exists at the previous session's scratchpad (`res.py`); it is gone. For `ExploreFundPage.tsx` conflicts: keep both sides, imports sorted by module path, mount branches one after another, each gated `tab.key === "X" && activeTab === "X"` except overview, portfolio and performance.
- x3 was found 6 commits behind x2; always check `git rev-list --count batch/x3..batch/x2` before testing x3.
- Antigravity clones need the packet inside the clone: cut the clone AFTER the packet is committed on the integration branch, and after any dependency card (TermTip) has merged.
- Antigravity sometimes cannot run WSL; its X4-21 report ran NO tests. Always re-run tests, types and lint yourself in the integration lane after merging.

## 3. Codex review findings (reviews A, B, C, E on batch/x4; review D was done by a Sonnet subagent). NOTHING below has been verified by me or fixed yet; the subagent that was to verify them and draft the two fix handoffs was stopped before writing anything. Codex reviews were read-only.
**Backend (review A, C, D):**
- B1 High `backend/app/services/explore/risk_section.py:258-262`: risk percentiles bypass rank visibility.
- B2 High `scheme_details.py:108-116`: ignores manual exit-load precedence (by-hand setting must beat parsed facts). A Sonnet reviewer earlier said the merge happens in `exit_load_from_facts`; verify.
- B3 Med `rolling_stats.py:205-209`: ten-year comparison accepts a years-stale benchmark.
- B4 Med `aum_flows.py:200-202`: leap-year month-end loses annual AUM growth.
- B5 Med `manager.py:133-138`: manager returns include years before appointment.
- B6 Med `manager.py:179-185`: response cap does not bound database work.
- B7 Low `scheme_facts_extract.py:115`: exit-load extraction uses half-even rounding (rule is half-up).
- B8 High `score_card.py:166`: stale funds can still receive a rank (must also require current rank candidacy, enough peers, `nav_date == pool_latest`).
- B9 Med `score_card.py:131`: score survives a category or plan change (constrain published, held and previous snapshots to the current category and plan).
- B10 Med `score_card.py:152`: peer distribution mixes methodology versions (filter peers by `published.methodology_version`).
- B11 Low `score_card.py:140`: future HELD snapshot affects today (add `as_of <= today`).
- B12 Med `fund_updates.py:118,150-153,178-179`: unbounded history reads before the 50-item cap.
- B13 Med `metrics_job.py:114`: one stale fund widens every peer's NAV read (use each scheme's own lower bound).
- B14 Med `watchlist.py`: no size cap on PUT (propose 100, 422) and about 6 queries per row on GET (batch the latest NAV and TER reads).
- B15 Med `screener.py:91-96`: risk filter uses raw `volatility_3y` but the row's `risk_band` exists only for Equity (make the filter equity-only).
- B16 Low watchlist DELETE not idempotent (404 on a repeat; return 204).
- B17 Low `user_watchlist` has no `scheme_id` index (new migration **0083**).
- B18 Low screener `page`/`size` not bounded with `Query(ge, le)` like `ListParams`.
**Front end (review B, E):**
- F1 Med `exploreTerms.ts:14` R-squared tip uses the wrong scale; F2 Med `exploreTerms.ts:5` volatility definition describes a different measurement. These sentences are owner-approved: if wrong, propose a sentence and ask the owner, do not silently change.
- F3 Low `lib/format.ts:57` compact counts round twice; F4 Low `lib/format.ts:79` large compact counts lose Indian grouping; F10 Low `exploreCopy.ts:272` fund-size output omits Indian grouping.
- F5 Med `ScreenerPage.tsx:155-171` an old response survives filter changes; F6 Med `:44-57` query numbers accepted outside API bounds; F7 Med `:388-397` out-of-range page shows contradictory results.
- F8 Med `SectorRotation.tsx:95-97` rotation values inaccessible to screen readers (keep test A8 green).
- F9 Low `ScoreCard.tsx:18-26` a falling score shows a positive change.
- F11 Med `RankedFundTable.tsx:119-133` list variants cannot be expanded (check the X2-20 packet and tests; may be intended).
- **F12 High (INTEGRATION, mine)** `frontend/src/shell/routes/explore.route.tsx:13-15`: routes still load placeholder pages. Wire the real pages: home, category, AMC, screener, compare, stocks (`StockFundsPage`), watchlist, fund page, methodology (behind login), scenarios as built.
- **F13 Med (INTEGRATION, mine)** `ExploreFundPage.tsx:138-145`: the calculator and the overview tile (`calcSlot`, `fitSlot` are `null`) are never mounted; wire `CalculatorCard` and the Fit card into the Overview slots.
Next step for these: relaunch ONE Sonnet subagent (background) to verify each finding against the code and write two Codex handoffs (`2026-12-08-explore-fix-backend-handoff.md`, lane `unifolio-explore-fixbe`, branch `batch/fix-be`; `...-fix-frontend-handoff.md`, lane `unifolio-explore-fixfe`, branch `batch/fix-fe`, both cut from batch/x4), keeping owner-decision items out of the handoffs. The prompt the stopped subagent had is in the transcript of the previous session; rebuild it from this list.

## 4. Owner decisions pending
1. **The "as of" scan test fails** (`frontend/src/lib/dataDates.test.ts`, the scan from task E-6): it forbids hard-coded "as of"/"as on" in `features/` and `components/` except an allowlist. `exploreCopy.ts` and `exploreCopy.test.ts` hold about ten mockup-approved "as of {date}" phrases. Options: (a) add both files to `SCAN_ALLOWLIST` (recommended: the mockup wins, owner approved the copy), or (b) move the Explore date phrases onto the `dataDates.ts` formatter (changes approved copy). Asked, not answered.
2. The ten earlier items from handoff 3 section 4 (fund page order, cost strip, grey pills, stock-name links, InSimpleWords wiring, unsigned score change line, hand-entered AMC notices, TER chip under Regulatory, methodology route behind login, failed-night metrics row) plus the six flagged sentences of the score methodology draft (`backend/app/content/explore_score_methodology.md`), `exploreHomeCopy.countersLabel`, `fitCard.consentFailed`, the colour-mix tokens, and the empty Portfolio, Performance and Risk tabs.
3. F2 and F1 (term sentences), after verification.

## 5. Do next (in order)
1. Confirm the H3-RT3 type errors are all TS2307, then merge `batch/x3-rt3` into x3 and x4; write the Antigravity packet for the compare card rows (use the X3-9 packet's "Left out on purpose" list; copy keys `rowTop10`, `rowManager`, `managerNotAvailable`; test ids `ex-compare-row-top10`, `ex-compare-row-manager`); the existing `batch/x3` compare card must be extended, so cut a clone from batch/x4 after the merge and give the owner the Antigravity prompt (Open folder, Branch, New).
2. G1 Sonnet review of the four last cards (X4-16, 19, 21, 22) was started and stopped. Relaunch one background Sonnet reviewer (read-only, no node commands). X4-21 deserves the closest look: its author ran no tests, though the integration run passed.
3. Verify the findings and write the two fix handoffs (section 3); give the owner two Codex prompts (new worktrees `unifolio-explore-fixbe`, `unifolio-explore-fixfe`; create them from batch/x4 first) and run the Codex-written tests yourself. Backend tests: one pytest at a time from `backend/` with `-p no:cacheprovider`.
4. Integration wiring (F12, F13, tabs `ready` flags, methodology route behind login). Compose carefully: `ExploreFundPage.tsx` is the conflict hotspot.
5. Fidelity gate (compare built pages with the mockups), integration gates X1 to X4, merge chain, tag `explore-rc`. Postgres-only tests for the manager's staging guide: `test_x4_valuation_tables_pg.py`, `test_explore_watchlist_pg.py`, `test_metrics_job_pg.py`.
6. Update `Docs/orchestration/delegation-log.md` and `decisions.md` (nothing was logged today after the handoff-4 entries: cards merged today, the ScenarioTable fix, the TermTip packet amendment for X4-19 and X4-22, the Codex review results).
7. The staging guide, final commit and manager prompt: only when the owner asks.

## 6. Standing rules
- Every worker prompt to the owner: separate copy-paste block per worker, with "Open this folder", "Branch", "New" or "Reuse". Fully ready-made; never ask the owner to substitute names.
- Keep lanes full: when the owner asks what else can run, say what is free for each worker.
- Never commit the owner's untracked workbooks and PDFs in the main checkout; never discard uncommitted lane or clone work; check `git status` before `git add -A` in an active Codex lane.
- Mockup wins; tokens only; all strings from `exploreCopy.ts` keys; if a PRD, ADR, schema or mockup conflicts, stop and tell the owner.
- WSL git retry on "UtilAcceptVsock" failures; one WSL frontend run at a time (they are slow, 1 to 9 minutes); FE checks: `export MSYS_NO_PATHCONV=1; wsl.exe -d Ubuntu -- bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" <lane> test|types|lint [paths]`, lanes `ex-x1..ex-x4`, `ex-x3-rt3`, `ag-explore-<wave>-<lane>`.
- Migration numbering is yours; next is 0083.
