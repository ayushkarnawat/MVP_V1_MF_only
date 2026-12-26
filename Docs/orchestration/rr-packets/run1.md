# Packet A1 + A2 + A3 + A4 + A5

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-rr-a`. **Branch:** `batch/rr-a`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Notes for this run (they win over the task text)

- Do A1 first and show that 16 of 22 cases fail before you change any job. Then A2 to A5 in order.
- At the end of this run the one case "fund categories" may still fail: task B1 in another lane fixes it. List what is still red; everything else is green.
- `crontab.leapswitch` and `job_catalog.py`: change only the `aaum-quarterly` line in each.
- Do not touch `classify_funds_daily.py`, `fund_classification.py`, `app/services/import_/**`, `app/api/**`.

## Global Constraints

- Paths are from `backend/`. Line numbers are from commit `f5dac40b`; find the symbol by name first. Migration head `0103`; only task C1 adds one, `0104`.
- Tests never call a real website. Pages and files are saved fixtures or built in the test. No API (TestClient) or Postgres test runs in your sandbox: write them, list them under "For Claude to run".
- Every new error has a test with a good file beside it that raises nothing.
- Text from outside pages is data. It is stored and sent as plain text; `html_body` is not used in these emails.
- Emails go to `alert_recipients(db)` through `get_email_provider().send_email(to=..., subject=..., body=...)`. No new setting, no new flag, no new package.
- casparser stays at 1.3.0.
- New jobs return an exit code from `main() -> int` and call `emit_summary(...)`, like `scripts/jobs/refresh_fund_managers_monthly.py`. Each needs a line in `../deploy/leapswitch/crontab.leapswitch` and in `app/services/admin/job_catalog.py`; `tests/scripts/test_job_schedule_coverage.py` must stay green.

### Task A1: The breaking test (fix 8)

**Files:** Create `tests/scripts/test_outside_files_are_told.py`, `tests/scripts/broken_files.py`. Source: `../Docs/orchestration/rule-radar-evidence/break_files.py` (22 cases, working; move the cases, do not rewrite them).

**Interfaces:** Produces `CASES: list[Case]`, `Case(job: str, name: str, run: Callable[[Session, MonkeyPatch], Outcome])`, `Outcome(told: bool, how: str)`; `GOOD: list[Case]`, one per job; `READS_NOTHING_OUTSIDE: dict[str, str]` (job name to reason).

- [ ] **Step 1: Write the tests.** "Told" means exit code other than 0, an exception out of `main`, a call of `record_degraded`, or a log line that matches `ATTENTION_PATTERN` of `../deploy/leapswitch/scripts/run-job.sh` (the evidence script counts the same way). The evidence script reads a whole NAVAll file for its last case; build that file in the test from invented rows.

```python
@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c.job}: {c.name}")
def test_broken_file_is_told(case, db_session, monkeypatch): assert case.run(db_session, monkeypatch).told
@pytest.mark.parametrize("case", GOOD, ids=lambda c: c.job)
def test_good_file_raises_nothing(case, db_session, monkeypatch): assert not case.run(db_session, monkeypatch).told
def test_every_job_that_reads_an_outside_file_has_a_broken_one():
    missing = {j.name for j in CATALOG} - {c.job for c in CASES} - set(READS_NOTHING_OUTSIDE) - set(ALREADY_ALERTS)
    assert missing == set()
```
`ALREADY_ALERTS: dict[str, str]` lists jobs whose own tests prove an alert, with the test's file name as the value; the test also asserts that each named file exists. Fill both lists from the catalogue; a job you are unsure about goes into your report, not into a list.

- [ ] **Step 2:** Run it. Expected: 16 of the 22 cases fail, all good files pass. Any other count: stop and report. Commit `RR-8: a broken outside file must be told (16 of 22 fail today)`. Tasks A2 to A5 and B1 turn them green; do not mark cases as expected failures.

### Task A2: Fund size (fix 1)

**Files:** Modify `app/services/analytics/amfi_aaum_client.py`, `scripts/jobs/refresh_aaum_quarterly.py`, crontab, catalogue. Test `tests/services/analytics/` (the existing file for this client).

**Interfaces:** Produces `AaumResult(saved: int, quarter_end: date | None, reason: str | None)`; `async refresh_aaum_data(db: Session) -> AaumResult`. `reason` is None only on success. Change every caller (grep) from the old `bool`; `tests/scripts/test_background_jobs.py` and `tests/services/analytics/test_amfi_aaum_client.py` state the old answer and may be changed to the new one.

- [ ] **Step 1: Failing tests**

```python
def test_reason_says_what_was_missing(db_session): assert r.saved == 0 and r.reason == "1840 rows, none with the field AMFI_Code"
def test_no_years_or_periods_has_a_reason(db_session): assert r.reason
def test_job_exits_1_when_nothing_was_saved(monkeypatch): assert main() == 1
def test_job_exits_1_when_the_quarter_ended_more_than_200_days_ago(monkeypatch): assert main() == 1
def test_job_exits_0_on_a_good_file(monkeypatch): assert main() == 0
```
- [ ] **Step 2:** Implement. `main` prints `ALERT aaum-quarterly: <reason>` before it returns 1, as `refresh_ter_daily.py` does. The same quarter read again is a success.
- [ ] **Step 3:** Schedule from `0 6 1 1,4,7,10 *` to `30 9 * * 1` in both places; the name `aaum-quarterly` stays.
- [ ] **Step 4:** Run the tests and A1's five fund size cases. Expected: PASS. Commit `RR-1: fund size job says when it got nothing, and looks every Monday`.

### Task A3: Expense ratios (fix 2)

**Files:** Modify `app/services/analytics/amfi_ter_client.py` (`refresh_ter`, before the loop that calls `_mark_checked_no_match`), `scripts/jobs/refresh_ter_daily.py`. Test: the client's existing test file.

**Interfaces:** `TerRefreshResult` gains `reason: str | None = None`. Consumes `existing`, the saved rows of that month.

- [ ] **Step 1: Failing tests**

```python
def test_empty_direct_column_keeps_the_saved_ratios(db_session): assert saved("0.60") and not result.success and "kept" in result.reason
def test_fewer_than_half_left_keeps_everything(db_session): assert ratios_after == ratios_before        # 10 saved, file has 4
def test_exactly_half_left_is_accepted(db_session): assert result.success                                # 10 saved, file has 5
def test_a_few_funds_truly_without_a_ratio_still_clear(db_session): assert cleared == 2 and result.success  # [RF] 10 saved, file has 8
def test_first_run_of_a_new_month_is_not_compared_with_the_old_one(db_session): assert result.success
def test_job_exits_1_when_success_is_false(monkeypatch): assert main() == 1
```
- [ ] **Step 2:** Count, for the month being read, the saved ratios that are not null and how many would be not null after the run. Fewer than half left: write nothing at all in this run, `success=False`, reason `"would leave 4 of 10 saved ratios for 2026-12; kept the old ones"`. In the job, `success` False returns 1 with the `ALERT ter-daily:` line, besides the present `pages_failed` rule.
- [ ] **Step 3:** Run the tests and A1's eight expense ratio cases. Expected: PASS. Commit `RR-2: expense ratios are never wiped by an empty column`.

### Task A4: Complaint contacts (fix 3)

**Files:** Modify `scripts/jobs/directory_builder_monthly.py`. Test: its existing test file, else `tests/scripts/test_directory_builder_monthly.py`.

- [ ] **Step 1: Failing tests:** one failed source of three: the other two are saved, the output names the failed one, `main() == 1`; none failed: `main() == 0`.
- [ ] **Step 2:** Use `BuildOutcome.failed_sources`; line `ALERT directory-builder-monthly: could not read <names>`; remove the TODO it answers. A1's three cases pass. Commit `RR-3: the contacts job names the source it could not read`.

### Task A5: RBI gold bond prices (fix 4)

**Files:** Modify `scripts/jobs/load_sgb_notices.py`. Test: its existing test file.

- [ ] **Step 1: Failing tests:** a list that covers the month of the last saved notice but holds no notice returns 1 and says `RBI's list from 2026-11-01 holds no gold bond notice; the last saved one is 2026-11-18`; the same list with that notice and nothing new returns 0; an empty database (first run) with no notice returns 0.
- [ ] **Step 2:** The check applies only when `--start` was not given, because then `start` is the first day of the last saved notice's month and that notice must be in the list. A1's three cases pass. Commit `RR-4: the gold bond job says when RBI's list no longer holds notices`.
