# Handoff: explore-h0-7-factsheet-files (H0-7: keep the factsheet PDFs (Task X0-7b))
**Status:** OPEN (7 Dec 2026, round 4). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md` (Task X0-7b); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x0-docs` (new worktree, branch `batch/x0-docs`, cut from `batch/x0`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X0-7b and the master plan's "Names verified in `debt-rc`". The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X0-7b only.

## Decisions already made (so you do not stop to ask)
- The storage helper is the one X0-4 added next to `save_raw_disclosure` (in `app/services/analytics/portfolio_disclosure_client.py` or the module it uses; find it). Add `save_scheme_document(amc_key, kind, month, filename, content) -> bool` beside it with the same rules: off the event loop, never raises, skips quietly when no bucket is configured, run-level disable after a failure, filename sanitised; key `scheme-docs/<amc>/factsheet/<yyyy-mm>/<filename>`. `kind` is `Literal["factsheet"]` for now.
- The call site is `_download_pdf` (or the function right after it that has the validated bytes) in `app/services/analytics/amfi_factsheet_client.py`; one best-effort call, wrapped so an exception never changes the parse result. If that file is not the one that downloads the PDFs, grep for `%PDF` under `app/services/analytics/` and use the real place; say so.
- The extractor (`app/services/explore/scheme_facts_extract.py`, X0-7) reads documents through a `DocumentSource`: confirm the key shape you write is the one its S3/bucket source lists, and add one test that proves a file written by `save_scheme_document` is found by that source (use the fake bucket the X0-4 tests use).

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.
