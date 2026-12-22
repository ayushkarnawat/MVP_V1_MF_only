# Handoff c1-run3: A bad file never wipes good holdings

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c1`. **Branch:** `batch/amc-r1-c1` (reused). **Base:** c1-run2, checked and committed by Claude.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R1-3`. Do not read the rest of the plan or the artifact. Skip the commit steps and Step 5.

**Decided by Claude, so you need not ask**
- **What "keep" means:** when the new read fails and the saved batch is WRITTEN, only two fields of that batch change: `parse_errors` (in the writer) and `raw_file_reference` (in the caller, as today for a failed file). `amc_name`, `written_at`, `source_url`, `match_*`, the holdings and the valuations stay. `written_at` matters: `debt_house_alerts` and `fund_xray.published_on` read it.
- **When it applies:** every kind of failure: weights, a sheet error passed in `parse_errors`, or no holdings. A saved batch that is itself FAILED is replaced as today.
- **Return value:** a kept batch is not counted in the number returned. A new FAILED batch is counted as today; `test_portfolio_disclosure_client.py` line 226 expects that and stays.
- **`parse_errors`:** build a new list, never change the stored one in place. Order: the errors passed in, then the weights entry if the total failed, then on the keep path `{"kept_previous": True, "failed_source_url": <url>}` last. The weights entry is added only when the total check failed.
- **`rule`:** `declared±1.5` when the sheet has a declared total, otherwise `90-101`. `our_total` and `file_total` are plain strings of the decimals.
- **The caller** (`refresh_portfolio_disclosures`, near line 1610): both status checks become `batch_failed(batch)`. The alert, `file_failed` and the archive step then work as they are.
- `import_manual_files` does not change in this task.
- **New since this handoff was first written:** the daily job already leaves every month a person loaded alone (`_by_hand_scheme_ids`, added by Claude in c1-run2). Keep it; your change is for the months the job itself saved, and for a second by-hand load that is worse than the first.

**Existing test that states the old rule, and its new values**
- `test_fix_l3_failed_reparse_replaces_written_rows_and_updates_amc`: rename to `test_f5_failed_reparse_keeps_written_rows`. Same batch id; `amc_name == "Old AMC"`; status WRITTEN; `source_url` is the old one; the number of holdings equals `len(_HOLDINGS)`; `batch_failed(batch)` is true.
- Any other test that breaks: change it only if it states "a failed re-read replaces good rows", and list it.

**Neighbouring tests to run:** `tests/services/analytics/test_portfolio_disclosure_writer.py`, `test_portfolio_disclosure_client.py`, `test_portfolio_disclosure_first_run_fixes.py`, `test_portfolio_disclosure_manual.py`, `test_portfolio_disclosure_retention.py`, `test_debt_file_alerts.py`, `test_lookthrough.py`, `tests/scripts/test_audit_disclosures.py`.
**Most important to get right:** after a bad file, members see exactly the holdings they saw before, and the team still gets the alert.
