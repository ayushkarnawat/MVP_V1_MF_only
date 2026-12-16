# Handoff c2-run1: One wealth function, real estate fields, gold estimate, XIRR hint, duplicate flag, small fixes

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c2`. **Branch:** `batch/q-c2-money-be`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`. Alembic head on the base is `0097`.
**Rules:** `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ), then `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`.
**Contracts (frozen, do not rename a field):** `backend/app/schemas/qa_fixes.py`; fixtures in `Docs/orchestration/qa-fixes-fixtures/`.
**Spec:** the planning artifact `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (item ids in each task header; it wins over the task text). Never touch `frontend/**`.
**Task queue (in this order, one commit-sized step at a time; Claude commits):** C2-1, C2-2, C2-4, C2-5, C2-6, C2-8.
Line numbers below come from tag `gre-rc5`; the base is newer. `git grep -n` the symbol first and report if the code already changed.

---

### Task C2-1: One wealth function (HM-1, HM-2, HM-3, HM-6)
**Files:** Modify `home.py` (near line 113), `instrument_allocation.py` (lines 14 to 44); create `backend/app/services/dashboard/household_wealth.py`. Test: `test_household_wealth.py`.
**Interfaces:** Produces `household_wealth(db: Session, family_id: int) -> ContractBWealth`; Home headline, class bar and the Investments donut all call it.
- [ ] Tests: `test_total_is_sum_of_classes` (fixture: 10,480,872 + 478,400 + 18,000,000 = 28,959,272), `test_shares_one_decimal_and_match_donut`, `test_zero_value_duplicate_member_excluded`, `test_untracked_lists_only_missing_classes` (equity is not "untracked"), `test_market_change_basis_is_market_priced_assets`. Expect FAIL.
- [ ] Implement; remove the hard-coded "Coming soon" classes for Debt, Others, Gold, Real Estate. Run, PASS, commit. Investigate the zero member first: if it shares a PAN with another member, merge at read time (no data change).

### Task C2-2: Real estate dashboard fields (HM-5) and GN7 equality (HM-4)
**Files:** Modify the real-estate dashboard service. Test: `test_re_dashboard_fields.py`.
- [ ] Tests: `test_share_of_tracked_wealth_pct_uses_net`, `test_oldest_valuation_date`, `test_dashboard_net_equals_household_class` (equality with C2-1). Implement, commit. If GN7 still differs on staging data (manager check 7), add the failing fixture then fix.

### Task C2-4: Estimated cost on the purchase date (GD-2)
**Files:** Modify `services/gold/estimate_cost.py` (lines 26 to 52). Test: `test_estimate_cost_purchase_date.py`.
- [ ] Tests: `test_uses_rate_on_purchase_date`, `test_year_only_uses_1_july`, `test_payload_has_making_charge_pct`. Implement, commit.

### Task C2-5: XIRR hint and stale days (GD-3, GD-4)
**Files:** Modify `services/gold/performance.py` (lines 71 to 73), `services/gold/valuation.py` (line 41). Tests: `test_gold_xirr_hint.py`, `test_gold_stale_days_setting.py`.
- [ ] Tests: `test_xirr_hint_needs_year_under_365_days_for_estimated` (347 days), `test_stale_uses_configured_days` (setting 10, rate six business days old is not stale). Implement, commit.

### Task C2-6: Gold fund first, folio imported later (GD-5)
**Files:** Create migration `0100_gold_duplicate_flag.py`; modify the CAS import hook and gold totals. Test: `test_gold_duplicate_after_import.py`.
- [ ] Tests: `test_gold_fund_then_import_marks_duplicate`, `test_duplicate_excluded_from_gold_totals`, `test_user_notice_code_returned`. Implement, Claude runs the migration, commit.

### Task C2-8: Small gold and property items (GD-8) and data-sources status (TX-2)
**Files:** the consent routes, withdrawal service, property share, CSV export, data-sources service. Test: `test_gre_small_fixes.py`.
- [ ] Tests: `test_consent_routes_404_when_flag_off`, `test_withdrawal_clears_notifications`, `test_share_of_tracked_wealth_uses_net`, `test_csv_header_matches_fields`, `test_data_source_status_not_loaded_for_empty_pin_directory`. Implement, commit.

---

---
**Report:** the CODEX REPORT block from the rules file: per task DONE, PARTIAL or BLOCKED; tests that were RED first; exact commands and counts; anything the code showed that disagrees with the task; a "For Claude to run" list (every API/TestClient or Postgres test, every migration upgrade and downgrade).
