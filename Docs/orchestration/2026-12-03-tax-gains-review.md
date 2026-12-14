# Tax & Gains calculation review, 3 Dec 2026 (batch/p2-a-be 457320e2, backend/app)

All 11 earlier fixes confirmed fixed (A4 note: a crash after commit can leave an orphan blob). 343 selected tests passed. PDF findings are from reading the code, not a failing run.

Must fix
1. services/tax/report.py:187-191 (replay.py:243-248, lots.py:195-198): a missing 2018 NAV does not withhold member and family totals; the sale drops out and a total is still shown.
2. services/reports/tax_doc.py:151-163: PDF ignores slab_missing and prints estimated tax 0.00 with no reason.
3. tax_doc.py:165-170: PDF prints fund-house totals when totals are withheld (they omit the unrated fund).
4. report.py:157, tax_doc.py:182-183: unrated funds and missing 2018 NAV are listed as "unknown purchase date".
Should
5. tax_doc.py:182: unknown_apart=false drops unknown lots from the PDF but still counts them.
6. tax_doc.py:183: unsold unknown lots print under "Sale value"/"Sold".
7. tax_doc.py:146-150: report.warnings never printed.
8. estimate.py:61 vs whatif_math.py:98-100: the tab nets only within a bucket; What-If sets short-term loss against long-term gain (50,000 loss, 2,00,000 gain: 9,375 vs 3,125 before cess). Owner/CA decision (D8).
9. frontend tax-gains/taxGainsTypes.ts:14, LotsTable.tsx:15: UI expects LT/ST, API sends long/short.
Minor: estimate.py:101 surcharge line shows uncapped rate; taxGainsApi getTaxYears response type wrong; api/tax_profiles.py:36 and profiles.py use date.today() not IST.
Also: an admin tax-class override is silently ignored for the unrated fund types (owner decision F).
