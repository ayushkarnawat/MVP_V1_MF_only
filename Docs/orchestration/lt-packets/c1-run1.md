# Packet B0

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-lt-c1`. **Branch:** `batch/lt-c1`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Notes for this run (they win over the task text)

- The addresses each page asks for: read `frontend/src/features/*/api.ts` (reading is allowed, changing is not). If you cannot see from the code which calls a page makes when it opens, take the calls its main page component starts at once.
- The scope of `/analytics/{scope}` and member ids come from the server: the script first asks for the member list and one fund the household holds, then fills the patterns.
- `--same` compares each reply of `--base` with the same reply of `--base-b`; it needs `--base-b` and says so if it is missing.
- An address that answers with an error is shown in the table as its status code, never as a time, and never counts as faster.
- Only the standard library and `httpx`.

## Global Constraints

- Paths are under `backend/` unless they start with `Docs/`. `A/` is `app/services/analytics/`, `D/` is `app/services/dashboard/`, `T/` is `tests/services/`. Line numbers are from commit `1b0af5a3`: find the symbol by name first.
- Tests first; show that each fails for the stated reason. Then implement, run the neighbouring test files, report. Claude commits, one commit per fix, with the message given.
- Money stays exact `Decimal`, never `float`. No number that a user sees may change, except where a task says so.
- Nothing remembered outlives what the task says. No shared cache, no new dependency, no refactor beyond the task.
- No real website is called in any test. All data is invented.
- "Today" is the India date (`today_ist()` or the `today` argument already passed in).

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
