# Handoff: sv2-codex2-inputs (Codex-2: SB-3, the inputs loader)
**Status:** OPEN (9 Dec 2026, wave 0). **Parent plan:** `Docs/superpowers/plans/2026-12-09-scorer-v2-backend-plan.md`, Task SB-3; program rules `Docs/orchestration/2026-12-09-sv2-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-sv2-inputs` (worktree, branch `batch/sv2-inputs`, cut from `batch/sv2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/orchestration/2026-12-09-sv2-common-rules.md`, then the master plan's "Global Constraints" and the backend plan's "Working rules" and Task SB-3.

## Your task queue
Task SB-3: `backend/app/services/analytics/scorer_v2/inputs.py` with `SeriesBundle` and `load_inputs(db, group, as_of)` and the tests listed in the plan.

## What the plan leaves to you (decisions made here)
- **Dependency:** `PeerGroup` and `SchemeRef` come from SB-2 (lane `universe`, written in parallel). Do not wait: define them locally as a minimal stand-in in your test file only, with the exact fields in the plan (`SchemeRef(scheme_id, amfi_code, plan_type, history_months)`, `PeerGroup(category_key, plan_type, full, provisional, flag, not_scored)`); `inputs.py` imports them from `scorer_v2/universe.py` under `TYPE_CHECKING` only, so the two lanes merge cleanly.
- Decision D-SB1: a month-end NAV is the last NAV on or before the month's last calendar day and no more than 7 days older, else `None`. If an existing month-end helper in `backend/app/services/analytics/` already defines this, use it and report which.
- Month-ends: 85 ending at `as_of` (the last day of the latest complete month). Benchmark series comes from the TRI table via the registry key in `explore/benchmarks.CATEGORY_BENCHMARK`; never the price index.
- Risk-free: call `risk_free_for_period(db, start, end)` and take its annual figure; when it has none, `rf_annual` is `None`. Never fall back to `settings.risk_free_rate` (6.5%); a test asserts this.
- P/E: read the monthly fund and index P/E tables from migration 0081 (find their model names in `models/reference.py`); the 3-month mean needs all three month-ends, else `None`.
- TER: total TER for the month of `as_of` from `scheme_ter`, not the latest.
- Bulk queries per group; a test asserts the query count does not grow with the number of funds.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run, Postgres-only tests for the ledger, open questions, drift found.

## Resolution of your 9 Dec block (read this; it replaces the risk-free bullet above)
You were right: `risk_free_for_period` averages daily observations and falls back to the 6.5% setting, which the decisions file forbids for V2. Do this instead: **add** `risk_free_month_end_mean(db: Session, month_ends: Sequence[date]) -> Decimal | None` to `backend/app/services/analytics/risk_free.py`, beside the old functions (do not change them). It takes, for each month-end, the last stored `tbill_91d` yield on or before that date (percent, via `_series_query`), averages those yields over all given month-ends, converts the mean to an effective annual rate `(1 + y/100 * 91/365) ** (365/91) - 1` (y in percent), and returns it as a `Decimal` fraction. It returns `None` when the series has no value on or before the first month-end, and never reads `settings.risk_free_rate`. Tests (in `backend/tests/services/analytics/test_risk_free_month_end_mean.py`): `test_mean_of_month_end_yields_then_effective_annual` (yields 6.0 and 7.0 give a mean of 6.5; assert the converted value to 6 decimals), `test_uses_last_value_on_or_before_month_end`, `test_none_when_no_value_before_first_month_end`, `test_ignores_config_fallback`. `load_inputs` calls it for `rf_annual` (85 month-ends for the full window; the provisional pass takes the last 37 from the same bundle in SB-5, so expose `month_ends`). Then do the rest of SB-3 as written.
