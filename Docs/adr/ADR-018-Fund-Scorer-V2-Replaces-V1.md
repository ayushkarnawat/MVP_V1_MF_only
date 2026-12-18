# ADR-018: Fund Scorer V2 (seven components, monthly) replaces Scorer V1

**Status:** Accepted. V1 retired in code by migration 0097. V2 results are visible only when the flag `explore.score_visible` is on; whether it is on in any environment is a runtime setting (not recorded in the repository).
**Date decided:** V1 on 13 Aug 2026; V2 spec locked 3 Dec 2026 (owner decisions O1 to O10); V1 retirement timing 9 Dec 2026; retirement code renumbered 0097 on 14 Dec 2026.
**Deciders:** Owner, Claude; weights corrected by Pratik (domain adviser) on 3 Dec 2026.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
V1 (13 Aug 2026) scored each held fund Return 45% / Risk 30% / Consistency 25% with a TER adjustment, tiers 1 to 5, recomputed per read. The owner's hard requirement was a score that is Unifolio's own. A ten-component methodology document existed but did not match V1 (disagreement noted 20 Oct 2026). The v2.0 developer specification (Nov 2026) defined a seven-component score.

## Decision
1. **Components and weights** (`backend/app/services/explore/score_config.py`): rolling median return 20, hit rate against benchmark 15, up/down capture 25, information ratio 10, Sortino 15, valuation (P/E) 10, TER 5 (total 100). The spec's own weights summed to 90; the domain adviser raised Sortino to 15 and P/E to 10 (3 Dec).
2. **Bands:** Excellent 80 and above, Good 65, Average 50, Below Average 35, Weak below; score shown to one decimal.
3. **Missing data:** a missing component is 50 with a `DATA_INCOMPLETE:<component>` flag; weights are never re-spread; a fund missing more than 25% of the weight is not scored.
4. **Peers:** one rule everywhere: fewer than 6 peers means no score and no rank; 6 to 9 is flagged; groups are never merged. Full-history funds only; one row per fund and plan. Sectoral is one flagged pool (O7). IDCW plans use the Growth twin (O4). Funds out of scope show "Not scored yet" (O1).
5. **One metric library** (`backend/app/services/metrics/library.py`) is used by every screen (O2); one dated 91-day T-bill series is the risk-free rate for the whole app (O8, `tbill-series-daily` job).
6. **Fund level only**, no portfolio roll-up (O3). Shown on Explore fund pages, in Home (band-drop card) and Insights, and in the PDF export ("Fund scores" section).
7. **Monthly job** `scorer-v2-monthly` on the 22nd at 08:00 IST (`scripts/jobs/scorer_v2_monthly.py`) writes `fund_score_v2` (migration 0079, hold columns 0084). A price gap in a later month keeps last month's score as "Being reviewed". Admin Scorer review (QA holds, confirm with a reason) exists behind permission `scorer.review`.
8. **V1 retired, no shadow period** (O10): migration 0097 drops `fund_scores` and cached composite rankings and the V1 code and screens were deleted in the same release. The V1 rule of "full FR-7 breakdown recomputed, never persisted" no longer applies; V2 stores its components.
9. **Legal:** band words are reviewed by counsel before commercial launch (O6); the owner signed the staging gate.

## Alternatives considered
Shadow period running V1 and V2 together: rejected (O10). Portfolio-level score: rejected (O3). Morningstar-style 3/5/10-year weighting: rejected for V1 on 13 Aug (score must be the product's own).

## Consequences
Attribute 09 "Mutual Fund Ranking" (PDF 5-factor formula, 6 Oct 2026) was decided as a feature separate from the Scorer. The code later dropped the composite ranking (migration 0048) and 0097 drops cached composite rankings; why the attribute-09 composite was not built as decided is not recorded. The older document `Docs/Scorer-Methodology-Unifolio.md` describes V1 and is historical.

## Not recorded
Whether `explore.score_visible` is on in staging or any production environment.

## Evidence
`Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md`; `decisions.md` 13 Aug, 6 Oct, 20 Oct, 3 Dec, 9 Dec 2026; migrations 0079, 0084, 0097; `backend/app/services/explore/{score_config,score_math,score_card}.py`; `backend/app/api/admin/scorer_v2.py`.
