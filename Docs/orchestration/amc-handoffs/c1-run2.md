# Handoff c1-run2: Any house by hand, Bandhan's page, keep the files

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c1`. **Branch:** `batch/amc-r1-c1` (reused). **Base:** c1-run1, merged and committed by Claude.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R1-2`. Do not read the rest of the plan or the artifact. Skip the commit step.

**Checked by Claude, so you need not look it up**
- `save_raw_disclosure(amc_key, month, filename, content)` in `portfolio_disclosure_client.py` is what the automatic job uses; call it, do not write a second one. `_RAW_ARCHIVE_DISABLED` is switched on for the whole process after one failure: reset it at the start of an import, as `refresh_fund_managers` does.
- It returns False both when no bucket is set and when storing fails. Only the second is a failure: raise the alert only if `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` is set.
- Store the files as given, a ZIP as a ZIP, once each, under the month they are for. Store after the holdings are written, outside `db.begin_nested()`.
- Other code asks for `kind is MANUAL`: `lookthrough.py:166`, `fund_xray.py:162`, `portfolio_disclosure_backfill.py:190` and `scripts/audit_pipelines/status.py:268`. For the four houses this gives the by-hand message only until a month is published. That is wanted; do not change those files.
- Existing tests that say Angel One, Bajaj, Trust or WhiteOak are automatic (`test_portfolio_disclosure_resolvers.py` near 26, 54 to 136, and locator tests in `test_portfolio_disclosure_client.py`): **you may change only their `kind` expectation.** Locator tests build their own entry with `dataclasses.replace(entry, kind=...)`, so the locators stay covered.
- `ensure_manual_queue_rows` makes the four houses "awaiting upload" by itself once their kind is MANUAL.

**Step 3 of the task (real files) is Claude's.** Do not look for real files.
**Neighbouring tests to run:** `tests/services/analytics/test_portfolio_disclosure_manual.py`, `test_portfolio_disclosure_resolvers.py`, `test_lookthrough.py`, `test_portfolio_disclosure_backfill.py`, `test_raw_disclosure.py`, `tests/scripts/test_audit_pipelines_status.py`.
**Most important to get right:** a house loaded by hand once stays automatic, and a storage problem never loses the load.
