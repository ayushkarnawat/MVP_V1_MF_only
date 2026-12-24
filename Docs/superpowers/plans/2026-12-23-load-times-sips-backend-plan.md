# Load Times and Stopped SIPs: Back-End Implementation Plan (Codex)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. Read `2026-12-23-load-times-sips-master-plan.md` first: its constraints, contracts and token rules apply here. Codex receives one handoff per run, cut from this file by `lt-packets/cut.py`. Steps use `- [ ]` checkboxes.

**Goal:** The same answers with far less work, one admin address for slow parts, and a SIP status worked out from each SIP's own due dates.

**Architecture:** Fixes B1 to B5 change how existing answers are reached, never what they are. B6 adds one table, one middleware and one read address. S1 and S2 replace the "count calendar months" rule by one function that follows each SIP.

**Tech Stack:** Python 3, FastAPI, SQLAlchemy, Alembic, pytest.

**Spec:** `Docs/orchestration/2026-11-17-batch-a4-load-times-investigation-report.html` (v7): Load times sections 4, 6, 7; Stopped SIPs sections 5, 6, 8, 9.

## Global Constraints

- Paths are under `backend/` unless they start with `Docs/`. `A/` is `app/services/analytics/`, `D/` is `app/services/dashboard/`, `T/` is `tests/services/`. Line numbers are from commit `1b0af5a3`: find the symbol by name first.
- Tests first; show that each fails for the stated reason. Then implement, run the neighbouring test files, report. Claude commits, one commit per fix, with the message given.
- Money stays exact `Decimal`, never `float`. No number that a user sees may change, except where a task says so.
- Nothing remembered outlives what the task says. No shared cache, no new dependency, no refactor beyond the task.
- No real website is called in any test. All data is invented.
- "Today" is the India date (`today_ist()` or the `today` argument already passed in).

## Review Focus

Marked **[RF]** in the tasks: a fund with no saved price (B1), a price that arrives for an old month (B5), two or three skipped payments and quarterly SIPs (S1, S2). RF 3 and 5 belong to the front end.

---

### Task B0: The measuring script

**Files:** Create `scripts/measure_pages.py`, `tests/scripts/test_measure_pages.py`.

**Produces:** `python scripts/measure_pages.py --base URL [--base-b URL] [--pages overview,portfolio|all] [--repeat 10] [--cold-cmd CMD] [--same] [--out FILE.json]`; `faster(a: list[float], b: list[float]) -> bool`; `same_reply(a, b) -> list[str]` (paths that differ).

- [ ] **Step 1: Failing tests**

```python
def test_faster_needs_lower_middle_and_8_of_10_pairs():
    assert faster([10]*10, [9]*10) is True
    assert faster([10]*10, [9]*7 + [11]*3) is False      # wins only 7
    assert faster([10]*10, [10]*10) is False
def test_same_reply_ignores_only_tiny_xirr_differences():
    assert same_reply({"xirr": "0.1200000000001"}, {"xirr": "0.12"}) == []
    assert same_reply({"xirr": "0.121"}, {"xirr": "0.12"}) == ["xirr"]
    assert same_reply({"value": "1.00"}, {"value": "1.01"}) == ["value"]
    assert same_reply([1, 2], [2, 1]) == ["[0]", "[1]"]   # order counts
def test_only_get_requests_and_token_never_printed(capsys): ...   # fake transport records methods; the token string is in no output
```
- [ ] **Step 2:** Implement with `httpx` (already a dependency). `PAGES` is one dictionary: page name to the GET addresses that page asks for at the start, started together, as the browser does: overview, portfolio, holdings, transactions, analytics (all sections), history, explore fund, gold, real estate, tax, home. Take the addresses from `frontend/src/features/*/api.ts`. An "xirr" difference is ignored when the key contains `xirr` and the values differ by less than `1E-9`. The token comes from the environment variable `MEASURE_TOKEN`. With `--base-b`, A and B run in turns, and `--cold-cmd` runs before every repeat. Output: a Markdown table `Page | A | B | Faster | Same data`, and the JSON file. It never sends anything but GET.
- [ ] **Step 3:** Tests pass. Commit `lt: measuring script`.

### Task B1: Use saved prices when a page is opened (LT-1)

**Files:** Modify `app/api/dashboard.py:207`; `D/aggregate.py:55`, `D/allocation.py:20`, `D/distributor_comparison.py:164` (`get_navs_on_or_before`); `A/allocation.py:40`, `A/benchmark.py:271, 376`, `A/category_ranking.py:428`, `A/fund_manager_allocation.py:121`, `A/investment_withdrawal.py:167`, `A/lookthrough.py:127`, `A/performance_ranking.py:89`, `A/ter.py:167, 174`. Test `T/dashboard/test_saved_prices.py`.

**Interfaces:** Consumes `compute_holdings(..., allow_stale_today: bool = False)` and `get_navs_on_or_before(..., allow_stale_today: bool = False)`, both exist.

- [ ] **Step 1: Failing tests** (count calls of the function in `D/nav.py` that asks `MFAPI_BASE`)

```python
def test_yesterdays_price_makes_no_outside_call(db_session): assert calls == [] and row.nav_date == YESTERDAY
def test_fund_without_any_price_is_fetched_once(db_session): assert calls == [AMFI_CODE]                      # [RF]
def test_price_site_down_page_still_answers(db_session): assert row.current_value == EXPECTED_FROM_SAVED
def test_distributor_comparison_uses_saved_prices(db_session): assert calls == []
def test_import_still_downloads(db_session): assert calls != []       # _prefetch_member_nav_history in app/api/imports.py
def test_every_page_read_says_saved_prices_are_fine():
    # reads the source of app/api, D/ and A/ with `ast`: every call of compute_holdings has allow_stale_today=True
    assert missing == []
```
- [ ] **Step 2:** Pass `allow_stale_today=True` in the 14 places. **Not** `stored_only=True`: a fund without a price must still be fetched. `D/nav.py`, the three daily jobs, `D/snapshots.py`, `D/fund_detail.py`, `A/category_ranking.py:121` and `app/api/imports.py` stay as they are.
- [ ] **Step 3:** Run the new file, `T/dashboard` and the test files of the changed `A/` modules. An existing test that expects a download on a page read gets the new expectation; list it. Commit `LT-1: pages read the prices the daily jobs saved`.

### Task B2: One fast XIRR calculator (LT-2)

**Files:** Modify `A/xirr.py`, `A/benchmark_windows.py:42-43, 210, 242, 286, 296, 346, 391, 406, 469, 478`, `scripts/xirr_caller_audit.py:136`. Delete `A/xirr_fast.py`. Create `T/analytics/xirr_cases.py`, `T/analytics/fixtures/xirr_old_answers.json`. Tests: `T/analytics/test_xirr_fast.py` (becomes `test_xirr_saved_answers.py`), `test_xirr_steep_declines.py`, `test_benchmark_windows.py`, `test_benchmark_windows_review_fixes.py`, `test_benchmark_windows_review_followups.py`, `test_benchmark_golden.py`, `xirr_reference/test_xirr_caller_dates.py`.

**Produces:** `xirr(cash_flows: list[tuple[date, Decimal]], guess: Decimal = Decimal("0.1")) -> Decimal | None` in `A/xirr.py`, the only calculator. `app/services/real_estate/loans.py` has its own `_newton_rate` for loans: not part of this.

- [ ] **Step 1: Write down the old answers, before any change.** `xirr_cases.py` yields `(name, cash_flows)`: the 25 reference cases, the steep declines, the 500 sets of `test_xirr_fast.py`, 200 invented histories of 2 to 1,800 flows from `random.Random(20261223)` using only `.random()`, and same-day buy and sell. A small script saves `{name: str(old xirr) or null}`.
- [ ] **Step 2: Failing tests**

```python
@pytest.mark.parametrize("name,flows", all_cases())
def test_same_answer_as_the_old_calculator(name, flows):
    old = SAVED[name]; new = xirr(flows)
    assert (new is None) == (old is None) and (old is None or abs(new - Decimal(old)) < Decimal("1E-9"))
def test_percentages_shown_are_equal(): ...        # every saved answer, quantized to 0.01 percent, old == new
def test_same_day_money_in_and_out_still_answers():
    assert xirr([(D1, Decimal(-5)), (D1, Decimal(5))]) == 0
def test_independent_solver_agrees(): ...           # xirr_reference/independent_xirr.py on the 25 cases, 1E-6
def test_1800_flows_are_solved_quickly():           # best of 5, on a machine at rest
    assert best < 0.05
def test_only_one_calculator_is_left():
    assert not Path("app/services/analytics/xirr_fast.py").exists()
    assert grep("xirr_fast|xirr_exact|xirr_bisect", "app", "scripts") == []
```
- [ ] **Step 3: Switch, first commit.** `xirr()` adds up the flows of the same day, then runs the code of `xirr_fast()` (18 digits, Newton, then `_bisect_rate`). A day that adds up to zero stays in the list, so the start date does not move. If fewer than two different dates are left, it uses the original list. Only the last two tests may still fail. Commit `LT-2: one fast XIRR calculator`.
- [ ] **Step 4: Remove, second commit.** Move `_newton_rate`, `_bisect_rate` and their constants into `xirr.py`, keeping the comments that explain the search range. Delete the old Newton loop, `xirr_bisect` and `xirr_fast.py`. `benchmark_windows.py` imports only `xirr`; its `solver` arguments go. Tests that call old and new keep every case and compare with the saved answers. Commit `LT-2: remove the old XIRR calculator`.
- [ ] **Step 5:** Run `T/analytics`, `T/dashboard`, `T/fund_page`, `T/gold`, `T/real_estate` and `tests/test_gre_goldens.py` in parallel parts. If any case differs by more than 9 decimals: stop, report the case, change nothing else. Then the old calculator stays.

### Task B3: Read the index history once per rebuild (LT-4)

**Files:** Modify `A/nse_indices_client.py` (`get_index_level_on_or_before` 262, `_upsert_index_history`), `A/recompute.py` (`recompute_household_analytics` 240), `A/category_ranking.py` (`compute_category_ranking`, step 3 only). Test `T/analytics/test_index_level_memory.py`.

**Produces:** `index_level_memory() -> ContextManager[None]` in `A/nse_indices_client.py`. `get_index_level_on_or_before` keeps its signature.

- [ ] **Step 1: Failing tests**

```python
def test_same_levels_as_the_database(db_session):    # trading day, weekend, before the first row, after the last row, both return types
    assert inside == outside
def test_one_question_per_index(db_session):         # 500 dates, 2 indices, count SELECTs on benchmark_index_history
    assert count == 2
def test_rows_saved_during_the_rebuild_are_seen(db_session):   # look up, _upsert_index_history an earlier day, look up again
    assert level == NEW_ROW
def test_nothing_is_remembered_afterwards(db_session): ...     # after the block a changed row is read from the database
def test_two_rebuilds_at_once_do_not_share(db_session): ...    # two asyncio tasks
```
- [ ] **Step 2:** A `ContextVar` holds `{(index, return_type): (dates, values)}` only inside the block. The first question loads all rows of that index in date order; `bisect_right` finds the level. `_upsert_index_history` drops the entry it writes to. Outside the block everything works as today. `recompute_household_analytics` runs its scopes inside the block, which covers the import rebuild and the 06:30 job.
- [ ] **Step 3: Fixed order.** The `category_ranking` list has a random order today: `compute_category_ranking` (`A/category_ranking.py:453`) loops over a `set` of scheme ids. Loop over `sorted(unique_scheme_ids)` instead; ranks and values do not change. Test in `T/analytics/test_category_ranking_order.py`: `test_funds_come_in_scheme_id_order(db_session)`, with at least five held funds given in another order.
- [ ] **Step 4:** Run the new file, `test_benchmark*.py` and the recompute tests. Commit `LT-4: read each index history once per rebuild`.

### Task B4: Member totals in the family summary (LT-5)

**Files:** Modify `app/api/portfolio.py` (`_summary` 93), `D/portfolio_summary.py:50-55`, `D/portfolio_schemas.py` (`PortfolioSummaryResponse` 44). Tests `T/dashboard/test_member_totals.py`, `tests/api/test_portfolio_member_totals.py` (for Claude to run).

**Produces:** `holdings_total(holdings: Sequence[HoldingRow]) -> Decimal` in `portfolio_summary.py`, used by `compute_portfolio_summary` too; `MemberTotalOut(id: str, value: PortfolioDecimal)`; `PortfolioSummaryResponse.member_totals: list[MemberTotalOut] | None = None`.

- [ ] **Step 1: Failing tests**

```python
@pytest.mark.parametrize("n", [1, 3, 6])
def test_member_totals_equal_the_single_member_summary(n): assert totals == {m: single_summary(m).total_value for m in members}
def test_member_without_holdings_is_zero(): assert totals[EMPTY] == Decimal("0.00")
def test_hidden_duplicate_member_is_not_listed(): assert [t.id for t in out.member_totals] == [m.id for m in out.members]
def test_fund_without_price_is_left_out_as_today(): ...
def test_totals_add_up_to_the_family_total(): assert sum(t.value for t in out.member_totals) == out.total_value
def test_single_member_summary_has_none(): assert out.member_totals is None
```
- [ ] **Step 2:** Sum the holdings that `_load_inputs` already loaded, per `household_member_id`, with `holdings_total`. No new question to the database. Commit `LT-5: family summary carries each member's total`.

### Task B5: Stop rebuilding the history on every visit (LT-6)

**Files:** Modify `D/snapshots.py` (`get_snapshots` 210). Test `T/dashboard/test_snapshot_reuse.py`.

**Produces:** `_must_rebuild(db: Session, rows: list[PortfolioSnapshot], version: int, today: date) -> bool`.

- [ ] **Step 1: Failing tests** (count `_compute_member_months` calls)

```python
def test_second_visit_same_day_writes_nothing(): assert rebuilds == 1
def test_incomplete_history_is_retried_once_the_next_day(): assert rebuilds == 2 and third_visit_same_day_rebuilds == 0
def test_new_transactions_rebuild_at_once(): ...
def test_new_month_rebuilds_at_once(): ...
def test_missing_price_that_arrives_rebuilds_at_the_next_visit(): assert not row.is_partial      # [RF] price saved by any route, same day
def test_price_for_a_later_month_does_not_rebuild(): ...   # still missing for the hollow month
def test_complete_history_is_never_rebuilt(): ...
```
- [ ] **Step 2:** Today's four conditions stay, but "any row is partial" becomes: a partial row was worked out before today (India date of `computed_at`; SQLite returns it without a zone, treat it as UTC), **or** a price it was missing is saved now. For the second part, one query: the earliest `NavHistory.date` with `nav >= 0` per fund in `missing_scheme_ids`; true if it is on or before the latest month that misses this fund. Commit `LT-6: rebuild the history only when something changed`.

### Task B6: Page speed for the admin panel (LT-12)

**Files:** Create `alembic/versions/0103_page_speed.py`, `app/models/page_speed.py`, `app/services/admin/page_speed.py`, `app/services/admin/page_speed_names.py`, `app/api/admin/page_speed.py`. Modify `app/main.py` (middleware, `lifespan`, router), `app/core` settings (`page_speed_enabled: bool = True`; `False` in `tests/conftest.py`), `app/services/export/render.py` (`run_export` 333 and the function that prints documents). Not `A/recompute.py`: Task B3 changes it at the same time. Tests `T/admin/test_page_speed.py`, `tests/api/admin/test_page_speed_api.py` (for Claude), one Postgres test for two savers at once (for the manager).

**Produces**

```python
class PageSpeed(Base):   # table page_speed; key (day, part)
    day: date; part: str; count: int; slow_count: int; total_ms: int (BigInteger); max_ms: int
class SpeedCounter:
    def add(self, part: str, ms: int, day: date) -> None
    def save(self) -> int                       # rows written; empties the counter first; never raises
class PageSpeedMiddleware:                      # plain ASGI, outermost
def record_job(part: str, ms: int) -> None      # own session, never raises
def slow_limit_ms(part: str) -> int
def week_range(week: Literal["this", "last", "4"], today: date) -> tuple[date, date]
def read_week(db: Session, week: str, today: date) -> PageSpeedOut   # the frozen contract
def names_for(part: str) -> tuple[str, str]     # (page, part)
```
- [ ] **Step 1: Failing tests**

```python
def test_a_request_adds_one_to_its_pattern(): assert row.part == "GET /household-members/{member_id}/holdings" and row.count == 1
def test_no_id_name_amount_or_search_text_is_stored(): ...      # request with a uuid in the path and ?q=Asha; none of it is in any column
def test_two_counters_add_up(): assert (row.count, row.slow_count, row.total_ms, row.max_ms) == (5, 1, 4300, 2500)
def test_limits(): assert [slow_limit_ms(p) for p in ("GET /x", "POST /imports/parse", "job:analytics_rebuild", "job:pdf_full")] == [2000, 20000, 30000, 60000]
def test_exactly_at_the_limit_is_not_slow(): ...
def test_failed_save_leaves_the_request_alone(caplog): assert response.status_code == 200 and "PAGE_SPEED_SAVE_FAILED" in caplog.text
def test_upload_time_starts_when_the_file_has_arrived(): ...    # slow receive(), fast handler: under 100 ms
def test_unknown_address_preflight_and_health_are_not_counted(): ...
def test_day_is_the_india_date(): ...                           # 19:00 UTC on 22 Dec is 23 Dec
def test_week_ranges(): assert week_range("this", date(2026,12,27)) == (date(2026,12,21), date(2026,12,27)) and week_range("last", date(2026,12,27)) == (date(2026,12,14), date(2026,12,20)) and week_range("4", date(2026,12,27)) == (date(2026,11,30), date(2026,12,27))
def test_read_week_matches_the_worked_example(): ...            # rows, order, averages rounded half up, previous seven days, null when missing
def test_empty_week(): assert out.slowest is None and out.rows == [] and out.total_requests == 0
def test_rows_older_than_90_days_go(): ...
def test_added_time_per_request_is_under_1_ms(): ...            # 2,000 calls of an empty app with and without the middleware
def test_every_name_points_to_a_real_route(): ...               # keys of PART_NAMES exist in app.routes
def test_admin_without_system_view_gets_403(client): ...
```
- [ ] **Step 2:** Middleware: note the clock when the last part of the request body has arrived (at once if there is no body), stop at `http.response.start`; the key is method + `scope["route"].path`; no route, `OPTIONS` or health check means no count. The counter lives in the process and is only touched on the event loop. A background task in `lifespan` saves it every 60 seconds in a thread, and once at shutdown. Saving is an insert that adds to the existing row on conflict (`sqlalchemy.dialects.postgresql`/`sqlite`), so three processes lose nothing. Once a day the save also deletes rows older than 90 days. With `page_speed_enabled` off, nothing is counted.
- [ ] **Step 3:** Jobs: `job:analytics_rebuild` at the end of a rebuild is added by Claude when B3 and B6 are merged, so leave it out and say so in the report; in `run_export`, only when the status is `ready`, `job:pdf_full` for all 24 sections and `job:pdf_sections` otherwise; `job:pdf_document` for the tax, What-If and journal prints.
- [ ] **Step 4:** Address `GET /admin/api/page-speed?week=` (default `this`), `require_admin("system.view")`, shaped like `app/api/admin/system.py`. `slow_parts` counts parts with `slow > 0`; `slowest` is the part with the highest average.
- [ ] **Step 5:** Names, one dictionary. `{…}` in the first column stands for the household and the single-member address; both get the same name. An address that is not listed is shown as it is, with page "Other".

| Address or job | Page | Part |
|---|---|---|
| `job:pdf_full` / `job:pdf_sections` / `job:pdf_document` | PDF reports | Full report / Selected sections / Tax and journal documents |
| `POST /imports/parse` / `POST /imports/confirm` | Statement upload | Reading the statement / Saving the statement |
| `job:analytics_rebuild` | After an import | Analytics rebuild |
| `{…}/holdings`, `/allocation`, `/sips`, `/sips/monthly`, `/cash-flow`, `/snapshots`, `/snapshots/{month}` | Mutual Funds | Holdings, Allocation, SIPs, SIPs of a month, Cash flow, Value history, Month detail |
| `GET /analytics/{scope}` | Mutual Funds | Analytics sections |
| `{…}/distributor-comparison` | Mutual Funds | Distributor comparison |
| `{…}/portfolio-summary`, `/portfolio-allocation`, `/portfolio-value-series`, `/portfolio-insights` | Portfolio | Summary, Allocation, Value over time, Insights |
| `{…}/home/summary`, `/allocation`, `/benchmarks`, `/movers`, `/news`, `/worth-a-look` | Home | Summary, Allocation, Benchmarks, Movers, News, Worth a look |
| `GET /household/search-index` | Search | Search |
| `GET /fund-page/{scheme_id}/summary`, `/insights` | Fund page | Summary, Insights |
| `GET /explore/home`, `/funds`, `/compare`, `/watchlist`, `/funds/{scheme_id}/overview`, `/returns`, `/risk` | Explore | Home, Fund list, Compare, Watchlist, Fund overview, Fund returns, Fund risk |
| the Gold and Real Estate page addresses | Gold / Real Estate | Dashboard, and one name per section heading on the page |
| `GET /journal/notes`, `/journal/timeline` | Journal | Notes, Timeline |

- [ ] **Step 6:** Migration up and down on SQLite; run `T/admin`. Commit `LT-12: record how long each part takes`.

---

# Stopped SIPs

### Task S1: Follow each SIP by its own due dates (SP-1, SP-2, SP-3, field of SP-4)

**Files:** Modify `D/sip.py`, `D/schemas.py` (`SipRow`, `SipMonthlyRow`), `A/investment_withdrawal.py:172-226`. Tests `T/dashboard/test_sip_streams.py`, `T/dashboard/test_sip.py` (five changed answers), `tests/api/test_sip_statements.py` (28 cases through the real import, for Claude).

**Attach:** Docs/orchestration/lt-reference/sip/proto.py

**Interfaces.** Everything that calls these today keeps its call: `compute_active_sips(db, ids, *, include_stopped=False, today)`, `compute_sips_for_month(db, ids, year, month, *, today)`. `sip_series` and `missed_instalments` stay for the Journal.

```python
GRACE_DAYS = 7
STOP_AFTER_MISSED = 3
@dataclass
class SipStream:
    paid: list[tuple[date, Decimal]]    # oldest first
    per_month: int = 1                  # above 1 only for a weekly or daily SIP
    frequent: bool = False
    @property
    def every(self) -> int              # months between payments
    def due(self, n: int) -> date       # n-th due date after the last payment
    def missed(self, as_of: date) -> int
def sip_streams(transactions: list[Transaction]) -> list[SipStream]
def statement_date(folio: Folio, references: dict[uuid.UUID, date], today: date) -> date
def is_stopped(stream: SipStream, units: Decimal, as_of: date) -> bool
# SipRow gains two fields that are never sent: missed: int = Field(0, exclude=True), first_missed: date | None = Field(None, exclude=True)
# SipMonthlyRow gains: expected: bool = False
```

**The rules, exactly**

1. **Statement date (SP-1):** the later of today's linked statement end (`_references`) and `folio.last_seen_as_of`. If `folio.units_check == "differs"`, `last_seen_as_of` is ignored. Neither known: `today`.
2. **Missed (SP-2):** a due date counts as missed when `due + 7 days <= statement date`. Three missed, or no units left: Stopped. A weekly or daily SIP is Stopped when its last payment is more than 30 days before the statement date.
3. **Bounced payments (SP-3):** a `REVERSAL` cancels the latest SIP payment with the same units up to 30 days before it.
4. **Following (SP-3):** within one amount (`_same_sip`), a payment joins the SIP whose due date is at most 7 days away, nearest first; otherwise it starts a new SIP. Six or more payments with a middle gap of 1 to 8 days form one weekly or daily SIP; `per_month` is its number of payments in the last 28 days.
5. **Changed amount or day (SP-3):** when one SIP ends and another starts 1 to 45 days later in the same folio, they are one SIP with the latest amount.
6. **How often:** the middle of the last six gaps, in months; monthly until there are three payments.
7. **Rows:** equal SIPs with the same last date and status are one row with `series_count`, as today.
8. **A month (SP-4):** payments found are shown. If there is none: a due date that the statement date does not cover yet (`due + 7 days > statement date`) gives one row with `expected=True`; otherwise nothing. A Stopped, weekly or daily SIP never gets an expected row.

- [ ] **Step 1: Failing unit tests** in `test_sip_streams.py`, transactions built in the test:

```python
@pytest.mark.parametrize("last,statement,stopped", [
    (date(2026,8,5), date(2026,11,11), False), (date(2026,8,5), date(2026,11,12), True),
    (date(2026,8,15), date(2026,11,22), True), (date(2026,8,28), date(2026,12,4), False), (date(2026,8,28), date(2026,12,5), True)])
def test_monthly_sip_stops_after_three_missed(last, statement, stopped): ...
def test_two_skipped_payments_never_show_as_stopped(): ...              # [RF] every day of the gap is Active
def test_three_skipped_then_paid_again_is_active_by_itself(): ...
def test_quarterly_is_active_between_payments_and_stops_on_12_jan(): ... # [RF] last paid 5 Apr 2026
def test_quarterly_with_two_payments_so_far_is_active_on_the_third_due_date(): ...
def test_payment_six_days_late_is_not_missed(): ...
def test_statement_date_uses_last_seen_unless_units_differ(): ...
def test_missing_last_seen_falls_back_to_todays_rule(): ...
def test_deleting_the_newer_import_brings_back_the_older_date(): ...
def test_equal_sips_on_5th_and_20th_are_two(): ...
def test_equal_sips_on_the_same_day_are_one_row_counted_twice(): ...
def test_debits_on_2_and_31_march_are_one_sip(): ...
def test_step_up_every_april_leaves_no_stopped_row(): ...
def test_day_moved_from_5_to_20_is_one_sip(): ...
def test_bounced_payments_do_not_count(): ...
def test_stamp_duty_paise_do_not_split_a_sip(): ...
def test_month_rows_paid_covered_expected_and_before_the_start(): ...
def test_missed_count_and_date_in_insights(): ...                         # at most 2 per active SIP; date is the first missed due date
def test_api_rows_do_not_contain_missed(): assert "missed" not in SipRow(...).model_dump()
```
- [ ] **Step 2: The 28 cases** (`tests/api/test_sip_statements.py`), today = 23 Dec 2026, statement to 20 Dec unless the artifact's section 6 says otherwise. This table is also `expected.json` (Task M-2). A = Active, S = Stopped, ×n = `series_count`, date = last payment.

| # | SIP rows | December | Journal | # | SIP rows | December | Journal |
|---|---|---|---|---|---|---|---|
| 1 | S 5 Sep | none | 0 | 15 | S 5 Nov | none | 0 |
| 2 | S 5 Aug | none | 1 | 16 | A 5 Dec | paid 5 | 1 |
| 3 | S 5 Jul | none | 1 | 17 | S ×4 24 Aug | none | 1 |
| 4 | A 5 Dec | paid 5 | 0 | 18 | A 5 Oct | none | 0 |
| 5 | S 5 May | none | 1 | 19 | A 20 Dec | paid 20 | 0 |
| 6 | S 5 May | none | 1 | 20 | A 5 Dec | paid 5 | 0 |
| 7 | A 5 Aug | expected 5 | 0 | 21 | A 25 May | expected 25 | 0 |
| 8 | A 5 Dec, S 20 Apr | paid 5 | 0 | 22 | S 5 May | none | 1 |
| 9 | A 30 Nov | expected 30 | 0 | 23 | A ×2 5 Dec | paid 5 twice | 0 |
| 10 | A 5 Dec (₹7,500) | paid 5 | 0 | 24 | A 5 Dec (₹2,500), S 5 Jun | paid 5 | 1 |
| 11 | S 5 Aug | none | 0 | 25 | A 5 Dec, S 12 Aug (₹3,000) | paid 5 | 1 |
| 12 | S 5 Sep | none | 0 | 26 | A 5 Aug | expected 5 | 0 |
| 13 | no SIP | none | 0 | 27 | A ×20 17 Dec | 13 paid | 0 |
| 14 | S 5 Aug | none | 1 | 28 | A 5 Apr | none | 0 |

The Journal column is Task S2's; until then only the first two columns are checked. The table is what the prototype with 3 payments really answered in the lab, case by case, and it was checked against the rules above. **Every file also holds a second SIP,** ₹2,000 on the 10th in another fund, not in the table: Active in all 28 cases, `expected` on 10 December in cases 7 and 26, no Journal card. Amounts in the database are the paid amount less stamp duty.

- [ ] **Step 3:** Implement. `proto.py` shows the shape; it has the limit 2, a doubled line in `every`, and `group` as a help field you may name better. `investment_withdrawal.py` reads `row.missed` and `row.first_missed` instead of counting months itself, still weighted by `series_count`.
- [ ] **Step 4:** Five tests in `test_sip.py` describe the old rule; change them exactly as the artifact's section 9 says (Stopped SIPs tab). All others stay. Run `T/dashboard`, `T/analytics/test_investment_withdrawal.py`, `T/tax`, `T/search`. Working out the SIPs of the 1,783-transaction family may take at most 20 ms longer than today.
- [ ] **Step 5:** Commits: `SP-1: use the newest statement that lists the fund`, `SP-2, SP-3: follow each SIP, Stopped after three missed payments`, `SP-4: mark expected payments`. SP-2 never goes in without SP-3.

### Task S2: The Journal agrees with the SIP card (SP-6)

**Files:** Modify `app/services/events/generators.py` (`_sip_episodes` 154, `_sip_events` 169). Tests `T/events/test_generators.py` (seven changed answers), new ones in the same file.

**Interfaces:** Consumes `sip_streams`, `statement_date`, `STOP_AFTER_MISSED`, `GRACE_DAYS` from S1.

- [ ] **Step 1: Failing tests**

```python
def test_journal_waits_for_three_whole_months_and_the_card(...):   # last paid 5 Aug: none on 30 Nov, one on 1 Dec
def test_journal_is_never_ahead_of_the_card_for_the_28th(...):     # last paid 28 Aug: none on 4 Dec, one on 5 Dec
def test_quarterly_running_writes_no_card(...): assert cards == []  # [RF]
def test_months_never_uploaded_write_no_card(...): assert cards == []       # units_check == "differs"
def test_stopped_in_an_older_statement_gets_its_card(...): assert len(cards) == 1
def test_running_the_job_twice_writes_one_card(...): ...
```
- [ ] **Step 2:** `every` is the longest interval among the folio's SIPs. The reference date is `min(today, statement_date(...))`. A new episode starts after a gap of more than `3 * every` months. A stopped card is written when `missed_instalments(last, reference) >= 3 * every`, **and** the third due date plus 7 days has passed, **and** `units_check` is not `"differs"`. The wording of the card stays and still names the first two missed months. Cards already written stay.
- [ ] **Step 3:** Seven existing tests get the new answers of the artifact's section 9; the other 31 stay unchanged. Commit `SP-6: the Journal follows the SIP card`. Now the Journal column of the 28 cases is checked too.
