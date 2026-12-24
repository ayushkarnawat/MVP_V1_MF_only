# Packet B2

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-lt-c2`. **Branch:** `batch/lt-c2`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Global Constraints

- Paths are under `backend/` unless they start with `Docs/`. `A/` is `app/services/analytics/`, `D/` is `app/services/dashboard/`, `T/` is `tests/services/`. Line numbers are from commit `1b0af5a3`: find the symbol by name first.
- Tests first; show that each fails for the stated reason. Then implement, run the neighbouring test files, report. Claude commits, one commit per fix, with the message given.
- Money stays exact `Decimal`, never `float`. No number that a user sees may change, except where a task says so.
- Nothing remembered outlives what the task says. No shared cache, no new dependency, no refactor beyond the task.
- No real website is called in any test. All data is invented.
- "Today" is the India date (`today_ist()` or the `today` argument already passed in).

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
