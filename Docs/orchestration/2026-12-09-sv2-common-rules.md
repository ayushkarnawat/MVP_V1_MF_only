# Scorer V2 program: common rules for every worker (9 Dec 2026)

Read after `ui-common-rules-codex.md`, `wave-common-rules.md` and `2026-12-07-explore-common-rules.md` (those three apply in full; this file only adds and overrides; `wave-common-rules.md` wins where they differ). The plan file wins over a handoff; the Scorer V2 decisions file wins over a plan. Program map: `Docs/superpowers/plans/2026-12-09-scorer-v2-master-plan.md`; lanes: `Docs/orchestration/2026-12-09-sv2-lane-board.md`.

- **Base:** every lane is cut from `batch/sv2`, which is the tag `explore-rc` (`9878e4b5`, Alembic head **0083**) plus the Scorer V2 docs. Migrations are additive and **unnumbered**: file `<lane>_<what>.py`, `down_revision = "0083"`, comment `# NUMBERED AT MERGE`; Claude numbers them in merge order from `Docs/orchestration/mf-migration-ledger.md`.
- **Claude commits; you never do.** The plan's "commit" steps are Claude's. You never commit, push, merge, stash, reset or check out. (This overrides the commit steps written in `2026-12-09-scorer-v2-backend-plan.md`.)
- **No skills, no sandbox git:** ignore the "REQUIRED SUB-SKILL" line at the top of the plans; it is for Claude.
- **No second copy of any formula.** The scorer package imports the metric library, the weights and bands, the peer rule and the benchmark map from where Explore built them. A formula missing from the library: add it to `backend/app/services/metrics/library.py` with its own test and say so in the report.
- **Nothing computes a score outside `scorer-v2-monthly`.** Never touch `fund_scores` or V1 (`scorer.py`, `fund_page/score.py`) until the retirement task; they stay live and green.
- **Names verified in `explore-rc` (use these; a name missing from the code: stop and report, never invent):**

| What | Where | Names |
|---|---|---|
| Metric library | `backend/app/services/metrics/library.py` | `rolling_returns`, `recency_weights`, `weighted_median`, `hit_rate`, `capture`, `capture_ratio`, `information_ratio`, `monthly_rate`, `sortino`, `alpha`, `beta`, `r_squared`, `max_drawdown`, `percentile_average_rank`, `pe_score`; constants `HALF_LIFE_MONTHS`, `PE_SAFE`, `PE_ZERO`, `MIN_DOWN_MONTHS`, `CAPTURE_BOUNDS` |
| Weights, bands, neutral | `backend/app/services/explore/score_config.py` | `COMPONENT_KEYS`, `WEIGHTS`, `BAR_KEYS`, `NEUTRAL`, `MAX_MISSING_WEIGHT`, `BAND_FLOORS`, `BAND_LOWEST`, `METHODOLOGY_VERSION`; `explore/score_math.py`: `combine(components) -> ScoreResult` (keys `median hit capture ir sortino pe ter`, flags `DATA_INCOMPLETE:<key>`, 25% rule inside), `band_for(score)`, `rank_scores(scores)` (competition ranks, ties share the best rank) |def band_for"` (the Explore tests import them) |
| Peer rule | `backend/app/services/explore/peer_rule.py` | `peer_flag(n_funds, *, db, on) -> PeerFlag`, `PoolRow`, `pick_pool_rows` |
| Benchmarks, TER gap | `backend/app/services/explore/benchmarks.py` | `CATEGORY_BENCHMARK` (keys like `"Equity Scheme - Large Cap Fund"`), `BenchmarkRef`, `benchmark_for`, `ter_gap_bps` |
| Option kind | `backend/app/services/explore/normalise.py` | `option_kind(scheme_name, option_text)` |
| Risk-free | `backend/app/services/analytics/risk_free.py` | `risk_free_for_period(db, start, end)`, `risk_free_latest` |
| Score card service | `backend/app/services/explore/score_card.py`, `backend/app/api/explore_score.py` | `score_card`, `NOT_SCORED_TEXT_KEYS`, `ScoreCard`, `ScoreBar`, `Unavailable` |
| Tables | migrations 0079, 0081; models in `backend/app/models/reference.py` | `FundScoreV2`, stock, fund and index monthly P/E tables, `ExploreFundMetrics` |
| Spec fixture | `backend/tests/services/metrics/spec_9_4_fixture.py` | Pratik's section 9.4 example (Nippon 77.7, DSP 84.2) |

- **Owner decisions (9 Dec):** one combined staging deploy at the end, run by the manager's Claude; nothing is deployed per wave; the staging guide is written only on the owner's word. Any new on-screen sentence not in the approved list (decisions section 12) is listed in your report; the owner approves it before merge.
- **Report:** end with the CODEX REPORT block from `wave-common-rules.md`; under 25 lines; Postgres-only and TestClient tests go under `For Claude to run:`.
- **Decide and report, do not stop, on a plan-versus-code conflict (added 9 Dec after SB-3 and SB-14 blocked on avoidable stops).** When the plan or handoff names a function and the function behaves differently from the plan, or the task needs something small that does not exist: follow `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` (it wins), make the smallest change that satisfies it, add it to the report under `Decisions` (what the code did, what you did, why), and carry on. **Stop only** when a public payload, a table, or something the plan names as untouchable would change, or when two owner decisions contradict each other. A new small function in a shared file (for example `risk_free.py`) is allowed when the decisions file requires different behaviour than the existing one: add it beside the old one, never change the old one's behaviour, give it its own test.
- **If a prerequisite does not exist (for example the MF Central resolver, which is on hold):** write the tests and code for the part that does exist, list the rest under `Not built because`, and report DONE with that note. A missing part of an on-hold plan is not a block.
- **Docs location:** the foundational docs (PRDs, schema, ADRs) are under `Docs/PRDs/`, not the `Docs/` root; read them there.
