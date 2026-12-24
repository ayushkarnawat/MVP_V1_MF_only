# Packet B6

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-lt-c3`. **Branch:** `batch/lt-c3`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Global Constraints

- Paths are under `backend/` unless they start with `Docs/`. `A/` is `app/services/analytics/`, `D/` is `app/services/dashboard/`, `T/` is `tests/services/`. Line numbers are from commit `1b0af5a3`: find the symbol by name first.
- Tests first; show that each fails for the stated reason. Then implement, run the neighbouring test files, report. Claude commits, one commit per fix, with the message given.
- Money stays exact `Decimal`, never `float`. No number that a user sees may change, except where a task says so.
- Nothing remembered outlives what the task says. No shared cache, no new dependency, no refactor beyond the task.
- No real website is called in any test. All data is invented.
- "Today" is the India date (`today_ist()` or the `today` argument already passed in).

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
