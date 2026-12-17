# Handoff c2-run1b: finish C2-1 and C2-3 (decisions made)

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q2-c2`. **Branch:** `batch/q2-c2-be` (reuse). Same rules as `c2-run1.md` (read its header rules again; test command `python -m pytest <file> -q -p no:cacheprovider --basetemp=.pytest-tmp` from `backend/`). Small drift is not a blocker: follow the code, note it under decisions.

## C2-1 (R2-6): the daily expense-ratio job exits non-zero when AMFI pages fail
Owner decision: your file allowlist is extended to **`backend/app/services/analytics/amfi_ter_client.py`** (add counts) in addition to `backend/scripts/jobs/refresh_ter_daily.py` and the test file `backend/tests/scripts/test_refresh_ter_daily_exit.py` (create).
- Add `pages_total: int = 0` and `pages_failed: int = 0` to `TerRefreshResult` (defaults keep every caller working); the fetch loop counts pages it tried and pages that still failed after the existing retries (a 429 that never recovered counts as failed). Never fabricate a count.
- `refresh_ter_daily.py` `main()`: if `pages_failed > 0` print one line to stderr `ALERT ter-daily: <failed> of <total> pages failed` (counts only, no URL) and return 1; otherwise return 0. Rows already stored stay.
- Tests (exact names): `test_failed_page_exits_nonzero` (fake fetcher raising 429 on page 5), `test_all_pages_ok_exits_zero`, `test_alert_line_has_counts_and_no_url`, `test_result_counts_pages_total_and_failed`.

## C2-3 (R2-17): `link_kind` on every news item
Owner decision: `source` means `url` is an absolute **http or https** link (the ingest accepts both; do not rewrite or drop http). `fund_page` = `url` starts with `/`. `none` = `url` is null or empty. `url` itself is never changed. Re-add the provisional implementation you removed (compute `link_kind` from `url` in one place in `fund_fund_updates` code; field on the item model with a derived value) and make your four retained red tests green; add `test_http_article_url_is_source`.
Files: `backend/app/services/explore/fund_updates.py`, `backend/tests/services/explore/test_fund_updates_url.py`.

## Also
Your C2-5 finding (rank withheld when a fund's live NAV date trails the pool's latest date) is the likely staging cause. Do not change the pipeline; the manager checks it on staging. If you see an existing test that pins `rank`/`not_ranked_reason` strictly, update only its expected keys and list it.

**Report:** `CODEX REPORT: c2-run1b` with the usual blocks; API tests under "For Claude to run".
