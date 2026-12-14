# Handoff: debt-codex2-p2-align (Codex-2: align the P2 front end with the real allocation route)
**Status:** OPEN (4 Dec 2026). **Parent plans:** `Docs/superpowers/plans/2026-12-02-debt-p2-screens-plan.md` (Tasks 11 and 12); rules `Docs/orchestration/2026-12-04-debt-common-rules.md`, `ui-common-rules-codex.md`.
**Lane:** `batch/debt-p2-align` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-p2-align` (cut from `batch/debt-candidate` at `f14e7896`). Never in the main checkout. **Worker:** Codex. **Committer:** Claude.

## Why
The real route output is now captured (`frontend/src/features/mutual-funds/fixtures/wire/asset_allocation_debt.json` and `holdings_debt.json`). It differs from the provisional types P2's front end was written against:
- `payload.debt.by_maturity` rows are `{key, label, percentage}` (no `value`, no `funds`); the types say `DebtTypeRow[]` (`value`, `funds`).
- `payload.debt.credit_funds` rows are `{scheme_id, scheme_name, debt_type, value, percentage}`; the types say `{scheme_name, debt_type, aa_or_lower_value, share_of_fund}`.
- Check every other key of `payload.debt`, `payload` (`holdings_as_of`, `nav_as_of`, `coverage`, `arbitrage_funds`) and the holdings sample (`status`, `debt_type`, `not_counted`, closed holdings) against `frontend/src/features/mutual-funds/types.ts` and list each difference.

## Task
1. Make `types.ts` (mutual-funds) match the wire samples exactly (the wire wins; list each change).
2. Make the front-end fixtures (`fixtures/debtAllocation*.ts`, `debtHoldings.ts` and any other debt fixture) derive from, or key-match, the wire files; add `test_fixture_keys_match_wire_sample` per fixture.
3. Update the components that read the changed fields (`DebtCard`, `DebtDrill`, anything under `allocation/` and `overview/` that consumes `by_maturity` or `credit_funds`) and their tests, keeping every string and test id as they are. Do not restyle; do not touch other features.
4. You cannot run vitest or tsc: Claude runs them. List every test you changed or added by name.

## Report
CODEX REPORT block: the full difference list (wire vs old type), files changed, tests changed by name, anything the real route lacks that a screen needs (a BACKEND ASK, never faked), open questions. No commits.
