# Packet B1 + B3

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-lt-c1`. **Branch:** `batch/lt-c1`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Global Constraints

- Paths are under `backend/` unless they start with `Docs/`. `A/` is `app/services/analytics/`, `D/` is `app/services/dashboard/`, `T/` is `tests/services/`. Line numbers are from commit `1b0af5a3`: find the symbol by name first.
- Tests first; show that each fails for the stated reason. Then implement, run the neighbouring test files, report. Claude commits, one commit per fix, with the message given.
- Money stays exact `Decimal`, never `float`. No number that a user sees may change, except where a task says so.
- Nothing remembered outlives what the task says. No shared cache, no new dependency, no refactor beyond the task.
- No real website is called in any test. All data is invented.
- "Today" is the India date (`today_ist()` or the `today` argument already passed in).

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
