# QA Round-2 Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans. Execution here is Claude (orchestrator) with Codex (back end) and Antigravity (front end) lanes; each lane gets a packet generated from this plan (`Docs/orchestration/qa-fixes2-handoffs/`).

**Goal:** Fix what QA round 2 found on staging (build `qa-fixes-rc1`): the failing family Analytics PDF, the Add data and Add Investment flow, scorer table flags and rank, expense-ratio consistency, news and watchlist links, gold and property small items, and leftover clean-up.

**Architecture:** Four lanes off `release/qa-fixes-2`: C1 and C2 (Codex, `backend/**`) and A1 and A2 (Antigravity, `frontend/**`), with disjoint files; Claude merges, runs the API and front-end checks, and screenshots against the mockups. Every back-end change is additive (the old link `ls-staging` shares the API).

**Tech Stack:** FastAPI + SQLAlchemy (Python 3.14 venv), Alembic (no new migration this round; head stays `0099`), React 19 + TypeScript + Vitest, Playwright print pipeline.

**Spec:** `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html` (22 items R2-1 to R2-22, 12 mockups) and `Docs/orchestration/2026-12-17-qa-round2-report.md` (evidence B1 to B7).

## Global Constraints
- Base: qa-fixes-rc1 (8492aff0) plus the round-2 PIN commit 940c5f56, branch release/qa-fixes-2. Alembic head `0099`; this round adds no migration.
- Additive API changes only; no field removed, renamed or changed in meaning. Money is whole-rupee integers on contracts; decimals travel as strings.
- Copy: only strings listed under a task's wording line; `TODO(copy)` marks proposed wording awaiting owner approval. No em dashes in user text, no emoji, no advice wording.
- Look: calm and premium, one accent colour, existing tokens only (see `qa-fixes2-mockups/token-map.md`); desktop 1280 and 1440 px; mobile out of scope.
- Workers never run git; Codex runs no API/TestClient or Postgres tests (listed for Claude); Antigravity runs no shell at all.
- Off limits (manager-owned): holdings-history backfill, rankings rebuild, Tax D3/D4, Vault consent withdrawal, Caddy/CSP (R2-22), staging data loads (PIN file R2-10), the old link `ls-staging`.
- No stamp-duty or tax rate is ever guessed; tax engine waits for the CA.

## Review Focus (not covered by a task's own happy-path tests)
1. A family with 7 members and 28 print sections: the export must finish or name the stuck section within 60 s (tests: C1-1, A1-2).
2. An old API that lacks the new optional fields (`link_kind`, `not_ranked_reason`, `expense_ratio_value`): the screens must behave exactly as today (tests: A2-2, A2-3, A2-4).
3. A fund with no expense ratio at all, or only a stale one: no invented value, no percentile (test: C2-2).
4. Back button and refresh on the full import page for Add data and Add Investment (tests: A1-1).
5. A watchlist with 0, 1, 3 and 4 ticked funds (test: A2-5).

## File structure (who owns what; no file appears in two lanes)
- C1: `services/export/render.py`, `services/reports/tax_doc.py`, valuation append service, `services/dashboard/{instrument_allocation,household_wealth}.py`.
- C2: `scripts/jobs/refresh_ter_daily.py`, `services/fund_page/summary.py`, Explore key numbers and `report_card.py`, `services/explore/fund_updates.py`, insights builder, `services/analytics/scorer_v2/{held_funds,pipeline}.py`.
- A1: shell nav (`ImportProvider`, `AddDataMenu`, `MutualFundsFrame`, `InvestmentsClassRows`), `print/**`, tax copy files, `profile-v2/lib/profileNav.ts`, `HoldingsViewSwitch`, contacts copy, small copy files named in A1-5.
- A2: held-fund page, `features/fund-scores/**`, `features/explore/**` (ContextNumber, ReportCard, UpdatesList, Watchlist*), `features/gold/{GoldDashboardPage,PastHoldingsTab}`.
- Manager (prompts, not lanes): PIN load (R2-10), TER reload and rankings rebuild (R2-6), diagnosis for R2-14, CSP header (R2-22).

## Runs and order
Run 1 of each lane starts at once (4 lanes). Then: Claude merges into `release/qa-fixes-2`, runs checks, sends a fix run per lane, then a front-end/back-end integration pass, the adversarial review gate, tag `qa-fixes-rc2`, staging guide for the manager, QA round 3.
Held until the manager's diagnosis returns: R2-14 (chain estimated cost and the month line). Not built in run 1.

## Tasks
### Task C1-1 (R2-1): Say which print sections are still waiting when an export times out

**Files:**
- backend/app/services/export/render.py (modify)
- backend/tests/core/test_print_pending_diag.py (create; copy the FakePage pattern of backend/tests/core/test_print_url_job.py)

**Interfaces:** Consumes the page attribute `data-print-pending` (comma-separated section ids, written by Antigravity task A1-2 on `document.documentElement`). Produces: the existing `export diag:` warning line gains `pending <id>,<id>` as one more entry via `note()`.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_diag_lists_pending_sections_on_ready_timeout: fake page whose build wait times out and whose evaluate() returns 'tax-gains,holdings' -> the diag entries include 'pending tax-gains,holdings'`
  - `test_pending_ids_are_sanitised_and_capped: ids outside [a-z0-9_-], longer than 40 chars, or more than 30 ids are dropped; the diag line never contains a URL or a number longer than 12 digits`
  - `test_no_pending_entry_when_page_reports_ready: success path adds nothing and logs no diag`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** In `_print_pdf`, when waiting for the ready flag fails or times out, read `document.documentElement.dataset.printPending` with one guarded `page.evaluate` (any exception means no entry), sanitise as above, and add `pending ...` through the existing `note(diag, ...)`. The log is already emitted in the `finally`. No new endpoint, no new setting.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C1-2 (R2-2): Tax PDF: plain notes sentence and an unrealised total row

**Files:**
- backend/app/services/reports/tax_doc.py (modify: `_rules_part` around line 139, the unrealised block around line 206)
- backend/tests/core/test_tax_doc_wording_total.py (create)

**Interfaces:** Produces no API change. The PDF notes text becomes the constant `RULES_NOTE = "These figures use tax rules version {version}. A few inputs are still being confirmed, so treat them as estimates and check with your tax adviser."` (owner-approved 17 Dec; `{version}` is the rules version string already shown on the cover, for example `v2026.1`). The unrealised section gets a final small table titled `Unrealised total` with three rows: long-term, short-term, total. Use the SAME function the Tax & Gains screen uses for its unrealised figures (find it with `git grep -n unrealised backend/app/services/tax*`), never a second sum.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_notes_have_no_internal_field_names: built document text contains none of stt_rate, stamp_duty_rate, elss_lock_in_years, surcharge_bands, slab_choices, surcharge_cap, 'PLACEHOLDERS', 'approved by the CA'`
  - `test_notes_use_the_approved_sentence_with_version`
  - `test_unrealised_total_row_equals_screen_total: for a synthetic member the total row equals the screen service's unrealised long-term + short-term, to the rupee`
  - `test_no_total_table_when_unrealised_section_not_selected`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Replace the `TextBlock(clean_text(report.rule_reviewed))` in `_rules_part` with `RULES_NOTE`; keep `report.rule_reviewed` stored (the admin page still shows it). Append the total table inside the existing `if 'unrealised' in params['sections']` block. Whole-rupee strings via the existing `amount()` helper. Do not touch the D3/D4 admin code or partial-totals logic.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C1-3 (R2-12): Do not save an identical property value row twice

**Files:**
- backend/app/services/assets/valuations.py (function `append`, line 30; called by backend/app/api/real_estate.py at create and in `add_valuation`)
- backend/tests/core/test_valuation_append_idempotent.py (create)

**Interfaces:** Signature of `append(db, asset_id, ValuationIn)` unchanged; it returns the existing row when one already has the same asset, as_of date, value and source.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_same_date_value_source_twice_stays_one_row`
  - `test_same_date_different_value_adds_a_row`
  - `test_same_value_different_source_adds_a_row`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Look up first (asset id, as_of, value, source); return the found row instead of inserting. No migration, no unique index (existing duplicates stay; a clean-up is a separate manager step).
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C1-4 (R2-13): Investments donut and Home bar give the same mutual-fund share; hover shows invested and gain for real estate

**Files:**
- backend/app/services/dashboard/instrument_allocation.py
- backend/app/services/dashboard/household_wealth.py
- backend/app/api/portfolio.py (only if it rounds shares itself)
- backend/tests/core/test_allocation_shares_agree.py (create)

**Interfaces:** Observed on staging (same family): Home bar says Mutual funds 35.9%, Gold 1.9%, Real estate 62.2% (sum 100.0); Investments donut says 36.0, 1.9, 62.2 (sum 100.1) and the real-estate hover shows Invested, Gain and XIRR as dashes. NOTE: the Home donut's 'Real Estate (property and REITs) 62.4%' is a different view (asset class, includes REIT funds) and must NOT change. Produces additive payload fields only: on the Investments allocation entry for real estate, fill `invested` and `gain` from the property totals (the property page already shows invested 1.80 Cr).

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_instrument_shares_match_home_and_investments: one synthetic family -> the three instrument shares on the Investments allocation equal the Home wealth shares and sum to 100.0`
  - `test_shares_use_largest_remainder_rounding`
  - `test_real_estate_entry_has_invested_and_gain_when_properties_exist`
  - `test_asset_class_view_is_unchanged: the REIT-inclusive share is not altered`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** One helper `rounded_shares(values: dict[str, Decimal]) -> dict[str, Decimal]` (one decimal, largest-remainder so the shares sum to exactly 100.0) used by both builders. Do not change the asset-class view.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C2-1 (R2-6): The daily expense-ratio job fails loudly when AMFI pages fail

**Files:**
- backend/scripts/jobs/refresh_ter_daily.py (modify)
- backend/tests/scripts/test_refresh_ter_daily_exit.py (create)

**Interfaces:** Today a 429 on a page logs `success=False` but the process exits 0, so nothing alerts. Produces: exit code 1 and one stderr line `ALERT ter-daily: <n> of <m> pages failed` when any page still fails after the existing retries; exit 0 only when every page loaded. Rows already stored by a partial run are kept.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_failed_page_exits_nonzero (fake fetcher raising 429 on page 5)`
  - `test_all_pages_ok_exits_zero`
  - `test_alert_line_has_counts_and_no_url`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Count failures inside the existing loop; return 1 from `main()` at the end. No new setting, no retry change.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C2-2 (R2-8): One expense-ratio source for the three places on the fund page

**Files:**
- backend/app/services/fund_page/summary.py (tile, lines ~77 and ~177)
- the Explore key-numbers builder (find: `git grep -n "expense_ratio" backend/app/services/explore`)
- backend/app/services/explore/report_card.py (the cost row; reason `no_cost_data`)
- backend/tests/core/test_expense_ratio_one_source.py (create)

**Interfaces:** Observed: HDFC Corporate Bond shows 0.38% in 'Fund at a glance' (summary tile), a dash in 'Key numbers' and 'Expense ratio not available' in the report card. Reuse the latest-non-empty helper added in round 1 (`ter_for` in `backend/app/services/analytics/scorer_v2/inputs.py`, or `latest_ter` if you find the one the summary tile uses; keep ONE). Produces additive fields: on the key-number entry for expense ratio and on the report-card cost row: `expense_ratio_value: str | null` (two decimals, no % sign) and `expense_ratio_as_of: str | null` (`YYYY-MM`). Existing fields keep their meaning.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_key_numbers_show_latest_ratio_when_no_peer_context`
  - `test_report_card_cost_row_carries_ratio_when_percentile_missing (band stays null; value present)`
  - `test_three_places_agree_for_a_fund_with_a_stale_ratio`
  - `test_all_fields_null_when_fund_has_no_ratio_at_all`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Resolve the ratio once per request and pass it to the three builders. Do not invent a percentile when peers are missing.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C2-3 (R2-17): Say what kind of link every news row has

**Files:**
- backend/app/services/explore/fund_updates.py (UpdateItem near line 53; `_update` near line 107)
- backend/tests/services/explore/test_fund_updates_url.py (add tests; keep the existing ones passing)

**Interfaces:** Produces an additive field on each news item: `link_kind: "source" | "fund_page" | "none"`. `source` = `url` is an absolute https link to the real article (never replaced by a fund-page link); `fund_page` = `url` is the relative fund-page link (`/explore/funds/<id>?tab=...`); `none` = `url` is null. `url` itself is unchanged.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_link_kind_source_for_article_items`
  - `test_link_kind_fund_page_for_templated_updates`
  - `test_link_kind_none_when_no_url`
  - `test_source_url_is_never_overwritten_by_a_fund_link`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Compute `link_kind` from `url` in one place. Check on the way that the GDELT-backed items keep the article url end to end and report if any path drops it (decisions list).
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C2-4 (R2-21): Never show a percentage above 100 in the insights text

**Files:**
- backend/app/services/fund_page/insights/rules.py (`_pct(value: Decimal) -> str`, line 69) and, only if a share is formatted there too, backend/app/services/dashboard/portfolio_insights.py (`_pct`, line 35)
- backend/tests/core/test_insights_percent_clamp.py (create)

**Interfaces:** Observed: `_pct(100.5)` returns `100.5%`. Produces: share and overlap percentages are clamped to 0..100 before formatting; other numbers (returns, gains) are not clamped.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_share_percent_never_above_100`
  - `test_gain_percent_above_100_is_not_clamped`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Clamp at the formatting boundary of share-type values only.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C2-5 (R2-7): Find why a scored fund has no rank, and say so in the payload

**Files:**
- backend/app/services/analytics/scorer_v2/held_funds.py (rank at line 33 and 79)
- backend/app/services/analytics/scorer_v2/pipeline.py (rank rules near lines 123 to 160)
- backend/tests/core/test_not_ranked_reason.py (create)

**Interfaces:** Observed on staging: Parag Parikh Flexi Cap (Direct) has score 88.0 and 'Excellent' but rank `-`, while other Flexi Cap funds show `2 of 23`. Known reasons rank is null: tier PROVISIONAL (pipeline line ~159), a group flagged `not_ranked` (small group), or the score row missing `rank`. FIRST find which applies by reproducing with a synthetic fixture (a FULL-tier fund with the cost part missing) and say what you found. Produces an additive field on each held-fund score-table row: `not_ranked_reason: "provisional" | "small_group" | "data_gap" | null` (null whenever `rank` is not null).

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_reason_provisional_when_tier_provisional`
  - `test_reason_small_group_when_group_not_ranked`
  - `test_reason_null_when_rank_present`
  - `test_full_tier_fund_with_missing_cost_part_still_gets_a_rank (only if your finding shows this is a bug; otherwise state in the report why not)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Report the root cause in `decisions` before anything else. If the cause is a data state on staging (not code), add only the reason field and the tests for it.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-1 (R2-4): Add data and Add Investment: a pop-up to choose, then the whole page

**Files:**
- frontend/src/shell/nav/ImportProvider.tsx
- frontend/src/shell/AddDataMenu.tsx
- frontend/src/features/mutual-funds/frame/MutualFundsFrame.tsx
- the import page route and its page (`paths.ts` in `frontend/src/shell/nav/` holds the `/import` path)
- tests next to each (update the round-1 tests that pin the overlay; list each change)

**Interfaces:** Round 1 made the whole import flow open as an overlay. Restore the whole page. Add data: the small pop-up only asks which family member (keep today's chooser strings and rules; the page you were on stays visible behind it). After Continue, navigate to the full import page for that member, exactly like before round 1. Back returns to the page the user started on (keep that origin in route state). Add Investment: keep today's two steps exactly (member, then kind of investment; every string, step and rule unchanged); after the kind is chosen, open the full page for it, not a pop-up. Refresh on the full page keeps the page. Nothing else about Add Investment changes.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `chooser_is_a_popup_over_the_current_page`
  - `continue_navigates_to_the_full_import_page_for_the_member`
  - `back_returns_to_the_origin_page`
  - `refresh_on_the_import_page_keeps_it`
  - `add_investment_two_steps_unchanged_then_full_page`
  - `closing_the_chooser_leaves_the_page_untouched`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Reuse the existing import route and page (it still exists for deep links). Delete only the overlay rendering of the flow, not the chooser.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-2 (R2-1): Print page: name the sections still waiting; ask once for the family holdings

**Files:**
- frontend/src/print/PrintReadyGate.tsx
- the print sections that request the family holdings: they call `frontend/src/features/dashboard/api.ts` line ~113 (`/household/aggregate/holdings`) through their section components under `frontend/src/print/` and `frontend/src/features/**/print*`; search by that function name
- tests: frontend/src/print/PrintReadyGate.test.tsx (create or extend)

**Interfaces:** Produces the root attribute `data-print-pending` = comma-separated ids from `sectionIds` that have not reported settled, written at the moment the 60 s timer sets `data-print-error`, and removed when the page becomes ready. Backend task C1-1 reads it. On staging the family export asked for the same holdings six times and one of 28 sections never reported.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `gate_sets_pending_ids_when_timeout_fires`
  - `gate_clears_pending_when_all_sections_settle`
  - `holdings_requested_once_for_all_print_sections (spy on the fetcher: one call for a page with several sections)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Use one shared query key (or one provider-level fetch) for the family holdings in print mode; sections read from it. Do not change section ids, the 60 s limit or the ready/error attributes.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-3 (R2-2): Tax tab chip wording

**Files:**
- frontend/src/components/reports/reportsCopy.ts (line 8, `rules`)
- frontend/src/features/mutual-funds/tax-gains/taxGainsCopy.ts (line 4, `rules`)
- their tests

**Interfaces:** Owner-approved 17 Dec. Change `rules` to `"Rules {version}. Estimates only, not tax advice."` in both files. Leave `rulesChanged` and everything else as is.

**New wording (owner-approved unless marked TODO(copy)):** Rules {version}. Estimates only, not tax advice.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `rules_chip_reads_estimates_only`
  - `rules_chip_no_longer_says_ca_reviewed`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Two string edits plus test updates.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-4 (R2-16): Profile menu: Data sources

**Files:**
- frontend/src/features/profile-v2/lib/profileNav.ts
- profileNav.test.ts and ProfileNav.test.tsx
- frontend/src/shell/nav/paths.ts and registry only if the route needs it (it exists: `paths.dataSources` = `/profile/data-sources`, registry id `profile-data-sources`)

**Interfaces:** Add one menu item labelled `Data sources` directly after `Documents`, linking to the existing route. No badge. The existing page is unchanged.

**New wording (owner-approved unless marked TODO(copy)):** Data sources

- [ ] **Step 1: Write the failing tests** (exact names):
  - `menu_lists_data_sources_after_documents`
  - `data_sources_item_opens_the_existing_route`
  - `no_new_badge_on_the_item`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** One array entry plus tests that pin label and path.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-5 (R2-19): Remove the two permanent New badges and make the guard real

**Files:**
- frontend/src/shell/InvestmentsClassRows.tsx (lines ~49 to 51: Gold row, `assetsShellCopy.rows.new`)
- frontend/src/features/mutual-funds/holdings/HoldingsViewSwitch.tsx (line ~45: X-Ray `newTag`)
- frontend/src/features/folio-health/folioHealthCopy.ts (line 4) and frontend/src/features/mutual-funds/overview/synopsisCopy.ts (line 3): unused New strings
- frontend/src/shell/noPermanentNewBadges.test.ts

**Interfaces:** Remove both badges and the unused strings. The existing guard searches for a `<NewBadge` component that does not exist, so it can never fail: rewrite it to fail on (a) any JSX text or copy value equal to `New` / `new` used as a badge label outside a date-gated component, and (b) the strings `newTag` and `rows.new`.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `gold_row_has_no_new_badge`
  - `xray_switch_has_no_new_tag`
  - `guard_fails_when_a_permanent_badge_string_is_added (add a temp fixture string in the test, assert the scanner flags it)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Scan `frontend/src` with the same approach other guard tests in the repo use (see `frontend/src/features/mutual-funds/guards.test.ts`).
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A1-6 (R2-20): Contacts group titles use the approved wording

**Files:**
- frontend/src/features/contacts/contactsCopy.ts (lines ~110 to 112)
- its test

**Interfaces:** Titles: `Your distributors` and `Regulators and complaints` (approved). Today they read `Found in your statements` and `Complaints and regulators`.

**New wording (owner-approved unless marked TODO(copy)):** Your distributors / Regulators and complaints

- [ ] **Step 1: Write the failing tests** (exact names):
  - `group_titles_match_the_approved_wording`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Two string edits plus the test.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A2-1 (R2-5): Held-fund page: stat band across the full width, no empty block

**Files:**
- the held-fund overview page (route /portfolio/mutual-funds/funds/:id; find the component that renders `Current value`, `Invested`, `Total gain`, `XIRR` next to `ScoreCard`: `git grep -n "Unifolio score" frontend/src`)
- its test

**Interfaces:** On staging the left box under the fund header stretches to the height of the score card and shows a large empty area. Build mockup 4 After: the stat band is full width; the score card and risk diagnostics flow beneath it. No stretched empty box at 1280 and 1440 px.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `stat_band_is_full_width_and_not_stretched`
  - `score_card_renders_below_the_band`
  - `no_element_has_a_forced_min_height_equal_to_the_card (assert the band container has no fixed or stretched height class)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Layout change only (grid areas or stacking); no copy change.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A2-2 (R2-7): Scores table: plain flags and a rank or a reason

**Files:**
- frontend/src/features/fund-scores/fundScoresLogic.ts (line ~33 builds `DATA INCOMPLETE: ${metric}`)
- the fund scores table component and copy file in the same folder
- frontend/src/types/qaFixes.ts or the table row type (add optional `not_ranked_reason`)
- tests next to each

**Interfaces:** Plain flags replace the capital-letter text: expense ratio -> `Expense ratio missing for now`, P/E -> `P/E missing for now` (proposed; awaiting owner approval, so keep them as constants in the copy file marked `TODO(copy)`). Rank cell: show the rank when present; when `rank` is null and the new optional field `not_ranked_reason` is set show `Not ranked yet` (proposed, `TODO(copy)`) with the reason as a tooltip: provisional = `Needs more history`, small_group = `Too few funds in its group`, data_gap = `Data missing`. When the field is absent (older API) show the dash as today.

**New wording (owner-approved unless marked TODO(copy)):** Expense ratio missing for now / P/E missing for now / Not ranked yet (+3 tooltips), all TODO(copy)

- [ ] **Step 1: Write the failing tests** (exact names):
  - `flag_text_is_plain_for_ter_and_pe`
  - `rank_shown_when_present`
  - `reason_shown_when_rank_null_and_reason_set`
  - `dash_when_no_reason_field`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Copy goes in the copy file; the table reads the optional field defensively.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A2-3 (R2-8): Expense ratio: one value in all three places

**Files:**
- frontend/src/features/explore/components/ContextNumber.tsx and ContextNumber.props.ts
- frontend/src/features/explore/components/ReportCard.tsx
- frontend/src/features/explore/exploreCopy.ts (`no_cost_data` near line 548; `expenseMissing` line 105)
- types: frontend/src/features/explore/types.ts
- tests next to each

**Interfaces:** Backend task C2-2 adds optional `expense_ratio_value` (string, two decimals) and `expense_ratio_as_of` (`YYYY-MM`) to the key-number entry for expense ratio and to the report-card cost row. Build mockup 6 After: Key numbers shows `0.38%` with a small `as of Oct 2026` line instead of a dash; the report card cost row shows the ratio when there is no peer comparison instead of `Expense ratio not available.` Use the existing comparison sentence when a percentile exists. New strings (proposed; `TODO(copy)`): `as of {month} {year}` and `Expense ratio {value}%.` Everything else keeps today's text. If the fields are absent, behave exactly as today.

**New wording (owner-approved unless marked TODO(copy)):** as of {month} {year} / Expense ratio {value}%. both TODO(copy)

- [ ] **Step 1: Write the failing tests** (exact names):
  - `key_number_shows_value_and_as_of_when_fields_present`
  - `key_number_unchanged_when_fields_absent`
  - `report_card_shows_ratio_when_no_percentile`
  - `report_card_keeps_comparison_sentence_when_percentile_exists`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Read only from the payload; no client-side maths.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A2-4 (R2-17): News rows: the arrow always means a site opens

**Files:**
- frontend/src/features/explore/components/UpdatesList.tsx and its types
- frontend/src/features/explore/types.ts (add optional `link_kind`)
- UpdatesList.test.tsx

**Interfaces:** Backend task C2-3 adds `link_kind: "source" | "fund_page" | "none"` on each item (`url` unchanged). Mockup 7 After: `source` -> row is a link that opens `url` in a new tab (`target=_blank`, `rel=noopener noreferrer`) with the existing arrow; `fund_page` -> in-app link to the fund page tab, no outward arrow, label unchanged; `none` -> not a link, no arrow, no pointer cursor. If `link_kind` is absent derive it: `url` starting `http` -> source, starting `/` -> fund_page, null -> none. Keep every existing string.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `source_row_opens_url_in_new_tab_with_arrow`
  - `fund_page_row_is_in_app_without_outward_arrow`
  - `none_row_is_not_clickable_and_has_no_arrow`
  - `kind_is_derived_from_url_when_field_missing`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** One small helper `linkKind(item)` in the component folder.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A2-5 (R2-18): Watchlist: tick funds to compare

**Files:**
- frontend/src/features/explore/WatchlistPage.tsx
- frontend/src/features/explore/components/WatchlistRow.tsx
- the existing compare tray hook frontend/src/features/explore/useCompareTray.ts (use as is)
- tests next to each

**Interfaces:** Mockup 8 After. Each watchlist row gets a checkbox bound to the existing compare tray (`tray.add/remove/has`, max 3). The existing `Compare side by side` button turns on at two funds and links to `tray.href`. Accessible name uses the existing compare copy (`exploreCompareCopy`), with the fund name. No new visible words.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `ticking_two_rows_enables_compare_and_links_to_tray_href`
  - `third_tick_allowed_fourth_blocked_with_existing_full_state`
  - `unticking_removes_from_tray`
  - `checkbox_state_matches_tray_after_reload (sessionStorage)`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Reuse the tray; do not add state.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task A2-6 (R2-15): Gold page: one price date; empty Past holdings sentence

**Files:**
- frontend/src/features/gold/GoldDashboardPage.tsx (header `Prices as on ...` and the value card date)
- frontend/src/features/gold/PastHoldingsTab.tsx and goldPastCopy.ts
- tests next to each

**Interfaces:** Mockup 11 After. The header and the Total gold value card both show the price date from the same field (staging showed 16 Dec in the header and 17 Dec on the card). Past holdings with no rows shows the approved sentence `No past holdings yet.` under the heading; the table headers stay hidden when empty.

**New wording (owner-approved unless marked TODO(copy)):** No past holdings yet.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `header_and_card_use_the_same_date`
  - `past_holdings_empty_shows_sentence_and_no_table_headers`
  - `past_holdings_with_rows_unchanged`
- [ ] **Step 2: Run them and see each fail for the stated reason** (Claude runs Vitest; you cannot, say so in the report).
- [ ] **Step 3: Implement.** Date comes from the payload (`prices_as_of` or the field the header already reads).
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

## Self-review
- Spec coverage: R2-1 (C1-1, A1-2), R2-2 (C1-2, A1-3), R2-3 (not built in run 1: waits for an owner pick of option A or B; default A will be a run-2 task), R2-4 (A1-1), R2-5 (A2-1), R2-6 (C2-1 plus manager reload), R2-7 (C2-5, A2-2), R2-8 (C2-2, A2-3), R2-9 (A2-2 removes the last user of the old Strong/Poor helper if any; else tidy in run 2), R2-10 (manager), R2-11 (calendar pickers: run 2, needs the shared DatePicker from round 1), R2-12 (C1-3), R2-13 (C1-4, A2 reads fields only), R2-14 (held), R2-15 (A2-6), R2-16 (A1-4), R2-17 (C2-3, A2-4), R2-18 (A2-5), R2-19 (A1-5), R2-20 (A1-6), R2-21 (C2-4; other parts run 2), R2-22 (manager).
- Types: `link_kind`, `not_ranked_reason`, `expense_ratio_value`, `expense_ratio_as_of` are named identically in the producing and consuming tasks.

## Decision 17 Dec 2026: R2-14 diagnosis moves into the staging guide
The owner will not send the diagnosis prompt to the manager now, and this laptop has no VM access, so it cannot be run from here. The read-only prompt (artifact section 7: Chain holding purchase date, purity, precision, rate and rate date, making charge, stored invested and value; family gold month components 1 to 17 Dec; Parag Parikh Flexi Cap Direct Growth November `fund_score_v2` row and pool size) becomes **step 0 of the staging guide**: the manager runs it just before staging, and any fix it shows is made then. R2-14 stays out of run 1 and run 2 unless the numbers prove a code error.
