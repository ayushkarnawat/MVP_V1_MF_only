# AMC Pipelines: Back-End Implementation Plan (Codex)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. Read `2026-12-22-amc-pipelines-master-plan.md` first: its Global Constraints, Contracts and Token budget rules apply to every task here. Codex receives one handoff per task. Steps use `- [ ]` checkboxes.

**Goal:** Correct imports for November and December, one named alert per house and reason, a server browser for pages that need one, and one intake service behind the Collector and the Admin page.

**Architecture:** Existing importers stay the only code that writes holdings and managers. The intake service stores files, then runs those same importers on the worker: a check is the importer inside a transaction that is rolled back, a save is the same call committed.

**Tech Stack:** Python, FastAPI, SQLAlchemy, Alembic (head 0100), pytest, Playwright Chromium, Postgres advisory locks.

**Spec:** `Docs/orchestration/2026-11-27-amc-data-pipelines-plan.html` (v15): section 4 (F1 to F11), 5, 7, 8A, 10, 11, 13, 14, 15.

## Global Constraints

As in the master plan. Paths below are under `backend/` unless they start with `deploy/` or `frontend/`. `A/` means `app/services/analytics/`, `TA/` means `tests/services/analytics/`. Line numbers are at commit `ee8f9ebd`.

- Run tests from `backend/`: `python -m pytest <file> -q | tail -n 15`. Every task: write tests, see them fail, implement, see them pass, run the neighbouring file, commit with the message given.
- No live web request in any test. Pages and files are saved fixtures.
- Alerts keep today's log lines (`PORTFOLIO_DISCLOSURE_ALERT`, `FUND_MANAGER_ALERT` style); new alerts are added next to them, so old log searches still work.

## Review Focus

The five in the master plan. Each is pinned by a test marked **[RF n]** below.

---

# Release 1 (staging by 29 December)

### Task R1-1: SBI's date and LIC's second file (F1, F2)

**Files:** Modify `A/portfolio_disclosure_client.py` (`_MONTH_PATTERN` to `_MONTH_YEAR_RE` 66–71, `_filename_as_of_date` 135, `_fetch_dated_records` 570, `_iter_located_files` 1382 with `single` breaks at 1423, 1428, 1471, `refresh_portfolio_disclosures` 1520). Test `TA/test_portfolio_disclosure_first_run_fixes.py`.

**Produces:** `_filename_as_of_date(url: str) -> date | None` (same signature); new failure cause string `"date_not_readable"`, used by R2-3.

- [ ] **Step 1: Failing tests, F1**

```python
def test_f1_year_followed_by_random_code():
    assert _filename_as_of_date("https://x/all-schemes-monthly-portfolio---as-on-30th-november-2026178a56e5-1b2c.xlsx") == date(2026, 11, 30)

def test_f1_every_recorded_name_keeps_its_date():      # parametrized: names of tests/fixtures/portfolio_disclosures/* and every URL already in TA/*.py
    assert _filename_as_of_date(name) == expected

@pytest.mark.parametrize("name", ["file-20261130178.xlsx", "report-1786543210.xlsx", "nov-5512.xlsx"])
def test_f1_long_numbers_are_not_dates(name):
    assert _filename_as_of_date("https://x/" + name) is None

def test_f1_listed_but_no_readable_date_is_reported(...):   # a house whose list has files and none dated
    assert "cause=date_not_readable" in alert_lines
```
Build the expected values of the second test by running today's function **before** changing it, and store them as a table in the test.

- [ ] **Step 2: Failing tests, F2**

```python
def test_f2_two_files_same_month_both_opened(...):        # LIC-shaped entry, debt + equity
    assert opened == [DEBT_URL, EQUITY_URL]
def test_f2_second_day_opens_only_the_missing_one(...):   # DEBT_URL already WRITTEN
    assert opened == [EQUITY_URL]
def test_f2_house_with_one_file_opens_one(...):
    assert opened == [ONLY_URL]
def test_f2_stops_after_the_first_file_when_no_live_fund_is_missing(...):   # corrected file listed above the older one
    assert opened == [CORRECTED_URL]
def test_f2_later_file_only_fills_gaps(...):              # fund A in both files, fund B only in the second
    assert source_of("A") == FIRST_URL and source_of("B") == SECOND_URL
```
- [ ] **Step 3:** Run, expect FAIL. Then implement:
  - F1: only when day, month and a `20\d{2}` year are all present, accept any characters after the year. The two-digit-year branch keeps today's `(?!\d)`.
  - F1 report: `_fetch_dated_records` counts records it drops for having no date. If a house listed files and every one was dropped, the cause is `date_not_readable`, not `no_file_found_after_deadline`.
  - F2: `SINGLE_WORKBOOK_MULTI_SHEET` means "one file holds many schemes". The first listed file of the month behaves as today. A later one is opened only while the house still has a live fund without a WRITTEN batch for that month, and it writes only such funds, only for the exact month-end being collected, and never a fund whose first file failed its check: 19 houses have this shape, and a page may list a corrected file above the older version, which must never win. Do it with an optional `needs_more: Callable[[], bool] | None = None` argument on `_iter_located_files` (None keeps today's break) and `LocatedFile.fill_gaps_only: bool = False`, set on every file after the first listed, also when the first was skipped as already written. `_locate_axis` passes `keep_all=False` on purpose: keep that.
- [ ] **Step 4:** Run both new groups and `TA/test_portfolio_disclosure_client.py`, expect PASS. Commit `disclosures: read SBI's date, open every file of the month (F1, F2)`.

### Task R1-2: Any house can be loaded by hand; Bandhan's page; keep the files (F3, F10, F11)

**Files:** Modify `A/portfolio_disclosure_manual.py` (`import_manual_files` 50), `A/portfolio_disclosure_resolvers.py` (Angel One 105, Bandhan 210, Bajaj 268, Trust 403, WhiteOak 467), `A/portfolio_disclosure_client.py` (`_save_archive` 106: make it callable from the importer). Test `TA/test_portfolio_disclosure_manual.py` (create if absent), `TA/test_portfolio_disclosure_resolvers.py`.

**Produces:** `import_manual_files(...)` accepts every key of `AMC_DISCLOSURE_RESOLVERS`; error for others stays `ValueError("… is not a known fund house")`.

- [ ] **Step 1: Failing tests**

```python
def test_f3_automatic_house_loads_by_hand_and_stays_automatic(db_session): 
    import_manual_files(db_session, "SBI Mutual Fund", [SBI_FILE], None, date(2026, 12, 29))
    assert AMC_DISCLOSURE_RESOLVERS["SBI Mutual Fund"].kind is DisclosureResolverKind.JSON_API
def test_f3_daily_job_keeps_the_by_hand_month(...):            # job finds nothing for the month
    assert written_batches_before == written_batches_after
def test_f3_unknown_house_refused(...): 
    with pytest.raises(ValueError, match="known fund house"): ...
def test_f3_four_houses_are_by_hand():
    assert all(AMC_DISCLOSURE_RESOLVERS[n].kind is DisclosureResolverKind.MANUAL for n in
        ("Bajaj Finserv Mutual Fund", "WhiteOak Capital Mutual Fund", "Trust Mutual Fund", "Angel One Mutual Fund"))
def test_f10_bandhan_page():
    assert AMC_DISCLOSURE_RESOLVERS["Bandhan Mutual Fund"].landing_url == "https://bandhanmutual.com/statutory-disclosures/scheme-portfolios"
def test_f11_by_hand_file_is_stored(fake_s3): 
    assert fake_s3.keys == ["<prefix>/iti-mutual-fund/2026-11/<file name>"]     # same key shape as the automatic job
def test_f11_storage_failure_alerts_and_still_loads(failing_s3): 
    assert result["schemes_written"] > 0 and degraded_calls == [("AMC holdings", "storage_failed", "ITI Mutual Fund")]
```
- [ ] **Step 2:** Run, expect FAIL. Implement. For the four houses change only `kind`; keep their other fields (`landing_url`, `link_pattern`, `endpoint_url`) because R2-9 and the hints use them. Archive after a successful write, never in a check.
- [ ] **Step 3: Real files.** Claude runs one real November file from each of the four new houses through the importer against a scratch database and records matched and unmatched counts. The files are not committed; a trimmed fixture is, only if the layout is new.
- [ ] **Step 4:** Tests PASS, commit `disclosures: load any house by hand, keep the file, Bandhan's right page (F3, F10, F11)`.

### Task R1-3: A bad file never wipes good holdings; failed weights keep their numbers (F5, F9) — Opus review

**Files:** Modify `A/portfolio_disclosure_writer.py` (49–72, docstring rule at 83, delete at 112), `A/portfolio_disclosure_client.py` (the caller at 1603 that detects FAILED batches). Test `TA/test_portfolio_disclosure_writer.py` (`test_fix_l3_failed_reparse_replaces_written_rows_and_updates_amc` at 195 asserts the old rule: rewrite it), `TA/test_portfolio_disclosure_client.py`.

**Produces:** On a failed re-read of a WRITTEN batch: holdings, `source_url`, `status`, `match_*` and valuations stay; `parse_errors` gets the failure entries plus `{"kept_previous": True, "failed_source_url": <url>}`. `batch_failed(batch: DisclosureBatch) -> bool` (FAILED, or `kept_previous` in `parse_errors`) is the only way callers ask. Weight entry shape: `{"error": "weights", "our_total": "88.4", "file_total": "100.0" | None, "rule": "90-101" | "declared±1.5"}`.

- [ ] **Step 1: Failing tests**

```python
def test_f5_good_then_bad_keeps_the_good_rows(db_session):
    # write good, then a file with weights 40%
    assert batch.status is WRITTEN and len(holdings) == n_good and batch.source_url == GOOD_URL
    assert batch_failed(batch)
def test_f5_bad_then_good_saves_the_good_rows(db_session): 
    assert batch.status is WRITTEN and batch.parse_errors is None
def test_f5_good_then_better_replaces(db_session): 
    assert batch.source_url == BETTER_URL
def test_f5_job_still_alerts_when_good_rows_are_kept(...):      # [RF 1]
    assert "failed_sum_check" in alerts and result.amcs_failed == 1
def test_f9_failed_fund_stores_both_totals(db_session): 
    assert batch.parse_errors[-1] == {"error": "weights", "our_total": "88.4", "file_total": "100.0", "rule": "declared±1.5"}
def test_f9_good_fund_stores_nothing(db_session): 
    assert batch.parse_errors is None
```
- [ ] **Step 2:** Run, expect FAIL. Implement: work out `status` first; if it is FAILED and the existing batch is WRITTEN, take the keep path and return before the delete. Rewrite the docstring rule to: "A failed re-parse keeps the saved rows and records the failure; `batch_failed` tells callers."
- [ ] **Step 3:** The caller uses `batch_failed`. A kept batch still gets its failed file archived in `raw_file_reference`.
- [ ] **Step 4:** Tests PASS, plus `tests/services/analytics/test_lookthrough.py`. Commit `disclosures: a bad file never replaces good holdings; keep the totals (F5, F9)`.
- [ ] **Step 5 (after the catch-up, no code now):** Claude lists the stored totals for Mahindra, Bandhan and ICICI and proposes a rule to the owner.

### Task R1-4: Holdings job runs to day 25 (F8)

Sent in the same handoff as R1-1; its own commit.

**Files:** Modify `deploy/leapswitch/crontab.leapswitch:62`, `app/services/admin/job_catalog.py:102`. Test: the existing `tests/services/admin/test_job_catalog.py::test_catalogue_matches_every_recorded_crontab_line`.

- [ ] **Step 1:** Change the crontab line to `45 5 1-25 * *`; run the test, expect FAIL. Change the catalogue; expect PASS.
- [ ] **Step 2:** Search `tests/test_deployment_config.py` and the deploy README for `1-20` and update them. Commit `disclosures: daily job runs until day 25 (F8)`.

### Task R1-5: Seven January reminders to three people (15B)

**Files:** Create `alembic/versions/0101_january_reminders.py`, `app/services/admin/recipients.py`. Modify `app/services/admin/reminders.py`, `scripts/jobs/verify_admin_audit.py`. Test `tests/core/test_admin_reminders.py`, `tests/services/admin/test_recipients.py`.

**Produces:** `alert_recipients(db: Session) -> list[str]`: the comma-separated `OPS_ALERT_EMAIL` setting, trimmed and without repeats; if empty, the active owner admins. R2-4 uses it too.

- [ ] **Step 1: Failing tests**

```python
def test_recipients_split_trim_dedupe(monkeypatch): assert alert_recipients(db) == ["a@x.in", "b@x.in", "c@x.in"]
def test_recipients_fall_back_to_owners(monkeypatch): assert alert_recipients(db) == ["owner@example.test"]
def test_reminder_always_condition_goes_to_the_team(...): assert sent[0].to == "a@x.in,b@x.in,c@x.in"
def test_reminder_subject_is_the_first_line(...): assert sent[0].subject == "Unifolio data check: Have the December holdings arrived?"
def test_reminder_uses_the_india_date(...):   # 30 Dec 20:50 UTC is 31 Dec in India
    assert "amc-2026-12-31" in run_due_reminders(db, today=india_today(now_utc))
def test_migration_adds_seven_rows_and_downgrade_removes_only_them(...): ...
```
- [ ] **Step 2:** Run, expect FAIL. Implement: condition `"always"`; recipient `"team"`; for keys starting `amc-` the subject is `"Unifolio data check: "` plus the message's first line, and the body is the rest. The two existing reminders keep their subject rules. `verify_admin_audit.py` passes the India date to the reminders only, not to the audit check.
- [ ] **Step 3:** The migration inserts keys `amc-<date>` with the text in the Appendix, word for word; downgrade deletes those seven keys.
- [ ] **Step 4:** PASS, `python -m alembic heads` prints one head, commit `admin: seven January data checks by email (15B)`.

---

# Release 2

### Task R2-1: Check the date inside the file; one month end, one set of files (F4, F6) — by 7 January

**Files:** Modify `A/portfolio_disclosure_parsing.py` (`ParsedSheet` 302, `parse_workbook` 606), `A/portfolio_disclosure_manual.py`, `A/portfolio_disclosure_client.py` (`_month_end_disclosure` 555, `_fetch_dated_records` 570). Test `TA/test_portfolio_disclosure_parsing.py`, `TA/test_portfolio_disclosure_manual.py`, `TA/test_portfolio_disclosure_client.py`; text extracts in `tests/fixtures/portfolio_disclosures/as_on_text/`.

**Produces:** `ParsedSheet.as_on: date | None = None`; `read_as_on(rows) -> date | None` (scans the first 15 rows for "as on", "as at" or "as of" followed by a date).

- [ ] **Step 1: Failing tests.** `read_as_on` on one saved title block per by-hand house (Bandhan, Edelweiss, Mahindra, Invesco, ITI, JM, HSBC, Bajaj, WhiteOak, Trust, Angel One) returns `date(2026, 11, 30)`. Then:

```python
def test_f4_wrong_month_stops_the_file():   # name says Nov, sheet says 31 Oct
    with pytest.raises(ValueError, match="says 31 October 2026"): ...
def test_f4_no_date_in_sheet_uses_the_file_name(): assert file_result.date_from == "file_name"
def test_f4_two_dates_in_one_file_stops(): 
    with pytest.raises(ValueError, match="two different dates"): ...
@pytest.mark.parametrize("listed, taken", [(["31"], ["31"]), (["29"], ["29"]), (["31", "29"], ["31"])])
def test_f6_31_january_2027(listed, taken): ...              # 31 Jan 2027 is a Sunday, 29 Jan the last working day
def test_f6_28_february_2027(): ...                          # also a Sunday; 26 Feb is accepted alone
```
- [ ] **Step 2:** FAIL, implement, PASS. A date in a sheet on the last working day counts as that month's end (same rule as `_month_end_disclosure`). The automatic job uses the sheet date only to raise `date_not_readable`-class alerts, not to refuse a file, in this release.
- [ ] **Step 3:** Commit `disclosures: check the date printed in the file; prefer the exact month end (F4, F6)`.

### Task R2-2: Factsheets get 18 tries, not one (F7) — by 7 January

**Files:** Modify `A/amfi_factsheet_client.py` (`looks_like_current_factsheet` 590, `refresh_fund_managers` 1120), `scripts/jobs/refresh_fund_managers_monthly.py`, `deploy/leapswitch/crontab.leapswitch`, `job_catalog.py:99`. Test `TA/test_amfi_factsheet_client.py`.

**Produces:** `looks_like_current_factsheet(..., required_month: date | None = None)`: when given (a month end), the newest "as on" date must be in that month's last week or later, else `(False, "stale_month")`. The first day of the month is not enough: the real November files of ICICI and JM carry dates up to 10 December (checked 22 Dec). `refresh_fund_managers(db, today: date | None = None)`. `factsheet_reference_period(period: date) -> date` (first day of the next month). `house_has_factsheet(db, amc_name, reference_period) -> bool`.

- [ ] **Step 1: Failing tests**

```python
def test_f7_8_january_with_november_factsheet_waits(...):   # [RF 5]
    assert result.amcs_waiting == 1 and rows_for(date(2027, 1, 1)) == 0
def test_f7_12_january_with_december_factsheet_loads(...): assert rows_for(date(2027, 1, 1)) > 0
def test_f7_second_run_skips_done_houses(...): assert downloads == []
def test_f7_day_25_alerts_for_each_house_still_older(...): assert alerts == [("AMC factsheets", "no_file_found", "Example Mutual Fund")]
def test_f7_reference_period(): assert factsheet_reference_period(date(2026, 12, 31)) == date(2027, 1, 1)
```
- [ ] **Step 2:** FAIL, implement, PASS. "Waiting" is not a failure and prints no alert before day 25. The by-hand command does not pass `required_month`; the intake check does (R3-4).
- [ ] **Step 3:** Cron `0 6 8-25 * *`, catalogue to match, the 45-day rule stays for calls without `required_month`. Commit `factsheets: daily from day 8 to 25, only the month just ended (F7)`.

### Task R2-3: One alert per house and reason (section 5) — by 7 January

**Files:** Create `A/house_alerts.py`. Modify both refresh clients, both job scripts, `scripts/jobs/check_manual_factsheets.py` (removed, with its cron line and catalogue row), `app/services/admin/degraded.py`. Test `TA/test_house_alerts.py`, `tests/scripts/test_refresh_jobs_summary.py`.

**Produces:**

```python
AlertKind = Literal["refused", "no_file_found", "date_not_readable", "could_not_read", "weights_do_not_add_up", "due_by_hand"]
FEATURES = {"holdings": "AMC holdings", "factsheet": "AMC factsheets"}
def report_house(kind: str, amc_name: str, reason: AlertKind, detail: str, *, today: date) -> None   # record_degraded, only from day 10 of the month
def close_house(db: Session, kind: str, amc_name: str) -> None                                         # clears that house's rows after a good load
def held_by_users(db: Session) -> dict[str, int]                                                       # house -> users holding any of its funds now
def new_or_renamed_houses(db: Session, listed: Iterable[str]) -> list[str]
NOT_EXPECTED: frozenset[str]                                                                            # houses with no funds to load, each with a one-line reason in a comment
```

- [ ] **Step 1: Failing tests**

```python
def test_nothing_is_reported_before_day_10(): assert calls == []
def test_each_cause_maps_to_one_kind(): 
    assert MAP == {"http_401": "refused", "http_403": "refused", "http_406": "refused", "http_429": "refused",
                   "no_file_found_after_deadline": "no_file_found", "date_not_readable": "date_not_readable",
                   "unreadable_file": "could_not_read", "download_failed": "could_not_read",
                   "failed_sum_check": "weights_do_not_add_up", "manual_upload_pending": "due_by_hand"}
def test_detail_names_the_house_and_the_number_of_users(): assert "held by 12 of our users" in detail
def test_a_good_load_closes_the_alert(db_session): ...
def test_held_by_users_ignores_sold_funds(db_session): assert held_by_users(db_session) == {"HDFC Mutual Fund": 2}
def test_unknown_house_in_the_amfi_list_is_reported_once(db_session): ...
def test_both_jobs_print_job_summary(capsys): 
    assert keys == {"done", "waiting", "failed", "by_hand", "schemes_saved"}
def test_storage_switch_off_is_reported(): assert ("AMC holdings", "storage_failed", "") in calls     # _RAW_ARCHIVE_DISABLED
def test_directory_failure_exits_with_error(): assert factsheet_main() == 1
def test_no_house_processed_is_not_success(): assert result.success is False
```
- [ ] **Step 2:** FAIL, implement, PASS. Find the exact cause strings in `_summarise_causes` (1292) and `_plain_cause` (324) first, and add any that the map above misses. Base `held_by_users` on the held-funds query in `app/services/dashboard/held_nav_refresh.py`. The digest e-mail sorts by it. `emit_summary` from `scripts/job_summary.py` prints the summary.
- [ ] **Step 3:** Commit `pipelines: one named alert per house, honest results (section 5)`.

### Task R2-4: Time limits, and the digest to the whole list (section 5) — by 7 January

**Files:** Create `deploy/leapswitch/scripts/job-minutes.txt`. Modify `deploy/leapswitch/scripts/run-job.sh`, `app/services/admin/degraded.py` (`send_digest`), `deploy/leapswitch/.env.example:85`, `deploy/leapswitch/README.md`. Test `tests/scripts/test_run_job_attention_pattern.py`, `tests/services/admin/test_degraded.py`, `tests/services/admin/test_job_catalog.py`.

**Consumes:** `alert_recipients` (R1-5). **Produces:** `job-minutes.txt`, one line per recorded job: `<job name> <minutes>`, minutes = three times the catalogue's `expected_minutes`.

The job-failure, missed-run and source-check e-mails already accept several addresses in `OPS_ALERT_EMAIL`, separated by commas; only the digest goes to owners alone. No change to those three.

- [ ] **Step 1: Failing tests.** `job-minutes.txt` equals the catalogue for every recorded job (the test prints the right line when it differs); the shell reads 90 for a name not in the file; the command run in the container is `timeout --kill-after=60 <n>m python …`; a stub `docker` that exits 124 makes `run-job.sh` exit 124 and send one failure e-mail; the digest goes to all three addresses, and to the owners when the setting is empty.
- [ ] **Step 2:** FAIL, implement, PASS. `timeout` runs **inside** the container, so the container ends by itself and nothing is left behind. The minutes are read with `awk` from the file: no extra container start, because some jobs run every minute.
- [ ] **Step 3:** Before Release 2, Claude compares `expected_minutes` with the real durations of the last 30 days in `job_executions` and raises those that are too low.
- [ ] **Step 4:** Commit `jobs: time limit per job, digest to the whole list`.

### Task R2-5: Expense ratios load in full (section 13) — by 20 January

**Files:** Modify `A/amfi_ter_client.py` (`_fetch_ter_rows` 155, `refresh_ter` 307), `scripts/jobs/refresh_ter_daily.py`, crontab and catalogue (`20 6` to `0 9`). Create `A/ter_page_store.py`. Test `TA/test_amfi_ter_client.py`, `tests/scripts/test_refresh_ter_daily_exit.py`.

**Produces:** `TerPageStore.load(month) -> dict[int, dict]`, `.save(month, page, payload)`, in the disclosure bucket under `ter/<MM-YYYY>/page-<n>.json`; a no-op when no bucket is set. `TerRefreshResult.incomplete_days: int`.

- [ ] **Step 1: Failing tests**

```python
async def test_429_on_page_5_then_success(): assert result.success and calls.count(5) == 2 and slept == [30]   # Retry-After: 30
async def test_429_all_day_keeps_the_other_pages(): assert store.pages == {1, 2, 3, 4} and result.success is False and result.matched > 0
async def test_next_day_asks_only_for_missing_pages(): assert calls == [1, 5, 6]     # page 1 again, to read pageCount
async def test_changed_page_count_starts_again(): assert calls == [1, 2, 3, 4, 5, 6, 7]
async def test_partial_run_never_clears_a_ratio(): assert ter_of(unseen_scheme) == Decimal("0.52")
def test_alert_after_three_incomplete_days(): assert degraded_calls == [("Expense ratios", "incomplete", "01-2027")]
```
- [ ] **Step 2:** FAIL, implement, PASS. One page at a time, one second apart. On 429 wait `Retry-After` (default 60, cap 300 seconds), at most 20 minutes of waiting a run, then stop and keep what came. `pages_failed` counts every page still missing. Another error on one page is counted and the next page is asked. Stored pages older than three days, or left by an earlier complete run, are ignored. A partial run saves matched funds; a partial or resumed run skips `_mark_checked_no_match`.
- [ ] **Step 3:** Commit `ter: one page at a time, honour 429, continue the next day`.

### Task R2-6: Gold rate fills its own gaps (section 13) — by 20 January

**Files:** Modify `scripts/jobs/refresh_metal_rates_daily.py`, `app/services/metals/history.py` only if needed, crontab and catalogue (second run `30 10`). Test `tests/scripts/test_refresh_metal_rates_daily.py`.

**Produces:** `missing_rate_dates(db: Session, end: date, days: int = 10) -> list[date]`: weekdays in the window that have gold ETF NAVs in `nav_history` but no rate.

- [ ] **Step 1: Check first (Claude, read-only on staging).** List the 25 dates and mark each: market holiday, no NAV, or a real miss. Only real misses are a bug. Put the list in the handoff. If all are holidays, this task ends with the second run and the look-back test only.
- [ ] **Step 2: Failing tests.** A missed Tuesday is filled on Wednesday; a holiday with no NAV is not "missing" and does not alert; a date that already has a rate is not rewritten; the second run of a good day changes nothing and exits 0.
- [ ] **Step 3:** FAIL, implement by calling the existing `backfill(db, start=d, end=d)` per missing date, PASS. Commit `gold rate: look back ten days, second run at 10:30`.

### Task R2-7: Hold scores when most expense ratios are missing (Q38) — must be live before 22 January

**Files:** Modify `scripts/jobs/scorer_v2_monthly.py` (`run` 28). Test `tests/scripts/test_scorer_v2_monthly.py`.

**Produces:** `ter_coverage(db: Session, scheme_ids: Collection[UUID], as_of: date) -> Decimal`: share of ranked funds whose latest expense ratio is not stale, by the `TerValue.stale` rule in `scorer_v2/inputs.py` (reuse `_latest_ters`).

- [ ] **Step 1: Failing tests.** Coverage 49%: nothing is written, last month's scores are untouched, output has `SCORER_V2_ALERT ter_missing share=0.49`, exit code 1. Coverage 50%: scores are written. `--dry-run` reports the share and never holds.
- [ ] **Step 2:** FAIL, implement next to the existing `risk_free_missing` path, PASS. Commit `scorer: keep last month's scores when most expense ratios are missing`.

### Task R2-8: Three data-date fixes for users (DU-1, DU-2, DU-5) — by 20 January

**Files:** `frontend/src/lib/dataDates.ts` and its test, `frontend/src/features/explore/components/FundFactsBand.tsx:209`, the Explore overview service, the benchmark index list. Small enough for Claude to do directly; no packet, because no layout changes.

- [ ] **DU-1:** add kinds for "fund size" (quarter) and "fund score" (month) to `DataDateKind`, formatted by the existing month tier. Both nouns are new wording ("Fund size", "Fund score"): show the owner the two finished lines before merging.
- [ ] **DU-2:** Explore passes the newest price date instead of today. **Ask the owner for a yes before merging; it changes a date users see.** Test: with prices up to 18 Dec, a view on 22 Dec shows 18 Dec.
- [ ] **DU-5:** find the one benchmark index more than 30 days old (query in the handoff), fix its source, test with a saved response.
- [ ] Commit each on its own.

### Task R2-9: Server browser (section 8A) — Opus review — by 10 January

**Scope, from the manager's check on the VM (22 Dec 2026, 16:14 IST):** build three only: HDFC factsheets (2 files), Mahindra Manulife holdings (1), Bandhan's debt workbook (1 of Bandhan's 77: it goes through the gap-filling path, and the house stays on the due list for the other 76). JM holdings and factsheet, Angel One, Bajaj and Trust refused the server (403 or 406): no `ServerBrowserSpec` for them. ICICI, Axis and Bandhan's 76 files only opened, and HSBC timed out: later. **Corrected 23 Dec:** two only. Mahindra's robots.txt disallows `/downloads`; no job visits it.

**Files:** Create `A/server_browser.py`, `tests/services/analytics/test_server_browser.py`, `tests/fixtures/server_browser/<house>.html`. Modify `A/portfolio_disclosure_resolvers.py`, `A/fund_manager_resolvers.py`, both refresh clients, `app/config.py`, `Docs/adr/ADR-023-Reference-Data-Sourcing-Policy.md` (dated amendment, same change).

**Produces:**

```python
@dataclass(frozen=True)
class ServerBrowserSpec:
    page_url: str
    steps: tuple[Step, ...]            # Step = Click(text) | Choose(label, value_template) | Agree(exact_text)
    file_pattern: str                  # must match the month: "{month_name}", "{yyyy}", "{dd}"
    expected_files: int
class BrowserOutcome(StrEnum): FILES = "files"; NOT_OUT_YET = "not_out_yet"; REFUSED = "refused"; CHANGED = "changed"
@dataclass(frozen=True)
class BrowserResult: outcome: BrowserOutcome; files: list[tuple[str, bytes]]; detail: str
def fetch_with_browser(spec: ServerBrowserSpec, target: date, *, launch=...) -> BrowserResult
def may_visit(db: Session, amc_name: str, kind: str, target: date, today: date) -> bool
```
`DisclosureResolverEntry` and the factsheet entry get `server_browser: ServerBrowserSpec | None = None`. The houses' `kind` stays `MANUAL`. Settings: `server_browser_enabled: bool = False`, `server_browser_blocked_houses: str = ""` (comma-separated; a "no" to our letter goes here).

- [ ] **Step 1: Failing tests, on saved pages served from a local file only**

```python
def test_right_month_returns_the_file(): assert r.outcome is FILES and [n for n, _ in r.files] == [EXPECTED_NAME]
def test_month_not_listed_yet(): assert r.outcome is NOT_OUT_YET
def test_older_month_is_never_downloaded(): assert r.files == []
@pytest.mark.parametrize("status", [401, 403, 406, 429])
def test_refusal_stops_at_once(status): assert r.outcome is REFUSED and requests_after_refusal == 0
def test_human_check_or_login_stops(): assert r.outcome is REFUSED
def test_changed_wording_of_the_mahindra_statement_stops(): assert r.outcome is REFUSED and "declaration" in r.detail
def test_layout_changed(): assert r.outcome is CHANGED
def test_file_over_60_mb_and_visit_over_2_minutes_stop(): ...
def test_switch_off_makes_no_visit(): assert launches == 0
def test_blocked_house_and_third_refused_day_are_not_visited(): assert may_visit(...) is False
def test_one_visit_a_day_and_none_after_07_00(): ...
def test_bandhan_key_is_never_in_logs_or_result(caplog): ...
def test_browser_name_is_not_changed(): assert launch_kwargs.get("user_agent") is None
def test_files_go_through_import_manual_files(): ...
```
- [ ] **Step 2:** FAIL, implement, PASS. Take the working click steps per house from `scripts/audit_pipelines/server_browser_check.py`; one fresh browser per house, one house at a time. `robots.txt` is read first and a disallowed page is `REFUSED`. Mahindra: `Agree("I AM NOT A US PERSON/RESIDENT OF CANADA")`, exact text only. The manager confirmed on 22 Dec 2026 that the statement is true for the company. Visits are counted from the job's own records in `degraded_parts` and `disclosure_batches`; no new table.
- [ ] **Step 3:** `REFUSED` and `CHANGED` report through `report_house` (`refused`, `could_not_read`) and leave the house on the due list.
- [ ] **Step 4:** Commit `disclosures: server browser for houses that need a real page, off by default (8A)`. Opus reviews the refusal paths only.

---

# Release 3 (before 10 February)

### Task R3-1: Tables, storage and hints (section 10)

**Files:** Create `alembic/versions/0102_pipeline_intakes.py`, `app/models/pipelines.py`, `app/services/intake/__init__.py`, `files.py`, `hints.py`. Modify `deploy/leapswitch/Caddyfile` (`/admin/api/*`: `request_body { max_size 64MB }`), `app/config.py`. Test `tests/services/intake/test_files.py`, `test_hints.py`, `tests/test_migrations.py`.

**Produces:** models `PipelineIntake`, `CollectorDevice`, columns exactly as in artifact section 10, `files` and `result` in the JSON shapes of the master contract, plus `execution_id` (int, null) on `PipelineIntake`. Partial unique index on `(kind, period, amc_name)` where status is `open`, `checking`, `ready` or `needs_look`.

```python
MAX_FILE_BYTES = 60 * 1024 * 1024
def add_file(db, intake: PipelineIntake, *, name: str, stream: BinaryIO, page_url: str | None, device_id: UUID | None) -> tuple[IntakeFile, bool]   # (file, duplicate)
def read_file(intake: PipelineIntake, sha256: str) -> bytes
def remove_file(db, intake: PipelineIntake, sha256: str) -> None
def file_label(name: str) -> str            # "Monthly_Portfolio_HSBC Small Cap Fund_31Dec2026.xlsx" -> "HSBC Small Cap Fund"
def hint_for(kind: Kind, amc_name: str, period: date) -> HouseHint     # short_name, page_url, allowed_hosts, pick, avoid
def host_allowed(url: str, hosts: list[str]) -> bool
```
- [ ] **Step 1: Failing tests.** 60 MB accepted, one byte more refused `file_too_large`; `.exe` renamed to `.xlsx` refused by content, not name; the same bytes under another name are `duplicate=True` and stored once; a second upload while a check runs is accepted; storage failure raises `storage_unavailable` and leaves no file entry; `file_label` gives equal labels for one house's November and December names, for all names in `tests/fixtures/intake/november_2026_names.tsv`; every house in either registry that is by-hand has a hint with an `https` page and at least one host.
- [ ] **Step 2:** FAIL, implement, PASS. Read the upload in chunks; never hold two copies in memory. Key `intake/<id>/<sha256>-<safe name>`. A new file sets `open` again and makes an earlier result out of date.
- [ ] **Step 3:** Commit `intake: tables, stored files, house hints (0102)`.

### Task R3-2: Due list and history

**Files:** Create `app/services/intake/due.py`. Test `tests/services/intake/test_due.py`.

**Produces:** `due_list(db: Session, period: date, today: date) -> DueList`; `history(db: Session, period: date) -> list[Intake]`; `default_period(today: date) -> date` (last month end).

- [ ] **Step 1: Failing tests**

```python
def test_by_hand_houses_are_always_listed(): ...
def test_automatic_house_appears_only_when_late_or_failed(): ...
def test_order_open_first_then_most_held_then_name(): assert names == ["HSBC", "Bandhan", "ITI"]
def test_status_table():   # parametrized
    # no data, before day 10 -> due; from day 10 -> late; automatic with an alert -> auto_failed;
    # intake needs_look, or failed weights -> needs_look; period loaded by any route -> saved
def test_factsheet_for_december_is_found_under_1_january(): assert item.newest_period == "2026-12-31"      # [RF 5]
def test_last_month_files_come_from_intakes_then_from_batches(): ...
def test_counts_match_the_items(): assert d.done + d.needs_look + d.to_do == d.total
```
- [ ] **Step 2:** FAIL, implement (one query per table, no query per house), PASS. Commit `intake: due list and history`.

### Task R3-3: Collector keys and the one origin exception — Opus review

**Files:** Create `app/services/intake/devices.py`, `app/api/admin/collector_deps.py`. Modify `app/api/admin/origin.py`, `app/api/admin/startup.py`, `app/config.py` (`collector_extension_origin: str = ""`). Test `tests/services/intake/test_devices.py`, `tests/api/admin/test_collector_origin.py`.

**Produces:** `create_device(db, admin: AdminUser, name: str) -> tuple[CollectorDevice, str]` (the key is returned once; 32 random bytes, only its SHA-256 is stored); `list_devices(db)`, `revoke(db, admin, device_id)`; dependency `require_collector(request, db) -> tuple[AdminUser, CollectorDevice]`, header `Authorization: Collector <key>`.

- [ ] **Step 1: Failing tests**

```python
# [RF 4] each returns 401 collector_key_invalid at the next request:
#   revoked key · expired key (90 days) · admin deactivated · admin whose role lost pipelines.run
def test_ip_allow_list_applies_to_collector_keys(): assert status == 403                                  # [RF 4]
def test_collector_key_opens_no_other_admin_address(): assert all(s in (401, 403) for s in statuses)       # every /admin/api route outside /collector/
def test_admin_cookie_is_ignored_on_collector_addresses(): assert status == 401
def test_only_the_extension_origin_may_post_to_collector(): ...                                            # admin origin, "null", another extension -> 403 origin_denied
def test_collector_get_without_origin_needs_a_key(): ...
def test_other_admin_addresses_keep_todays_rule(): ...
def test_empty_setting_closes_collector_addresses(): assert status == 404
def test_connect_and_revoke_are_in_the_audit_log_without_the_key(): ...
def test_startup_refuses_a_bad_extension_origin(): ...                                                     # only chrome-extension://<32 letters a-p>
```
- [ ] **Step 2:** FAIL, implement, PASS. The path test is exact: `scope["path"].startswith("/admin/api/collector/")` after refusing any path with `..`, `//` or `%`. Share the IP check with `require_admin` through one helper; do not copy it. `last_used_at` is written at most once a minute.
- [ ] **Step 3:** Commit `admin: Collector keys and their own addresses`.

### Task R3-4: Check, save and remove on the worker — Opus review

**Files:** Create `app/services/intake/run.py`, `scripts/jobs/pipeline_intake.py`, `A/house_lock.py`. Modify `A/portfolio_disclosure_manual.py`, `scripts/jobs/import_manual_fund_managers.py`, `A/portfolio_disclosure_client.py` and `A/amfi_factsheet_client.py` (take the lock per house), `app/services/admin/job_catalog.py`, `app/services/admin/run_now.py`, `app/worker_server.py`. Test `tests/services/intake/test_run.py`, `tests/services/admin/test_run_now.py`, `tests/scripts/test_import_manual_fund_managers.py`, `tests/functional_postgres/test_intake_locks.py`.

**Produces:**

```python
# importers: one result per file, the caller decides whether to commit
@dataclass(frozen=True)
class FileOutcome: name: str; result: FileResult; reason: str | None; date_found: date | None; date_from: str | None; other_house: str | None
def import_manual_files_detailed(db, amc_name, files, *, as_of, today, source_tag: str, quiet: bool) -> ManualImportResult   # outcomes, matched, unmatched, sheets, weight_failures
def import_factsheets(db, amc_name, files: list[tuple[str, bytes]], *, period: date, today: date, quiet: bool) -> ManualImportResult   # no commit, no sys.exit
def lock_house(db: Session, amc_name: str) -> None        # pg_advisory_xact_lock; no-op on SQLite
# intake
def queue_action(db, admin: AdminUser, intake_id: int, action: Literal["check", "save"]) -> None
def run_check(intake_id: int) -> None
def run_save(intake_id: int) -> None
def remove(db, admin: AdminUser, intake_id: int, reason: str) -> RemoveResult     # holdings_batches, manager_rows, ratio_rows
def auto_save_blockers(result: CheckResult, outcomes: list[FileOutcome]) -> list[str]
```
`import_manual_files` and `run()` stay as thin wrappers, so both commands behave as today. `JobSpec` gets `internal_only: bool = False`; the job `pipeline-intake` is `@manual`, `internal_only=True`, params `intake_id` (int) and `action` (choice). The public "Run now" address refuses it and the Jobs page hides its button; the worker accepts it.

- [ ] **Step 1: Failing tests, importers.** One unreadable file among three: the other two are read and it is `unreadable`; a sheet that names another registered house and matches nothing here is `wrong_house` with that name; a workbook without a holdings table is `no_table`; a file dated in another month is `wrong_month`; the old commands' tests still pass unchanged.
- [ ] **Step 2: Failing tests, check and save**

```python
def test_check_changes_nothing(db):                         # [RF 3] row counts and checksums of every table except pipeline_intakes and job_executions
    assert snapshot(before) == snapshot(after) and degraded_calls == [] and archive_calls == []
def test_check_and_save_give_the_same_numbers(): assert check.matched == saved.matched
def test_save_refused_when_a_file_came_after_the_check(): assert code == "check_out_of_date"
def test_save_writes_source_url_with_the_intake_id(): assert url == "manual:i12/HSBC Small Cap Fund.xlsx"
def test_fund_with_bad_weights_keeps_last_month_and_others_save(): ...
def test_remove_takes_back_only_this_intake(): ...           # another intake and an automatic batch of the same house stay
def test_remove_factsheet_takes_back_managers_and_ratios_of_that_month_only(): ...
def test_second_action_waits_and_says_so(): assert intake.waiting is True
def test_worker_restart_does_not_leave_checking(): ...        # [RF 2] execution ended, or older than 30 minutes -> status "open", error "check_stopped"
def test_blockers():                                          # parametrized, Q19's five rules
    # wrong house · wrong date or date only from the file name · unreadable file · 89% of last month matched · a new weight failure
def test_auto_save_off_never_saves_by_itself(): ...           # INTAKE_AUTO_SAVE=false (default)
def test_auto_save_on_with_no_blockers_saves_with_saved_by_null_and_an_audit_entry(): ...
```
- [ ] **Step 3: Postgres-only test:** the daily job and a save for one house do not write at the same time (two connections); a check does not block another house.
- [ ] **Step 4:** FAIL, implement, PASS. Decisions that the tests leave open:
  - A check opens its own session, calls the importer with `quiet=True`, then rolls back. `quiet` turns off alerts and archiving.
  - One at a time: the worker job takes the advisory lock `intake-worker` and waits up to ten minutes; `waiting` is true until it has it.
  - `source_url` is `manual:i<id>/<file name>`; scheme matching still sees the plain file name.
  - Save archives the files as F11 does, calls `close_house`, and writes an audit entry (`pipelines.save`; `audit_system` when saved by the rules). Remove writes `pipelines.remove` with the reason.
  - `queue_action` needs `pipelines.run`, not `jobs.run`, and shares only the sending part of `run_now.queue`.
- [ ] **Step 5:** Commit `intake: check, save and remove on the worker`.

### Task R3-5: Both sets of addresses (section 11)

**Files:** Create `app/api/admin/pipelines.py`, `app/api/admin/collector.py`. Modify `app/main.py`, `tests/test_real_app_router_wiring.py`, `tests/test_admin_modules_wiring.py`. Test `tests/api/admin/test_pipeline_routes.py`, `test_collector_routes.py` (Claude runs both).

**Consumes:** everything above. **Produces:** the addresses in artifact section 11, with the contract types as `response_model`.

- [ ] **Step 1: Failing tests.** Each address returns its contract type; the full path holdings: start, two files, check, poll, save, history, remove; starting twice for one house and month returns the same intake; `POST /remove` without a reason is 422; no Remove address exists under `/collector`; a Collector file records its `device_id`; an oversized body is refused before it is read; every address refuses an admin without `pipelines.run`.
- [ ] **Step 2:** FAIL, implement as thin functions over the services, PASS. Commit `admin: pipeline and Collector addresses`.

### Task R3-6: Shared browser logic (TypeScript, no screens)

**Files:** Create in `frontend/src/admin/features/pipelines/panel/`: `panelApi.ts`, `folderPickup.ts`, `uploadQueue.ts`, `usePanelState.ts`, each with a test file. No JSX in this task.

**Produces:**

```ts
export interface PanelApi { due(period?: string): Promise<DueList>; start(kind: Kind, amc: string, period: string, source: Source): Promise<Intake>; get(id: number): Promise<Intake>;
  upload(id: number, file: File, pageUrl: string | null, onProgress: (pct: number) => void): Promise<UploadResult>; removeFile(id: number, sha: string): Promise<Intake>; check(id: number): Promise<Intake>; save(id: number): Promise<Intake>; cancel(id: number): Promise<void>; }
export function adminPanelApi(): PanelApi;                                   // cookie, /admin/api/pipelines
export function collectorPanelApi(base: string, key: string): PanelApi;      // key, /admin/api/collector
export interface FolderAccess { state(): Promise<"ready" | "ask" | "none">; choose(): Promise<void>; list(sub: string): Promise<FileSystemFileHandle[]>; clear(sub: string): Promise<number>; }
// LocalNote and PanelUpload are already in types.ts
export interface PanelState { due: DueList | null; intake: Intake | null; screen: "list" | "collect" | "check" | "problems" | "saved"; uploads: PanelUpload[]; notes: LocalNote[]; savedThisSession: Intake[]; offline: boolean; keyInvalid: boolean; }
export function usePanelState(api: PanelApi, folder: FolderAccess | null): [PanelState, PanelActions];
```
`PanelActions`: `openHouse`, `notOutYet`, `checkNow`, `saveNow`, `cancel`, `markClosed(label)`, `retry(name)`, `sendWaiting`, `clearFolder`, `back`, `dropFiles(File[])`.

- [ ] **Step 1: Failing tests.** One file at a time; a failed file is retried alone; the same file twice is counted once; progress reaches 100; the check starts by itself when `missing_labels` is empty; polling every 2 seconds stops when the panel closes; "Not out yet" puts the item last and brings it back after two days (local storage); `markClosed` lowers the missing count; server unreachable sets `offline` and keeps the files; 401 sets `keyInvalid`; a partly downloaded file (`.crdownload`, or a size that still changes) is not read; files already sent are not sent again after a restart.
- [ ] **Step 2:** FAIL, implement, PASS. Adapt to the R3-0 result. Commit `panel: shared logic for the Collector and the Admin page`.

### Task R3-7: The extension around the panel

**Files:** Create `tools/collector/` (`package.json`, `vite.config.ts` with an alias to the shared panel folder, `manifest.json`, `src/background.ts`, `src/downloads.ts`, `src/connect.ts`, `src/sidepanel.html`, `src/sidepanel.tsx`, tests, `README.md` with the five setup steps of artifact 7.2).

**Produces:** Manifest V3 with exactly `"permissions": ["sidePanel", "downloads", "storage"]`, `host_permissions` for our Admin address only, `externally_connectable` for the same address, and a fixed `key` so the extension id never changes. `belongsToHouse(item: { url: string; referrer: string; finalUrl: string }, hosts: string[]): boolean`. `targetPath(period: string, house: string, name: string): string`.

- [ ] **Step 1: Failing tests.** A test reads `manifest.json` and fails on any other permission; `belongsToHouse` needs an exact host or a true subdomain (`evilhsbc.co.in` and `hsbc.co.in.evil.com` are refused); a download with no active house, or from another site, is left where Chrome put it and nothing about it is stored or logged; `targetPath` removes `..`, slashes and reserved Windows names; an unknown address on the house's own page asks "Is this from Kotak?" once and remembers the answer; the connect message is accepted from the Admin address only; the key is in `chrome.storage.local` and in no log line.
- [ ] **Step 2:** FAIL, implement, PASS. `sidepanel.tsx` shows the shared panel from packets U1 to U4 with `collectorPanelApi`. Until they are merged it renders a plain list, so this task can finish alone.
- [ ] **Step 3:** `npm run build` gives a folder that loads in Chrome without warnings. Commit `collector: Chrome side panel`.

---

## Appendix: reminder text for Task R1-5

Key `amc-<date>`. The first line is the subject; the rest is the body.

**2026-12-31** Is the November catch-up finished?

```text
Today is the last day SBI and LIC can load November automatically.
1. Admin, Jobs: the holdings job was started after the fixes went live, and it finished.
2. SBI shows November holdings. LIC shows both of its files.
3. Bajaj, Angel One, Trust and WhiteOak have November holdings.
If not: these files can still be loaded by hand until 14 January.
```

**2027-01-08** The factsheet window opens

```text
1. Admin, Jobs: the factsheet job ran this morning.
2. No fund house was marked done with a November factsheet.
If a November factsheet was saved as the new month, stop the job and tell Claude.
```

**2027-01-11** Have the December holdings arrived?

```text
1. Admin, Today: each late house has its own alert with its name and the reason.
2. The alert email reached all three people.
3. Most automatic houses show 31 December.
4. Start the by-hand round for the houses on the list.
```

**2027-01-14** Finish the by-hand round

```text
Last day for late November files.
1. Every by-hand house shows 31 December, or has a reason.
2. The number of schemes per house is close to last month.
3. No file from the wrong month was saved.
```

**2027-01-20** Accuracy check of 20 funds

```text
1. Pick 20 funds: 10 our users hold, and 10 from different houses.
2. For each, compare the top five holdings, the as-on date and the fund manager with the fund house's own file.
3. All 20 must match.
4. Home: Others is not large for a member who holds only equity funds.
Fund scores are calculated on 22 January from this data, so fix mistakes before then.
```

**2027-01-27** January sign-off

```text
Both windows closed on 25 January.
1. Holdings: at least 51 of 52 houses on 31 December.
2. Factsheets: every house we can read is on December.
3. Every missing house has an alert that names it.
4. Expense ratios and gold rates have no unexplained gaps.
5. Note what still needed a person, and decide what February should improve.
```

**2027-02-02** The 31 January weekend rule

```text
31 January is a Sunday.
1. Houses with a file dated 31 January use that file only.
2. Houses that publish only 29 January are accepted.
3. No house has two files saved for the same month.
```

