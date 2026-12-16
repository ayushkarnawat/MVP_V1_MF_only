# QA Fixes: Front-end Packets Plan (Antigravity lanes A1 to A4)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (Claude writes and gates the packets), with the `model-orchestration` skill. **Antigravity reads only its packet, never this plan.** Claude generates each packet with `packet_ref_qf.py <mockup>` plus the delta listed in each task here. A packet is ready only when it carries every field of the Packet Standard below.

**Goal:** Every changed screen is built so it looks exactly like its mockup in the planning artifact: same layout, words, spacing, colours (through live tokens) and states.

**Architecture:** Each task is one packet. The packet embeds the extracted mockup (html, png, dark png, tree json) from `Docs/orchestration/qa-fixes-mockups/`, builds against the contract fixture (so no front-end lane waits for a back-end lane), and is accepted only when `compare_qf.py` passes against a real screenshot.

**Tech Stack:** React, TypeScript, Vitest; live tokens (`qa-fixes-mockups/token-map.md`); Playwright for rendering; `Docs/orchestration/wave-fe-check.sh <lane> test` in WSL; fidelity harness per `2026-12-01-fidelity-harness-runbook.md`.

**Spec:** `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (mockups 1 to 15 and the item cards; the mockup wins), master plan contracts A to D, packet standards `2026-12-07-explore-antigravity-packet-standard.md` and `2026-12-01-mf-antigravity-packet-standard.md` (skeleton and rules that apply unchanged).

## Global Constraints

Master plan constraints apply. Front-end specific:

- **Look is the mockup, calmer and premium:** one accent colour, neutral greys, thin borders, generous spacing, no gradients, no emoji, no multi-colour chips. Where a mockup shows fixed hex, use the mapped token; never a literal colour, size or radius.
- **Existing screens keep their wording and structure.** Only what the mockup changes changes. The shell (sidebar, top bar, theme toggle) is not rebuilt.
- **Copy lives in the feature's copy file** (`exploreCopy.ts`, `goldCopy.ts`, `realEstateCopy.ts`, `assetsSharedCopy.ts`, `contactsCopy.ts`, and a new `qaFixesCopy.ts` only for strings with no home). A string not in the packet's "New wording" list is `TODO(copy)`.
- **Contract data comes from fixtures first** (`qa-fixes-fixtures/*.json`) through the real API hook; the hook is typed with `frontend/src/types/qaFixes.ts`. Tests mock the hook with the fixture.
- **States are part of the screen:** every packet lists loading, empty, error and flag-off, and each has a test.
- **Desktop at 1280 and 1440 px; light and dark.** The mobile layout is out of scope this round.
- **Check:** `wave-fe-check.sh <lane> test` green, then `compare_qf.py <mockup> <screenshot>` pass, before the packet is reported done.

## Packet Standard (what Claude puts in every packet)

1. Header: lane, branch, worktree path, "folder to open", base sha, items covered (artifact ids).
2. **Mockup block** from `packet_ref_qf.py`: file list, element list with inline pixel styles, the verbatim strings, the screenshot paths (light and dark).
3. **Files you own** and **files you must not touch** (from the lane's ownership list).
4. **Data:** contract name, fixture path, hook name.
5. **Copy:** existing strings kept, **New wording** list, everything else `TODO(copy)`.
6. **States** (loading, empty, error, flag off) with what each shows.
7. **Test ids** and the Vitest test names with assertions (the red tests).
8. **Acceptance:** check command, compare command, and a "done means" line. A "do not build" list (anything the mockup does not show).
9. Report format: at most 10 lines: files changed, tests green, compare result, anything that disagreed with the mockup.

## Review Focus (front end)

1. **No score, no gap:** each reason group renders one line and no card; the fund page has no blank area at 1280 and 1440 (A1-3).
2. **One wealth number:** headline, class bar and donut render the same `total_rupees` from Contract B and the headline never uses compact form (A2-2).
3. **Overlay keeps the page:** the page behind Add data does not change route; Back and refresh behave (A4-1).
4. **Documents with no Vault consent:** shows the Vault empty state with the "Open Vault" button, not an error (A3-4).
5. **Date and PIN fields:** no date can be typed by hand; locality fills from the PIN and stays editable (A2-5).

---

## Lane A1: Scorer screens (branch `batch/q-a1-scorer-ui`)

Owns: score cards (`features/individual-fund/overview/ScoreCard.tsx`, `features/explore/components/ScoreCard.tsx`), fund-page layout, methodology page, Fund scores table, mobile list, PDF score page, dead V1 components, the new `ScoreDisclaimer`.

### Task A1-1: ScoreDisclaimer and dead V1 removal (SC-5, SC-4)
**Files:** Create `frontend/src/components/ScoreDisclaimer.tsx` and test; modify the score card, Fund scores table footer, mobile list, PDF score page; delete the dead V1 files (`AnalyticsView`, `ScorerSection`, `ScorerGroup`, `FundScoreDetailModal`, `FundScoreCard`, the old `ScoreCard`, `scoreBand()` with Strong/Poor) after `git grep` proves no import.
**Interfaces:** Produces `<ScoreDisclaimer />` (no props; renders the existing methodology not-advice sentence, test id `qf-sc-disclaimer`). A2 and A3 add it to the Home Worth card and the Insights line after this merges.
- [ ] Write `ScoreDisclaimer.test.tsx`: `renders_the_methodology_sentence`, `appears_on_card_table_mobile_list_and_pdf_page`. Expect FAIL.
- [ ] Implement, delete dead files, run lane check, expect PASS. Commit.

### Task A1-2: Score card look and label (mockup 1; SC-1, SC-10)
**Files:** Modify the fund-page `ScoreCard.tsx` (near line 220 for the plan label) and its styles.
**Data:** Contract A fixture `contract-a-score-card.json`.
**States:** scored (full card), provisional (existing chip kept), cost not available (the "not available, counted as 50" chip), loading skeleton, flag off (renders nothing).
**New wording:** none (same labels as today; the plan label reads "Direct plans" or "Regular plans" from `plan`).
- [ ] Tests: `rank_line_says_direct_plans_for_direct`, `cost_part_shows_not_available_chip_and_half_bar`, `seven_parts_with_weights_and_values`, `band_scale_line_and_disclaimer_present`, `renders_nothing_when_flag_off`. Expect FAIL.
- [ ] Rebuild the card to mockup 1: header with "Unifolio score", 34 px score and band chip; rank line; seven rows with weight (muted, 11 px) and value right-aligned with a 4 px neutral bar filled in the single accent; footer with band scale line, not-advice line, "How is this calculated?" link. Run, PASS, compare mockup 1, commit.

### Task A1-3: Not-scored states and fund-page layout (mockups 13 and 2; SC-6, SC-9, SC-8 closed)
**Files:** Modify the score card container, fund-page layout (`stat band` spans full width), `exploreCopy.ts`.
**Data:** Contract A (`not_scored_reason`).
**States:** per reason group: permanent (`debt`, `liquid`, `arbitrage`, `index`, `sectoral_thematic`, `hybrid`, `solution_oriented`, `fund_of_funds`) show one chip line in the header chips row and **no card**; temporary (`history_under_3_years`, `small_group`, `plan_unknown`, `data_missing`) show a slim one-line card naming the reason.
**New wording (to be approved by the owner before merge):** the chip lines `Not scored: liquid funds are not scored`, `... index funds are not scored`, `... sector funds are not scored`, `... hybrid funds are not scored`, `... arbitrage funds are not scored`, `... debt funds are not scored`, plus the slim-card lines per temporary reason. Until approved, keep them as `TODO(copy)` constants.
- [ ] Tests: `permanent_reason_renders_one_chip_and_no_card` (parametrised over the 8), `temporary_reason_renders_slim_card`, `stat_band_is_full_width_without_score_card`, `no_empty_score_rows_for_unscored_fund`. Expect FAIL.
- [ ] Implement per mockups 13 and 2; check at 1280 and 1440. Run, PASS, compare, commit.

### Task A1-4: Methodology tie line (SC-7)
- [ ] Test `methodology_mentions_full_precision_ranking` (one sentence, wording from the packet's New wording list, approved before merge). Implement, commit.

---

## Lane A2: Home, Investments, Gold and Real Estate screens (branch `batch/q-a2-home-gold-ui`)

Owns: Home wealth card and class bar, Investments donut, Gold and Real Estate pages and add forms, shared consent component, Data sources page.

### Task A2-1: Shared consent screen (mockup 3; TX-1)
**Files:** Modify `features/assets-shared/AssetConsentScreen.tsx` (line 18 split on ": " removed); create `ConsentScreen.tsx` used by assets now and Explore fit later.
**Data:** consent text from the existing endpoint; `**` already stripped server side, and the component also strips defensively.
**States:** unchecked (agree button disabled), checked, loading, error, withdrawn.
**New wording:** the helper line "Read this once. You can withdraw at any time from Profile." (optional; the owner may drop it) and the small label "Before you add gold or property".
- [ ] Tests: `renders_bullets_without_markdown_marks`, `first_bullet_is_one_column`, `agree_disabled_until_checked`, `withdraw_warning_is_neutral_box_with_bold_text`. Expect FAIL.
- [ ] Build to mockup 3: neutral icon tiles with line icons (no emoji), neutral warning box, right-aligned buttons. Run, PASS, compare, commit.

### Task A2-2: Home headline, class bar, donut (mockups 12 and 14; HM-1, HM-2, HM-3)
**Files:** Modify the Home wealth card, the Gold/Real Estate strip, the Investments donut; create `lib/format.ts` `formatRupeesWhole`.
**Data:** Contract B fixture `contract-b-wealth.json`.
**Decision:** option B of mockup 12 (headline whole number; compact in small tiles; full value on hover) and option B of mockup 14 (one bar, three rows linking to their pages; untracked classes in one grey line "Direct stocks, FDs and bonds, US stocks: coming soon").
- [ ] Tests: `formatRupeesWhole_28959272_is_2_89_59_272`, `headline_shows_total_rupees_whole`, `class_bar_rows_match_contract_values_and_shares`, `donut_total_equals_headline`, `rows_link_to_gold_and_real_estate`, `untracked_line_lists_only_untracked`, `market_change_label_says_market_priced_assets`. Expect FAIL.
- [ ] Implement; remove the three old tiles. Run, PASS, compare 12 and 14 in light and dark, commit.

### Task A2-3: Gold page (GD-1, GD-2, GD-3 front end)
**Data:** Contract D fixture.
- [ ] Tests: `sentence_reads_down_when_direction_down` (no "up -₹"), `one_year_hidden_when_null_and_since_date_shown`, `estimated_row_shows_making_charge_pct`, `xirr_dash_shows_needs_year_hint`. Update `goldBenchmarkCopy.ts` (lines 21 to 23) and `SameMoneyInGoldCard.tsx` (lines 103 to 106). **New wording:** "XIRR needs a year of history", "since <date>" form, the down/fell phrasing (approved with the packet). Implement, PASS, commit. pass 2 where it needs the corrected rates.

### Task A2-4: Real Estate page and zero member (HM-5, HM-6)
- [ ] Tests: `tiles_show_values_not_dashes`, `empty_chart_cards_are_hidden`, `zero_value_member_row_hidden`, `coming_soon_placeholders_hidden`. Modify `RealEstateTiles.tsx` (lines 74 to 81) and the member list. Implement, PASS, commit.

### Task A2-5: Add property (mockup 11; GD-6, GD-7)
**Files:** `PropertyBasicsStep.tsx` (163 to 190), `CostValueStep.tsx` (line 125), `AddPropertyRoute.tsx` (94 to 95), a shared `DatePicker`.
- [ ] Tests: `single_pin_office_fills_locality_and_stays_editable`, `several_offices_show_chips`, `date_field_has_calendar_and_rejects_typed_text`, `stamp_duty_hint_when_buyer_kind_missing`, `delhi_shows_no_rules_card`, `purchase_date_sent_to_stamp_duty`. **New wording:** the hints "choose buyer kind to fill stamp duty" and "Delhi circle rates are not loaded; enter yours". Implement, PASS, compare mockup 11, commit.

### Task A2-6: Data sources page (TX-2)
- [ ] Tests: `first_column_has_a_label_on_every_row`, `unloaded_source_says_not_yet_loaded`. Modify `DataSourcesPage.tsx` (line 50). Commit.

---

## Lane A3: Mutual Fund pages and Contacts (branch `batch/q-a3-mf-pages-ui`)

Owns: What-If, Journal, holdings strips, Profile (`profileNav.ts`, new Documents page), Contacts, tax report dialog.

### Task A3-1: What-If (mockup 8; MF-1)
**Files:** `useWhatIf.ts` (line 78), `SellStep.tsx` (line 108).
- [ ] Tests: `previous_result_stays_while_loading`, `runs_on_enter`, `runs_on_button`, `runs_600ms_after_last_key`, `typing_1_12_125_issues_one_final_request`. Expect FAIL, implement, PASS, commit.

### Task A3-2: Journal first view (mockup 7; MF-2)
**Files:** `JournalPage.tsx` (line 474).
- [ ] Tests: `first_visit_shows_notes_and_suggestions`, `empty_notes_still_shows_suggestions`. Implement, commit.

### Task A3-3: Two-decimal numbers (MF-3)
**Files:** `ByFundStrip.tsx` (line 21), `holdingsViewLogic.ts` (line 40).
- [ ] Tests: `percent_shows_max_two_decimals` (9.4177 shows 9.42%), `overlap_never_over_100`. Commit.

### Task A3-4: Profile Documents (mockup 9; MF-4)
**Files:** `profileNav.ts` (line 55: path and the permanent "New" badge removed), create `features/profile-v2/pages/ProfileDocumentsPage.tsx`.
**Data:** the existing Vault documents list hook, read-only.
**States:** list (grouped chips All, Statements, SOAs, Tax, Other), empty, loading, error, no Vault consent or withdrawn (shows "Documents live in your Vault. Open Vault to get started." and the button).
**New wording:** that sentence, "A simple view. To request statements or upload, use the Vault.", button "Open Vault".
- [ ] Tests: `documents_tab_stays_in_profile`, `list_equals_vault_list`, `row_has_view_and_download_only`, `no_upload_request_or_delete`, `open_vault_button_navigates_to_vault`, `no_consent_shows_vault_empty_state`. Expect FAIL, implement, PASS, compare mockup 9, commit.

### Task A3-5: Contacts (mockup 10; MF-5)
**Files:** `SuggestionStrip.tsx` (line 45), `ContactsPage.tsx` (line 191), `contactsCopy.ts`.
**Data:** Contract C fixture.
**States:** suggestions with names, name null (shows the ARN, a "not in the register" chip and a typed-name field), empty contacts (suggestions still shown), dismiss per group, add button adds one contact only.
- [ ] Tests: `renders_three_groups`, `null_name_shows_arn_and_type_a_name_field`, `typed_name_is_saved_on_add`, `existing_contacts_list_unchanged`, `suggestions_visible_when_no_contacts`, `dismiss_hides_group_only`. Implement, PASS, compare, commit. **New wording:** group titles, "not in the register", "Type a name (optional)", "names from AMFI's register".

### Task A3-6: Debt empty states and tax report dialog (MF-7, MF-8)
- [ ] Tests: `debt_tiles_say_holdings_not_loaded_yet`, `debt_rating_says_ratings_not_provided`, `report_dialog_shows_message_on_409_and_429`. Modify the tiles and `CreateTaxReportDialog.tsx` (line 104). Add `ScoreDisclaimer` to the Insights line when A1-1 has merged. Commit.

---

## Lane A4: Navigation, Explore and Admin screens (branch `batch/q-a4-nav-explore-ui`)

Owns: `ImportProvider.tsx`, `FocusLayout.tsx`, `MutualFundsFrame.tsx`, Explore pages, admin screens. `profileNav.ts` is A3's.

### Task A4-1: Import overlay and Add Investment menu (mockup 6; NV-1, NV-2)
**Files:** `shell/nav/ImportProvider.tsx` (line 37), `MutualFundsFrame.tsx` (line 176), `shell/AddDataMenu.tsx`.
**States:** menu closed, open, flags off (Gold and Real estate hidden), overlay open with the page behind unchanged.
- [ ] Tests: `add_data_overlay_does_not_change_route`, `back_button_closes_overlay_and_keeps_page`, `refresh_keeps_page`, `add_investment_menu_lists_mutual_fund_gold_real_estate`, `gold_and_real_estate_hidden_when_flags_off`. Expect FAIL, implement (overlay driven by route state), PASS, compare mockup 6, commit.

### Task A4-2: Remove the arrow and permanent badges (NV-3)
**Files:** `FocusLayout.tsx` (line 28), `MutualFundsFrame.tsx` (four tabs), `FolioHealthPage`, `SynopsisBand`, `exportSections`.
- [ ] Tests: `no_back_arrow_left_of_add_data`, `no_new_badge_without_new_until_date` (a repo-wide test that scans for the badge component and requires a `newUntil` prop). Implement, commit.

### Task A4-3: Explore fit card and consent (EX-1, TX-1 consumer)
**Files:** `PortfolioFitCard.tsx` (line 647).
**States:** 403 consent_required with draft text shows "Not available yet" (no red box); published not accepted shows the shared consent screen (from A2-1); ready shows fit.
- [ ] Tests: `draft_consent_shows_not_available_yet`, `needs_consent_shows_consent_screen`, `ready_shows_fit`, `expense_ratio_matches_stat_band`. **New wording:** "Not available yet". Implement, commit. Depends on A2-1's component: merge order A2 before A4 for this file.

### Task A4-4: News tab and percentile line (mockup 4; EX-2, EX-4)
- [ ] Tests: `news_item_with_url_opens_in_new_tab`, `news_item_without_url_is_not_a_link`, `percentile_line_hidden_when_rank_switch_off`. Cards use the Home news card style. Commit.

### Task A4-5: SIP calculator (mockup 5; EX-5)
**Files:** `CalculatorCard.tsx` (lines 255 to 271).
- [ ] Tests: `slider_has_visible_track_and_end_labels`, `typed_amount_updates_slider`, `slider_updates_typed_amount`, `typed_amount_clamped_to_range`. Compare mockup 5, commit.

### Task A4-6: Counts label and admin small fixes (EX-6, TX-3)
- [ ] Tests: `stock_count_shows_current_and_exited`, `admin_reference_data_lists_rows_to_verify`, `admin_email_sent_count_matches_rows`. Commit.

## Self-review (run before dispatch)

Every mockup 1 to 15 has an owning packet (1: A1-2, 2 and 13: A1-3, 3: A2-1, 4: A4-4, 5: A4-5, 6: A4-1, 7: A3-2, 8: A3-1, 9: A3-4, 10: A3-5, 11: A2-5, 12 and 14: A2-2, 15 is the reminder email in C1-7). Every packet's test ids start `qf-`. Contract names match the master plan. No packet touches another lane's files.
