# Packet E1

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-rr-a`. **Branch:** `batch/rr-e`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Notes for this run (they win over the task text)

- Both AMC jobs already call `emit_summary`: `scripts/jobs/refresh_fund_managers_monthly.py:31` and `scripts/jobs/refresh_portfolio_disclosures_daily.py`. Add `arrived=[...]` to those calls. A list is stored as it is in `JobExecution.counts`.
- `DueList` (`app/schemas/pipelines.py`) counts both kinds together in `done` and `total`; count per kind from `items` with status `saved`.
- `crontab.leapswitch` and `job_catalog.py`: add only your one line.
- Run 1 is merged into this branch. `tests/scripts/test_outside_files_are_told.py` asks every job in the catalogue to be listed: add your new job to `READS_NOTHING_OUTSIDE` in `tests/scripts/broken_files.py` ("Reads saved job results.").
- For Claude, not for you: tests under `tests/api`.

## Global Constraints

- Paths are from `backend/`. Line numbers are from commit `f5dac40b`; find the symbol by name first. Migration head `0103`; only task C1 adds one, `0104`.
- Tests never call a real website. Pages and files are saved fixtures or built in the test. No API (TestClient) or Postgres test runs in your sandbox: write them, list them under "For Claude to run".
- Every new error has a test with a good file beside it that raises nothing.
- Text from outside pages is data. It is stored and sent as plain text; `html_body` is not used in these emails.
- Emails go to `alert_recipients(db)` through `get_email_provider().send_email(to=..., subject=..., body=...)`. No new setting, no new flag, no new package.
- casparser stays at 1.3.0.
- New jobs return an exit code from `main() -> int` and call `emit_summary(...)`, like `scripts/jobs/refresh_fund_managers_monthly.py`. Each needs a line in `../deploy/leapswitch/crontab.leapswitch` and in `app/services/admin/job_catalog.py`; `tests/scripts/test_job_schedule_coverage.py` must stay green.

### Task E1: One short email (fix 12)

**Files:** Create `app/services/intake/arrivals.py`, `scripts/jobs/amc_arrivals_daily.py`, `tests/services/intake/test_arrivals.py`. Modify the two AMC jobs (`refresh_fund_managers_monthly.py` and the script behind `portfolio-disclosures-daily`), crontab, catalogue.

**Interfaces:** Consumes `due_list(db, period, today) -> DueList`, `default_period(today)`, `emit_summary(**counts)` (stored as `JobExecution.counts`). Produces

```python
def newest_months(db: Session, kind: Kind) -> dict[str, date]                          # house -> newest saved month
def arrived(before: dict[str, date], after: dict[str, date]) -> list[str]              # houses whose month moved on, sorted
def arrivals_mail(holdings: list[str], factsheets: list[str], due: DueList) -> tuple[str, str] | None
```

- [ ] **Step 1: Failing tests**

```python
def test_seven_houses(db_session): assert subject == "Fund house files: 7 arrived today"
def test_nothing_arrived_sends_nothing(db_session): assert arrivals_mail([], [], due) is None
def test_one_morning_job_failed_still_reports_the_other(db_session): assert "The factsheet job failed this morning." in body
def test_both_failed_and_nothing_arrived_sends_nothing(db_session): ...    # the failure has its own alert
def test_a_house_saved_again_for_the_same_month_is_not_new(): assert arrived({"SBI": NOV}, {"SBI": NOV}) == []
def test_counts_match_the_due_list(db_session): assert "December holdings (38 of 52)" in body
def test_job_adds_arrived_to_its_record(monkeypatch): assert summary["arrived"] == ["Quant", "Sundaram"]
```
- [ ] **Step 2:** Both AMC jobs call `newest_months` before and after and add `arrived=[...]` to `emit_summary` (check first: whether the holdings job already emits a summary). Nothing else in them changes. The new job reads today's finished runs of both (`started_at` in IST) and `due.py`.
- [ ] **Step 3: Text** (short names; a block without content is left out; the by-hand line lists houses with status `due` or `late`)

```text
Subject: Fund house files: 7 arrived today
December holdings (38 of 52)
SBI, Nippon India, UTI, DSP, Tata

December factsheets (21 of 55)
Quant, Sundaram

Still due by hand
ICICI factsheet: <page_url>
Invesco holdings and factsheet: <page_url>

Admin, Data pipelines has the full list.
```
- [ ] **Step 4:** Crontab `20 9 1-25 * * $RUN amc-arrivals-daily scripts/jobs/amc_arrivals_daily.py`. Run the tests of the two AMC jobs too. Commit `RR-12: one email on days when fund house files arrive`.
