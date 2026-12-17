# -*- coding: utf-8 -*-
# Single source for the round-2 plan and the lane packets. T[id] = dict(item, title, lane, files, ifc, tests, impl, mock)
T = {}
def t(id, item, title, lane, files, ifc, tests, impl, mock=None, copy=None):
    T[id] = dict(item=item, title=title, lane=lane, files=files, ifc=ifc, tests=tests, impl=impl, mock=mock, copy=copy)

# ---------------- C1 (Codex, backend) ----------------
t("C1-1", "R2-1", "Say which print sections are still waiting when an export times out", "C1",
 ["backend/app/services/export/render.py (modify)", "backend/tests/core/test_print_pending_diag.py (create; write a minimal inline fake page class with `evaluate`, `wait_for_function`, `content` etc. as the code under test needs; test_print_url_job.py has no fake page to copy)"],
 "Consumes the page attribute `data-print-pending` (comma-separated section ids, written by Antigravity task A1-2 on `document.documentElement`). Produces: the existing `export diag:` warning line gains `pending <id>,<id>` as one more entry via `note()`.",
 ["test_diag_lists_pending_sections_on_ready_timeout: fake page whose build wait times out and whose evaluate() returns 'tax-gains,holdings' -> the diag entries include 'pending tax-gains,holdings'",
  "test_pending_ids_are_sanitised_and_capped: ids outside [a-z0-9_-], longer than 40 chars, or more than 30 ids are dropped; the diag line never contains a URL or a number longer than 12 digits",
  "test_no_pending_entry_when_page_reports_ready: success path adds nothing and logs no diag"],
 "In `_print_pdf`, when waiting for the ready flag fails or times out, read `document.documentElement.dataset.printPending` with one guarded `page.evaluate` (any exception means no entry), sanitise as above, and add `pending ...` through the existing `note(diag, ...)`. The log is already emitted in the `finally`. Keep `READY_WAIT_SECONDS` exactly as the code has it today (it is 90; the plan's 60 was wrong, do not change it). No new endpoint, no new setting.")
t("C1-2", "R2-2", "Tax PDF: plain notes sentence and an unrealised total row", "C1",
 ["backend/app/services/reports/tax_doc.py (modify: `_rules_part` around line 139, the unrealised block around line 206)", "backend/tests/core/test_tax_doc_wording_total.py (create)"],
 "Produces no API change. The PDF notes text becomes the constant `RULES_NOTE = \"These figures use tax rules version {version}. A few inputs are still being confirmed, so treat them as estimates and check with your tax adviser.\"` (owner-approved 17 Dec; `{version}` is the rules version string already shown on the cover, for example `v2026.1`). The unrealised section gets a final small table titled `Unrealised total` with three rows: long-term, short-term, total. Use the SAME function the Tax & Gains screen uses for its unrealised figures (find it with `git grep -n unrealised backend/app/services/tax*`), never a second sum.",
 ["test_notes_have_no_internal_field_names: built document text contains none of stt_rate, stamp_duty_rate, elss_lock_in_years, surcharge_bands, slab_choices, surcharge_cap, 'PLACEHOLDERS', 'approved by the CA'",
  "test_notes_use_the_approved_sentence_with_version",
  "test_unrealised_total_row_equals_screen_total: for a synthetic member the total row equals the screen service's unrealised long-term + short-term, to the paisa",
  "test_no_total_table_when_unrealised_section_not_selected"],
 "Replace the `TextBlock(clean_text(report.rule_reviewed))` in `_rules_part` with `RULES_NOTE`; keep `report.rule_reviewed` stored (the admin page still shows it). Append the total table inside the existing `if 'unrealised' in params['sections']` block. Format the total rows with the same `amount()` helper the other rows of that table use (two decimals, as the table already shows; do not invent a whole-rupee format). Do not touch the D3/D4 admin code or partial-totals logic.")
t("C1-3", "R2-12", "Do not save an identical property value row twice", "C1",
 ["backend/app/services/assets/valuations.py (function `append`, line 30; called by backend/app/api/real_estate.py at create and in `add_valuation`)", "backend/tests/core/test_valuation_append_idempotent.py (create)"],
 "Signature of `append(db, asset_id, ValuationIn)` unchanged; it returns the existing row when one already has the same asset, as_of date, value and source.",
 ["test_same_date_value_source_twice_stays_one_row", "test_same_date_different_value_adds_a_row", "test_same_value_different_source_adds_a_row"],
 "Look up first (asset id, as_of, value, source); return the found row instead of inserting. No migration, no unique index (existing duplicates stay; a clean-up is a separate manager step).")
t("C1-4", "R2-13", "Investments donut and Home bar give the same mutual-fund share; hover shows invested and gain for real estate", "C1",
 ["backend/app/services/dashboard/instrument_allocation.py", "backend/app/services/dashboard/household_wealth.py", "backend/app/api/portfolio.py (only if it rounds shares itself)", "backend/tests/core/test_allocation_shares_agree.py (create)"],
 "Observed on staging (same family): Home bar says Mutual funds 35.9%, Gold 1.9%, Real estate 62.2% (sum 100.0); Investments donut says 36.0, 1.9, 62.2 (sum 100.1) and the real-estate hover shows Invested, Gain and XIRR as dashes. NOTE: the Home donut's 'Real Estate (property and REITs) 62.4%' is a different view (asset class, includes REIT funds) and must NOT change. Produces additive payload fields only: on the Investments allocation entry for real estate, fill `invested` and `gain` from the property totals (the property page already shows invested 1.80 Cr).",
 ["test_instrument_shares_match_home_and_investments: one synthetic family -> the three instrument shares on the Investments allocation equal the Home wealth shares and sum to 100.0",
  "test_shares_use_largest_remainder_rounding",
  "test_real_estate_entry_has_invested_and_gain_when_properties_exist",
  "test_asset_class_view_is_unchanged: the REIT-inclusive share is not altered"],
 "One helper `rounded_shares(values: dict[str, Decimal]) -> dict[str, Decimal]` (one decimal, largest-remainder so the shares sum to exactly 100.0) used by both builders. Do not change the asset-class view.")

# ---------------- C2 (Codex, backend) ----------------
t("C2-1", "R2-6", "The daily expense-ratio job fails loudly when AMFI pages fail", "C2",
 ["backend/scripts/jobs/refresh_ter_daily.py (modify)", "backend/tests/scripts/test_refresh_ter_daily_exit.py (create)"],
 "Today a 429 on a page logs `success=False` but the process exits 0, so nothing alerts. Produces: exit code 1 and one stderr line `ALERT ter-daily: <n> of <m> pages failed` when any page still fails after the existing retries; exit 0 only when every page loaded. Rows already stored by a partial run are kept.",
 ["test_failed_page_exits_nonzero (fake fetcher raising 429 on page 5)", "test_all_pages_ok_exits_zero", "test_alert_line_has_counts_and_no_url"],
 "Count failures inside the existing loop; return 1 from `main()` at the end. No new setting, no retry change.")
t("C2-2", "R2-8", "One expense-ratio source for the three places on the fund page", "C2",
 ["backend/app/services/fund_page/summary.py (tile, lines ~77 and ~177)", "the Explore key-numbers builder (find: `git grep -n \"expense_ratio\" backend/app/services/explore`)", "backend/app/services/explore/report_card.py (the cost row; reason `no_cost_data`)", "backend/tests/core/test_expense_ratio_one_source.py (create)"],
 "Observed: HDFC Corporate Bond shows 0.38% in 'Fund at a glance' (summary tile), a dash in 'Key numbers' and 'Expense ratio not available' in the report card. Reuse the latest-non-empty helper added in round 1 (`ter_for` in `backend/app/services/analytics/scorer_v2/inputs.py`, or `latest_ter` if you find the one the summary tile uses; keep ONE). Produces additive fields: on the key-number entry for expense ratio and on the report-card cost row: `expense_ratio_value: str | null` (two decimals, no % sign) and `expense_ratio_as_of: str | null` (`YYYY-MM`). Existing fields keep their meaning.",
 ["test_key_numbers_show_latest_ratio_when_no_peer_context", "test_report_card_cost_row_carries_ratio_when_percentile_missing (band stays null; value present)", "test_three_places_agree_for_a_fund_with_a_stale_ratio", "test_all_fields_null_when_fund_has_no_ratio_at_all"],
 "Resolve the ratio once per request and pass it to the three builders. Do not invent a percentile when peers are missing.")
t("C2-3", "R2-17", "Say what kind of link every news row has", "C2",
 ["backend/app/services/explore/fund_updates.py (UpdateItem near line 53; `_update` near line 107)", "backend/tests/services/explore/test_fund_updates_url.py (add tests; keep the existing ones passing)"],
 "Produces an additive field on each news item: `link_kind: \"source\" | \"fund_page\" | \"none\"`. `source` = `url` is an absolute https link to the real article (never replaced by a fund-page link); `fund_page` = `url` is the relative fund-page link (`/explore/funds/<id>?tab=...`); `none` = `url` is null. `url` itself is unchanged.",
 ["test_link_kind_source_for_article_items", "test_link_kind_fund_page_for_templated_updates", "test_link_kind_none_when_no_url", "test_source_url_is_never_overwritten_by_a_fund_link"],
 "Compute `link_kind` from `url` in one place. Check on the way that the GDELT-backed items keep the article url end to end and report if any path drops it (decisions list).")
t("C2-4", "R2-21", "Never show a percentage above 100 in the insights text", "C2",
 ["backend/app/services/fund_page/insights/rules.py (`_pct(value: Decimal) -> str`, line 69) and, only if a share is formatted there too, backend/app/services/dashboard/portfolio_insights.py (`_pct`, line 35)", "backend/tests/core/test_insights_percent_clamp.py (create)"],
 "Observed: `_pct(100.5)` returns `100.5%`. Produces: share and overlap percentages are clamped to 0..100 before formatting; other numbers (returns, gains) are not clamped.",
 ["test_share_percent_never_above_100", "test_gain_percent_above_100_is_not_clamped"],
 "Clamp at the formatting boundary of share-type values only.")
t("C2-5", "R2-7", "Find why a scored fund has no rank, and say so in the payload", "C2",
 ["backend/app/services/analytics/scorer_v2/held_funds.py (rank at line 33 and 79)", "backend/app/services/analytics/scorer_v2/pipeline.py (rank rules near lines 123 to 160)", "backend/tests/core/test_not_ranked_reason.py (create)"],
 "Observed on staging: Parag Parikh Flexi Cap (Direct) has score 88.0 and 'Excellent' but rank `-`, while other Flexi Cap funds show `2 of 23`. Known reasons rank is null: tier PROVISIONAL (pipeline line ~159), a group flagged `not_ranked` (small group), or the score row missing `rank`. FIRST find which applies by reproducing with a synthetic fixture (a FULL-tier fund with the cost part missing) and say what you found. Produces an additive field on each held-fund score-table row: `not_ranked_reason: \"provisional\" | \"small_group\" | \"data_gap\" | null` (null whenever `rank` is not null).",
 ["test_reason_provisional_when_tier_provisional", "test_reason_small_group_when_group_not_ranked", "test_reason_null_when_rank_present", "test_full_tier_fund_with_missing_cost_part_still_gets_a_rank (only if your finding shows this is a bug; otherwise state in the report why not)"],
 "Report the root cause in `decisions` before anything else. If the cause is a data state on staging (not code), add only the reason field and the tests for it.")

# ---------------- A1 (Antigravity, frontend) ----------------
t("A1-1", "R2-4", "Add data and Add Investment: a pop-up to choose, then the whole page", "A1",
 ["frontend/src/shell/nav/ImportProvider.tsx", "frontend/src/shell/AddDataMenu.tsx", "frontend/src/features/mutual-funds/frame/MutualFundsFrame.tsx", "the import page route and its page (`paths.ts` in `frontend/src/shell/nav/` holds the `/import` path)", "tests next to each (update the round-1 tests that pin the overlay; list each change)"],
 "Round 1 made the whole import flow open as an overlay. Restore the whole page. Add data: the small pop-up only asks which family member (keep today's chooser strings and rules; the page you were on stays visible behind it). After Continue, navigate to the full import page for that member, exactly like before round 1. Back returns to the page the user started on (keep that origin in route state). Add Investment: keep today's two steps exactly (member, then kind of investment; every string, step and rule unchanged); after the kind is chosen, open the full page for it, not a pop-up. Refresh on the full page keeps the page. Nothing else about Add Investment changes.",
 ["chooser_is_a_popup_over_the_current_page", "continue_navigates_to_the_full_import_page_for_the_member", "back_returns_to_the_origin_page", "refresh_on_the_import_page_keeps_it", "add_investment_two_steps_unchanged_then_full_page", "closing_the_chooser_leaves_the_page_untouched"],
 "Reuse the existing import route and page (it still exists for deep links). Delete only the overlay rendering of the flow, not the chooser.", mock=[1])
t("A1-2", "R2-1", "Print page: name the sections still waiting; ask once for the family holdings", "A1",
 ["frontend/src/print/PrintReadyGate.tsx", "the print sections that request the family holdings: they call `frontend/src/features/dashboard/api.ts` line ~113 (`/household/aggregate/holdings`) through their section components under `frontend/src/print/` and `frontend/src/features/**/print*`; search by that function name", "tests: frontend/src/print/PrintReadyGate.test.tsx (create or extend)"],
 "Produces the root attribute `data-print-pending` = comma-separated ids from `sectionIds` that have not reported settled, written at the moment the 60 s timer sets `data-print-error`, and removed when the page becomes ready. Backend task C1-1 reads it. On staging the family export asked for the same holdings six times and one of 28 sections never reported.",
 ["gate_sets_pending_ids_when_timeout_fires", "gate_clears_pending_when_all_sections_settle", "holdings_requested_once_for_all_print_sections (spy on the fetcher: one call for a page with several sections)"],
 "Use one shared query key (or one provider-level fetch) for the family holdings in print mode; sections read from it. Do not change section ids, the 60 s limit or the ready/error attributes.")
t("A1-3", "R2-2", "Tax tab chip wording", "A1",
 ["frontend/src/components/reports/reportsCopy.ts (line 8, `rules`)", "frontend/src/features/mutual-funds/tax-gains/taxGainsCopy.ts (line 4, `rules`)", "their tests"],
 "Owner-approved 17 Dec. Change `rules` to `\"Rules {version}. Estimates only, not tax advice.\"` in both files. Leave `rulesChanged` and everything else as is.",
 ["rules_chip_reads_estimates_only", "rules_chip_no_longer_says_ca_reviewed"], "Two string edits plus test updates.", copy="Rules {version}. Estimates only, not tax advice.")
t("A1-4", "R2-16", "Profile menu: Data sources", "A1",
 ["frontend/src/features/profile-v2/lib/profileNav.ts", "profileNav.test.ts and ProfileNav.test.tsx", "frontend/src/shell/nav/paths.ts and registry only if the route needs it (it exists: `paths.dataSources` = `/profile/data-sources`, registry id `profile-data-sources`)"],
 "Add one menu item labelled `Data sources` directly after `Documents`, linking to the existing route. No badge. The existing page is unchanged.",
 ["menu_lists_data_sources_after_documents", "data_sources_item_opens_the_existing_route", "no_new_badge_on_the_item"], "One array entry plus tests that pin label and path.", mock=[9], copy="Data sources")
t("A1-5", "R2-19", "Remove the two permanent New badges and make the guard real", "A1",
 ["frontend/src/shell/InvestmentsClassRows.tsx (lines ~49 to 51: Gold row, `assetsShellCopy.rows.new`)", "frontend/src/features/mutual-funds/holdings/HoldingsViewSwitch.tsx (line ~45: X-Ray `newTag`)", "frontend/src/features/folio-health/folioHealthCopy.ts (line 4) and frontend/src/features/mutual-funds/overview/synopsisCopy.ts (line 3): unused New strings", "frontend/src/shell/noPermanentNewBadges.test.ts"],
 "Remove both badges and the unused strings. The existing guard searches for a `<NewBadge` component that does not exist, so it can never fail: rewrite it to fail on (a) any JSX text or copy value equal to `New` / `new` used as a badge label outside a date-gated component, and (b) the strings `newTag` and `rows.new`.",
 ["gold_row_has_no_new_badge", "xray_switch_has_no_new_tag", "guard_fails_when_a_permanent_badge_string_is_added (add a temp fixture string in the test, assert the scanner flags it)"],
 "Scan `frontend/src` with the same approach other guard tests in the repo use (see `frontend/src/features/mutual-funds/guards.test.ts`).")
t("A1-6", "R2-20", "Contacts group titles use the approved wording", "A1",
 ["frontend/src/features/contacts/contactsCopy.ts (lines ~110 to 112)", "its test"],
 "Titles: `Your distributors` and `Regulators and complaints` (approved). Today they read `Found in your statements` and `Complaints and regulators`.",
 ["group_titles_match_the_approved_wording"], "Two string edits plus the test.", copy="Your distributors / Regulators and complaints")

# ---------------- A2 (Antigravity, frontend) ----------------
t("A2-1", "R2-5", "Held-fund page: stat band across the full width, no empty block", "A2",
 ["the held-fund overview page (route /portfolio/mutual-funds/funds/:id; find the component that renders `Current value`, `Invested`, `Total gain`, `XIRR` next to `ScoreCard`: `git grep -n \"Unifolio score\" frontend/src`)", "its test"],
 "On staging the left box under the fund header stretches to the height of the score card and shows a large empty area. Build mockup 4 After: the stat band is full width; the score card and risk diagnostics flow beneath it. No stretched empty box at 1280 and 1440 px.",
 ["stat_band_is_full_width_and_not_stretched", "score_card_renders_below_the_band", "no_element_has_a_forced_min_height_equal_to_the_card (assert the band container has no fixed or stretched height class)"],
 "Layout change only (grid areas or stacking); no copy change.", mock=[4])
t("A2-2", "R2-7", "Scores table: plain flags and a rank or a reason", "A2",
 ["frontend/src/features/fund-scores/fundScoresLogic.ts (line ~33 builds `DATA INCOMPLETE: ${metric}`)", "the fund scores table component and copy file in the same folder", "frontend/src/types/qaFixes.ts or the table row type (add optional `not_ranked_reason`)", "tests next to each"],
 "Plain flags replace the capital-letter text: expense ratio -> `Expense ratio missing for now`, P/E -> `P/E missing for now` (proposed; awaiting owner approval, so keep them as constants in the copy file marked `TODO(copy)`). Rank cell: show the rank when present; when `rank` is null and the new optional field `not_ranked_reason` is set show `Not ranked yet` (proposed, `TODO(copy)`) with the reason as a tooltip: provisional = `Needs more history`, small_group = `Too few funds in its group`, data_gap = `Data missing`. When the field is absent (older API) show the dash as today.",
 ["flag_text_is_plain_for_ter_and_pe", "rank_shown_when_present", "reason_shown_when_rank_null_and_reason_set", "dash_when_no_reason_field"],
 "Copy goes in the copy file; the table reads the optional field defensively.", mock=[5], copy="Expense ratio missing for now / P/E missing for now / Not ranked yet (+3 tooltips), all TODO(copy)")
t("A2-3", "R2-8", "Expense ratio: one value in all three places", "A2",
 ["frontend/src/features/explore/components/ContextNumber.tsx and ContextNumber.props.ts", "frontend/src/features/explore/components/ReportCard.tsx", "frontend/src/features/explore/exploreCopy.ts (`no_cost_data` near line 548; `expenseMissing` line 105)", "types: frontend/src/features/explore/types.ts", "tests next to each"],
 "Backend task C2-2 adds optional `expense_ratio_value` (string, two decimals) and `expense_ratio_as_of` (`YYYY-MM`) to the key-number entry for expense ratio and to the report-card cost row. Build mockup 6 After: Key numbers shows `0.38%` with a small `as of Oct 2026` line instead of a dash; the report card cost row shows the ratio when there is no peer comparison instead of `Expense ratio not available.` Use the existing comparison sentence when a percentile exists. New strings (proposed; `TODO(copy)`): `as of {month} {year}` and `Expense ratio {value}%.` Everything else keeps today's text. If the fields are absent, behave exactly as today.",
 ["key_number_shows_value_and_as_of_when_fields_present", "key_number_unchanged_when_fields_absent", "report_card_shows_ratio_when_no_percentile", "report_card_keeps_comparison_sentence_when_percentile_exists"],
 "Read only from the payload; no client-side maths.", mock=[6], copy="as of {month} {year} / Expense ratio {value}%. both TODO(copy)")
t("A2-4", "R2-17", "News rows: the arrow always means a site opens", "A2",
 ["frontend/src/features/explore/components/UpdatesList.tsx and its types", "frontend/src/features/explore/types.ts (add optional `link_kind`)", "UpdatesList.test.tsx"],
 "Backend task C2-3 adds `link_kind: \"source\" | \"fund_page\" | \"none\"` on each item (`url` unchanged). Mockup 7 After: `source` -> row is a link that opens `url` in a new tab (`target=_blank`, `rel=noopener noreferrer`) with the existing arrow; `fund_page` -> in-app link to the fund page tab, no outward arrow, label unchanged; `none` -> not a link, no arrow, no pointer cursor. If `link_kind` is absent derive it: `url` starting `http` -> source, starting `/` -> fund_page, null -> none. Keep every existing string.",
 ["source_row_opens_url_in_new_tab_with_arrow", "fund_page_row_is_in_app_without_outward_arrow", "none_row_is_not_clickable_and_has_no_arrow", "kind_is_derived_from_url_when_field_missing"],
 "One small helper `linkKind(item)` in the component folder.", mock=[7])
t("A2-5", "R2-18", "Watchlist: tick funds to compare", "A2",
 ["frontend/src/features/explore/WatchlistPage.tsx", "frontend/src/features/explore/components/WatchlistRow.tsx", "the existing compare tray hook frontend/src/features/explore/useCompareTray.ts (use as is)", "tests next to each"],
 "Mockup 8 After. Each watchlist row gets a checkbox bound to the existing compare tray (`tray.add/remove/has`, max 3). The existing `Compare side by side` button turns on at two funds and links to `tray.href`. Accessible name uses the existing compare copy (`exploreCompareCopy`), with the fund name. No new visible words.",
 ["ticking_two_rows_enables_compare_and_links_to_tray_href", "third_tick_allowed_fourth_blocked_with_existing_full_state", "unticking_removes_from_tray", "checkbox_state_matches_tray_after_reload (sessionStorage)"],
 "Reuse the tray; do not add state.", mock=[8])
t("A2-6", "R2-15", "Gold page: one price date; empty Past holdings sentence", "A2",
 ["frontend/src/features/gold/GoldDashboardPage.tsx (header `Prices as on ...` and the value card date)", "frontend/src/features/gold/PastHoldingsTab.tsx and goldPastCopy.ts", "tests next to each"],
 "Mockup 11 After. The header and the Total gold value card both show the price date from the same field (staging showed 16 Dec in the header and 17 Dec on the card). Past holdings with no rows shows the approved sentence `No past holdings yet.` under the heading; the table headers stay hidden when empty.",
 ["header_and_card_use_the_same_date", "past_holdings_empty_shows_sentence_and_no_table_headers", "past_holdings_with_rows_unchanged"],
 "Date comes from the payload (`prices_as_of` or the field the header already reads).", mock=[11], copy="No past holdings yet.")

RUNS = {
 "c1-run1": ("C1", "C1-1 C1-2 C1-3 C1-4", "Export diag, tax PDF wording and total, duplicate value row, allocation shares"),
 "c2-run1": ("C2", "C2-1 C2-2 C2-3 C2-4 C2-5", "Expense-ratio job alert, one expense ratio, news link kind, insights clamp, rank reason"),
 "a1-run1": ("A1", "A1-1 A1-2 A1-3 A1-4 A1-5 A1-6", "Add data flow, print gate, tax chip, Data sources menu, New badges, contacts titles"),
 "a2-run1": ("A2", "A2-1 A2-2 A2-3 A2-4 A2-5 A2-6", "Held-fund layout, scores table, expense ratio, news rows, watchlist compare, gold page"),
}
LANE = {"C1": ("batch/q2-c1-be", r"C:\Users\Dell\lanes\unifolio-q2-c1"), "C2": ("batch/q2-c2-be", r"C:\Users\Dell\lanes\unifolio-q2-c2"),
        "A1": ("batch/q2-a1-ui", r"C:\Users\Dell\ag-q2-a1"), "A2": ("batch/q2-a2-ui", r"C:\Users\Dell\ag-q2-a2")}
