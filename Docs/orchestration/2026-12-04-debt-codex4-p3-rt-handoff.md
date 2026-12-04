# Handoff: debt-codex4-p3-rt (Codex-4: P3 Task 11, front-end foundation, wire samples and red tests)
**Status:** OPEN (4 Dec 2026). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p3-yardsticks-risk-plan.md`, Task 11; rules `Docs/orchestration/2026-12-04-debt-common-rules.md`; front-end rules `ui-common-rules-codex.md`.
**Lane:** `batch/debt-p3-rt` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-p3-rt` (cut from `batch/debt-candidate` at `f14e7896`: every debt lane merged and the 22 real-route wire samples exist). Never in the main checkout. **Worker:** Codex. **Committer:** Claude.
**Read first:** the plan's Task 11 (strings, test names and test ids are verbatim there), mockups `Docs/orchestration/debt-mockups/FP/` and `DA/`.

## Task
Task 11 as the plan states: types, copy keys, API functions (paths must pass `python backend/scripts/check_wire.py`), fixtures and the red tests. **Fixtures import the committed wire samples** under `frontend/src/features/*/fixtures/wire/` (individual-fund `corporate_/liquid_/gilt_` performance, risk, composition; admin `classes_changed.json`, `class_overrides.json`, `today_debt.json`); invent no shape. `test_fixture_keys_match_wire_sample` per fixture compares key sets with the wire file.
Rulings:
- **Risk card hidden reason:** the real risk route today has `beta_reason` and `sharpe.{value,band,tone}` but no Sharpe hiding field; Task 4 (Codex-5, running) adds `hidden_reason`. Write the Sharpe-hiding red test against the field name `sharpe.hidden_reason` ("not_meaningful_for_type") and mark it `it.todo` with a comment until Claude regenerates `liquid_risk.json`; every other test is written live.
- **Small peer group:** the wire sample carries `peer_median.state` ("shown", "small", "hidden") and `hidden_reason`; the chip text is a copy key, the state comes from the data.
- Types follow the wire files exactly (names, nullability); where the plan's wording differs from a wire key, the wire key wins and you list the difference as DRIFT.
- You cannot run vitest: Claude runs it. Run what you can (`tsc` is not available to you either); say so.

## Report
CODEX REPORT block (`wave-common-rules.md`): files changed, tests written (all red, named), the DRIFT list, fixtures vs wire key check, open questions. No commits.
