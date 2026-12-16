# QA Fixes: Back-end Plan (Codex lanes C1, C2, C3)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. Claude generates one Codex handoff per task from this file (Task Q-0.3 of the master plan). Codex reads its handoff only. Every Codex change gets the adversarial review gate. Codex runs service and unit tests; **Claude runs the API (TestClient) tests at integration**.

**Goal:** Implement the back-end half of the 45 artifact items behind Contracts A to D.

**Architecture:** Three lanes on disjoint modules. C1 owns the scorer, C2 owns money, gold and real estate, C3 owns MF numbers, contacts and Explore. Contract payloads are in the master plan and fixtures in `Docs/orchestration/qa-fixes-fixtures/`.

**Tech Stack:** Python, FastAPI, SQLAlchemy, Alembic (0096 head), pytest. Synthetic probes already exist in `Docs/orchestration/qa-synthetic-2026-12-15/` and are converted into permanent tests where a task says "convert".

**Spec:** artifact item ids in each task header (`Docs/orchestration/2026-12-15-qa-ui-mockups.html`, section 6). Master plan constraints apply: off-limits list, whole-rupee integers, no new flags, copy rule.

## Global Constraints

- Line numbers in the artifact come from tag `gre-rc5`; staging runs a later build. **First step of every task: `git grep -n` the named symbol in the lane's base and confirm the line; if the code already changed, report before editing.**
- Test files go next to the existing tests for that module (find with `git grep -l <module> backend/tests`); new file names are given. Test names below are exact.
- A task that needs staging data is marked **pass 2** and is not started until its dependency exists (master Task Q-3.1).
- One commit per task: `q-<lane>: <item ids> <what>`.

## Review Focus (back end)

1. Same total from every path: Home, donut and member sums (C2-1).
2. Rank ties at full precision, and equal scores share a rank (C1-5).
3. Gold rate lookups with no row inside the freshness window return "unavailable", never an old figure (C2-3).
4. ARN register slow or down: strip still returns, names null (C3-3).
5. Reminder email sends once, never twice, and never before the second month exists (C1-7).

---

## Lane C1: Scorer back end (branch `batch/q-c1-scorer-be`)

Files owned: `backend/app/services/explore/score_card.py`, `backend/app/services/analytics/scorer_v2/*`, the two V1 score routes, admin Scorer review service, migration 0098, reminder service and job.

### Task C1-1: Plan label in one case (SC-1)
**Files:** Modify `backend/app/services/explore/score_card.py` (near line 184). Test: `test_score_card_plan_label.py`.
**Interfaces:** Produces `plan: Literal["direct","regular"]` in the score-card payload (Contract A).
- [ ] Write `test_plan_label_direct_when_stored_uppercase` (stores `"DIRECT"` as the real writer does; asserts payload `plan == "direct"`) and `test_plan_label_regular`. Run, expect FAIL.
- [ ] Return the lower-cased plan from the service. Run, expect PASS. Commit.

### Task C1-2: Cost part uses the latest non-null expense ratio (SC-2)
**Files:** Modify `backend/app/services/analytics/scorer_v2/inputs.py` (near line 83). Test: `test_inputs_ter_fallback.py` (convert the SCB probe from `qa-synthetic-2026-12-15/scorer/test_qa_scorer.py`).
**Interfaces:** Produces `ter_for(scheme_id, score_date) -> TerValue(value: float, month: date, stale: bool)` used by the cost part; `stale` is true when the month is older than the score month.
- [ ] Tests: `test_cost_uses_latest_non_null_before_score_date` (rows: Oct 0.70, Nov NULL, plus Nov 0.69 on a second fund; assert 0.70 with `stale=True` for the first, 0.69 `stale=False` for the second), `test_cost_missing_everywhere_is_neutral_50`. Expect FAIL.
- [ ] Implement the lookup with the same rule the stat band uses. Run, expect PASS. Commit. **Republish of November scores is a separate manual correction run (pass 2, owner decision D13), not part of this task.**

### Task C1-3: Admin Scorer review names the missing condition (SC-3)
**Files:** Modify the admin scorer review service. Test: `test_admin_scorer_incomplete_reasons.py`.
**Interfaces:** Produces `incomplete_reason: "pe_missing_month:<YYYY-MM>" | "equity_coverage_below_60" | "ter_missing" | null` per fund row.
- [ ] One test per reason, each asserting the string for a constructed fund. Expect FAIL, implement, expect PASS. Commit.

### Task C1-4: V1 score routes return 404 when the switch is off (SC-4)
**Files:** Modify `backend/app/api/analytics.py` (near line 42) and the fund-page score route. Test: `test_v1_score_routes_gated.py` (API test, Claude runs).
- [ ] `test_v1_score_routes_404_when_score_visible_off` (both routes), `test_v1_score_routes_unchanged_when_on`. Verify first against tag `sv2-retire-rc4` that this is not already fixed; if it is, close the task. Implement the check using the existing `explore.score_visible` setting. Commit.

### Task C1-5: Rank on full precision (SC-7)
**Files:** Modify `scorer_v2/persist.py` (ranking). Test: `test_rank_full_precision.py`.
- [ ] `test_ranks_73_04_73_01_72_94` asserts ranks 1, 2, 3 while displayed scores are 73.0, 73.0, 72.9; `test_equal_full_precision_share_rank` asserts two equal scores share rank 1 and the next is rank 3. Implement, commit.

### Task C1-6: Reason codes (SC-6, covers owner item 1)
**Files:** Modify `score_card.py` `_not_scored_reason` (lines 91 to 97). Test: `test_not_scored_reason_codes.py`.
**Interfaces:** Produces `not_scored_reason(category: str | None, *, plan_known: bool, history_months: int | None, group_size: int | None, data_complete: bool) -> NotScoredReason | None`.
- [ ] Parametrised test `test_reason_by_category`: category to code: liquid funds `liquid`; Arbitrage `arbitrage`; any debt category `debt`; "Other Scheme - Index Funds" and ETFs `index`; Sectoral/Thematic `sectoral_thematic`; Aggressive Hybrid, Balanced Advantage, Multi Asset, Equity Savings `hybrid`; Solution Oriented `solution_oriented`; International fund of funds `fund_of_funds`; and for the 11 scored equity categories `history_under_3_years`, `small_group`, `plan_unknown`, `data_missing` by their inputs, else `None`. Add `test_permanent_reasons_have_show_disclaimer_false_card` (permanent reasons produce no card payload). Expect FAIL, implement, expect PASS, commit.

### Task C1-7: Scorer insight-line reminder email (artifact 5.3)
**Files:** Create migration `backend/alembic/versions/0098_admin_reminders.py`, `backend/app/models/admin_reminders.py`, `backend/app/services/admin/reminders.py`; modify the daily admin job to call `run_due_reminders(db, today)`. Test: `test_admin_reminders.py`.
**Interfaces:** Table `admin_reminders(id, key unique, message, earliest_date date, condition_key text, recipient text, sent_at timestamptz null, created_at)`; seed rows `scorer-insight-line` (earliest 2027-01-16, condition `published_score_months>=2`) and `scorer-insight-line-late` (earliest 2027-01-25, condition `published_score_months<2`). `run_due_reminders(db: Session, today: date) -> list[str]` returns keys sent.
- [ ] Tests: `test_not_sent_before_date`, `test_not_sent_when_condition_false_before_second_month`, `test_sent_once_when_due_and_condition_true`, `test_second_run_sends_nothing`, `test_late_email_sent_on_25_jan_when_still_one_month`, `test_audit_entry_written`. Expect FAIL.
- [ ] Implement via the existing mail service; condition counts distinct published `as_of` months in `fund_scores_v2`. Run service tests; Claude runs the migration upgrade and downgrade. Commit. Email wording is the mockup 15 text (copy rule: that text is approved with the artifact).

---

## Lane C2: Money, Gold and Real Estate back end (branch `batch/q-c2-money-be`)

Files owned: `backend/app/api/home.py`, household aggregate and `services/dashboard/instrument_allocation.py`, `services/gold/*`, `services/real_estate/*`, stamp-duty data and service, migrations 0099 and 0100, data-sources status.

### Task C2-1: One wealth function (HM-1, HM-2, HM-3, HM-6)
**Files:** Modify `home.py` (near line 113), `instrument_allocation.py` (lines 14 to 44); create `backend/app/services/dashboard/household_wealth.py`. Test: `test_household_wealth.py`.
**Interfaces:** Produces `household_wealth(db: Session, family_id: int) -> ContractBWealth`; Home headline, class bar and the Investments donut all call it.
- [ ] Tests: `test_total_is_sum_of_classes` (fixture: 10,480,872 + 478,400 + 18,000,000 = 28,959,272), `test_shares_one_decimal_and_match_donut`, `test_zero_value_duplicate_member_excluded`, `test_untracked_lists_only_missing_classes` (equity is not "untracked"), `test_market_change_basis_is_market_priced_assets`. Expect FAIL.
- [ ] Implement; remove the hard-coded "Coming soon" classes for Debt, Others, Gold, Real Estate. Run, PASS, commit. Investigate the zero member first: if it shares a PAN with another member, merge at read time (no data change).

### Task C2-2: Real estate dashboard fields (HM-5) and GN7 equality (HM-4)
**Files:** Modify the real-estate dashboard service. Test: `test_re_dashboard_fields.py`.
- [ ] Tests: `test_share_of_tracked_wealth_pct_uses_net`, `test_oldest_valuation_date`, `test_dashboard_net_equals_household_class` (equality with C2-1). Implement, commit. If GN7 still differs on staging data (manager check 7), add the failing fixture then fix.

### Task C2-3: Gold sentence and rate freshness (GD-1) (pass 2)
**Files:** Modify `services/gold/same_money.py` (near line 57), `services/gold/benchmark.py` (`_rate`). Test: `test_gold_same_money_signs.py` (convert from `qa-synthetic-2026-12-15/gold-re`).
- [ ] Tests: `test_direction_down_when_value_falls`, `test_amount_is_absolute`, `test_rate_lookup_respects_freshness_window` (no row inside the window returns unavailable), `test_one_year_pct_null_under_365_days` (218-day history), `test_history_since_is_first_rate_date`. Starts after the manager checks the stored 24k rows. Implement, commit.

### Task C2-4: Estimated cost on the purchase date (GD-2)
**Files:** Modify `services/gold/estimate_cost.py` (lines 26 to 52). Test: `test_estimate_cost_purchase_date.py`.
- [ ] Tests: `test_uses_rate_on_purchase_date`, `test_year_only_uses_1_july`, `test_payload_has_making_charge_pct`. Implement, commit.

### Task C2-5: XIRR hint and stale days (GD-3, GD-4)
**Files:** Modify `services/gold/performance.py` (lines 71 to 73), `services/gold/valuation.py` (line 41). Tests: `test_gold_xirr_hint.py`, `test_gold_stale_days_setting.py`.
- [ ] Tests: `test_xirr_hint_needs_year_under_365_days_for_estimated` (347 days), `test_stale_uses_configured_days` (setting 10, rate six business days old is not stale). Implement, commit.

### Task C2-6: Gold fund first, folio imported later (GD-5)
**Files:** Create migration `0100_gold_duplicate_flag.py`; modify the CAS import hook and gold totals. Test: `test_gold_duplicate_after_import.py`.
- [ ] Tests: `test_gold_fund_then_import_marks_duplicate`, `test_duplicate_excluded_from_gold_totals`, `test_user_notice_code_returned`. Implement, Claude runs the migration, commit.

### Task C2-7: Stamp duty (GD-6) (pass 2)
**Files:** Create migration `0099_stamp_duty_rule_source.py` (adds `effective_from`, `source_url`); modify the stamp-duty service and `data/stamp_duty_rules.json`. Test: `test_stamp_duty_purchase_date.py`.
- [ ] Tests: `test_pune_80_lakh_male_urban` (5,60,000 duty plus 30,000), `test_pune_80_lakh_female_urban` (5,10,000), `test_rule_not_yet_effective_returns_needs_input`, `test_delhi_returns_no_rules_status`, `test_response_has_source`. The rate values and real effective dates come from a source the owner or the CA names (decisions D5, D6); do not guess them. Implement, commit.

### Task C2-8: Small gold and property items (GD-8) and data-sources status (TX-2)
**Files:** the consent routes, withdrawal service, property share, CSV export, data-sources service. Test: `test_gre_small_fixes.py`.
- [ ] Tests: `test_consent_routes_404_when_flag_off`, `test_withdrawal_clears_notifications`, `test_share_of_tracked_wealth_uses_net`, `test_csv_header_matches_fields`, `test_data_source_status_not_loaded_for_empty_pin_directory`. Implement, commit.

---

## Lane C3: MF, Explore and Admin back end (branch `batch/q-c3-mf-explore-be`)

Files owned: `services/fund_page/overlap.py`, `services/fund_page/insights/rules.py`, `services/analytics/xirr.py` (lifetime base only), debt-tile service, `services/contacts/*`, `services/dashboard/arn_lookup.py`, `services/explore/*` except the scorer, `api/explore_fit_consent.py`, admin queries.

### Task C3-1: Overlap clamp and percent rounding (MF-3)
**Files:** Modify the fund-page overlap (near line 46) and insights `_pct` (near line 66). Test: `test_overlap_clamp.py`.
- [ ] Tests: `test_two_nifty_50_funds_overlap_is_100_00`, `test_pct_rounds_to_two_decimals`. Implement, commit.

### Task C3-2: Returns base nets a bounced SIP (MF-6)
**Files:** Modify `services/analytics/xirr.py` (lines 151 to 177). Test: `test_returns_base_bounced_sip.py` (convert `q1_returns_base.py`).
- [ ] Tests: `test_uti_returns_nets_reversal` (about 51.2%, not 50.7%), `test_sbi_liquid_unchanged` (13.3%). Implement, commit.

### Task C3-3: Contact suggestions with names (MF-5)
**Files:** Modify `services/contacts/lookup.py`, `services/dashboard/arn_lookup.py`; create `services/contacts/suggestions.py`, `backend/app/data/contact_regulators.json`. Test: `test_contact_suggestions.py`.
**Interfaces:** Produces `build_suggestions(db: Session, family_id: int) -> ContractCContacts`.
- [ ] Tests: `test_distributor_name_from_arn_directory`, `test_unknown_arn_name_null_source_null`, `test_register_timeout_returns_null_not_error` (timeout 3 s, injected), `test_name_cached_24h`, `test_houses_and_registrars_from_holdings`, `test_regulators_static_list_includes_sebi_scores`, `test_existing_contacts_excluded`. Implement; nothing is added to the user's contacts automatically. Commit.

### Task C3-4: Debt tile reasons (MF-7)
- [ ] Tests: `test_holdings_state_not_loaded_when_no_footer`, `test_holdings_state_no_ratings_when_file_has_none`, `test_holdings_state_ok`. Add `holdings_state` to the debt tile payload. Commit. Loading the SBI file is the manager's job (check 5).

### Task C3-5: Tax report failure (MF-8) (pass 2)
- [ ] Step 1 is manager check 1 (the job's `error_code` and the log). Write `test_report_create_conflict_codes` (409 and 429 return distinct codes the dialog can show) now; implement the real cause fix only after the diagnosis names it, with a test that reproduces it.

### Task C3-6: Explore fit and consent strip (EX-1, TX-1)
**Files:** Modify `api/explore_fit_consent.py` (line 39) and the fit service. Test: `test_explore_fit_states.py` (convert `explore-frontend/test_qa_e1_fit_states.py`).
- [ ] Tests: `test_consent_text_strips_double_asterisks`, `test_fit_reads_latest_non_null_expense_ratio`, `test_draft_consent_returns_consent_required`, `test_published_not_accepted_returns_consent_card`, `test_accepted_returns_fit`. Implement, commit. Publishing the consent text is the owner's action, not code.

### Task C3-7: Percentile gating and ELSS and counts (EX-2, EX-3, EX-6)
**Files:** `services/explore/overview.py` (line 71), `services/analytics/scheme_universe.py` (line 150), `services/explore/lists.py` (line 234), stock-count payload. Test: `test_explore_overview_percentile.py`, `test_explore_elss_group.py`, `test_stock_counts.py`.
- [ ] Tests: `test_percentile_hidden_when_rank_switch_off`, `test_template_has_no_doubled_word` ("small cap fund" not "small cap fund funds"), `test_bare_elss_series_not_in_elss_top5` (the 5 closed-ended series stay a separate unranked group), `test_stock_counts_current_and_exited` (258 and 5). Implement, commit.

### Task C3-8: News links (EX-4) (pass 2)
**Files:** Modify `services/explore/fund_updates.py` (lines 34 to 35 and 114). Test: `test_fund_updates_url.py`.
- [ ] Tests: `test_templated_item_links_to_holdings_tab`, `test_item_without_source_has_url_null`. Implement; running the news job is the manager's check 6. Commit.

### Task C3-9: Admin small fixes (TX-3)
- [ ] Tests: `test_reference_data_to_verify_lists_rows`, `test_email_sent_count_matches_rows`. Implement, commit.
