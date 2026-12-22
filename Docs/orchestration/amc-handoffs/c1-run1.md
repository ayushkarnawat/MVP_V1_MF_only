# Handoff c1-run1: SBI's date, LIC's second file, holdings job to day 25

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c1`. **Branch:** `batch/amc-r1-c1` (new). **Base:** `leapswitch-redesign` at `fef5e1d7` plus this handoff. Alembic head `0100`.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only the section(s) named below. Do not read the rest of the plan or the artifact.

**Do, in this order:** `### Task R1-1`, then `### Task R1-4`. Skip the commit steps.

**Checked by Claude, so you need not look it up**
- Each date pattern ends in `(\d{4}|\d{2})(?!\d)` (lines 66 to 71). That is why SBI's `…november-2026178a56e5-….xlsx` has no date.
- While discovering, `_fetch_dated_records` returns references without downloading, so its own `if not keep_all: break` does not hide LIC's second file. The three `if single: break` lines in `_iter_located_files` do.
- `_newest_group_first` keeps the listing order inside one month; "first listed" in the task means first in that order.
- "Live fund without a WRITTEN batch" is worked out in the caller, `refresh_portfolio_disclosures`, which already has the house's families and the target month. Use the same live-fund helper it uses today.
- `prior_hits` and `yielded_month` keep their meaning: an older month is still never tried once the newest month was found, written or not.
- `date_not_readable` applies to houses found through `_fetch_dated_records` and to the link-pattern houses. It is a cause in `failure_causes`, like `unreadable_file`; it is not reported before the publication deadline (`_publication_due`), where "waiting" stays.

**Neighbouring tests to run:** `tests/services/analytics/test_portfolio_disclosure_client.py`, `test_portfolio_disclosure_first_run_fixes.py`, `test_portfolio_disclosure_resolvers.py`, `test_portfolio_disclosure_backfill.py`, `tests/services/admin/test_job_catalog.py`, `tests/test_deployment_config.py`.
**Most important to get right:** no recorded file name may change its date, and an older version of a file may never replace a newer one.
