# H-R5b: loan, rent, yield engine fixes after the Sonnet review (backend, Codex)

**Work in:** `C:\Users\Dell\lanes\unifolio-gre-r2`, branch `batch/gre-h-r5b` (cut from `batch/gre`).
**Read first:** `2026-12-10-gre-common-rules.md`, `backend/app/services/real_estate/{loans,rent,returns}.py` and their tests, spec 12.C and section 5/6.5.
**Task queue: that one task.** Tests first, then the fix. Claude runs pytest; you run nothing.

1. **Rented-yield eligibility (returns.py ~126).** Drop the `or not property.cost` gate. A rented property counts in the yield table unless its `cost_basis_kind` is excluded by spec section 5; missing cost must not drop its rent. Test: two rented flats, one with `cost=None`; both rents counted.
2. **Mid-month leases (rent.py ~44).** Keep the rule "a lease row counts for a month if it is in force on that month's last day" (whoever holds the flat at month end earns the month), now documented in the module docstring. Add tests for a mid-month `to_date` followed by a re-let the next day: the new row counts that month, the old one does not.
3. **Precision (loans.py 30, 51).** Compute `i = rate/1200` and the `(1 + i)` multiplication inside the same prec-40 context. Round `final_emi` the same way as `displayed_emi`.
4. **Validation.** `LoanTerms` rejects, at construction, an EMI that does not exceed first-month interest (when rate > 0) and a typed rate outside 0..30 on every path (amount, EMI, tenure solves), not only the solved-rate path. Keep the existing golden tests green.
5. **Units.** `total_return_with_rent` returns a fraction; state that in the docstring and name the field/return clearly (do not change the number).
6. Leave vacancy as the flat run-rate average (spec); no change.

Report line: CODEX REPORT: H-R5b.
