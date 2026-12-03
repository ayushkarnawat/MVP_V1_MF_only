# Tax/What-If and Admin/Journal back-end reviews, 3 Dec 2026

Two Sonnet reviews of batch/p3-be. Findings are the reviewers'; line numbers are at that commit. P2-b1 Tasks 1-2 (estimate, report, routes) were not in that tree and are NOT reviewed.

## Tax and What-If
Must fix: T1 services/tax/replay.py:211 asks for a tax rule on every past sale; rules start 1 Apr 2026, so any earlier sale raises NoTaxRule (What-If 500, exemption use, reminders). T2 classes.py:30 maps index funds and other ETFs to "other", which has no seeded rule: 500. T3 replay.py:214 grandfathering multiplies post-split units by the 2018 NAV; mergers use the destination scheme. T4 whatif_lots.py:139 has no 7-day limit on the 2018 NAV; use grandfather_nav(). T5 whatif.py:104 surcharge cap applied to slab-taxed debt, against D6.
Should: T6 replay.py:160 unpaired mergers become sales silently (lots.py:121,144 drop warnings). T7 lots.py:172 unknown-cost gains count as zero exemption used. T8 profiles.py:63, whatif.py:104 surcharge silently zero without regime/profile. T9 whatif_lots.py:106 stale NAV used, no NAV date. T10 replay.py:132 gifts get known cost and date against D8. T11 tax_profiles router not mounted; tax rules admin adapter never registered. T12 sale_date unbounded, 500. T13 hybrid mapping: aggressive hybrid, arbitrage, equity savings to confirm.
Minor: date.today() not IST; lot cost without stamp duty differs by paise.
To confirm with CA: D9 says exit load does not reduce the gain, but its figure and the code reduce it; exit-load day boundary.

## Admin and Journal
Must: A1 p1-ad-2-be last two commits (6dc5a972, 8770efd0) are not in p3-be (expected until the real merge; verify there). A2 services/tax/rules_admin.py register() is never called.
Should: A3 signin.py:84-208 lock is per IP, not per admin. A4 store.delete removes files before commit (journal purge, lifecycle). A5 breakglass.py approval never expires. A6 privacy export downloads full account data without a second person. A7 user search, CSV and account views not audited. A8 reactivated account leaves erasure request stuck. A9 Caddyfile has no admin.unifolio.in block.
Minor: no no-store on admin private reads; X-Admin-Reason ignored; journal PDFs served inline; journal.* settings missing from SETTING_SPECS.

Not verified: Postgres behaviour, migrations on real data, front end, MF Central quota, source watcher, job worker.
