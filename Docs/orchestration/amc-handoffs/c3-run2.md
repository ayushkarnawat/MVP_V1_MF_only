# Handoff c3-run2: Hold scores when most expense ratios are missing

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c3`. **Branch:** `batch/amc-r2-c3` (reused). **Base:** c3-run1, merged and committed by Claude.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R2-7`. Do not read the rest of the plan or the artifact. Skip the commit step.

**Checked by Claude, so you need not look it up**
- `scorer_v2/inputs.py` already falls back to an older expense ratio and marks it `stale` when it is older than the score month. `_latest_ters(db, scheme_ids, score_date)` returns `TerValue(value, month, stale)`. A fund counts as covered when it has one and it is not stale.
- "Ranked funds" are the schemes in the `full` pools of the groups from `build_universe`; a group flagged `not_ranked` does not count.
- The hold sits next to the `risk_free_missing` path in `run()`: an empty `WriteSummary`, a rollback and exit code 1. `SCORER_V2_ALERT` already e-mails, so no new alert token is needed.
- The limit is "fewer than half", so exactly 50% writes. No universe at all (zero ranked funds) keeps today's behaviour.
- `--dry-run` prints `ter_share` in its report and never holds.

- The sample funds in `tests/scripts/test_scorer_v2_monthly.py` and `tests/functional_postgres/test_scorer_v2_monthly.py` may have no expense ratio, so the new hold would stop them. Give the shared sample a fresh ratio for each ranked fund; keep every assertion.

**Neighbouring tests to run:** `tests/scripts/test_scorer_v2_monthly.py`, `tests/core/test_inputs_ter_fallback.py`. For Claude to run: `tests/functional_postgres/test_scorer_v2_monthly.py`.
**Most important to get right:** on a hold nothing at all is written and last month's scores stay published.
