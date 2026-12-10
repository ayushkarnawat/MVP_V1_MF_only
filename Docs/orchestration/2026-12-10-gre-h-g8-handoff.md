# Handoff: gre-h-g8 (H-G8: gold review fixes and missing tests)
**Status:** OPEN (round 5). **Source:** Sonnet review of H-G4/G5/G6a/G6b (10 Dec night); Claude already fixed four items without tests (commit "fix(gre): gold exchange and redemption amounts rounded to paise..."). Rules: `2026-12-10-gre-common-rules.md` (including "Fewer blocked reports").
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f1`, branch `batch/gre-h-g8` (cut from `batch/gre`). Worker: Codex. No shell, no git. Backend only.
## Part A: tests for fixes Claude already made (do not change the fixes; write the tests)
1. `tests/services/gold/test_exchange.py`: default credit with a fractional rate (10.5 g of 22k at 7123.456 per g) succeeds and the amount is rounded half-up to paise on both sides.
2. `tests/services/gold/test_redemption.py`: proposal and confirmation succeed with fractional grams and a 3-decimal anchor price; the amount is rounded half-up to paise.
3. `tests/services/gold/test_gold_services.py`: `OVERRIDE_STALE_DAYS` (90, in `services/gold/valuation.py`): an override 91 days old gives status `stale`, 89 days gives `current`; the value is the override either way.
4. `tests/api/test_gold.py`: a dashboard with one rough entry and one ETF with no NAV still returns the footnote "Returns exclude 2 holdings without a cost (₹X L)" where X counts only the priced one.
## Part B: small fixes (test and fix in the same pass)
5. `services/gold/rough_entry.py` (about lines 174-177): refining a rough entry to zero hard-deletes the asset. If the asset has any `asset_valuations` or liability row, do not delete: close it (status `closed`, quantity zero) and keep the rows. Test both paths.
6. `api/gold.py` (about lines 407-408): `PATCH /gold/holdings/{id}` with `pledged` true or false must go through `services/gold/pledge.py` (creating or closing the liability) and never only flip the flag. Test: unpledging closes the loan.
7. `api/gold.py` (about line 367): `POST /gold/holdings` with `gold_type='etf'` or `'fund'` must check the scheme is a gold scheme (use the same gold-scheme test `services/gold/mf_gold.py` uses; reuse it) and `held_in` must match `gold_type`: 422 with a plain message otherwise.
8. `services/gold/quick_capture.py` (about line 99): a malformed band string raises `ValueError`, not `decimal.InvalidOperation`.
9. `services/gold/splits.py` (about lines 399-404): scale quantity of flows whose source is `manual` or `estimate` (both), leaving imported ledger rows untouched as today. Test with an `estimate` purchase on an ETF.
## Not in this task (owner decisions pending, do not touch)
Unknown-cost and rough gold cannot be sold; realised gains of past holdings in family tiles; invested tile net of sales.
## Report
Decisions section as usual. Report line: CODEX REPORT: H-G8.
