# Packet B1 + B2

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-rr-b`. **Branch:** `batch/rr-b`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Notes for this run (they win over the task text)

- `unknown_issuer` comes from `parser.py:284 to 295`; the other codes for a user's own mistake are `wrong_password`, `scanned_pdf`, `demat_cas`.
- `tests/fixtures/classification/amfi_rows_2026-11-28.tsv` is the saved AMFI list; use its distinct headings.
- Tests that state how many Explore groups there are may get the one new group: `tests/api/test_explore_category_groups.py` (for Claude to run), `tests/services/explore/test_category_explainers.py`.
- The test file for all broken outside files belongs to another lane. Do not create it.
- Do not touch `scripts/jobs/` except `classify_funds_daily.py`.

## Global Constraints

- Paths are from `backend/`. Line numbers are from commit `f5dac40b`; find the symbol by name first. Migration head `0103`; only task C1 adds one, `0104`.
- Tests never call a real website. Pages and files are saved fixtures or built in the test. No API (TestClient) or Postgres test runs in your sandbox: write them, list them under "For Claude to run".
- Every new error has a test with a good file beside it that raises nothing.
- Text from outside pages is data. It is stored and sent as plain text; `html_body` is not used in these emails.
- Emails go to `alert_recipients(db)` through `get_email_provider().send_email(to=..., subject=..., body=...)`. No new setting, no new flag, no new package.
- casparser stays at 1.3.0.
- New jobs return an exit code from `main() -> int` and call `emit_summary(...)`, like `scripts/jobs/refresh_fund_managers_monthly.py`. Each needs a line in `../deploy/leapswitch/crontab.leapswitch` and in `app/services/admin/job_catalog.py`; `tests/scripts/test_job_schedule_coverage.py` must stay green.

### Task B1: Fund categories (fix 5)

**Files:** Modify `scripts/jobs/classify_funds_daily.py`, `app/services/fund_classification.py` (239 to 241, 252, 317), `app/services/explore/category_groups.py`, `app/services/explore/category_explainers.py` if it lists groups. Tests: the existing test files of each.

**Interfaces:** Produces `is_life_cycle(heading: str) -> bool` in `fund_classification.py`; `CategoryGroup("life_cycle", "Life Cycle", ...)` in `CATEGORY_GROUPS`, placed after `hybrid`.

- [ ] **Step 1: Failing tests**

```python
@pytest.mark.parametrize("years", [5, 10, 15, 20, 25, 30])
def test_any_life_cycle_length_is_hybrid(years): assert classify(...).asset_class is AssetClass.HYBRID
def test_life_cycle_funds_have_their_own_group(): assert group_for("Life Cycle Funds - Life Cycle Fund with Maturity of 20 Years") == "life_cycle"
def test_each_unknown_heading_is_reported_with_its_count(db_session): assert calls == [("fund-categories", "unknown_name", HEADING, "3 funds")]
def test_todays_amfi_headings_report_nothing(db_session): assert calls == []     # the distinct headings of the saved AMFI file
def test_an_unknown_heading_is_reported_again_the_next_day(db_session): assert len(calls) == 2
```
- [ ] **Step 2:** `^Life Cycle Funds? - Life Cycle Fund with Maturity of \d+ Years$`, checked where the three lists were. Report through `record_degraded(feature="fund-categories", kind="unknown_name", scope_key=heading, detail=f"{n} funds")` after the run's own commit.
- [ ] **Step 3:** The Explore reply gains a group. Check the front end needs nothing: grep `frontend/src` for a fixed list of group keys and report the hits; do not edit them. A1's two cases pass. Commit `RR-5: unknown fund categories are reported; Life Cycle funds get a group`.

### Task B2: Statements and stamp duty (fixes 6 and 7)

**Files:** Modify `app/api/imports.py:362` (the `except ParseError as exc` around `parse_cas_pdf_bytes`), `app/services/import_/parser.py:203` (`STAMP_DUTY_RATE`, `_attach_stamp_duty`). Tests: `tests/services/import_/`, plus one API test for Claude.

**Interfaces:** Consumes `stamp_duty_rate` from `app/services/tax/rules.py` (check first: how a rule is read for a date without a session in the parser; if the parser has none, add an optional argument `stamp_rate: Callable[[date], Decimal] | None = None` to `_attach_stamp_duty` and its callers, filled in the API layer). None means the fixed number.

- [ ] **Step 1: Failing tests**

```python
def test_unreadable_statement_is_counted(client): assert calls == [("statement-import", "parse_failed", "", "")]
def test_unknown_issuer_is_counted(client): assert calls[0][1] == "unknown_issuer"
@pytest.mark.parametrize("code", ["wrong_password", "scanned_pdf", "demat_cas"])
def test_a_users_own_mistake_is_not_counted(client, code): assert calls == []
def test_report_holds_no_personal_detail(client): assert not any(x in str(calls) for x in (NAME, PAN, FILE_NAME))
def test_rate_changes_in_the_middle_of_a_statement(): assert (before.stamp_duty, after.stamp_duty) == (Decimal("0.50"), Decimal("1.00"))
def test_without_a_rule_the_fixed_rate_is_used(): assert row.stamp_duty == Decimal("0.50")
```
- [ ] **Step 2:** `record_degraded(feature="statement-import", kind=exc.code)` only for the two codes. The user's reply does not change. The rate is the one in force on the purchase date.
- [ ] **Step 3:** Run the whole `tests/services/import_/` folder in parts. Expected: every existing test unchanged and green. Commit `RR-6, RR-7: unreadable statements are counted; stamp duty follows the tax rules`.
