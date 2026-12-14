# Tax recheck of a81dbb5f, 3 Dec 2026

Earlier findings 1-7 and minors fixed (rules_admin.py:326 still uses date.today()). Decision J wording correct in response and PDF. 289 existing tests passed.

1. High, regression: services/tax/lots.py:202-203. replay_warnings now includes every past sale, so one old over-redemption (e.g. June 2024, another fund) withholds this year's tax, report and What-If (whatif.py:173-176). Fix: scope sale-dependent warnings to the tax year (realised_from), same in What-If.
2. High, decision I not met: services/tax/estimate.py:73-86 floors each bucket before netting, so a long-term loss in equity or hybrid never reduces the other's gain. Hybrid LT -1,00,000 with equity LT +2,00,000: tab 9,750, What-If 0. Fix: net equity_lt and other_lt signed before flooring; exemption_used_this_year (lots.py:189-193) uses the same figure.
3. High: report.py:187 moved unrated and missing-NAV lots to unavailable_lots; the tax-gains screens never render it, or warnings. Front end.
Minor: family warnings not de-duplicated or attributed to a member (report.py:162). Short-term loss goes to equity long-term before hybrid, matching What-If; not the lowest-tax order (CA).
