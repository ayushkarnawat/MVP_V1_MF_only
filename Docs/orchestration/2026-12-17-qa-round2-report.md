# QA round 2 report (retest of the QA fixes), 17 Dec 2026

Release under test: tag `qa-fixes-rc1` (`8492aff0`, Alembic 0099) on staging. Two parts: **Section A automated** (done), **Section B manual** (waits for your results from `2026-12-17-qa-round2-manual-guide.md`).

# Section A. Automated QA

## A1. Summary
| Area | Result |
|---|---|
| Back-end fixes (24 tasks) | 19 fixed, 3 partly, 2 not built. About 200 targeted tests, 0 failures. All arithmetic checks matched |
| Front-end fixes (22 tasks, code reading) | 17 fixed, 5 partly, 0 not built. Look versus mockups NOT checked (needs a browser, Section B) |
| Full test suites before staging | Front end 1,096 files passed. Back end passed except 2 tests that fail on the old code too |
| Live site probes (public, no login) | 17 groups pass, 1 regression, 2 wording differences, 1 known header gap |
| Staging steps | Deploy healthy, migrations 0099, gold rates backfilled; TER and SBI Liquid November blocked at the source; 3 exports not yet run |

## A2. Findings, worst first
| # | Severity | What | Where | Suggested fix |
|---|---|---|---|---|
| F1 | **HIGH (regression)** | Old link `ls-staging.unifolio.in` now returns 404 on `/` and `/login`. It returned 200 in round 1 (MF-14 passed) | Live probe | Manager: check what the web server serves for that name and what is in its front-end folder; restore |
| F2 | MEDIUM | Two permanent "New" badges remain, though the owner asked for none: Gold row in Investments (`shell/InvestmentsClassRows.tsx:49`) and the X-Ray switch in Holdings (`HoldingsViewSwitch.tsx:45`). Two unused "New" strings in `folioHealthCopy.ts`, `synopsisCopy.ts`. The test meant to prevent this can never fail (it searches for a component that does not exist) | Front-end audit, confirmed by me | Remove both badges, strings, and make the test scan for the badge text |
| F3 | MEDIUM | Date fields: only the Add-property purchase date has the calendar. Rent and EMI dates, the update-value sheet and every Gold add step still use the browser date box (the owner asked that no date be typed) | Front-end audit | Use the shared DatePicker in those places |
| F4 | MEDIUM | Zero-value member hiding is backend only, no front-end test; the duplicate-member case is manual row RT-10 | Front-end audit | Check RT-10; add the test |
| F5 | LOW (wording) | Contacts group titles differ from the approved wording: built "Found in your statements", "Fund houses and registrars for your funds", "Complaints and regulators"; approved "Your distributors", "Fund houses and registrars", "Regulators and complaints" | Front end and live bundle | Change three strings, or approve the built ones |
| F6 | LOW | Old `scoreBand()` (Strong/Poor) still in `lib/format.ts:159`; nothing calls it | Front end | Delete |
| F7 | LOW | Gold empty state, Vault, and the What-If blocked-units link still go to `/import` as a full route instead of the overlay | Front end | Route them through the overlay |
| F8 | LOW | Journal "See all" and "Manage" are still no-ops | Front end | Wire or hide |
| F9 | LOW | Insights text can show a percentage above 100 ("100.5%"); the overlap table is clamped, this path is not | Back end audit | Clamp the insights percent helper |
| F10 | LOW | Consent routes answer 403, not 404, when the flag is off (plan said 404). No CSV export exists for gold/property, so that item is moot | Back end audit | Accept |
| F11 | NOT BUILT (known) | Returns column nets a bounced SIP (C3-2); real Tax report failure fix (C3-5, replaced by the export address fix, to be proved in RT-01 to RT-03) | Back end audit | Part of the next patch / the CA round |
| F12 | PARTLY | Explore fit card has no "latest expense ratio" rule (C3-6); percentile gating, doubled word and stock counts have no back-end test (C3-7), front end claims them | Audits | Confirm in RT-37, RT-38 |
| F13 | LOW | No content-security policy anywhere; no anti-framing header on the main site | Live probe | Known since round 1; add report-only CSP in a later patch |
| F14 | INFO | Investments donut "coming soon" is decided by the back end bucket status; no front-end test | Front-end audit | Check RT-08 |
| F15 | INFO | PIN to locality autofill is built, but only works once the PIN directory is loaded (the monthly PIN job needs a CSV) | Front-end audit | Check RT-31; load the PIN directory if it is empty |

## A3. Staging steps (from the manager's record, `2026-12-17-staging-deploy-record-qa-fixes.md`)
Deploy healthy (health 200 x3, no tracebacks), Alembic 0099, reminders seeded (2 rows, nothing emailed), stamp-duty table 18 rows (Pune off), gold backfill wrote 47 dates (25 days still missing, mostly weekends; weekday gaps 2 Oct, 20 Oct, 10 Nov, 24 Nov, 17 Dec). Open: expense ratios (AMFI answered 429 again, November still 81% empty, December none); SBI Liquid November not published; the three exports not yet run (RT-01 to RT-03).

## A4. What the automated side could not check
Look and spacing against mockups; any logged-in screen; the real PDFs; the real data numbers. All are in Section B.

---
## Appendix 1. Live probes (raw, from the probe agent; its "Amount to sell" and gold-label misses are corrected in A1: the string is in the live bundle and the gold labels are back-end text)
# QA2 live probe, qa-fixes-rc1, 17 Dec 2026 (GET/HEAD only, no login)

## 1. Health, front pages, headers
| Probe | Status | Result |
|---|---|---|
| API /health run 1 | 200 | 0.16s |
| API /health run 2 | 200 | 0.12s |
| API /health run 3 | 200 | 0.10s |
| App front page | 200 | 0.09s |
| Admin front page | 200 | 0.09s |
| Old link ls-staging front page | 404 | Not 200 or redirect. Old link serves 404 at "/" (finding, may be intended retirement) |
| Strict-Transport-Security | present | max-age=31536000 |
| X-Content-Type-Options | present | nosniff |
| Referrer-Policy | present | strict-origin-when-cross-origin |
| Content-Security-Policy | ABSENT | not sent on app front page |
| X-Frame-Options / frame-ancestors | ABSENT | no clickjacking header |

## 2. Unauthenticated API (API host)
| Route | Status | Result |
|---|---|---|
| /holdings | 404 | not 500; route may live under another path |
| /household/aggregate/tax-gains | 401 | refused |
| /reports/jobs/abc/document | 401 | refused |
| /explore/funds | 401 | refused |
| /explore/funds/0000...0001/score | 401 | refused |
| /funds/0000...0001/score | 404 | gone |
| /contacts/suggestions/grouped | 401 | new route exists, refused |

## 3. App bundle proofs (140 JS files fetched: main + lazy chunks; count = files containing)
| String | Files | Result |
|---|---|---|
| Mutual fund (CAS upload) | 1 | PASS |
| Amount to sell | 0 | FAIL (no "amount to sell", "to sell" or similar anywhere; only "Fund to sell" exists) |
| Real estate (net of loans) | 1 | PASS |
| Unifolio score | 1 | PASS |
| /profile/documents | 2 | PASS |

Approved wording strings (file 2026-12-16-qa-fixes-approved-wording.md):
| String | Files | Result |
|---|---|---|
| Not scored (chip, "liquid funds are not scored") | 1 | found |
| Not scored yet: less than 3 years of history | 1 | found |
| too few funds in this category to rank | 1 | found |
| plan type not known | 1 | found |
| some data is missing for now | 1 | found |
| Funds are ranked on their full-precision scores... | 1 | found |
| Before you add gold or property | 1 | found |
| Read this once. You can withdraw at any time from Profile. | 1 | found |
| XIRR needs a year of history | 1 | found |
| since <date> (gold history) | 9 | found ("since " is generic; not isolated) |
| down ₹<amount> | 0 | NOT FOUND. Gold page has "Your gold is down" / "Your gold is down" wording instead; amount may be built from a template, check by eye |
| choose buyer kind to fill stamp duty | 1 | found |
| Delhi circle rates are not loaded; enter yours | 1 | found |
| Documents live in your Vault. Open Vault to get started. | 1 | found |
| A simple view. To request statements or upload, use the Vault. | 1 | found |
| Open Vault | 1 | found |
| Your distributors | 0 | NOT FOUND. Bundle title is "Found in your statements" instead (differs from approved text) |
| Fund houses and registrars | 1 | found (bundle: "Fund houses and registrars for your funds") |
| Regulators and complaints | 0 | NOT FOUND. Bundle title is "Complaints and regulators" instead |
| not in the register | 1 | found |
| Type a name (optional) | 1 | found |
| names from AMFI's register | 1 | found (matched "names from AMFI") |
| Not available yet | 1 | found |
| Contacts "Open" button | 1 | found as `Open` child text |
| daily rate | 0 | NOT FOUND (could be backend-served text) |
| rate for the month | 0 | NOT FOUND (could be backend-served text) |
| rate on 1 July | 0 | NOT FOUND (could be backend-served text) |

Must be gone or rare:
| Check | Count | Result |
|---|---|---|
| Badge "New" text | 3 files | Folio health badge (`badge:New`), a `newTag` span with "New", a "new" status label (holdings change), a "newChip" on a glance card. Looks like some permanent badges remain (Folio health, newTag span). Review by eye |
| "coming soon" near Gold or Real estate | 0 direct hits | "Coming soon" exists 11 files (disabled links, legend items with ": coming soon" suffix driven by class status); no literal Gold or Real estate pairing in the code |

## 4. Admin front end
| String | Files | Result |
|---|---|---|
| Sent only | 1 | PASS |
| to verify | 1 | PASS |

## 5. Oddities
| Item | Note |
|---|---|
| Speed | all responses under 0.2s, no 5xx seen |
| Old link | ls-staging.unifolio.in/ returns 404 |
| Headers | no CSP and no frame protection on the app |
| Mixed content | not checked beyond bundle text (no http:// scan done) |

## Summary
- PASS: 17 probe groups (health x3, app, admin, 6 of 7 API probes, 4 of 5 must-have strings, admin x2, 3 security headers)
- FAIL: 10 items
- Failures: old link 404; CSP absent; X-Frame-Options absent; "Amount to sell" missing;
- Wording not found: "down ₹", "Your distributors" (bundle has "Found in your statements"), "Regulators and complaints" (bundle has "Complaints and regulators"), "daily rate", "rate for the month", "rate on 1 July"
- Watch: /holdings gives 404 (likely a different path), permanent "New" badges still in code

---
## Appendix 2. Back-end audit, task by task
# QA2 back end audit, tag qa-fixes-rc1 (code read, targeted tests run, nothing edited)
All paths under C:\Users\Dell\lanes\unifolio-q-rel\backend. Tests run one pytest process at a time. Every listed test passed (0 fail).

| Task | Original defect (plain words) | Fix at | Pinning test | Run | Verdict |
|---|---|---|---|---|---|
| C1-1 | Scorer plan label showed wrong case (stored DIRECT) | app/services/explore/score_card.py:216 (plan=...lower()) | tests/core/test_score_card_plan_label.py::test_plan_label_direct_when_stored_uppercase, ::test_plan_label_regular | pass | FIXED |
| C1-2 | Cost part scored a fund neutral when the month's expense ratio was NULL | app/services/analytics/scorer_v2/inputs.py:45-60 (latest non-null, stale flag) | tests/core/test_inputs_ter_fallback.py::test_cost_uses_latest_non_null_before_score_date, ::test_cost_missing_everywhere_is_neutral_50 | pass | FIXED (Nov republish is a manual step, outside code) |
| C1-3 | Admin Scorer review did not say which condition was missing | app/services/admin/scorer_v2_admin.py:30,52,85 | tests/core/test_admin_scorer_incomplete_reasons.py::test_pe_missing_month, ::test_equity_coverage_below_60, ::test_ter_missing | pass | FIXED |
| C1-4 | Old V1 score routes still answered | app/api/explore_score.py:46 (score_visible gate); V1 routes /analytics/funds/{id}/score and /fund-page/{id}/score no longer exist | tests/api/test_v1_score_routes_gated.py::test_v1_score_routes_absent[False/True] | pass | FIXED (differs from plan: 404 in BOTH switch states, routes removed, not "unchanged when on") |
| C1-5 | Rank used rounded scores (73.04 and 73.01 tied) | app/services/explore/score_math.py:36 rank_scores, called from scorer_v2/pipeline.py:123 | tests/core/test_rank_full_precision.py::test_ranks_73_04_73_01_72_94, ::test_equal_full_precision_share_rank | pass | FIXED |
| C1-6 | Not-scored funds had one vague reason | app/services/explore/score_card.py:113 not_scored_group (liquid, arbitrage, index, sectoral_thematic, solution_oriented, fund_of_funds, hybrid, debt, plus history/small_group/plan_unknown/data_missing) | tests/core/test_not_scored_reason_codes.py::test_reason_by_category[...] (110 cases passed in group run) | pass | FIXED (function is not_scored_group(category, reason), not the planned 5-argument signature) |
| C1-7 | No reminder email to add the scorer insight line | app/services/admin/reminders.py:14 run_due_reminders; migration 0098; admin job calls it | tests/core/test_admin_reminders.py (7 tests incl. not_sent_before_date, sent_once, second_run_sends_nothing, late_email_sent_on_25_jan, audit_entry_written) | pass | FIXED (migration upgrade/downgrade not run by me) |
| C2-1 | Home total, class bar and donut disagreed; "Coming soon" classes; zero member listed | app/services/dashboard/household_wealth.py:45 (wealth_amounts :31); used by api/home.py:163, api/portfolio.py:85, api/real_estate.py:432; instrument_allocation.py:11 | tests/core/test_household_wealth.py::test_total_is_sum_of_classes, ::test_shares_one_decimal_and_match_donut, ::test_zero_value_duplicate_member_excluded, ::test_untracked_lists_only_missing_classes, ::test_market_change_basis_..., ::test_negative_real_estate_net_share_is_zero...; tests/api/test_household_wealth.py | pass (22 in group) | FIXED |
| C2-2 | Property dashboard fields missing / net not equal to household class | app/api/real_estate.py:182-183, :432 | tests/core/test_re_dashboard_fields.py::test_share_of_tracked_wealth_pct_uses_net, ::test_oldest_valuation_date, ::test_dashboard_net_equals_household_class | pass | FIXED (GN7 on real staging data not checkable here) |
| C2-3 | Gold "same money" sentence had wrong direction; old rates used with no freshness limit; 1-year % on short history | app/services/gold/same_money.py:62,89-92; services/gold/benchmark.py:11-20 (7-day window) | tests/core/test_gold_same_money_signs.py::test_direction_down_when_value_falls, ::test_amount_is_absolute, ::test_rate_lookup_respects_freshness_window, ::test_one_year_pct_null_under_365_days, ::test_history_since_is_first_rate_date | pass | FIXED |
| C2-4 | Estimated gold cost used the wrong date's rate | app/services/gold/estimate_cost.py:40,50-62 (year uses 1 July; month first-in-month; 15-day window); making_charge_pct :29-32 | tests/core/test_estimate_cost_purchase_date.py::test_uses_rate_on_purchase_date, ::test_year_only_uses_1_july, ::test_payload_has_making_charge_pct, ::test_old_rate_beyond_15_days_is_unavailable | pass | FIXED |
| C2-5 | XIRR hint wrong for estimated cost under a year; stale days hard-coded | app/services/gold/performance.py:74-77; stale days read from setting at services/gold/holdings_reader.py:105, used valuation.py:41 | tests/core/test_gold_xirr_hint.py::test_xirr_hint_needs_year_under_365_days_for_estimated; tests/core/test_gold_stale_days_setting.py::test_stale_uses_configured_days | pass | FIXED |
| C2-6 | Gold fund first then folio import double counts | api/gold.py:226-227,495,542-543 (excluded at read time, notice duplicate_of_mf_folio) | tests/core/test_gold_duplicate_after_import.py::test_duplicate_excluded_from_gold_totals, ::test_notice_returned_when_excluded | pass | FIXED (by design no migration 0100, no stored flag; plan test names differ) |
| C2-7 | Stamp duty wrong / not dated / no source | app/services/real_estate/stamp_duty.py:28-47,67-100; migration 0099; data seed | tests/core/test_stamp_duty_purchase_date.py (11 tests incl. 80 lakh male, female one point lower, before 2022 None, urban disabled, delhi None, source_and_kind) | pass | FIXED as built (Pune urban rows disabled until sign-off; plan's Pune 5,60,000/5,10,000 tests replaced by "not available") |
| C2-8 | Small gold/property items and data-sources status | services/assets/sources.py:20,53 (not_loaded); withdrawal clears notifications; share uses net | tests/api/test_gre_small_fixes.py::test_data_source_status_not_loaded_for_empty_pin_directory, ::test_shared_consent_preserves_403_when_flag_off; tests/core/test_gre_small_fixes.py::test_withdrawal_clears_notifications; test_re_dashboard_fields share test | pass | PARTLY: no CSV export code or header test found in gold/real_estate (csv header item not built); consent routes keep 403 when flag off, plan said 404 |
| C3-1 | Overlap above 100 and 4-decimal rounding | app/services/fund_page/overlap.py:48-49,172 (clamp 0..100, 2 dp); insights/rules.py:69 _pct (2 dp) | tests/core/test_overlap_clamp.py::test_two_nifty_50_funds_overlap_is_100_00, ::test_pct_rounds_to_two_decimals | pass | FIXED (note: insights _pct does not clamp, _pct(100.5) gives 100.5%; only matters if fed over-100 values) |
| C3-2 | Returns base did not net a bounced SIP (UTI 50.7 vs 51.2) | none: app/services/analytics/xirr.py has no lines 151-177 and no returns-base or reversal code | none (test_returns_base_bounced_sip.py does not exist) | n/a | NOT BUILT (parked in "As built": no code found where the plan said) |
| C3-3 | Contact suggestions had ARN numbers, no names | app/services/contacts/suggestions.py:30 (4 s budget), :100 build_suggestions, :135 3 s register timeout; api/contacts.py:82 route /contacts/suggestions/grouped; data/contact_regulators.json | tests/services/contacts/test_contact_suggestions.py (12 tests: names from directory, unknown null, timeout null, cached, houses/registrars, regulators incl. SEBI SCORES, existing excluded, max 5 lookups) | pass | FIXED (new grouped route, old one unchanged) |
| C3-4 | Debt tile did not say why it was empty | app/services/fund_page/composition.py:178,205; schemas.py:267 holdings_state not_loaded/no_ratings/ok | tests/core/test_debt_holdings_state.py (4 tests) | pass | FIXED |
| C3-5 | Tax report fails, cause unknown | only the conflict codes: api/reports.py:57 (409 export_in_progress); runner.py error codes exist already | tests/api/test_reports_routes.py::test_report_create_conflict_codes | pass | NOT BUILT (real cause fix parked: waits for the printing diagnosis; only the conflict-code test exists) |
| C3-6 | Fit strip: consent text shows ** and fit ignores latest expense ratio | api/explore_fit_consent.py:41 (strips **), :37 consent_required 403; services/explore/fit.py has NO expense-ratio code | tests/core/test_explore_fit_states.py::test_consent_text_strips_double_asterisks, ::test_draft_consent_returns_consent_required, ::test_published_not_accepted_returns_consent_card, ::test_accepted_returns_fit; test_fit_reads_latest_non_null_expense_ratio does not exist | pass | PARTLY (consent states done; latest-non-null expense ratio in fit not built or pinned) |
| C3-7 | Percentile line not gated, doubled word "fund funds", bare ELSS series ranked, 258 vs 263 stock counts | ELSS only: services/explore/lists.py:453 (bare "ELSS" skipped from top list); scheme_universe.py:154 | tests/core/test_explore_elss_group.py::test_bare_elss_series_not_in_elss_top5. No tests exist for percentile gating, doubled word, stock counts (grep) | pass | PARTLY (ELSS done; percentile gate, template word and counts live in front end exploreCopy.ts/HoldingsTracker.tsx per plan A4-4/A4-6, not pinned by any back end test; front end not audited here) |
| C3-8 | News items had no useful link | services/explore/fund_updates.py:114 (url None), :219 (templated item links to ?tab=portfolio) | tests/services/explore/test_fund_updates_url.py::test_templated_item_links_to_holdings_tab, ::test_item_without_source_has_url_null | pass | FIXED |
| C3-9 | Admin "to verify" list empty; email sent count wrong | services/admin/reference.py (draft+changed rows); services/admin/email_admin.py:40 | tests/core/test_admin_small_fixes.py::test_reference_data_to_verify_lists_rows, ::test_email_sent_count_matches_filtered_rows | pass | FIXED |

## Arithmetic checks (script scratchpad\arith.py calling the real functions, in-memory SQLite)
| Check | Expected | Actual | Result |
|---|---|---|---|
| a. MH Rs 80 lakh residential, metro_cess, male | duty 5% + 1% cess = 4,80,000; registration 1% capped = 30,000; total 5,10,000 | 480000 / 30000 / 510000 | OK |
| a. same, female sole buyer | duty 4% (+1% cess) = 4,00,000; total 4,30,000 | duty 4%, cess 1%, 400000, total 430000 | OK |
| a. Pune (urban) | not available | None (rows disabled, needs_signoff) | OK |
| a. Delhi / before 1 Apr 2022 | unsupported / not loaded | None / None | OK |
| b. month precision, rows exist in month | first stored rate in the month (10 Mar 3000, not 20 Mar 3100) | 3000 | OK |
| b. month, no row in month | latest within 15 days before month start (3100 from 20 Mar for April) | 3100 | OK |
| b. month, nearest row 42 days back | unavailable | ValueError "No gold rate" | OK |
| b. year-only, 1 July row | 1 July rate | 6000 | OK |
| b. year-only, no 1 July, row 11 days before | latest within 15 days | 7000 | OK |
| b. year-only, row 30 days or more before | unavailable | ValueError | OK |
| c. scores 73.04, 73.01, 72.94 | ranks 1, 2, 3 (display would be 73.0, 73.0) | 1, 2, 3 | OK |
| c. two equal full-precision scores | share rank 1, next is 3 | {1, 1, 3} | OK |
| d. property 23,000,000 gross, net 18,000,000; MF 10,480,872; gold 478,400 | property class 18,000,000; total 28,959,272 | same; shares 36.2/1.7/62.2 sum 100.1 (rounding only) | OK |
| d. property net negative (-5,000,000) | share clamps to 0; all shares 0..100; sum about 100 | share 0.0, MF 95.2, gold 4.8, sum 100.0 | OK |
| e. overlap 100.0049, 100.5, 99.999 | 100.00 | 100.00 | OK |
| e. overlap 73.456, -0.2 | 73.46, 0.00 | 73.46, 0.00 | OK |
| e. insights text _pct(100.5) (other path) | would be clamped | "100.5%" | NOTE (not clamped; low risk) |

## Totals
24 tasks: FIXED 19, PARTLY 3 (C2-8, C3-6, C3-7), NOT BUILT 2 (C3-2, C3-5), CANNOT TELL 0. Test failures: 0. Arithmetic differences: 0.

---
## Appendix 3. Front-end audit, task by task
# QA2 front-end audit, tag qa-fixes-rc1 (code reading only; mockups judged from code, not rendered)

Paths below are under C:\Users\Dell\lanes\unifolio-q-rel\frontend\src. "FE" = front end.

## Per-task table
| Task | Original defect | Fix file:line | What a person sees | Pinning test | Verdict |
|---|---|---|---|---|---|
| A1-1 | No "not advice" line on score card, table, mobile, PDF; old V1 scorer code left | components/ScoreDisclaimer.tsx:4; used at features/explore/components/ScoreCard.tsx:573, features/mutual-funds/other/FundScoresGroup.tsx:261, mobile/features/analytics/MobileFundScores.tsx:194, print/FundScoresPage.tsx:150, features/individual-fund/InsightsPage.tsx:61 | The sentence "Neutral descriptions from comparison with similar funds, not advice." under card, table, phone list, PDF page, Insights | components/ScoreDisclaimer.test.tsx::appears_on_card_table_mobile_list_and_pdf_page ; features/no-legacy-scorer.guard.test.ts | PARTLY: dead `scoreBand()` with Strong/Poor still in lib/format.ts:159 (no non-test caller; still tested in lib/format.test.ts). Other V1 files are gone |
| A1-2 | Card said "Regular plans" for a Direct fund; poor look | features/explore/components/ScoreCard.tsx:416 (plan lower-case from API, copy at exploreCopy.ts:758 "{plan} plans"); layout 302-340 (34px score) | "Rank 3 of 23 · Flexi Cap, Direct plans"; header, 7 rows with weights, footer with band scale, not-advice line, "How is this calculated?" | features/explore/components/ScoreCard.qf.test.tsx::rank_line_says_direct_plans_for_direct, cost_part_shows_not_available_chip_and_half_bar, seven_parts_with_weights_and_values, band_scale_line_and_disclaimer_present, renders_nothing_when_flag_off | FIXED (look vs mockup 1 not rendered) |
| A1-3 | Same "not scored yet" text and 7 dash rows for liquid, index, arbitrage; empty left area on fund page | ScoreCard.tsx:202 (permanent: no card), :206-250 (slim card); chip copy exploreCopy.ts:784-797; full-width stat band in features/explore/ExploreFundPage.tsx | Permanent reasons: one header chip "Not scored: index funds are not scored", no card. Temporary: slim one-line card | ScoreCard.qf.test.tsx::permanent_reason_renders_one_chip_and_no_card, temporary_reason_renders_slim_card, stat_band_is_full_width_without_score_card, no_empty_score_rows_for_unscored_fund | FIXED |
| A1-4 | Tie rule not explained | features/explore/components/MethodologyPage.tsx:162 (copy exploreCopy.ts:811) | One sentence on the methodology page | features/explore/components/MethodologyPage.test.tsx (tie line case) | FIXED |
| A2-1 | Consent screen showed raw ** marks, first bullet in two columns, emoji tiles | features/assets-shared/ConsentScreen.tsx:32 (strips **), AssetConsentScreen.tsx:4 | Clean bullets, label "Before you add gold or property", helper line, neutral warning box; Explore fit reuses it (PortfolioFitCard.tsx:569) | features/assets-shared/ConsentScreen.test.tsx::renders_bullets_without_markdown_marks, first_bullet_is_one_column, agree_disabled_until_checked, withdraw_warning_is_neutral_box_with_bold_text | FIXED |
| A2-2 | Home headline was MF only; donut and Investments said "Coming soon" for Gold and Real Estate; three tiles | features/home/sections/WealthCard.tsx:91; ShareOfWealth.tsx:41-104 (class bar); sections/Allocation.tsx:193 (donut centre) and soon rows only when no contract (:140, :222); lib/format.ts:54 formatRupeesWhole; old ShareOfWealthTiles no longer rendered | Headline "₹2,89,59,272" whole; bar rows Mutual funds, Gold, Real estate (net of loans) linking to pages; one grey line for untracked classes | features/home/HomeWealthA2.test.tsx (7 tests: headline_shows_total_rupees_whole, class_bar_rows..., donut_total_equals_headline, rows_link..., untracked_line..., market_change_label...); lib/format.test.ts | FIXED. Notes: untracked line still reads "...: coming soon" (allocationGreCopy.ts:32, approved design); Investments page donut (features/portfolio/sections/InstrumentAllocation.tsx) was NOT changed in FE, it shows "Coming soon" for any bucket the backend marks not live (backend now sends wealth buckets, portfolio.py:86); no FE test for that |
| A2-3 | "up -₹1,981 / rate rose -27.3%"; XIRR dash unexplained; estimated row | features/gold/SameMoneyInGoldCard.tsx:95-125; goldBenchmarkCopy.ts:21-28; GoldHoldingsTable.tsx:96,131 | "Your gold is down ₹1,981 this month. The gold rate fell 27.3%"; "since <date>" when no 1-year; "XIRR needs a year of history"; "· x% making charge" on estimated rows | features/gold/GoldA2.test.tsx::sentence_reads_down_when_direction_down, one_year_hidden_when_null_and_since_date_shown, estimated_row_shows_making_charge_pct, xirr_dash_shows_needs_year_hint | PARTLY: the 17 Dec addition "daily rate / rate for the month / rate on 1 July" (how the estimate rate was found) is NOT in any FE file |
| A2-4 | Real Estate tiles showed dashes, three empty chart cards, zero-value member listed, placeholders | features/real-estate/RealEstateTiles.tsx:66-90; dashboard hides empty cards | Values in tiles (dash only when truly missing); empty cards hidden | features/real-estate/RealEstateA2.test.tsx::tiles_show_values_not_dashes, empty_chart_cards_are_hidden, coming_soon_placeholders_hidden | PARTLY: zero-value member hiding is backend only (no FE filter, no test zero_value_member_row_hidden) |
| A2-5 | Date boxes native browser control; PIN gave no locality; stamp duty hints | features/real-estate/PropertyBasicsStep.tsx:102-110,175-230 (PIN to locality); CostValueStep.tsx:132 (DatePicker), :83-95 hints; components/DatePicker.tsx | Calendar picker dd/mm/yyyy for purchase date; locality auto-fills (badge "auto", editable) when PIN has one office, chips when several; hints "choose buyer kind to fill stamp duty", "Delhi circle rates are not loaded; enter yours" | features/real-estate/AddPropertyA2.test.tsx (6 tests named in plan) | FIXED for Add property. Gap: other dates still native `type="date"`: property detail rent/EMI (PropertyDetailRoute.tsx:246,292), UpdateValueSheet.tsx:99, all Gold add steps. PIN fill needs the backend PIN directory loaded (QA item G8) |
| A2-6 | Data sources first column empty; describes unloaded data | features/assets-shared/DataSourcesPage.tsx:50-63; dataSourcesCopy.ts:13 | Label on every row; unloaded rows say "Not yet loaded" | features/assets-shared/DataSourcesPage.test.tsx::first_column_has_a_label_on_every_row, unloaded_source_says_not_yet_loaded | FIXED |
| A3-1 | What-If result reloaded on every key | features/mutual-funds/whatif/useWhatIf.ts:94-98 (600 ms debounce, runNow), SellStep.tsx:116-131 (Enter, "Show result" button) | Result waits for Enter, button or 600 ms pause | useWhatIf.test.ts::runs_600ms_after_last_key, typing_1_12_125_issues_one_final_request, result_stays_while_typing_before_debounce_fires; SellStep.test.tsx::runs_on_enter, runs_on_button | FIXED (test renamed from plan's previous_result_stays_while_loading; response is set null while the request runs, so a brief loading state still shows after the pause) |
| A3-2 | Journal first open hid "Worth noting" | features/journal/JournalPage.tsx:474-486 (strip rendered above first-visit card OR workspace) | Strip shows on first open, with or without notes | features/journal/JournalPage.firstView.test.tsx::first_visit_shows_notes_and_suggestions, empty_notes_still_shows_suggestions | FIXED (note: "See all" and "Manage" are still no-ops, JournalPage.tsx:483) |
| A3-3 | X-Ray banner showed 25-digit numbers | features/mutual-funds/holdings/holdingsViewLogic.ts:33, ByFundStrip.tsx:25 | "3.24% to 3.51%", capped at 100 | holdings/holdingsViewLogic.test.ts::percent_shows_max_two_decimals, overlap_never_over_100; ByFundStrip.test.tsx::percent_shows_max_two_decimals | FIXED for the banner. Not covered in FE: Insights sentences "100.03%" and "9.4177%" come from backend text (backend/app/services/fund_page/insights/templates.py) |
| A3-4 | Profile Documents opened the Vault inside Mutual Funds | features/profile-v2/pages/ProfileDocumentsPage.tsx; route shell/routes/profile-documents.route.tsx; nav features/profile-v2/lib/profileNav.ts:54 (no badge) | See check 6 | ProfileDocumentsPage.test.tsx (6 named tests all present) | FIXED |
| A3-5 | Contacts empty, no suggestions | features/contacts/SuggestionStrip.tsx:30-125; ContactsPage.tsx:48-76,139-155,264-278 | Three groups, ARN + "not in the register" + "Type a name (optional)", dismiss per group, suggestions shown with zero contacts | features/contacts/SuggestionStrip.test.tsx (6 named tests present) | PARTLY: group titles differ from approved wording, see wording list |
| A3-6 | Debt tiles blank; report dialog generic error | individual-fund/overview/DebtProfileBand.tsx:89, MaturityLadder.tsx:22, TopHoldings.tsx:131, CreditQualityBar.tsx:31, FundAllocation.tsx:176; components/reports/CreateTaxReportDialog.tsx:123-127; InsightsPage.tsx:61 | "Holdings not loaded yet." / "Ratings not provided."; 409 "A report is already being created..." and 429 "Too many report requests..." | overview/DebtEmptyStates.test.tsx (2); components/reports/CreateTaxReportDialog.test.tsx::report_dialog_shows_message_on_409_and_429 | FIXED |
| A4-1 | "Add data > Mutual fund" changed the page behind; Add Investment had no Gold/RE | shell/nav/ImportProvider.tsx:36-51 (same path, route state importOverlay), :58-69,:77-85; features/mutual-funds/frame/MutualFundsFrame.tsx:195-262 (menu, flag gated); shell/AddDataMenu.tsx:10-23 | See check 3 | shell/nav/ImportProvider.test.tsx::add_data_overlay_does_not_change_route, back_button_closes_overlay_and_keeps_page, refresh_keeps_page; MutualFundsFrame.test.tsx::add_investment_menu_lists_mutual_fund_gold_real_estate, gold_and_real_estate_hidden_when_flags_off | FIXED. Gap: Gold empty state (gold/GoldDashboardRoute.tsx:55), Vault (mutual-funds/vault/VaultScreen.tsx:78) and What-If blocked-units link (whatif/BlockedUnits.tsx:60) still go to /import as a full route |
| A4-2 | Left arrow by Add data; permanent "New" badges everywhere | shell/layout/FocusLayout.tsx:28 ("Back", no icon); profileNav.ts (badge gone) | Arrow gone. Two permanent "New" badges REMAIN, see check 2 | shell/noPermanentNewBadges.test.ts (no_back_arrow_left_of_add_data, no_new_badge_without_new_until_date) | PARTLY: the badge test is VACUOUS (it only scans for a `<NewBadge` component that does not exist), so it cannot catch the two live badges |
| A4-3 | Red error box on fit card when consent is draft | features/explore/components/PortfolioFitCard.tsx:554-575 | Draft: "Not available yet" (no red box); published not accepted: shared consent screen; ready: fit | PortfolioFitCard.test.tsx::draft_consent_shows_not_available_yet, needs_consent_shows_consent_screen, ready_shows_fit, expense_ratio_matches_stat_band | FIXED |
| A4-4 | News rows not clickable; percentile line shown | features/explore/components/UpdatesList.tsx:149-215 (whole row via stretched link, new tab for https); ReportCard.tsx:179 (rank hidden when switch off) | Row with a URL is clickable anywhere; rows without a URL (own notices) are plain text | UpdatesList.test.tsx::news_item_with_url_opens_in_new_tab, news_item_without_url_is_not_a_link; ReportCard.test.tsx::percentile_line_hidden_when_rank_switch_off | FIXED (notices with no URL stay unclickable, as designed) |
| A4-5 | Slider dot looked like a mystery; no typed amount | features/explore/components/CalculatorCard.tsx:276-340 | Visible track, rupee end labels, "drag or type" hint, typed box clamped to range | CalculatorCard.test.tsx::slider_has_visible_track_and_end_labels, typed_amount_updates_slider, slider_updates_typed_amount, typed_amount_clamped_to_range | FIXED |
| A4-6 | "258 stocks" vs 263; admin count/labels | explore/components/HoldingsTracker.tsx:609-618 ("{n} exited"); admin/features/reference/ReferencePage.tsx:44-58; admin/features/email/EmailPage.tsx:34-54,145 | Count tile shows current plus "n exited"; admin escalation tab label shows count of rows to verify; email log has "sent only" toggle with tile equal to rows | HoldingsTracker.test.tsx::stock_count_shows_current_and_exited; ReferencePage.test.tsx::escalation_label_count_equals_listed_rows; EmailPage.test.tsx::sent_tile_equals_rows_when_toggle_on | FIXED (admin tests renamed from plan names) |

## Specific checks
1. Approved wording, exact in non-test src: FOUND exactly: all 8 permanent chips (explore/exploreCopy.ts:784-791), 4 slim-card lines (:794-797), methodology tie line (:811), consent label and helper (features/assets-shared/assetsShellCopy.ts:3,5), "XIRR needs a year of history" (gold/goldDashboardCopy.ts:68), "since {date}" (goldBenchmarkCopy.ts:28), "Your gold is down ..." (the "down ₹<amount>" meaning, split across copy and amount), both property hints (real-estate/realEstateAddCopy.ts:61-62), the 3 Documents strings (ProfileDocumentsPage.tsx:181,190,228), "not in the register", "Type a name (optional)", "names from AMFI's register" (contacts/contactsCopy.ts:114-116), "Not available yet" (exploreCopy.ts:141), "Open" (contacts/SuggestionStrip.tsx, literal, not in copy file).
   DIFFERENT: Contacts group titles (contactsCopy.ts:110-112) read "Found in your statements", "Fund houses and registrars for your funds", "Complaints and regulators"; approved: "Your distributors", "Fund houses and registrars", "Regulators and complaints". No file has the approved titles.
   MISSING: "daily rate", "rate for the month", "rate on 1 July" (17 Dec addition for gold estimated cost): nowhere in FE src (may be backend-supplied label text; no FE code shows it).
2. Permanent "New" badges in non-test src:
   - features/mutual-funds/holdings/HoldingsViewSwitch.tsx:45-46 (copy holdingsViewCopy.ts:4 newTag="New") on the X-Ray switch, always shown: PERMANENT BADGE, still there.
   - shell/InvestmentsClassRows.tsx:49-51 (assetsShellCopy.ts:12 rows.new = "new") pill beside Gold on Investments, always shown: PERMANENT BADGE, still there (this is the one the owner named in GN4).
   - Dead, unused strings (not rendered): folio-health/folioHealthCopy.ts:4 `badge: "New"`, mutual-funds/overview/synopsisCopy.ts:3 `newChip: "New"`. Should be deleted.
   - ProfileNav.tsx:43 still supports an `item.badge`, but no profileNav entry sets one.
   - Legit status words (not badges): explore/exploreCopy.ts:662 badge.new (holding is new this month), xray/xrayCopy.ts:29 kindNew, journal WorthNoting "NEW FUND" event kind, shell/layout/TopBar.tsx "New note" button.
3. Add data / Add Investment: opens as overlay on the current page. ImportProvider.tsx:36-51 navigates to the SAME pathname with state importOverlay (no /import); Back closes it; refresh keeps the page. Left arrow gone (FocusLayout "Back" has no svg; AddDataMenu summary has no svg). Exceptions: three secondary links still route to /import (A4-1 row).
4. What-If amount: no per-keystroke fetch. useWhatIf.ts:94-98 debounces 600 ms; Enter (SellStep.tsx:116-120) and "Show result" button (:126-133) call runNow which skips the wait.
5. Journal first open: yes, JournalPage.tsx:474-486 renders WorthNoting when items exist, above both the first-visit card and the workspace. Fetch at :169-180, independent of notes.
6. Profile Documents: path /profile/documents (paths.ts:69, route file shell/routes/profile-documents.route.tsx), stays inside ProfileFrame. Shows: heading "Your documents", note "A simple view...", "Open Vault" button (navigates to the Vault, :139-141), filter chips All/Statements/SOAs/Tax/Other with counts, rows with View and Download only, loading skeleton, error with retry, and the no-consent empty state with the approved sentence. No upload, request or delete button.
7. Contacts: manual add untouched (ContactsPage.tsx:234 and ContactsEmpty, AddContactDrawer). Grouped suggestions load from /contacts/suggestions/grouped (ContactsPage.tsx:48-76). Only the Distributors group has "+ Add"; houses and regulators show only an "Open" link when detail is an https URL (SuggestionStrip.tsx:98-111); nothing is saved from them. Note: houses or regulators whose detail is a phone or email show no button at all.
8. Home: headline is formatRupeesWhole of the contract total (WealthCard.tsx:91, 115), e.g. ₹2,89,59,272, not "2.90 Cr"; the donut centre uses the same (Allocation.tsx:193). Class bar and donut get Gold and Real estate (net of loans) from the contract; "Coming soon" rows only appear on the legacy no-contract path. The grey untracked line for Direct stocks, FDs and bonds, US stocks still says "coming soon" (by design).
9. Explore: news rows fully clickable via a stretched link (UpdatesList.tsx:197,208 `after:absolute after:inset-0`) when the item has a URL. SIP calculator: visible track plus end labels plus "drag or type" hint plus typed box (CalculatorCard.tsx:276-340). Compare side by side: WIRED, not a no-op: CompareTray.tsx:167-189 is a router Link to tray.href (route /explore/compare, shell/routes/explore-compare.route.tsx) when 2 or more funds are in the tray; with 0 or 1 funds it is a greyed aria-disabled button (:192-214). Unchanged by this release (E6b stays a retest with 2 or 3 funds).
10. Add property: purchase date uses the calendar DatePicker (CostValueStep.tsx:132, shows dd/mm/yyyy, typed text rejected). PIN autofill IS implemented, covered by task A2-5 (PropertyBasicsStep.tsx:102-110: one post office fills locality, several show chips, always editable). It only works if the backend returns offices for the PIN (the PIN directory was unloaded in QA, item G8). Other date fields are still native (list in A2-5 row).

## Not verified
Visual match to mockups (nothing was rendered); Vitest was not run. Rows rely on test names found by search, not on reading every assertion.

---
# Section B. Manual QA round 2 (owner, 17 Dec 2026, 15:20 to 16:05 IST, 16 screenshots, 1 PDF)

## B1. Row results
| Row | Result | Note |
|---|---|---|
| RT-01 Tax report, one member | PASS | Cover: Rohan Vijay Kulkarni, 1 member, 0 lots sold, Rules v2026.1. 21-page PDF opens |
| RT-02 Tax report, family | PASS | Cover: 7 members, 0 lots sold, "2 lots with unknown date, listed separately", Partial totals |
| RT-03 Analytics "Export PDF" | **FAIL** | Pop-up "We could not finish your report", code **EXP-PAGE** (= the page printer reported a print error), 15:23. The Tax report path now works; the page-export path does not. Needs the server's `export diag` line (manager prompt below) |
| RT-04 Two clicks | PASS with note | Dialog stays until cancelled, but its text says you can keep working while it runs; it does not run in the background (G5) |
| RT-05 PDF numbers | NOTE | See B2: the PDF has per-lot rows but no unrealised total row, so it cannot be tied to the screen's total; page 21 leaks internal CA wording (G3) |
| RT-06 to RT-10 | PASS | Numbers checked in B2 |
| RT-11 Add Data pop-up | **FAIL (design)** | Background page stays (good), but after choosing the member the whole import flow stays in a pop-up. Owner wants a full page after the member step (G1) |
| RT-12 Add Investment menu | **FAIL (design)** | Same. Wanted: pop-up asks family member, then kind of investment; then that flow opens as a full page (G1) |
| RT-13, RT-14 | PASS | Owner saw no arrow and no "New" badge (my code audit still lists two in the code: F2; Gold row in Investments and the X-Ray switch were not visible in the shots, please recheck) |
| RT-15 to RT-19 | PASS | What-If, Journal, two decimals, Profile Documents, Contacts |
| RT-20 Debt tiles | NOTE | Screenshot is the Overview tab only; see G7 (expense ratio shown as 0.38% in one tile and "—" / "not available" in two others on the same page) |
| RT-21 Score card | **FAIL (partial)** | Card is better; the left side is still a big white area (G2); cost shows "not available, counted as 50" while the same page shows expense ratio 0.69% (G4) |
| RT-22, RT-23, RT-24 | PASS | HDFC Corporate Bond header chip "Not scored: debt funds are not scored", fit card "Not available yet" |
| RT-25 Ranks | NOTE | See B2 and G6 (Parag Parikh scored 88.0 but rank is "—"; almost every row flagged "DATA INCOMPLETE: TER") |
| RT-26 Admin Scorer review | PASS | |
| RT-27 Old score screens | PASS | `/explore/scores` says page not found, as intended |
| RT-28 Consent | PASS | |
| RT-29 Gold page | PASS with note | Checked in B2; "down ₹213 ... rate fell 0.2%" needs a check (G8) |
| RT-30 Estimated cost | NOTE | Shot shows the Chain row with "Estimated" and "12.0% making charge"; the line that names how the rate was found ("rate for the month") was not in the shot. Please send the holding's detail |
| RT-31 Add property | **FAIL** | PIN 400001 typed, locality stayed empty. Cause is data: the PIN directory has never been loaded (G9) |
| RT-32 Property page | PASS | Numbers in B2. A repeated row is visible in Valuation history (G10) |
| RT-33 Data sources | **FAIL** | There is no "Data sources" item in the Profile menu (menu: Personal Information, Family Members, Connected Accounts, Folio health, Documents, Settings, Subscription & Billing, Tax Information, Data & Privacy). The page exists at `/profile/data-sources` but nothing links to it (G14) |
| RT-34 News tab | **FAIL** | Clicking a news row opens the fund's Portfolio tab in the same page, not a site; some rows show an arrow and do nothing (G11) |
| RT-35 SIP calculator | PASS | |
| RT-36 Compare side by side | **FAIL** | Cause found from the screenshot (B6): the button is right (greyed until two funds are chosen) but the Watchlist rows have no way to add a fund to compare (G12) |
| RT-37, RT-38 | PASS | |
| Part 8 Admin (RT-39 to RT-42) | PASS | |
| Part 9 Regression (RT-43 to RT-52) | PASS | |

## B2. Numbers checked against the screenshots
| What | Shown | Check | Result |
|---|---|---|---|
| Home wealth by class | MF 1,04,08,521 + Gold 5,46,851 + Real estate 1,80,00,000 | = 2,89,55,372 = the headline | **Matches to the rupee** |
| Home class shares | 35.9, 1.9, 62.2 | 35.947, 1.889, 62.164 | Correct rounding, sum 100.0 |
| Home donut (other chart) | Real Estate (property and REITs) 62.4, Equity 34.8, Gold 1.9, Debt 0.9, Others 0.1 | Sums 100.1; real estate 62.4 here vs 62.2 in the bar (REIT funds count as real estate in the donut) | NOTE: two charts on one page give two real-estate shares (G13) |
| Investments donut | Gold 1.9, MF **36.0**, Real estate 62.2 (sum 100.1), total 2.90 Cr | Home says MF 35.9 | NOTE: 0.1 rounding gap between pages (G13) |
| Real estate page | 1.00 Cr (Delhi) + 80 L (Pune) | = 1.80 Cr; loans 0; net 1.80 Cr; invested 1.80 Cr; share 62.2% | Matches Home and Investments. Round-1 gap (1.81 vs 1.80) is **gone** |
| Donut hover, Real estate | Invested "—", Gain "—", XIRR "—" | Real estate page shows invested 1.80 Cr, appreciation 0.0% | NOTE (G13) |
| Gold page | Types: SGB 1.25 L + ETF 10,593 + physical 4.11 L | = 5.47 L = total gold value; invested 1,000 + 1,50,000 + 1,86,000 + 56,110 = 3.93 L | Matches; Home gold 5,46,851 = 5.47 L |
| Gold XIRR | "XIRR needs a year of history" on the three newest rows; SGB 25.6% | as designed | PASS |
| Tax & Gains, Rohan | Unrealised 22,54,878 = 22,12,129 long-term + 42,748 short-term | 22,12,129 + 42,748 = 22,54,877 | Matches (1 rupee rounding) |
| Score card, Parag Parikh | 88.0 from parts 86.4, 77.3, 100.0, 72.7, 95.5, 100.0, cost 50 at weights 20, 15, 25, 10, 15, 10, 5 | weighted sum 87.97 | **Adds up to 88.0** |
| Fund scores table | "10 of 14 scored; 4 not scored yet" | rows seen: 88.6, 88.4, 88.0, 82.8, 73.1, 71.3, 50.2 | order correct |
| Tax PDF | 21 pages, Rohan | per-lot unrealised rows only; no total | cannot be tied to 22,54,878 (G3) |

## B3. Findings from the manual round (new, numbered G)
| # | Severity | What | Cause or next step |
|---|---|---|---|
| G1 | **HIGH (design)** | Add data and Add Investment keep the whole import flow inside a pop-up | Owner rule: a pop-up only to choose the family member (Add data: member, then the kind is the menu item chosen) and for Add Investment the member then the kind; after that the flow opens as a **full page**, like before. The page behind the pop-up stays during the pop-up. Change the overlay to a chooser and navigate to the full page |
| G2 | MEDIUM | Held-fund page (Mutual Funds, fund page): a large white block on the left under the stat band, score card on the right | The stat band box is stretched to the card's height. Lay the stat band across the full width and let the page flow (mockup 2) |
| G3 | **HIGH (trust)** | Tax PDF page 21 prints internal text: "approved by the CA, 1 Dec 2026; CA PLACEHOLDERS pending confirmation: stt_rate, stamp_duty_rate, elss_lock_in_years, surcharge_bands, slab_choices, surcharge_cap ..." and the screen says "Rules v2026.1 . CA reviewed" | Both say the CA approved while the CA questions are open. Replace with the plain statement owner approves; no field names. Also add an unrealised total row to the PDF |
| G4 | MEDIUM | Score card says cost "not available, counted as 50" on Parag Parikh Flexi Cap while the page shows expense ratio 0.69% | The code now uses the latest non-empty expense ratio, but the November scores on staging were published before the fix. The November scores must be rebuilt (manager step, after the expense-ratio data is in) |
| G5 | LOW | Report progress dialog says you can keep working but it blocks the page | Either run it truly in the background (show a small progress chip) or change the text |
| G6 | MEDIUM | Fund scores table: Parag Parikh has score 88.0 but rank "—"; flags read "DATA INCOMPLETE: TER" and "PE" in capitals, on almost every row | Rank missing needs a look (small group or a data gap). Flags are jargon; use plain words ("expense ratio missing for now"). The TER flags also clear after the rebuild in G4 |
| G7 | MEDIUM | HDFC Corporate Bond: expense ratio 0.38% in "Fund at a glance", "—" in Key numbers and "Expense ratio not available" in the report card | One value, three places: read it from one source |
| G8 | NOTE | Gold "This month": "down ₹213, rate fell 0.2%". 0.2% of a 5.47 L holding is about ₹1,100, not ₹213 | Needs the rates on 1 Dec and today (manager prompt) |
| G9 | MEDIUM | PIN code 400001 does not fill the locality | The PIN directory table is empty on staging (the monthly job only loads a CSV that nobody supplied). Needs a PIN directory file (India Post data) loaded once. The screen code is fine. Owner decision: which source file |
| G10 | LOW | The Delhi house shows two identical "Purchase 01 Jan 2026" rows in Valuation history | Known harmless duplicate from round 1; now visible. Skip adding an equal row when saving |
| G11 | MEDIUM | News rows: some open the fund's Portfolio tab (not the source site); some show an arrow and do nothing | By design the "what changed" rows go to the fund's Portfolio tab and only real articles have a site link; but a row with no link must not show an arrow, and the owner wants the site to open for articles |
| G12 | MEDIUM | "+ Compare" and "Compare side by side" do not work for the owner | The button code adds to a tray and a tray link appears at two funds; need to see why the tray is not shown. Needs a screenshot |
| G13 | LOW | Chart numbers: 62.4% vs 62.2% real estate on Home; Investments shows 36.0 where Home shows 35.9; donut hover shows "—" for invested and gain | Use one calculation for every chart and tooltip |

Carried from Section A and still open: F1 old link 404, F2 two "New" badges in code, F3 typed date fields, F5 Contacts titles wording, F7 links that leave the page, F8 Journal "See all"/"Manage".

## B4. What passed, in short
Both tax PDFs (one member and the family), the whole Home wealth block, the Investments donut, one property total across Home, Investments and Real estate, the family card, the menus' arrow, What-If, Journal, two-decimal numbers, Profile Documents, Contacts, the not-scored chips and slim cards, the methodology line, admin pages, regression and isolation.

## B5. Needed from the owner
1. RT-03 is the blocker: the manager's server log for 15:23 IST (prompt given in chat).
2. Screenshots: RT-30 (holding detail), RT-33 (Data sources page), RT-36 (after clicking "+ Compare"), RT-20 (HDFC Corporate Bond, Portfolio tab).
3. Decisions: (a) the PIN directory source (India Post open data file), (b) accept the Add data / Add Investment flow in G1, (c) the PDF and screen wording about the CA (G3).

## B6. Owner answers and extra screenshots (17 Dec, 16:17 to 16:21 IST)

### Screenshots, checked
| Screen | What the shot shows | Result |
|---|---|---|
| Watchlist (RT-36) | "Compare tray" holds 1 of 3 (ICICI Prudential Focused). "Compare side by side" and "Compare selected (1 of 3)" are greyed with "Add at least two funds". The two watchlist rows have only "Off" and "Remove" | The greyed button is **correct**. The gap is that a watchlist row has no Compare box, so the owner cannot reach two. The tray persists (the fund page adds to it). "What changed this month" is empty for both rows |
| Profile menu (RT-33) | No Data sources item | FAIL, see G14 |
| Gold, totals | Value 5.47 L = SGB 1.25 L + ETF 10,593 + physical 4.11 L; invested 3.93 L = 1,000 + 1,50,000 + 1,86,000 + 56,110 = 3,93,110; profit 1.54 L | Adds up. Returns also tie (Necklace 2.74/1.50 = +82.9%) |
| Gold, Chain row | "Estimated", "12.0% making charge", invested 1.86 L for 12 g, value 1.37 L (-26.2%) | Cannot be tied. 1.86 L for 12 g is about ₹13,800 per gram of gold after the 12% charge, far above today's rate (24k about ₹12,600 per gram), yet the gold benchmark says -5.67% over a year. Needs the chain's purchase date, purity and the rate used (G15). The line that says how the rate was found is not in the shot |
| Gold, "This month" | "down ₹213, rate fell 0.2%" | 0.2% of 5.47 L is about ₹1,100 (even physical alone, 4.11 L, would move about ₹820). ₹213 does not match (G8 stays open) |
| Gold, page header | "Prices as on 16 Dec 2026" at the top, "17 Dec 2026" on the value card | Two dates on one page (G16) |
| Gold, Past holdings | Table headers and no rows, no sentence | Empty state needs one line (G17) |

### New findings
| # | Severity | What | Next step |
|---|---|---|---|
| G14 | MEDIUM | No "Data sources" item in the Profile menu; page unreachable | Add the item (label as the page's own title, "Data sources") |
| G15 | **MEDIUM (number)** | Estimated Chain cost looks too high (above) | Manager reads the holding's inputs (prompt line below) |
| G16 | LOW | Two price dates on the Gold page (16 Dec and 17 Dec) | Show one date, or name each |
| G17 | LOW | Past holdings empty with no sentence | "No past holdings yet." |

### Decisions (owner, 17 Dec)
1. **Add data (G1):** keep today's flow (pop-up to choose the member); after the member is chosen, the import flow opens as the **whole page**, as before. **Add Investment:** keep the current flow exactly (member, then kind); only change is that the page that follows is **whole-page, not a pop-up**. Nothing else changes in Add Investment.
2. **CA wording (G3), my recommendation, adopted by the owner:**
   - Screen, next to the year: "Rules v2026.1. Estimates only, not tax advice." (the words "CA reviewed" go).
   - PDF last page: "These figures use tax rules version 2026.1. A few inputs are still being confirmed, so treat them as estimates and check with your tax adviser." The internal field names and "approved by the CA" are removed.
   - When the CA's answers are in and approved, the "reviewed by a CA" line can come back.
   - Also add an unrealised total row to the PDF.
3. **PIN directory (G9), best safe free source:** India Post's **All India Pincode Directory**, published by the Government of India on data.gov.in under the **Government Open Data License - India**. It is the official list (post-office name, PIN, district, state) and its columns match what our loader reads (`pincode, officename, officetype, district, statename`). The loader never downloads by design, so one person downloads the CSV once, the manager loads it, and the Data sources page names it. Cautions: I have not read the licence text itself (check the Gazette notice before launch); a 2015 review called this data "not open", but the portal now states GODL; data.gov.in is sometimes slow or asks for a free sign-in. No file has been downloaded by me.
   Sources: [data.gov.in directory page](https://data.gov.in/resource/all-india-pincode-directory-till-last-month), [data.gov.in catalogue entry](https://data.gov.in/catalog/all-india-pincode-directory-through-webservice), [AIKosh listing](https://aikosh.indiaai.gov.in/home/datasets/details/all_india_pincode_directory_till_last_month_1.html).

### Add to the manager's read-only prompt
"(7) For the Chain gold holding of the test family: show its purchase date, purity, price precision (day, month or year), the rate and rate date used, making charge percent and the stored invested and value amounts."

## B7. The manager's server log (17 Dec evening), read and explained
| Item | What the server showed | What it means |
|---|---|---|
| RT-03 export failures | Three whole-family page exports (28 sections) at 09:53, 09:55 and 09:56 UTC (15:23, 15:25, 15:26 IST) each waited the full 60 seconds, then failed with 0 bytes. The page printer's only blocked request was a font from Google (`/css2`), which also shows on the exports that worked, so it is harmless. In the first run three `/household/aggregate/...` calls (allocation, holdings six times, tax-gains) were still unfinished at 60 seconds. In the next two, every call finished, yet the page never said "ready" | Two causes. (a) The print page asks the family-wide numbers six times over for the same holdings, slowly. (b) Even when the numbers arrive, one of the 28 sections never tells the page it is done, so the page waits until it times out. The Tax reports use a different, smaller page and are not affected. The release fix (job id in the address) was right for the Tax report but not for this page |
| Old link | `ls-staging.unifolio.in` returns 404 because the folder Caddy serves for it, `/srv/frontend`, is **empty**. The folder was last changed on 16 Dec 05:53 UTC | It broke on **16 Dec**, one day before our release, so it is not caused by the QA-fixes deploy. Round 1 passed it on 15 Dec. Nothing in the repo refills that folder. Decision below |
| PIN directory | `pin_directory` has 0 rows | Confirmed: nothing to look up until the CSV is loaded |
| Scorer, Parag Parikh | Expense ratio is 0.69 in Sep and Oct, empty for Nov. The published November score (87.95) records the cost part as missing and counts it as 50 | Confirmed. The fixed code uses 0.69, so the score changes on rebuild. Manager step "Rankings rebuild" |
| Gold rates | 22k 11,453.20 to 11,429.92; 24k 12,503.50 to 12,478.08 (1 Dec to 16 Dec) | That is a fall of 0.203%, so "rate fell 0.2%" is **correct** |
| Gold "down ₹213" | not asked of the server | The month gain is closing value minus opening value minus money added, and it includes SGB interest. All 43.82 fine grams at the 0.2% fall would be about ₹1,100, interest pulls it up, so ₹213 may be right. It cannot be settled without the month's opening value, closing value, money added and interest. Added to the next manager prompt |
| Delhi house, two rows | Two identical rows, 1 Jan 2026, ₹1,00,00,000, source "purchase", saved at 12:36:24 and 12:39:49 UTC on 15 Dec | The property was created once (one purchase row at creation); a second purchase-valued entry was saved about three minutes later (most likely "Update value" with the purchase price), and the code allows an identical row. Harmless, fix is to skip an identical row (G10) |

### New finding
| # | Severity | What | Plan |
|---|---|---|---|
| G18 | **HIGH** | Analytics "Export PDF" for the family fails every time (RT-03) | (1) The print page must say which sections are still waiting when it times out, and the server must log them, so a failure names itself. (2) Fix the section that never reports. (3) Stop asking six times for the same holdings: share one request across the page. Then re-test RT-03 |

### Decision needed: the old link
The old address has had no site behind it since 16 Dec. Recommended: make it **redirect to `ls-redesign.unifolio.in`** (same path), a one-line change the manager makes in the web server config. The alternative is rebuilding the old site, which nobody uses now.

### Second read-only prompt for the manager's Claude (small)
```
READ-ONLY on the VM, change nothing, one report. (1) Chain gold holding of the test family: show purchase date, purity, price precision (day/month/year), the rate and rate date used, making charge percent, stored invested and value. (2) Family gold "this month" for 1 Dec to 17 Dec 2026: month-opening value, closing value, net money added, income (SGB interest) in the month, and the resulting gain. (3) List the files in /opt/unifolio-redesign/deploy/leapswitch that mention MAIN_FRONTEND_DIST, and show that variable's value in .env (no other variables).
```
