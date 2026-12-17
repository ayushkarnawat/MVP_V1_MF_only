# Handoff c2-run1: Expense-ratio job alert, one expense ratio, news link kind, insights clamp, rank reason

**Worker:** Codex (backend only). **Folder to open:** `C:\Users\Dell\lanes\unifolio-q2-c2`. **Branch:** `batch/q2-c2-be` (new, cut from `release/qa-fixes-2`). **Base:** qa-fixes-rc1 (8492aff0) plus the round-2 PIN commit 940c5f56, branch release/qa-fixes-2.
**Read in order:** `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`, then `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ). Where the standing rules say no new wording, this packet's wording lines win.
**Spec:** `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html` (item ids are in each task header; it wins over the task text) and `Docs/orchestration/2026-12-17-qa-round2-report.md` section B for the evidence.
**Never touch:** `frontend/**`, any file listed under another lane, the Off limits list in the plan.
**Task queue (in this order):** C2-1, C2-2, C2-3, C2-4, C2-5.
Line numbers were read on the base; `git grep -n` is not available to you, so search by symbol and report if the code differs from the task.
**Do not stop for small drift.** If the code differs a little from a task (a constant, a helper's format, a missing example file), follow what the code already does, list it under decisions and carry on. Stop a task only if it needs a file outside its Files list or contradicts the spec in a way that changes behaviour.
**Run tests like this** (the shared temp folder is locked for your sandbox): from `backend/`, `python -m pytest <file> -q -p no:cacheprovider --basetemp=.pytest-tmp`. Delete nothing; leave `.pytest-tmp` for Claude.

## Tasks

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


## Report format
`CODEX REPORT: <key>`: status per task, files changed, tests (red-first, green), response example for every endpoint field you changed, decisions, API/Postgres tests under `For Claude to run`, open questions.
