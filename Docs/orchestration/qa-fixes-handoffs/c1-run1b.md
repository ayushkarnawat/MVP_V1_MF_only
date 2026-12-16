# Handoff c1-run1b: finish the four tasks run 1 could not complete

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c1`. **Branch:** `batch/q-c1-scorer-be` (reuse the folder; run 1's work is committed). Rules as in `c1-run1.md`. Claude decided the four open questions; they are final.

**C1-2 (finish):** you may edit `backend/tests/services/analytics/scorer_v2/test_inputs.py`. Update `test_ter_is_month_t` to the new rule (latest non-null TER on or before the score date, `stale=True` when older than the score month). Do not change anything else in that file.

**C1-3 (decision):** do not change which rows the admin review lists. Add `incomplete_reason` to the rows it already lists (HELD rows): one of `pe_missing_month:<YYYY-MM>`, `equity_coverage_below_60`, `ter_missing`, or null, derived from the row's `held_reason` and flags. Test file `test_admin_scorer_incomplete_reasons.py`, one test per reason.

**C1-5 (decision):** you may edit `backend/app/services/explore/score_math.py` (the ranking lives there) and update the existing rounded-rank test expectations to full-precision ranks. Make `test_rank_full_precision.py` pass. Ties at full precision share a rank and the next rank skips.

**C1-6 (decision, Contract A is additive):** do not reshape the live card. Contract A in `backend/app/schemas/qa_fixes.py` is a normalised alternative shape that the front end also accepts; the live API stays the existing `ScoreCard` model. Add to the live `ScoreCard` two fields: `not_scored_reason: NotScoredReason | None = None` and `show_disclaimer: bool = True`. Keep `state`, `reason`, `text_key` unchanged. Add `not_scored_group(category: str | None, reason: str | None) -> NotScoredReason | None` in `score_card.py` and fill the two fields in `score_card()`:
- `reason` `plan_unknown`, `small_group`, `history_under_3_years` map to the same-named code; `no_published_score` maps to `data_missing`; `out_of_scope` maps by the category string: contains "Liquid" -> `liquid`; "Arbitrage" -> `arbitrage`; "Index" or "ETF" -> `index`; "Sectoral" or "Thematic" -> `sectoral_thematic`; "Solution Oriented" -> `solution_oriented`; "FoF" or "Fund of Funds" -> `fund_of_funds`; other "Hybrid" -> `hybrid`; other "Debt" -> `debt`; else `data_missing`. Check the real `sebi_category` strings in the code or tests first and use them.
- `show_disclaimer` is false when `not_scored_reason` is one of the eight permanent reasons (`debt, liquid, arbitrage, index, sectoral_thematic, hybrid, solution_oriented, fund_of_funds`), else true.
- Tests: `test_not_scored_reason_codes.py` (parametrised, as in the task C1-6 text) and `test_permanent_reasons_have_show_disclaimer_false`. Existing explore card tests must still pass.

**Report:** the CODEX REPORT block, same format. "For Claude to run": every API test you touched.
