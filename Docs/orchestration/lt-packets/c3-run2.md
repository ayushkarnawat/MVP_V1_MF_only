# Packet B4 + B5

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-lt-c3`. **Branch:** `batch/lt-c3`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Notes for this run (they win over the task text)

1. B1 is already in this folder: `compute_holdings` is called with `allow_stale_today=True`. Keep that.
2. Another lane is changing `D/sip.py`, `D/schemas.py`, `A/investment_withdrawal.py` and `services/events/generators.py` at the same time. Do not touch them.
3. The front end already reads `member_totals` as `[{ "id": "<member id>", "value": "11001573.00" }]` or `null`. Keep these names and send the value as text.
4. Do B4 first and completely, then B5. If B4 is done and B5 is not, report PARTIAL and say so.

## Global Constraints

- Paths are under `backend/` unless they start with `Docs/`. `A/` is `app/services/analytics/`, `D/` is `app/services/dashboard/`, `T/` is `tests/services/`. Line numbers are from commit `1b0af5a3`: find the symbol by name first.
- Tests first; show that each fails for the stated reason. Then implement, run the neighbouring test files, report. Claude commits, one commit per fix, with the message given.
- Money stays exact `Decimal`, never `float`. No number that a user sees may change, except where a task says so.
- Nothing remembered outlives what the task says. No shared cache, no new dependency, no refactor beyond the task.
- No real website is called in any test. All data is invented.
- "Today" is the India date (`today_ist()` or the `today` argument already passed in).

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
