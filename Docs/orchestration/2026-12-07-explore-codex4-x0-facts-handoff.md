# Handoff: explore-codex4-x0-facts (Codex-4: scheme_facts table and the extraction runner)
**Status:** OPEN (7 Dec 2026, wave 1 round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x0-data-fixes-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x0-facts` (worktree, branch `batch/x0-facts`, cut from `batch/explore-candidate`, which is the tag `debt-rc` plus the Explore docs). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/superpowers/plans/2026-12-07-explore-master-plan.md` (Global Constraints and "Names verified in `debt-rc`"), then your plan, then the spec page `Docs/orchestration/2026-12-07-explore-feature-decisions-v4.html` only where the plan points.

## Your task queue (Claude says which one to start)
Task X0-7 (bundle H0-4).

## What the plan leaves to you (decisions made here)
- `extract_facts` is a pure function over text; the three fixture documents are committed text excerpts you write from the **format** of real SID, KIM and factsheet wording (invented fund names and numbers, no real document copied).
- Storage contract (decided 7 Dec after your report): the job reads documents through a `DocumentSource` interface; the real one lists and reads `scheme-docs/<amc_key>/<kind>/<yyyy-mm>/<filename>` in the bucket named by `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` using `build_s3_client` from `app/services/import_/file_storage.py` (as `portfolio_disclosure_retention.py` does); tests use a fake source. Do not touch the fund-manager job or `amfi_factsheet_client`: keeping its PDFs is Task X0-7b, later. A fund with no document gets `extraction_status = 'no_source'`; an empty or missing bucket setting makes the whole run a quiet no-op that logs once.
- Do not touch the by-hand exit-load setting; X4 switches its readers.
- Job `scheme-facts-extract`, Sunday 03:00 (`0 3 * * 0`), registered with one `_job(...)` line and one crontab line.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), Postgres-only tests to add to the ledger list, open questions, drift found.
