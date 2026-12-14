# Handoff: debt-codex1-segregation-fmp (Codex-1: API-level segregation test and the FMP heading alias)
**Status:** OPEN (5 Dec 2026). **Parent:** wiring audit of 5 Dec on `batch/debt-candidate`; rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Lane:** `batch/debt-wire` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-wire` (fast-forwarded to `batch/debt-candidate` at `db2602c6`; plans copied into `Docs/superpowers/plans/`). Never the main checkout. **Worker:** Codex-1. **Committer:** Claude.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the debt common rules; `backend/tests/api/debt_fixture.py`, `backend/scripts/dump_wire_samples.py`, `backend/app/services/segregation.py`, `backend/tests/services/test_segregation.py`; P5 plan Tasks 2 to 5 (`2026-12-02-debt-p5-special-cases-tax-class-plan.md`).

## Part A: a route-level test that holdings rows carry the side-pocket fields
**Gap:** `status`, `segregation` and `not_counted` are tested at service level only; no real-route test shows `segregation` on the holdings dashboard response, and the debt wire fixture household has no segregated fund (the stored sample `holdings_debt.json` has none).
1. In `debt_fixture.py` add one segregated side pocket to the household (invented fund names and numbers; the main fund plus its side-pocket scheme, built the way `test_segregation.py` builds one). Do not change any existing fixture row, so every other wire sample stays byte-identical except the holdings sample(s) that now gain the pocket rows.
2. New `backend/tests/api/test_holdings_segregation_route.py` using the real `TestClient` and the fixture: assert the holdings route returns, for the pocket row, `segregation` with the fields the service sends (read `schemas.py` for the exact names, do not guess), that the main fund and the pocket costs add to the original cost, and that the pocket's gain is not 100 percent. One test also asserts `status` and `not_counted` keys are present on every row.
3. You cannot run TestClient in your sandbox: write it, run what you can (import check, collection), and list the commands Claude must run, including `python scripts/dump_wire_samples.py` to regenerate samples. Claude commits the regenerated JSON.

## Part B: the FMP heading alias
The classifier's debt heading table has `Fixed Term Plan` only. A fund filed under the older heading `Debt Scheme - Fixed Maturity Plans` still classifies as debt, fixed maturity (by name), but logs `CLASS_UNKNOWN_HEADING`. Add that heading (via `canonical_category`, as the other rows are built) to the `DebtType.FIXED_MATURITY` list in `fund_classification.py`, keep every other row as it is, and add one row to `tests/services/test_fund_classification.py` next to the existing `Fixed Term Plan` row (line 143) plus one assertion that no unknown-heading alert fires for it. Update `golden_classes.tsv` ONLY if the golden test says a row now differs, and report that row.

## Rules
Do not touch front-end files, the P0 golden except as stated, or any existing string. Any contract gap (a field the plan promises that the route does not send) goes in the report as DRIFT with both names.

## Report
CODEX REPORT block: files changed, tests written and run, commands Claude must run, DRIFT, open questions. No commits.

## Paste-ready prompt
```
You are Codex-1 on the Unifolio debt program. Work only in C:\Users\Dell\lanes\unifolio-debt-wire on branch batch/debt-wire. Read, in order: Docs/orchestration/ui-common-rules-codex.md, Docs/orchestration/wave-common-rules.md, Docs/orchestration/2026-12-04-debt-common-rules.md, then your task Docs/orchestration/2026-12-05-debt-codex1-segregation-fmp-handoff.md. Do Parts A and B only. No commits. Finish with the CODEX REPORT block.
```
