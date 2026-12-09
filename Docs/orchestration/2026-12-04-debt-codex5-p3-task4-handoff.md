# Handoff: debt-codex5-p3-task4 (Codex-5: P3 Task 4, hidden metrics, duration, debt bands)
**Status:** OPEN (4 Dec 2026). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p3-yardsticks-risk-plan.md`, Task 4; rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Lane:** `batch/debt-p3-t4` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-p3-t4` (cut from `batch/debt-candidate` at `2109cb07`: P0 to P5 backend merged, so P2's `build_debt_profile` and P3's `debt_peer_stats` both exist). Never in the main checkout. **Worker:** Codex. **Committer:** Claude.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan's Task 4 and the mockups' risk card states (`Docs/orchestration/debt-mockups/FP/04-proposed-liquid-fund.html`).

## Task
Task 4 exactly as the plan states (`risk.py`, `risk_bands.py`): `band_for(metric, value, fund_class, debt_type=None, thresholds=None)` (equity unchanged; debt uses `(p33, p67)` from `debt_peer_stats`; drawdown sign flipped; no thresholds means no band, never a guess); `RiskMetricOut.hidden_reason: str | None` = `"not_meaningful_for_type"` for Sharpe and beta of `OVERNIGHT_LIQUID` and `MONEY_MARKET`; beta replaced by `modified_duration` for debt funds, read from P2's `build_debt_profile`. Write the five named tests first.
- Do not add a migration and do not touch goldens except additive keys; if a fund-page golden changes, regenerate it with the repo script and list the keys.
- Read the thresholds through P3's existing accessor; do not read the table twice.
- You cannot run async or API tests: list the ones Claude must run.

## Report
CODEX REPORT block (`wave-common-rules.md`): files changed, tests written and run, golden keys added, DRIFT, open questions. No commits.
