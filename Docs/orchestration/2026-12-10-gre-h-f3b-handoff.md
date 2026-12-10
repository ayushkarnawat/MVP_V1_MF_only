# H-F3b: asset services fixes after the Sonnet review (backend, Codex)

**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f1`, branch `batch/gre-h-f3b` (cut from `batch/gre`).
**Read first:** `2026-12-10-gre-common-rules.md`, the H-F3 files in `backend/app/services/assets/` and `backend/tests/services/assets/test_services.py`, spec 2.2, 2.3, 12.A.1, 12.F.5.
**Task queue: that one task.** Tests first (add to `test_services.py`), then the fix. Claude runs pytest; you run nothing.

## Fixes (owner decision on 1: charges count as money paid)
1. **Charges in XIRR.** A purchase outflow is `amount + charges` (charges default 0). Applies to every outflow kind that carries charges; sale/redemption inflows are `amount - charges`. Test: amount 100000 + charges 3000 gives a lower XIRR than amount alone.
2. **Family XIRR per holding.** `family_xirr` excludes any asset that cannot show an XIRR (no valuation, flow after valuation, purchase span under 365 days, stale valuation, past asset with no exit flow) and computes from the rest. Return None only when no asset qualifies. Return which asset ids were excluded and why (a small typed result field), so the UI can say "n holdings not counted".
3. **Valuation staleness.** A terminal valuation older than the settings limit hides that asset's XIRR. Read the limit from `app_settings` through the existing helper (key already in `KNOWN_SETTING_KEYS` from H-F2; if no key fits, STOP and report, do not invent one). Test both sides of the boundary.
4. **Valuation ordering.** `latest` ties break on `created_at`, then an insertion sequence, not the random uuid. Reject a future-dated `as_of` (later than today in IST) with a clear error.
5. **Owner shares.** Service rule: owner rows for an asset sum to exactly 100 (Decimal). Enforce in the owner-writing service and on read in the XIRR weighting (an asset whose shares do not sum to 100 is excluded with reason `owner_shares_invalid`).
6. **Lots.** Same-day lots tie-break on `created_at` then sequence. Lots with zero quantity are rejected.
7. **`add_flow`.** Reject a purchase/sale with no quantity where the asset kind needs one (gold, units); allow zero-amount flows of kind `bonus` only; reject `flow_date` before `acquired_on`.
8. **Liabilities.** Add `latest_balance(db, liability_id, on=None)` with the same ordering rule as valuations.

## What the plan leaves to you
Decide and report: names of the result type fields, error classes (reuse existing ones where present).

Report line: CODEX REPORT: H-F3b.
