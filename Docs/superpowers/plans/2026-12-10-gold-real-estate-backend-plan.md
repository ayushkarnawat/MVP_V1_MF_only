# Gold and Real Estate: Backend Implementation Plan (Codex lanes)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill (per-task handoff, adversarial review gate). Read `2026-12-10-gold-real-estate-master-plan.md` first (Global Constraints, Review Focus). Steps use checkbox syntax. A handoff is generated from one task below plus the common rules file.

**Goal:** Build every back-end piece of the Gold and Real Estate program: spine tables and lifecycle, the in-house gold rate engine, SGB master and schedule, gold and property services and APIs, loans, rent, index estimate, stamp duty, Ready Reckoner, net-worth aggregation and reminders.

**Architecture:** New packages `services/assets/`, `services/metals/`, `services/gold/`, `services/real_estate/`, `services/places/`, `services/networth/`; models in `models/assets.py`, `models/metals.py`, `models/real_estate_ref.py`; routers in the empty files Claude committed (`api/assets.py` etc.). No second copy of any formula: XIRR is `services/analytics/xirr.py`. Reference-table loaders are scripts in `backend/scripts/jobs/`.

**Tech Stack:** Python 3, SQLAlchemy, Alembic, pytest, `Decimal` everywhere.

**Spec:** `specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section numbers cited per task; **section 12 wins**), PRD-07 and PRD-08.

## Global Constraints and Review Focus

As in the master plan. They apply to every task here.

## Working rules for every task

- **Cycle:** write the failing tests (names and assertions below), run them to see them fail for the right reason, implement the signatures, run green, report. **Claude commits** (the plan's commit steps are Claude's); workers never commit, push, merge, stash, reset or check out.
- Tests live under `backend/tests/` mirroring the module (`tests/services/gold/…`). Run targeted: `cd backend; python -m pytest -p no:cacheprovider -q <path>`. **[Claude runs]** marks API `TestClient` and Postgres tests.
- Migrations: file `XXXX_gre_<name>.py`, comment `# NUMBERED AT MERGE`, additive. Models match the spec table columns exactly (section 2, 3 and 12); extra columns need a stop-and-report.
- Before coding, read the spec sections the task names; do not read other docs. A name from the common rules table that does not exist on the base: stop and report.
- Report block `CODEX REPORT`: files changed, tests run with result, spec deviations (none expected), names added.

---

## Phase F: Foundation

### Task H-F1: Spine tables, models and lifecycle (Opus gate 1)

**Files:** Create `models/assets.py` (`Asset, AssetOwner, AssetCashFlow, AssetValuation, AssetLiability, LiabilityBalance, GoldDetail, PropertyDetail, PropertyRecurringItem, PropertyReferenceValue`), `services/assets/owners.py`, `services/assets/privacy.py`, migration `XXXX_gre_spine.py`; Modify `admin/user_data.py` (register tables, `_scope`), `auth/account_deletion.py` (call privacy), `import_/deletion.py`, `dashboard/member_merge.py`; Test `tests/models/test_assets.py`, `tests/services/assets/test_owners.py`, `tests/services/assets/test_privacy.py`, `tests/functional_postgres/test_assets_cascade.py`.

**Interfaces:**
- Produces: `owners.set_owners(db, asset_id: UUID, rows: list[OwnerShare]) -> None` raising `ShareSumError`; `OwnerShare(member_id: UUID | None, external_label: str | None, share_pct: Decimal)`; `privacy.delete_for_user(db, user_id) -> int`; `privacy.export_for_user(db, user_id) -> dict[str, list[dict]]`; `privacy.on_member_removed(db, member_id) -> None`; `privacy.on_member_merged(db, keep_id, drop_id) -> None`.

- [ ] **Step 1: Tests (spec 2.1 to 2.6, 10, 12.F.6, 12.F.7):**
  - `test_check_constraints_reject_unknown_values` for `asset_class` (`gold`, `real_estate`), `status` (`active`, `past`), `acquired_on_precision`, `cost_basis_kind` (`purchase`, `estimated_from_rate`, `gift_or_inheritance`, `unknown`), `entry_precision`, `source`, cash-flow `kind` (all nine kinds incl. `redemption`, `exchange_out`, `exchange_in`), cash-flow `source`, valuation `source`, liability `kind`, balance `source`.
  - `test_share_sum_rules`: 100 ok; 99.99 raises `ShareSumError`; 33.3333 + 33.3333 + 33.3334 ok; one row with `external_label` and null member is allowed and excluded from `family_share(asset_id)`.
  - `test_unique_member_per_asset`; `test_owner_row_blocks_member_delete` (RESTRICT fails loudly).
  - `test_every_new_table_in_user_data` (every table name in `models/assets.py` appears in `USER_DATA`, children before parents).
  - `test_delete_for_user_removes_all_rows_and_returns_count`; `test_export_for_user_has_every_table_key`; **[Claude runs]** `test_postgres_account_deletion_removes_every_new_table` (deletion is table by table, not FK cascade).
  - `test_member_with_owner_row_is_not_removed_with_last_import` (`removed_with_last_import` false); `test_on_member_removed_called_by_remove_member`.
  - `test_merge_sums_shares_when_both_members_own_asset` (30 + 20 = 50, asset total still 100); `test_merge_moves_rows_when_only_one_owns`.
  - `test_valuation_and_balance_tables_are_append_only` (service exposes no update or delete).
- [ ] **Step 2: Implement** per spec 2.1 to 2.6 columns and types; `Numeric(7,4)` for shares; `ondelete=RESTRICT` on `asset_owners.household_member_id`; index `(asset_id, flow_date)`; hooks wired into the four lifecycle modules; `set_owners` enforces the sum in the service on both dialects.
- [ ] **Step 3:** run the four test files green (Postgres file: Claude runs); report.

### Task H-F2: Plumbing: settings, flags, notification kinds, consent purpose, helpers

**Files:** Modify `services/settings` (`KNOWN_SETTING_KEYS`), `feature_flags` seed, `notifications` (`KIND_SEED`, migration seeding), consent enum (migration `XXXX_gre_consent_purpose.py` with `ALTER TYPE ... ADD VALUE 'asset_tracking'`), `core/decimal_utils.py`, `job_catalog.py`, `source_watch` registry; Test `tests/test_gre_plumbing.py`, `tests/core/test_decimal_utils_gre.py`.

**Produces:** `GRAMS_PLACES`, `AREA_PLACES`, `quantize_grams(Decimal) -> Decimal`, `quantize_area(Decimal) -> Decimal`; consent purpose `asset_tracking`; flags `gold`, `real_estate`; notification kinds `sgb_maturity`, `asset_value_stale`, `rent_renewal`, `loan_balance_stale`; `dependencies.get_asset_user` = `get_data_user` plus the `asset_tracking` consent check (403 without it).

- [ ] **Step 1: Tests:** `test_settings_defaults` asserts these keys and defaults: `gold.making_pct.jewellery=12`, `.coin=3`, `.bar=1`; `gold.purity_factor.22k=0.916`, `.18k=0.750`, `.14k=0.585`; `gold.anchor_warn_days=45`, `gold.anchor_low_confidence_days=60`, `gold.anchor_stop_days=120`; `gold.min_clean_etfs=3`; `gold.unit_break_factor=3`; `gold.median_outlier_pct=3`; `gold.spread_alert_pct=0.30`; `gold.stale_business_days=3`; `metal.rate_chain=["etf_nav_derived","admin_manual"]`; `re.value_nudge_months=12`; `re.reminder_repeat_months=6`; `re.nhb_link_ratio_by2018_to_by2024` (no default, set by H-R2); `reminders.family_weekly_cap=1`; `reminders.sgb_maturity_days=60`; `reminders.loan_balance_months=6`. `test_flags_exist_and_default_off`; `test_kinds_seeded_and_have_copy_keys`; `test_consent_purpose_added_up_and_down` (SQLite no-op, Postgres **[Claude runs]**); `test_grams_and_area_helpers_round_half_up`; `test_asset_routes_403_without_consent` over every router path (one parametrized test; paths come from `app.routes` with prefix in `/assets /gold /real-estate /networth /metals /places`); `test_catalog_lists_every_gre_job` (names from H-G2, H-G3, H-R1, H-R2, H-R6, H-G7); `test_source_watch_covers_gre_hosts` (rbi.org.in pages used, nhb RESIDEX portal, data.gov.in, nse security list, igrmaharashtra link-out is link only and not fetched).
- [ ] **Step 2: Implement** the above; `get_asset_user` lives in `api/deps.py`; categorical consent value stays a native enum (the one allowed exception).
- [ ] **Step 3:** run targeted tests green; report.

### Task H-F3: Asset services

**Files:** Create `services/assets/{cash_flows,valuations,liabilities,lots,xirr_adapter}.py`; Test under `tests/services/assets/`. **Needs** H-F1.

**Produces:** `cash_flows.add_flow(db, asset_id, flow: FlowIn) -> AssetCashFlow`; `valuations.append(db, asset_id, ValuationIn) -> AssetValuation` and `valuations.latest(db, asset_id) -> AssetValuation | None` (latest `as_of` wins; ties by `created_at`); `liabilities.add_balance(db, liability_id, BalanceIn)`; `lots.fifo_consume(lots: list[Lot], qty: Decimal) -> list[LotUse]`; `xirr_adapter.to_cashflows(flows: Sequence[AssetCashFlow], terminal: tuple[date, Decimal] | None) -> list[tuple[date, Decimal]]` (signs: purchase, capital_cost, charge, exchange_in outflows negative; sale, income, redemption, exchange_out inflows positive; amounts stored positive); `xirr_adapter.family_xirr(db, member_ids) -> Decimal | None`.

- [ ] **Step 1: Tests:** `test_latest_valuation_wins_and_history_kept`; `test_valuation_cannot_be_edited`; `test_fifo_sells_oldest_lot_first` (3 lots 10 g, 20 g, 30 g; sell 25 g consumes 10 + 15); `test_fifo_over_sale_raises`; `test_adapter_signs` (one of each kind); `test_exchange_uses_one_credit_amount_both_sides` (exchange_out amount == exchange_in amount, net XIRR flow zero); `test_family_xirr_uses_only_cost_basis_purchase_or_estimated` (a rough and a gift asset in the same member list are ignored; result finite); `test_xirr_hidden_under_one_year_for_purchase` returns `None` for a 200-day span.
- [ ] **Step 2: Implement** signatures; XIRR through `analytics/xirr.xirr` only.
- [ ] **Step 3:** targeted green; report.

### Task H-F4: Goldens and the independent verifier

**Files:** Create `tests/fixtures/gre/gold_family_x.json`, `tests/fixtures/gre/re_family_x.json`, `scripts/verify_gre_goldens.py` (independent re-computation, pattern `data-001-golden-independent.py`), `tests/test_gre_goldens.py`.

- [ ] **Step 1:** Author the fixtures from the two PDFs' X families with **every dated cash flow**: the coin purchase date 10 Nov 2018 and Gold Fund date 17 Nov 2020 (implied by their own XIRRs; the PDF omits them), the Kothrud, Andheri, FC Road and Lonavala loan terms (PDF gives totals only), valuations, rents.
- [ ] **Step 2: Tests:** `test_family_gold_xirr_is_20_72_within_0_01` (deviation from 20.74 recorded in the fixture `notes`); `test_total_gold_value_and_invested_match_pdf_to_the_rupee` (258.07 g fine, ₹12.67 L invested); `test_loan_balance_after_63_emis_is_4500648_with_unrounded_emi_4469290` and `test_loan_balance_with_rounded_emi_is_4500640_04`; `test_ready_reckoner_example_is_10702341_and_26_14_percent`; `test_stamp_duty_fixture_overrides_prefill` (fixture ₹5,00,000 vs computed ₹5,55,000); `test_independent_script_agrees_with_fixture` (runs `verify_gre_goldens.py`, exit 0).
- [ ] **Step 3:** run; report the recorded deviation list.

### Task H-F5: Net-worth aggregator skeleton

**Files:** Create `services/networth/{classify,aggregator}.py`; Test `tests/services/networth/test_aggregator_skeleton.py`. **Needs** H-F3.

**Produces:** `aggregator.compute_networth(db, member_ids: Sequence[UUID], on: date) -> NetWorth` where `NetWorth` has `classes: dict[str, ClassTotal]`, `tracked_wealth: Decimal`, `by_source: dict[str, dict[str, Decimal]]`, `footnotes: list[str]`; `classify.class_of(asset) -> str`.

- [ ] **Step 1: Tests:** `test_sum_of_classes_equals_tracked_wealth`; `test_negative_net_property_never_breaks_donut` (gross values used for donut shares, net for the net-worth tile); `test_loan_netted_not_shown_again_as_liability`; `test_outside_co_owner_share_excluded`.
- [ ] **Step 2: Implement** skeleton returning gold and real-estate classes from module assets only (H-X1 adds MF look-through and the Home merge).
- [ ] **Step 3:** green; report.

---

## Phase G1 and G2: Gold

### Task H-G1: Gold rate engine (Opus gate 2)

**Files:** Create `models/metals.py` (`MetalRate, MetalRateAnchor, GoldEtfBacking, MetalRateCalibration`), migration `XXXX_gre_metals.py`, `services/metals/{provider,anchors,calibration,quality,rate_engine}.py`; Test `tests/services/metals/`.

**Produces:** `provider.RateQuote(price_per_g: Decimal, as_of: date, method: str, label: str, low_confidence: bool, stale_business_days: int)`; `provider.MetalRateProvider.rate(metal, purity, on) -> RateQuote | None`; `anchors.parse_notice(html: str) -> list[Anchor]` (raises `NoticeFormatError`); `calibration.fit_ratio(anchor_price: Decimal, navs: Sequence[Decimal]) -> Decimal`; `calibration.fit_drift(anchors) -> Decimal`; `quality.clean_etfs(day_navs, prev_navs, *, cfg) -> list[EtfQuote]`; `rate_engine.daily_rate(db, on: date, purity: str = "24k") -> RateQuote`.

- [ ] **Step 1: Tests (spec 4.2a, 4.2b, 10):**
  - `test_median_not_mean`: 14 ETFs, four with 10x or 100x unit breaks → rate within 0.5% of truth.
  - `test_nav_break_in_either_direction_drops_etf` (NAV ×3 up and ÷3 down); `test_calibration_window_never_straddles_a_break`.
  - `test_missing_nav_day_drops_that_etf_not_reuse_yesterday`.
  - `test_fewer_than_three_clean_etfs_is_low_confidence`; `test_spread_above_0_30_percent_is_low_confidence`.
  - `test_freshness_flags`: newest anchor 46 days old → warning flag only; 61 days → `low_confidence`; 121 days → `label_blocked` and "typical" wording not allowed.
  - `test_window_with_no_nav_day_uses_preceding_trading_day_and_flags_partial`; `test_two_prices_on_one_due_date_both_stored` (12 May 2023 fixture).
  - `test_parse_notice_reads_window_and_fails_loudly_on_new_wording`; `test_five_day_window_converted_to_three_day_basis`; `test_issue_price_treated_as_nominal`.
  - `test_drift_corrected_ratio` (ratio × exp(drift × years)); `test_drift_reestimate_alerts_when_it_moves_more_than_0_3_points`.
  - `test_disclosure_scaling`: ₹67,817.55 lakh ÷ 485,000 g × 999/995 = ₹14,039 per gram within ±1.
  - `test_purity_rates` (22K × 0.916, 18K × 0.750, 14K × 0.585 from settings).
  - `test_error_over_1_5_percent_blocks_unifolio_label`.
  - `test_backing_row_copies_grams_fineness_value` and `test_disclosure_batch_fk_set_null` (retention deletes the batch, row survives).
- [ ] **Step 2: Implement** per signatures; thresholds from `app_settings`; anchors found through `analytics/rbi_release_discovery`.
- [ ] **Step 3:** targeted green; report.

### Task H-G2: Daily rate job, history backfill, rates API

**Files:** Create `scripts/jobs/refresh_metal_rates_daily.py`, `services/metals/history.py`, `scripts/jobs/load_sgb_notices.py`, endpoint in `api/metals.py`; crontab lines in `deploy/leapswitch/crontab.leapswitch`; Test `tests/scripts/test_refresh_metal_rates_daily.py`, `tests/services/metals/test_history.py`, **[Claude runs]** `tests/api/test_metals.py`. **Needs** H-G1, H-F2.

- [ ] **Step 1: Tests:** `test_job_refuses_when_no_etf_nav_dated_today` (non-zero exit, no `metal_rates` row, failure email called); `test_job_runs_after_0700` (cron string parsed from crontab file: minute/hour ≥ 07:00, after `explore-nav-topup`); `test_alert_email_on_low_confidence_day`; `test_history_backfill_from_2007_interpolates_ratio_between_anchors`; `test_pre_2015_uses_rbi_annual_statistics_table`; `test_tracking_error_logged_against_every_notice`; `test_load_sgb_notices_closes_nothing_without_confirmation_flag` (the automatic closing belongs to H-G6a; this job only writes anchors); `test_nav_verified_against_amfi_navall_not_mfapi`. API **[Claude runs]**: `GET /metals/rates?metal=gold&purity=24k&from=&to=` returns `price_per_g` as strings with `label`, `low_confidence`, `stale_business_days`.
- [ ] **Step 2: Implement.** Report the per-year anchor counts and the backfill's date coverage.
- [ ] **Step 3:** green; report.

### Task H-G3: SGB master and schedule

**Files:** Create `models/metals.py::SgbSeries` (if not in H-G1), `scripts/jobs/load_sgb_series.py`, `services/gold/sgb_schedule.py`, admin reference tab entry; Test `tests/scripts/test_load_sgb_series.py`, `tests/services/gold/test_sgb_schedule.py`. **Needs** the SGB cell review (research note) and H-F2.

**Produces:** `sgb_schedule.interest_dates(issue: date, maturity: date) -> list[date]` (month-end clamp); `sgb_schedule.interest_flows(grams: Decimal, nominal_price: Decimal, rate_pct: Decimal, issue: date, maturity: date, purchase_date: date) -> list[tuple[date, Decimal]]`.

- [ ] **Step 1: Tests (spec 12.B.4, 9):** `test_loader_reads_67_rows_and_67_unique_isins`; `test_loader_refuses_tranche_without_price_or_subscription_window` (a tranche loads only when its issue price and subscription window are confirmed in the review note; otherwise `UnconfirmedTranche`); `test_issue_date_derived_from_subscription_window_and_flagged` (owner decision 10 Dec: where the issue date is not confirmed, take the CSV's date, check it falls 3 to 8 days after `sub_close`, else raise; store `issue_date_derived=true`; confirmed dates store false); `test_derived_flag_listed_for_admin` (a helper `derived_tranches(db)` returns them so a later confirmation replaces the date, and the loader never lets a derived date overwrite a confirmed one); fixture rows: tranche 1 issue 2015-11-30 price 2684; tranche 66 (2023-24 Series III) issue 2023-12-28 nominal 6199 online 6149; tranche 67 issue 2024-02-21 nominal 6263 online 6213 maturity 2032-02-21; `test_interest_on_nominal_price_even_for_online_buyer`; `test_interest_rounds_half_up_to_paise`; `test_month_end_clamp` (issue day 31 pays 30 Jun and 28 or 29 Feb; tranche 61 case); `test_last_payment_at_maturity`; `test_interest_only_on_or_after_purchase_date`; `test_first_premature_date_and_interest_dates_derived`.
- [ ] **Step 2: Implement.** The CSV is `Docs/gold-real-estate/research/data/2026-12-10-sgb-series-draft.csv`; the loader reads a frozen copy under `backend/data/` with the review's confirmations applied; it never edits a cell from memory.
- [ ] **Step 3:** green; report.

### Task H-G4: Gold services

**Files:** Create `services/gold/{fine_grams,valuation,cost_basis,performance,allocation,mf_gold,benchmark}.py`; Test `tests/services/gold/`. **Needs** H-F3, H-G2, H-G3.

**Produces:** `fine_grams.of(holding) -> Decimal`; `valuation.value(holding, quote: RateQuote, on: date) -> Decimal`; `cost_basis.visibility(kind: str, entry_precision: str) -> CostVisibility(invested_label, show_return, show_xirr, chip)` (spec section 5 table); `performance.family_performance(holdings, on) -> Performance` (only `purchase`/`estimated_from_rate`, with `excluded_count`, `excluded_value`); `benchmark.gold_returns(db, on) -> dict[str, Decimal]` (1Y, 3Y, 5Y, 10Y from `metal_rates`); `mf_gold.look_through(db, member_ids, on) -> Decimal`.

- [ ] **Step 1: Tests (12.A.1, 4.4, 5):** `GP-1 test_fine_grams_per_type` (SGB units = grams; ETF units × derived grams per unit `NAV ÷ price_per_g`; Gold Fund value ÷ 999 rate; physical gross × purity); `GP-2 test_visibility_table` all five rows of the spec table; `GP-3 test_xirr_hidden_under_one_year`; `GP-4 test_rough_175g_excluded_from_family_performance_and_total_value_includes_it`; `GP-5 test_gift_and_unknown_excluded_xirr_still_solves`; `GP-6 test_footnote_text_names_count_and_rupees` ("Returns exclude 2 holdings without a cost (₹26 L)" format); `GP-7 test_estimated_cost_is_a_purchase_flow_with_is_estimate_true`; `GP-8 test_gift_flow_is_one_purchase_at_market_value_on_date_received`; `GP-9 test_family_xirr_golden_20_72`; `GP-10 test_benchmark_card_cagr_matches_pdf_formula`; `GP-11 test_allocation_by_type_sums_to_total`; `GP-12 test_mf_look_through_reads_gold_silver_rows_once` (a CAS-held gold fund is not counted again).
- [ ] **Step 2: Implement** signatures. Stale price: quote's `stale_business_days > 3` marks the holding "stale" in the result.
- [ ] **Step 3:** green; report.

### Task H-G5: Gold API and golden payloads

**Files:** Fill `api/gold.py`; Create `tests/api/test_gold.py`, `tests/fixtures/gre/payloads/gold_*.json` (the golden payloads the front end consumes). **Needs** H-G4.

Routes (member route plus aggregate over one function): `GET /gold/dashboard`, `GET /gold/holdings/{id}`, `POST /gold/holdings` (SGB, ETF, physical), `PATCH /gold/holdings/{id}`, `GET /gold/estimate-cost?grams=&purity=&form=&date=&precision=`, `POST /gold/holdings/{id}/price-override`, `GET /gold/holdings/{id}/reminders`, `GET /gold/past`.

- [ ] **Step 1: Tests [Claude runs]:** `test_member_and_aggregate_share_one_function`; `test_other_users_member_id_returns_404`; `test_no_consent_returns_403`; `test_money_fields_are_strings`; `test_dashboard_payload_matches_golden_json` for the fixture family (empty, one member, family combined, partial/stale price, error); `test_payload_has_footnote_fields` (`excluded_count`, `excluded_value`).
- [ ] **Step 2: Implement** thin routes; write each golden payload the front-end fixtures copy (names `gold_dashboard_family.json`, `gold_dashboard_member.json`, `gold_empty.json`, `gold_stale.json`, `gold_holding_sgb.json`, `gold_holding_physical.json`, `gold_holding_fund_link.json`, `gold_past.json`, `gold_reminders.json`).
- [ ] **Step 3:** Claude runs the API tests; report.

### Task H-G6a: Depth part 1: redemption, sale, exchange, pledge, past

**Files:** Create `services/gold/{redemption,sale,exchange,pledge}.py`; Test `tests/services/gold/`. **Needs** H-G4.

- [ ] **Step 1: Tests (12.B.5, 12.B.6, 4.4):** `test_auto_redemption_asks_did_you_still_hold_it` (proposal state, default yes after 30 days, nothing closed before confirmation); `test_confirmed_redemption_writes_redemption_flow_source_rbi_notice_and_moves_to_past`; `test_denied_redemption_writes_nothing`; `test_sale_uses_fifo_lots`; `test_past_holdings_kept_even_if_sale_action_disabled`; `test_exchange_writes_one_credit_amount_both_sides_and_creates_new_piece`; `test_exchange_default_credit_is_fine_grams_times_rate`; `test_pledge_creates_gold_loan_liability_and_flags_holding`.
- [ ] **Step 2: Implement.**
- [ ] **Step 3:** green; report.

### Task H-G6b: Depth part 2: locker, quick capture, rough entry, estimates, splits

**Files:** Create `services/gold/{locker,quick_capture,rough_entry,estimate_cost,same_money,splits}.py`, `models/metals.py::SchemeCorporateAction`; Test `tests/services/gold/`. **Needs** H-G4.

- [ ] **Step 1: Tests:** `test_quick_capture_500g_plus_is_600g`; `test_rough_entry_refinement_yes_reduces_rough_by_fine_grams` (175 g rough, add 54.96 g fine → ≈120.04 g left; zero removes the entry); `test_refinement_no_leaves_rough_untouched`; `test_refinement_asked_on_every_add_while_rough_exists`; `test_locker_bulk_saves_many_pieces`; `test_estimated_cost_uses_monthly_average_for_month_precision_and_annual_for_year`; `test_pre_2007_uses_rbi_annual_table_label_annual_average`; `test_same_money_in_gold_excludes_estimated_gift_rough_unknown`; `test_this_month_line`; `test_split_proposed_at_3x_break_not_applied_until_confirmed`; `test_confirmed_split_rescales_only_manually_typed_units_and_adds_visible_row` ("Units adjusted for 10:1 split on 6 Feb"; invested amount unchanged); `test_statement_imported_units_untouched_by_split`.
- [ ] **Step 2: Implement.**
- [ ] **Step 3:** green; report.

### Task H-G7: Reminders through notifications

**Files:** Create `services/assets/reminders.py`, `scripts/jobs/asset_reminders_daily.py` (08:00 IST); Test `tests/services/assets/test_reminders.py`. **Needs** H-G6a, H-R5, H-F2. Pattern: `services/tax/reminders.py`.

- [ ] **Step 1: Tests (12.D, 12.E.3):** `test_calls_notify_never_sends_email_itself`; `test_family_budget_one_prompt_a_week_plus_monthly_digest`; `test_sgb_maturity_60_days_before`; `test_sgb_early_exit_is_opt_in_and_wording_neutral` ("Early redemption window opens 21 Feb"); `test_property_nudge_and_index_reminder_are_one_message_at_12_months_then_every_6`; `test_snooze_per_asset`; `test_locker_items_never_named_in_any_notification_or_digest`; `test_quiet_hours_respected`.
- [ ] **Step 2: Implement.** State lives in notifications, no new table.
- [ ] **Step 3:** green; report.

---

## Phase R1, R2 and R3-lite: Real Estate

### Task H-R1: PIN directory and stamp duty

**Files:** Create `models/real_estate_ref.py` (`PinDirectory, StampDutyRule`), migration `XXXX_gre_re_reference.py`, `scripts/jobs/refresh_pin_directory_monthly.py`, `services/places/pin.py`, `services/real_estate/stamp_duty.py` (the duplicate check moved to H-R3: it needs the spine models), seed file `backend/data/stamp_duty_rules.json`, admin reference tab; endpoints in `api/places.py` and `api/real_estate.py` (`GET /places/pin/{pin}`, `GET /real-estate/stamp-duty`); Test `tests/services/real_estate/`, `tests/scripts/`, **[Claude runs]** API.

**Produces:** `pin.lookup(db, pin: str) -> PinInfo(offices, district, state_code, index_geo_code) | None`; `stamp_duty.estimate(db, *, state_code, property_kind, area_kind, buyer_kind, price: Decimal, rr_value: Decimal | None, on: date) -> StampDutyEstimate | None` (None for unseeded states).

- [ ] **Step 1: Tests (12.C.7, 12.A.5):** `test_loader_about_160000_rows_idempotent` (fixture of 1,000 rows loads twice with no duplicates); `test_pin_lookup_returns_localities_district_state_index_city`; `test_unknown_pin_returns_none`; `test_stamp_duty_only_maharashtra_and_delhi_seeded` (other state → `None`); `test_mumbai_is_6_percent_no_local_body_tax`; `test_womens_concession_residential_only_and_lost_with_male_co_owner`; `test_duty_base_is_max_of_price_and_rr_value`; `test_registration_capped`; `test_fixture_override_beats_prefill`; `test_rules_keyed_by_kind_buyer_effective_from_and_have_source_url`; **[Claude runs]** `test_places_pin_route` and `test_stamp_duty_route` (strings, consent).
- [ ] **Step 2: Implement.** GODL-India attribution string stored in the sources payload (H-X2).
- [ ] **Step 3:** green; report.

### Task H-R2: Price index (NHB RESIDEX) and estimate engine

**Files:** Create `models/real_estate_ref.py::PriceIndexSeries`, `scripts/jobs/load_price_index.py`, `services/real_estate/index_estimate.py`; Test `tests/scripts/test_load_price_index.py`, `tests/services/real_estate/test_index_estimate.py`.

**Produces:** `index_estimate.estimate(db, *, geo_code: str, anchor_value: Decimal, anchor_date: date, on: date) -> IndexEstimate(value, quarter_label, lower_confidence, revised: bool) | None`.

- [ ] **Step 1: Tests (6.1, 12.C.3):** `test_loader_posts_form_with_chkbefore1718_1` (request body fields exactly as spec section 9); `test_raw_json_kept_for_audit`; `test_alert_on_failed_call_schema_change_or_missing_quarter`; `test_key_includes_vintage_so_revisions_coexist`; `test_assessment_series_only_market_ignored`; `test_by2024_from_jun_2018_by2018_before_linked_by_overlap_mean_ratio` (ratio stored in `app_settings`); `test_values_mapped_mid_quarter`; `test_held_flat_after_last_published_quarter`; `test_no_estimate_before_jun_2013`; `test_more_than_10_years_back_flags_lower_confidence`; `test_agricultural_land_gets_none_commercial_labelled_residential_index_guide`; `test_label_names_index_and_quarter` ("NHB RESIDEX Pune · Jun 2026"); `test_revision_sets_revised_flag`; `test_estimate_formula` (`anchor × I(t) ÷ I(anchor_date)`).
- [ ] **Step 2: Implement.** Browser-like user agent and home-page cookie sent anyway (spec section 9).
- [ ] **Step 3:** green; report. **NHB launch gate:** a setting `re.index_estimate_enabled` (default true in tests, flag-controlled at launch) lets staging ship without the estimate.

### Task H-R3: Property services

**Files:** Create `services/real_estate/{cost,ownership,value_feed,appreciation,units,duplicates}.py`; Test `tests/services/real_estate/`. **Needs** H-F3, H-R2.

**Produces:** `value_feed.current_value(db, asset, on) -> ValueView(value, source_label, as_of, mode)`; `ownership.family_share(asset) -> Decimal`; `ownership.loan_share(asset, liability) -> Decimal` (ownership share by default, borrower share when set); `duplicates.find(db, member_ids, pin, type_, price) -> list[UUID]` (same PIN, type and price within ±10% across two members, 12.A.5).

- [ ] **Step 1: Tests (6.3, 12.C.3 to 12.C.6):** `test_typed_value_used_when_newer_than_12_months`; `test_follow_index_applies_continuously_from_typed_date_not_a_12_month_jump`; `test_fixed_mode_keeps_user_value_however_old`; `test_default_mode_follow_index_for_residential_in_covered_city_else_fixed`; `test_rough_property_created_fixed`; `test_appreciation_and_cagr_match_pdf_section_04`; `test_appreciation_hidden_for_purchase_price_only_older_than_5_years`; `test_worth_about_today_field_overrides_when_no_index_covers_date`; `test_area_unit_conversions_roundtrip` (sq ft, sq m, sq yd, acre, guntha); `test_net_value_after_loan_by_share`; `test_borrower_share_sole_borrower_with_outside_sibling` (loan counted 100% to the borrower); `test_outside_co_owner_excluded_from_family_totals`; `test_duplicate_same_pin_type_price_within_10_percent_across_two_members`; `test_total_invested_cost_includes_stamp_duty_and_renovation`.
- [ ] **Step 2: Implement.**
- [ ] **Step 3:** green; report.

### Task H-R4: Property API and golden payloads

**Files:** Fill `api/real_estate.py`; Create `tests/api/test_real_estate.py`, payloads `tests/fixtures/gre/payloads/re_*.json`. **Needs** H-R3.

Routes: `GET /real-estate/dashboard`, `GET /real-estate/properties/{id}`, `POST /real-estate/properties`, `PATCH`, `POST /real-estate/properties/{id}/valuations`, `GET /real-estate/estimate?pin=&type=&anchor_value=&anchor_date=`, `GET /real-estate/properties/{id}/growth`.

- [ ] **Step 1: Tests [Claude runs]:** same set as H-G5 (404, 403, strings, golden match) plus `test_add_property_four_fields_creates_asset_with_estimate_preview`, `test_value_date_and_source_saved_atomically`, `test_duplicate_property_warning_in_response` (field `possible_duplicate_of`), `test_old_purchase_returns_worth_about_today_prompt_flag`.
- [ ] **Step 2: Implement; write payloads** `re_dashboard_family.json`, `re_empty.json`, `re_property_valuation.json`, `re_update_value_sheet.json`, `re_growth.json`, `re_card_variants.json` (under construction, vacant, plot), `re_index_check.json`, `re_index_revised.json`.
- [ ] **Step 3:** Claude runs; report.

### Task H-R5: Pure engines: loans, rent, yields

**Files:** Create `services/real_estate/{loans,rent,returns}.py`; Test `tests/services/real_estate/test_loans.py` etc. **Needs** base only.

**Produces:** `loans.solve(*, amount=None, emi=None, rate=None, months=None) -> LoanTerms` (exactly one None); `loans.balance_after(terms, first_emi_date, today) -> Decimal`; `rent.expected_monthly(items, month) -> Decimal`; `returns.total_return_with_rent(flows, today_value, today) -> Decimal | None`.

- [ ] **Step 1: Tests (6.4 to 6.6, 12.C.1):** `test_balance_golden_4500648_with_unrounded_emi`; `test_rounded_emi_gives_4500640_04_and_is_recorded`; `test_emi_shown_rounded_half_up_to_rupee`; `test_tenure_from_rounded_emi_is_ceiling_with_smaller_last_emi`; `test_rate_zero_emi_is_amount_over_months`; `test_emi_at_or_below_interest_is_rejected_with_message`; `test_solved_rate_outside_0_to_30_percent_rejected`; `test_rate_solved_by_newton_with_bisection_fallback`; `test_k_counts_emi_dates_up_to_and_including_today`; `test_ltv`; `test_rent_escalation_and_renewal_months_default_11`; `test_vacancy_months_reduce_yield`; `test_rented_yield_table`; `test_total_return_with_rent_uses_xirr_over_capital_net_rent_and_value`.
- [ ] **Step 2: Implement.** Pure functions, no database access.
- [ ] **Step 3:** green; report.

### Task H-R6: Ready Reckoner card, Delhi table, growth, one-tap check

**Files:** Create `models/real_estate_ref.py::RrRate`, `scripts/jobs/load_rr_delhi.py`, `services/real_estate/{rr_card,growth,one_tap}.py`; Test `tests/services/real_estate/`. **Needs** H-R2, H-R3, Claude's Task M-2 file.

- [ ] **Step 1: Tests (6.2, 12.C.2, 12.C.4, 12.E.4):** `test_rr_example_is_10702341_and_26_14_percent`; `test_card_text_is_reference_rate_not_market_value`; `test_delhi_loader_idempotent_and_has_8_categories_residential_and_commercial`; `test_zone_picker_narrowed_by_pin`; `test_typed_rate_flow_saves_property_reference_value`; `test_use_rr_as_current_value_writes_valuation_source_ready_reckoner`; `test_other_states_return_deep_link_and_no_rate`; `test_one_tap_compares_with_last_typed_value_not_estimate`; `test_keep_resets_staleness_and_use_estimate_writes_index_estimate_accepted`; `test_growth_series_includes_net_value_over_time_from_balances`.
- [ ] **Step 2: Implement.** The loader refuses a file lacking the owner's sign-off marker.
- [ ] **Step 3:** green; report.

### Task H-R7: Income and debt API

**Files:** Fill remaining routes in `api/real_estate.py`; Test `tests/api/test_real_estate_debt.py`, payloads `re_loan.json`, `re_rent.json`, `re_rent_check.json`, `re_past.json`. **Needs** H-R3, H-R5.

Routes: `POST /loans/solve`, `POST /real-estate/properties/{id}/loan`, `POST /real-estate/properties/{id}/rent`, `POST /real-estate/properties/{id}/rent-check` (same, changed, vacant), `GET /real-estate/past`, `POST /assets/quick-capture`.

- [ ] **Step 1: Tests [Claude runs]:** `test_solve_returns_fourth_value_as_strings`; `test_solve_rejects_with_message_on_edge_cases` (three cases of Task H-R5); `test_rent_check_changed_closes_and_opens_rows_keeps_history`; `test_quick_capture_creates_rough_property_fixed_mode`; `test_borrower_share_saved_and_used`; plus 404, 403 and golden payload tests as in H-G5.
- [ ] **Step 2: Implement.**
- [ ] **Step 3:** Claude runs; report.

---

## Phase X: Cross-cutting

### Task H-X2: Consent and sources support

**Files:** Create `services/assets/consent.py`, `services/assets/sources.py`, endpoints `GET /assets/consent`, `POST /assets/consent`, `DELETE /assets/consent`, `GET /assets/data-sources`; Test `tests/services/assets/test_consent.py`, **[Claude runs]** API. **Needs** H-F2.

- [ ] **Step 1: Tests (12.E.1, 12.E.2, 10):** `test_consent_required_before_first_add`; `test_withdrawal_erases_gold_and_property_data` (calls `privacy.delete_for_user` for asset tables only, keeps account); `test_consent_text_comes_from_admin_published_version`; `test_data_sources_payload_lists_amfi_rbi_nhb_india_post_godl_india_and_states_with_update_cadence`; `test_godl_india_attribution_string_present`; `test_gold_for_minor_member_blocked_until_counsel_flag` (flag `assets.minors_enabled` default false).
- [ ] **Step 2: Implement.** Front-end `DataDateKind`s (`goldRate`, `propertyValue`, `priceIndex`) belong to H-FE1a, not here.
- [ ] **Step 3:** green; report.

### Task H-X1: Full net-worth aggregator and Home merge (Opus gate 3)

**Files:** Modify `services/networth/aggregator.py`, `services/home/allocation.py`, `services/dashboard/instrument_allocation.py`; Test `tests/services/networth/test_aggregator.py`, `tests/services/home/test_allocation_gre.py`, MF regression files already on the base. **Needs** H-G4, H-R3, H-F5.

- [ ] **Step 1: Tests (12.A.3, 12.A.4, 7):** `test_home_gold_equals_mf_look_through_plus_module_assets_not_mf_link`; `test_by_source_reconciles_to_gold_page_with_gold_inside_other_funds_line`; `test_cas_held_gold_fund_appears_once`; `test_instrument_view_moves_gold_funds_out_of_mutual_funds_only` (the folio view is unchanged); `test_real_estate_label_no_longer_counts_invits` (label "Real Estate (REITs and InvITs)" relabelled; test reads the label from the payload); `test_sum_of_classes_equals_tracked_wealth`; `test_rough_entry_in_total_not_in_returns`; `test_share_tiles_read_of_tracked_wealth`; `test_rough_footnote_includes_n_rough_entries`; `test_existing_mf_goldens_unchanged` (reviewed MF regression files, unmodified).
- [ ] **Step 2: Implement.** Merge module values at read time and add `by_source`; do not rename stored keys.
- [ ] **Step 3:** green; report; Claude then runs the Opus gate 3.
