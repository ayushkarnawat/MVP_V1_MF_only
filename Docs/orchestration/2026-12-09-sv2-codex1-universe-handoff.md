# Handoff: sv2-codex1-universe (Codex-1: SB-2, the universe and gates)
**Status:** OPEN (9 Dec 2026, wave 0). **Parent plan:** `Docs/superpowers/plans/2026-12-09-scorer-v2-backend-plan.md`, Task SB-2; program rules `Docs/orchestration/2026-12-09-sv2-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-sv2-universe` (worktree, branch `batch/sv2-universe`, cut from `batch/sv2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md`, `Docs/orchestration/2026-12-09-sv2-common-rules.md`, then the master plan's "Global Constraints" and the backend plan's "Working rules" and Task SB-2.

## Your task queue
Task SB-2: `backend/app/services/analytics/scorer_v2/__init__.py` and `universe.py` with `SchemeRef`, `PeerGroup`, `build_universe(db, as_of)` and the tests listed in the plan.

## What the plan leaves to you (decisions made here)
- Read `explore/peer_rule.py` (`PoolRow`, `pick_pool_rows`, `peer_flag`) and `explore/normalise.py` (`option_kind`) first and reuse them; do not re-implement the duplicate-Growth-row rule.
- Category keys are the canonical strings in `explore/benchmarks.CATEGORY_BENCHMARK`; map each scheme's category to a key with the same canonical function Explore's pool loader uses (find it in `services/explore/peer_pool.py`).
- The not-scored reason strings must be keys that already exist in `explore/score_card.NOT_SCORED_TEXT_KEYS`; add none. If one reason has no key, stop and report it under Open questions.
- `history_months` counts month-ends from the first stored NAV to `as_of`; full is 85 month-ends (84 returns). Use two bulk queries, never one per fund.
- Tests build their own small fixtures in the in-memory test database; use no real fund names.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run, Postgres-only tests for the ledger, open questions, drift found.
