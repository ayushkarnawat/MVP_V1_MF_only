# Explore X3: Screener, Compare (up to 3), Similar Funds, Stock Lookup, Scenarios (release 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-07-explore-master-plan.md` and `2026-12-07-explore-antigravity-packet-standard.md`. X2 (metrics table, J2, shared table, watchlist) must be on the release candidate. Each feature in this plan sits behind its own route and can be dropped without touching the rest; the only shared piece is the table.

**Goal:** Filter the whole market by category, fund house, plan, cost, size, 3-year return, risk and history; compare up to three funds side by side with the overlap between each pair and with the user's portfolio; see similar funds; find which funds hold a stock; see how a fund did in each stored market scenario.

**Architecture:** All reads from `explore_fund_metrics` and existing tables, no new table. Similar funds are precomputed by J2 into `similar_ids`. Compare reuses the existing pair-overlap function and X1's portfolio-fit. Scenarios wrap the stored scenario results.

**Spec:** Explore plan v4: 0G (release 3), 7 (screener, compare, similar, stocks, scenarios; E8, E10), 12.3. Mockups: S5, S6, S9 d, S23 (compare tray strip), S8. What-If's calculator is the X1 calculator (S24); S7 is superseded.

## Global Constraints

Master plan constraints apply. Specific to X3: compare takes at most 3 funds (Q25 B); the screener uses an allow-list of filters and sorts, never free text; ranks and scores stay hidden by their flags; a stock lookup says "among funds with published holdings" because holdings exist for only part of the market; similar funds never use the words "best" or "recommended"; no advice.

## Review Focus

Compare with a fund that has no holdings file (overlap shown as unavailable with the reason, the rest of the row still shown); a compare link with four ids (rejected with a clear message); a screener query that matches nothing ("Loosen cost or size" and a Reset button); a stock held by a fund with no latest batch; a scenario the fund did not live through ("This fund did not exist then").

## Tasks

| # | Task | Worker | Size |
|---|---|---|---|
| X3-1 | `GET /explore/funds` (screener) | Codex-BE | M |
| X3-2 | `GET /explore/compare` | Codex-BE | M |
| X3-3 | Similar funds: J2 precompute and endpoint | Codex-BE | M |
| X3-4 | `GET /explore/stocks/{isin}/funds` | Codex-BE | S |
| X3-5 | `GET /explore/funds/{id}/scenarios` | Codex-BE | S |
| X3-6 | J3 price gap repair (only if J1 is seen to miss nights) | Codex-BE | S, conditional |
| X3-7 | Routes, compare tray state, filter components, "Try in What-If" link | Codex-FE (shell: both reviewers) | M |
| X3-8 | Screener page (S5) | Antigravity | L |
| X3-9 | Compare page and tray (S6, S9 d, S23 strip) | Antigravity | L |
| X3-10 | Similar funds block and stock lookup page | Antigravity | M |
| X3-11 | Scenarios block | Antigravity | S |
| X3-12 | Integration gate and carry-over list | Claude | S |

## Backend tasks (Codex)

### Task X3-1: Screener
**Files:** Create `backend/app/services/explore/screener.py`; extend router; Test `backend/tests/services/explore/test_screener.py`, `backend/tests/api/test_explore_screener.py`; golden `screener.json`.
**Interfaces:** `screen(db: Session, user_id: UUID, f: ScreenFilters) -> ListResult` with `ScreenFilters(category, amc, plan, cost_max, size_min, ret3y_min, risk, history_min, sort, dir, page, size)`; `GET /explore/funds?...`; same envelope as X2-8; optional partial indexes only if the measured scan exceeds 50 ms (record the number).
- [ ] **Step 1: red tests.** `test_each_filter_narrows`; `test_unknown_sort_rejected`; `test_empty_result_has_hint_code`; `test_history_min_excludes_young_funds`; `test_held_flag_present`; `test_rank_null_when_flag_off`; `test_mount_requires_login`. **Steps 2 to 5:** run, implement, pass, commit.

### Task X3-2: Compare
**Files:** Create `backend/app/services/explore/compare.py`; extend router; Test + golden `compare.json`.
**Interfaces:** `compare(db: Session, user_id: UUID, ids: Sequence[UUID], scope: Scope) -> CompareResult` (rows: returns, risk, cost, size, held; `pair_overlaps` from the existing pair-overlap function in `services/fund_page/overlap.py`; `portfolio_overlap` per fund from `portfolio_fit`); more than 3 ids raise `TooManyFunds` (HTTP 422, code `too_many`).
- [ ] **Step 1: red tests.** `test_three_funds_pair_overlaps_equal_existing_function`; `test_four_ids_rejected`; `test_fund_without_holdings_overlap_unavailable_with_reason`; `test_duplicate_id_collapsed`; `test_under_100ms_budget` (timed on the fixture). Steps 2 to 5 as usual.

### Task X3-3: Similar funds
**Files:** Modify `backend/app/services/explore/metrics_job.py`; Create `services/explore/similar.py`; extend router; Test.
**Interfaces:** `top_similar(pool_holdings: Mapping[UUID, Sequence[HoldingRow]], k: int = 5) -> dict[UUID, list[UUID]]` (pair overlap inside the category pool; written to `similar_ids` by J2 from the holdings J2 already reads); `GET /explore/funds/{id}/similar` reads the column.
- [ ] **Step 1: red tests.** `test_top_five_by_overlap_within_category`; `test_fund_without_holdings_has_none`; `test_endpoint_reads_stored_ids`; `test_j2_runtime_increase_recorded` (VM). Steps 2 to 5 as usual.

### Task X3-4: Stock reverse lookup
**Files:** Create `backend/app/services/explore/stock_funds.py`; extend router; Test + golden.
**Interfaces:** `funds_holding(db: Session, user_id: UUID, isin: str, plan: str | None) -> StockFundsResult` (each fund's latest written batch only, largest weight first, `held` flag, `basis: "among funds with published holdings"`).
- [ ] **Step 1: red tests.** `test_latest_batch_only`; `test_ordered_by_weight_desc`; `test_unknown_isin_empty_with_reason`; `test_basis_label_present`. Steps 2 to 5 as usual.

### Task X3-5: Scenarios
**Files:** Create `backend/app/services/explore/scenarios.py`; extend router; Test + golden.
**Interfaces:** `scenarios_for_fund(db: Session, scheme_id: UUID) -> list[ScenarioRow]` reading the stored scenario results (read only, no recompute); a scenario older than the fund returns `{"status": "unavailable", "reason": "fund_not_existing"}` for that row.
- [ ] **Step 1: red tests.** `test_rows_equal_stored_results`; `test_scenario_before_launch_unavailable`; `test_no_write`. Steps 2 to 5 as usual.

### Task X3-6 (conditional): J3 gap repair
Built only if X1's five-night check or later logs show J1 missing nights. Weekly Sunday 04:00 job `explore-nav-gap-repair`: finds live funds with holes in the last 90 days and refills them from the price source with concurrency about 20 and one retry. Red tests: `test_finds_holes_in_last_90_days`; `test_idempotent`; `test_limits_concurrency`.

## Front-end foundation (Codex)

### Task X3-7: Routes, compare tray state, filters, the What-If link
**Files:** `explore-screener.route.tsx` (`/explore/screener`), `explore-compare.route.tsx` (`/explore/compare`), `paths.ts`, `registry.test.ts`; `features/explore/useCompareTray.ts`; `components/ScreenerFilters.tsx`; the fund page header link "Try in What-If" for funds the family does not hold (facts only, no advice; confirm the What-If tab accepts any fund and record what it needs).
**Interfaces:** `useCompareTray(): { ids: string[], add(id), remove(id), full: boolean }` (maximum 3, kept in the address as `?ids=a,b,c`); naming differs from the existing held-funds `ComparePage` (`FundComparePage`).
- [ ] **Step 1: red tests.** tray add, remove, full state at 3, URL round trip; registry test for both routes; `ScreenerFilters` emits the allow-listed query; the link renders only for not-held funds. **Steps 2 to 5:** run via `wave-fe-check.sh`, implement, pass, commit.

## Antigravity packet cards

| Card | Mockups | Route | Builds | Test id prefix |
|---|---|---|---|---|
| X3-8 Screener | S5, S8 a (empty result) | `/explore/screener` | `ScreenerPage.tsx`, uses `SortableTable`, `FilterChips`, `Pagination`, `ScreenerFilters` | `ex-screen-` |
| X3-9 Compare | S6, S9 d, S23 (tray strip) | `/explore/compare`, tray on lists and fund pages | `FundComparePage.tsx`, `components/CompareTray.tsx`, `CompareTable.tsx` | `ex-compare-` |
| X3-10 Similar and stock lookup | composed (no mockup; owner approves): similar funds from the S6 row style; stock lookup from S3's list style | block on the fund page, `/explore/stocks/:isin` | `components/SimilarFunds.tsx`, `StockFundsPage.tsx` | `ex-similar-`, `ex-stock-` |
| X3-11 Scenarios | composed (no mockup) | block on the Performance tab | `components/ScenarioTable.tsx` | `ex-scen-` |

Acceptance beyond the standard: the tray says "3 of 3" at the limit and disables further adds; compare rows are returns, risk, cost, size, overlap between each pair and with the portfolio, "You hold"; the fund-house mark is `SchemeLogo`.

### Task X3-12: Integration gate and carry-over list (Claude; nothing is deployed per wave)
- [ ] **Step 1: integration gate on the developer machine, before this wave merges into `batch/explore-candidate`:** compare under 100 ms on the fixture; each feature on its own route; the fidelity gate on S5 and S6; the owner approves the two composed screens.
- [ ] **Step 2: merge.** `--no-ff` into `batch/explore-candidate`; number this wave's migrations from `mf-migration-ledger.md` and check each is additive; run the affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build` and the guards; Sonnet whole-branch review; record in `decisions.md`, `session.md` and the ledger.
- [ ] **Step 3: carried to the one combined staging guide (master plan Task M4, written only when the owner asks; the manager's Claude runs it on the LeapSwitch VM behind `ls-redesign` after everything is built):** no migration; J2's added runtime for similar funds recorded on the VM; J3 only if J1 is seen to miss nights.

## Self-review record

| Check | Result |
|---|---|
| Spec coverage (0G release 3) | screener, compare 3, similar, stock lookup, scenarios each have a task |
| Type consistency (`ScreenFilters`, `ListResult`, `CompareResult`) | `ListResult` is X2-8's |
| Review Focus tests present | X3-1, X3-2, X3-4, X3-5 |
| Proportion | signatures and test names |
