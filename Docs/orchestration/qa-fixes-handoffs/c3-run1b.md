# Handoff c3-run1b: widen the scope, update superseded tests, finish run 1

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c3`. **Branch:** `batch/q-c3-mf-explore-be` (reuse; run 1 is committed). Rules as in `c3-run1.md`. Claude ran your tests: 5 existing tests fail; decisions below are final.

**Superseded tests, you may update:** `tests/services/fund_page/test_fund_page_overlap.py` (three tests: four-decimal strings become two-decimal, e.g. `'60.00'`, `'25.00'`); `tests/services/explore/test_fit_consent.py::test_give_then_withdraw_appends_and_locks_fit` (expected `content` becomes `APPROVED_TEXT` with the `**` marks stripped; keep the stored hash rule).

**C3-9 (redo):** your change makes the admin email log show only sent rows, which hides failures. Revert the log's default population. Instead add an optional query parameter `status=sent` to the log endpoint that applies the Sent tile's 30-day window, so the tile count equals the filtered rows. Default behaviour unchanged; `test_email_log_masks_recipient` must pass unchanged. Test: `test_email_sent_count_matches_filtered_rows`.

**C3-2 (unblocked):** the Returns column is not in `analytics/xirr.py`. Find where the holdings Returns percentage is computed (unrealised gain divided by invested; search `app/services/dashboard` and `app/api` for the Returns field of the holdings or overview payload) and fix it there, naming the file in your report. Read the QA probe `Docs/orchestration/qa-synthetic-2026-12-15/mf-debt-tax/q1_returns_base.py` for the data. Tests as in the task (`test_uti_returns_nets_reversal`: about 51.2% not 50.7%; `test_sbi_liquid_unchanged`: 13.3%).

**C3-3 (changed scope):** do not reshape `suggestions.py`. Keep its async function and UUID ownership. Read the existing contacts-suggestions endpoint and its response shape, then add an additive `groups` field to that response in the Contract C shape (`backend/app/schemas/qa_fixes.py::ContractCContacts`), built from the same resolution plus: distributor name from the ARN directory (`app/services/dashboard/arn_lookup.py`), `name: null, name_source: null` when unresolved, a 3-second timeout that returns null names (never an error), a 24-hour cache, fund houses and registrars from the user's holdings, and the static regulators list from a new `backend/app/data/contact_regulators.json` (SEBI SCORES, AMFI investor help, KFintech and CAMS investor help; URLs and names only). Existing contacts are excluded. Tests as in task C3-3, adapted to the async function and UUID.

**C3-6 (reduced):** drop the expense-ratio part (the fit service has none; the front end owns that). The `**` stripping is done; keep it.

**C3-7 (clarified):** you may edit `backend/app/services/explore/report_card.py` and the template that produces "small cap fund funds". Fix the doubled word and hide the percentile line when the rank switch is off (read the setting the way the rank list does). The stock-count item has no back end part (EX-6 is front end only): drop it. The ELSS part is done.

**Report:** CODEX REPORT block. "For Claude to run": every API test you touched.
