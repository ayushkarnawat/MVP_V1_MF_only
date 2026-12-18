---
artifact: prd
version: "1.0"
created: 2026-12-18
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic 0099)"
product: Unifolio
module: Fund Scorer V2
type: retrospective
---

# PRD-11: Fund Scorer V2

> **Retrospective PRD (written 18 Dec 2026 from the built system).** This module was built from decision documents and plans before a PRD of this number existed. This file records what is built and the rules it follows, and points to the original design material. It does not invent requirements; anything not confirmed in code is listed under Open questions.

## Purpose
Give every mutual fund in scope one score that is Unifolio's own, comparable within its peer group, recomputed monthly, and explainable component by component.

## Users
Investors viewing a fund on Explore or the Individual Fund page; Home and Insights readers (band-drop card); PDF report readers; admin reviewers (Scorer review).

## Scope (built)
- Seven components and weights (`backend/app/services/explore/score_config.py`): rolling median return 20, hit rate against benchmark 15, up/down capture 25, information ratio 10, Sortino 15, valuation (P/E) 10, TER 5. Total 100.
- Bands: Excellent 80 and above, Good 65, Average 50, Below Average 35, Weak below 35. Score shown to one decimal.
- Peer rules: fewer than 6 peers means no score and no rank; 6 to 9 peers is flagged; peer groups are never merged. Full-history funds only; one row per fund and plan. Sectoral is one flagged pool. IDCW plans use their Growth twin. Funds out of scope show "Not scored yet".
- One metric library (`backend/app/services/metrics/library.py`) and one dated 91-day T-bill series as the risk-free rate across the app.
- Monthly job `scorer-v2-monthly` (22nd, 08:00 IST) writes `fund_score_v2`. A price gap in a later month keeps the previous score shown as "Being reviewed".
- Admin Scorer review: held scores can be published or kept, with a reason (`/admin/api/scorer-v2/held`, `/publish`, `/keep`; permission `scorer.review`).
- Where it shows: Explore fund pages, Individual Fund page, Home band-drop card, Insights, and the "Fund scores" section of the PDF export.

## Out of scope / deferred
Portfolio-level score (rejected, O3). Shadow period running V1 beside V2 (rejected, O10). The feature-parity "Mutual Fund Ranking" composite from the analytics PDF (attribute 09) was not built as decided; the reason is not recorded.

## User flows
Open a fund: score card shows band, score and the seven component bars, with a methodology link (`GET /score/methodology`). Fund with missing data: card shows which component is `DATA_INCOMPLETE`.

## Functional requirements
FR-1 score = weighted sum of the seven components, each scaled 0 to 100 against peers. FR-2 a missing component counts as 50 and carries a `DATA_INCOMPLETE:<component>` flag; weights are never re-spread. FR-3 a fund missing more than 25% of the weight is not scored. FR-4 results are stored, not recomputed per read. FR-5 visibility is controlled by the runtime flag `explore.score_visible`.

## Business rules
Money and ratios are `Decimal`. V1 (Return 45, Risk 30, Consistency 25 with TER adjustment) is retired: `fund_scores` and cached composite rankings were dropped by migration `0097`; the V1 code and screens were deleted in the same release. Band words are to be reviewed by counsel before commercial launch.

## Data
Tables `fund_score_v2` (migrations 0079, 0084), `scheme_facts`, `explore_fund_metrics`, `stock_valuation_monthly`, `fund_pe_monthly`, `index_pe_monthly`. Routes: `GET /funds/{scheme_id}/score`, `GET /score/methodology`, `/admin/api/scorer-v2/*` (`Docs/API-Reference.md`).

## Edge cases
New funds without full history; funds whose benchmark has no history; plans with no Growth twin; a month with a price gap; fewer than 6 peers.

## Non-functional notes
The monthly job reads the stored metrics; runtime depends on the Explore metrics job having run first (`Docs/Background-Jobs-Reference.md`).

## Code map
`backend/app/services/analytics/scorer_v2/`, `backend/app/services/explore/{score_config,score_math,score_card}.py`, `backend/app/api/explore_score.py`, `backend/app/api/admin/scorer_v2.py`, `backend/scripts/jobs/scorer_v2_monthly.py`, `frontend/src/features/fund-scores/`.

## Test coverage pointers
`backend/tests/test_no_legacy_scorer.py` (V1 is gone), `frontend/src/features/no-legacy-scorer.guard.test.ts`, scorer tests under `backend/tests/`.

## Open questions
Whether `explore.score_visible` is on in any environment (a runtime setting, not in the repository). Counsel review of band wording. Why attribute 09 was dropped.

## References
`Docs/adr/ADR-018-Fund-Scorer-V2-Replaces-V1.md`; `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md`; `Docs/Scorer-V2/00-RESUME-HERE.md`; `Docs/Scorer-Methodology-Unifolio.md` (describes V1; historical).
