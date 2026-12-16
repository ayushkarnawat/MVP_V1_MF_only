# Handoff c3-run1: Overlap clamp, returns base, contact suggestions, debt tiles, Explore fit and ELSS, admin fixes

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c3`. **Branch:** `batch/q-c3-mf-explore-be`. **Base:** `gold-dispersion-rc7 (1680b5cf, plus the contracts commit)`. Alembic head on the base is `0097`.
**Rules:** `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ), then `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`.
**Contracts (frozen, do not rename a field):** `backend/app/schemas/qa_fixes.py`; fixtures in `Docs/orchestration/qa-fixes-fixtures/`.
**Spec:** the planning artifact `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (item ids in each task header; it wins over the task text). Never touch `frontend/**`.
**Task queue (in this order, one commit-sized step at a time; Claude commits):** C3-1, C3-2, C3-3, C3-4, C3-6, C3-7, C3-9.
Line numbers below come from tag `gre-rc5`; the base is newer. `git grep -n` the symbol first and report if the code already changed.

---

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

### Task C3-6: Explore fit and consent strip (EX-1, TX-1)
**Files:** Modify `api/explore_fit_consent.py` (line 39) and the fit service. Test: `test_explore_fit_states.py` (convert `explore-frontend/test_qa_e1_fit_states.py`).
- [ ] Tests: `test_consent_text_strips_double_asterisks`, `test_fit_reads_latest_non_null_expense_ratio`, `test_draft_consent_returns_consent_required`, `test_published_not_accepted_returns_consent_card`, `test_accepted_returns_fit`. Implement, commit. Publishing the consent text is the owner's action, not code.

### Task C3-7: Percentile gating and ELSS and counts (EX-2, EX-3, EX-6)
**Files:** `services/explore/overview.py` (line 71), `services/analytics/scheme_universe.py` (line 150), `services/explore/lists.py` (line 234), stock-count payload. Test: `test_explore_overview_percentile.py`, `test_explore_elss_group.py`, `test_stock_counts.py`.
- [ ] Tests: `test_percentile_hidden_when_rank_switch_off`, `test_template_has_no_doubled_word` ("small cap fund" not "small cap fund funds"), `test_bare_elss_series_not_in_elss_top5` (the 5 closed-ended series stay a separate unranked group), `test_stock_counts_current_and_exited` (258 and 5). Implement, commit.

### Task C3-9: Admin small fixes (TX-3)
- [ ] Tests: `test_reference_data_to_verify_lists_rows`, `test_email_sent_count_matches_rows`. Implement, commit.

---
**Report:** the CODEX REPORT block from the rules file: per task DONE, PARTIAL or BLOCKED; tests that were RED first; exact commands and counts; anything the code showed that disagrees with the task; a "For Claude to run" list (every API/TestClient or Postgres test, every migration upgrade and downgrade).
