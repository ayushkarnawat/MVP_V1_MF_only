# Handoff: debt-codex3-p5-be-c (Codex-3: P5 Task 7, tax class body and lot class)
**Status:** OPEN (4 Dec 2026, wave 2). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-p5-special-cases-tax-class-plan.md`, Task 7; rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Lane:** `batch/debt-p5-be-c` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-p5-be-c` (cut from `batch/debt-p5-be-b`, which holds P0 and P5 Tasks 2 to 5, with `batch/debt-p3-be` merged in for `overrides_for`). Never in the main checkout. **Worker:** Codex. **Committer:** Claude.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan's Task 7 and `Docs/orchestration/debt-p5-finance-signoff.md` section C (the owner approved the table as the test cases on 4 Dec).

## Task
Task 7 exactly as the plan states (`tax/classes.py`: new body reading `overrides_for`, then `classify_fund(...).tax_class`; `lot_tax_class`), with these rulings:
- The existing MF tests that assert `OTHER` for the parked Decision F categories change on purpose: the owner signed those off on 4 Dec. List each changed test by name in the report.
- A fund of funds with 70% or more in debt funds (by look-through when the data exists, else the plan name, marked low confidence) is `specified` for units bought on or after 1 Apr 2023.
- `overrides_for` comes from `app/services/classifier_overrides.py` (P3 Task 9) in your lane; the classifier's `override` argument is honoured by `classify_fund` (P0 Task 8b).
- You cannot run async or API tests in your sandbox: mark which ones Claude must run.

## Report
CODEX REPORT block (`wave-common-rules.md`): files changed, tests written and run, the changed MF tests by name, open questions, drift. No commits.
