# Handoff: debt-codex4-opening-flag (Codex-4: "includes an opening balance" flag for totals and the printed XIRR)
**Status:** OPEN (5 Dec 2026). **Parent:** P5 Task 10 second part; audit `Docs/orchestration/debt-p5-approximate-audit.md`; owner decisions of 4 Dec (A3 and A5 approved, built by Antigravity when the data has a flag). Rules: `2026-12-04-debt-common-rules.md`, `wave-common-rules.md`, `ui-common-rules-codex.md`.
**Lane:** `batch/debt-p3-rt` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-p3-rt` (fast-forwarded to `batch/debt-candidate` at `cbb09cbd`). **Worker:** Codex-4. **Committer:** Claude.
**Read first:** `backend/app/services/dashboard/portfolio_schemas.py` (`PortfolioSummaryResponse`), the code that fills it, the route that returns the XIRR bundle (`XirrBundle` in `frontend/src/features/mutual-funds/types.ts` is its mirror; find its backend schema), and how `opening_lot` is decided on `HoldingRow` in `dashboard/holdings.py`.

## Why
Antigravity could not show the approximate note on the portfolio summary strip (A5) or the printed returns and XIRR table (A3) because neither response says whether an opening-balance lot is in the figures.

## Build (additive keys only)
1. `has_opening_lot: bool = False` on `PortfolioSummaryResponse` and on the XIRR bundle response. Meaning: true when any lot included in the figures (open or closed, for the member or family scope asked for) is an opening-balance lot, using the same rule that sets `opening_lot` on holdings rows. Find the one helper that decides "this lot is an opening lot" and reuse it; if there is none, extract it into one shared function used by the holdings row and these two responses (list the files touched).
2. Tests (failing first), with the synthetic data the existing dashboard tests use: `test_summary_has_opening_lot_true_when_an_opening_lot_is_held`, `..._false_without`, `test_summary_flag_covers_a_closed_opening_lot_in_lifetime_figures`, `test_xirr_bundle_flag_matches`, and one parity test that the flag equals "any row has opening_lot" for the same scope.
3. You cannot run TestClient or async tests: run what you can, and list the commands Claude must run. Claude regenerates wire samples and the front-end types.

## Rules
Backend only. Never remove or change an existing key. A scope or member filter must change the flag exactly as it changes the totals. Report DRIFT for any contract difference.

## Report
CODEX REPORT block: files, tests (red/green counts), commands for Claude, DRIFT, questions. No commits.

## Paste-ready prompt
```
You are Codex-4 on the Unifolio debt program. Work only in C:\Users\Dell\lanes\unifolio-debt-p3-rt on branch batch/debt-p3-rt. Read, in order: Docs/orchestration/ui-common-rules-codex.md, Docs/orchestration/wave-common-rules.md, Docs/orchestration/2026-12-04-debt-common-rules.md, then your task Docs/orchestration/2026-12-05-debt-codex4-opening-flag-handoff.md. Do only that task. No commits. Finish with the CODEX REPORT block.
```
