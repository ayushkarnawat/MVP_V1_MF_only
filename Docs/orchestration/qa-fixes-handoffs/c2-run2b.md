# Handoff c2-run2b: C2-3 now (the manager's data check only decides data, not code)

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c2`. **Branch:** `batch/q-c2-money-be` (reuse). Rules as in `c2-run2.md`. Claude overrides the "starts after the manager checks the stored 24k rows" line: the code rules below are correct whatever the stored rows say; whether the stored rows are wrong is a separate data task for the manager.

**C2-3, rules to implement** (in the gold benchmark/performance code you found: `benchmark._rate`, the `this_month` field and the `GoldSameMoney` producer):
- `_rate(date)` returns the latest rate on or before that date **within a 7-day freshness window**; no row inside the window returns "unavailable" (never an older rate from months back).
- The this-month line carries `direction` ("up" or "down") and an **absolute** `amount`; never a negative amount (the old text read "up -₹1,981").
- `one_year_pct` is null when fewer than 365 days of rates exist; never compute a "1 year" figure from a shorter history.
- Produce the frozen `GoldSameMoney` payload fields (`backend/app/schemas/qa_fixes.py`, `ContractDGoldStamp`) from these.
Tests (the names in `c2-run2.md`): `test_direction_down_when_value_falls`, `test_amount_is_absolute`, `test_rate_lookup_respects_freshness_window`, `test_one_year_pct_null_under_365_days` and its siblings.

**Reference test source:** it is not in git on your branch. Open `C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\qa-synthetic-2026-12-15\gold-re\test_qa_gold_re.py` read-only for the synthetic inputs; copy ideas, not the file. C2-7 (stamp duty) is still NOT STARTED.
