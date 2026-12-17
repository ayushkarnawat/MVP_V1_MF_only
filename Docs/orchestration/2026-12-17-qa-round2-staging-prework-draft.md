# QA round-2 fixes: staging pre-work (DRAFT, becomes the staging guide's step 0 and retest list)

Draft only. The owner asks for the full guide when the lanes and the review are done. Nothing here has been run.

## Step 0: read-only diagnosis (the manager's Claude runs this before staging; any fix it shows is made then)
Read-only on the VM, change nothing, one report, no questions.
1. **Chain gold holding (R2-14):** purchase date, purity, price precision (day/month/year), the rate and its date used for the estimate, making-charge percent, stored invested and stored value. Say whether invested = grams x rate x (1 + making charge) holds with those numbers.
2. **Family gold "this month" (1 to 17 Dec 2026):** opening value, closing value, net money added, SGB interest, and the resulting gain. Show the arithmetic.
3. **Parag Parikh Flexi Cap Direct Growth (R2-7):** its November `fund_score_v2` row (pool/group key, `rank`, `tier`, `score_as_of`), the number of funds sharing that pool, and the latest NAV date of this fund versus the latest NAV date in the pool. (Back-end finding: a scored fund can lose its rank when its NAV date trails the pool's.)
4. **Expense ratio, plan check (R2-8):** for one Regular-plan fund and its Direct twin, the latest non-empty `scheme_ter` row of each, and what the fund page shows in "Fund at a glance" for each.
5. **Tax PDF total (R2-2):** for one real member, the unrealised long-term, short-term and total on the Tax and Gains screen, then the same three numbers in the new PDF's "Unrealised total" table. They must match to the paisa.

## Steps for the deploy (in this order, in the staging guide)
1. Backup (as before), code switch, back-end build.
2. **Load the PIN file:** `docker compose run --rm backend python scripts/jobs/refresh_pin_directory_monthly.py`. Expect "loaded 164890 offices". Check `select count(*), count(distinct pin) from pin_directory;` gives 164890 and 19486, and PIN 400001 gives MUMBAI, MH.
3. No migration this round (Alembic stays 0099). Deploy, health, logs.
4. **Expense ratios:** run the ter-daily job for the missing November month; it now exits non-zero and alerts when AMFI answers 429. If it fails again, report and do not loop (December waits 10 minutes between tries).
5. **Rebuild the Scorer rankings** after the TER reload (manager-owned), so Parag Parikh and others carry the cost part.
6. Optional: remove the duplicate valuation rows on the Delhi house (two identical 1 Jan 2026 rows) once, by hand, with the owner's yes.
7. Report-only CSP header in Caddy (R2-22), manager-owned, optional.

## Retest list for QA round 3 (the owner, step by step, like round 2)
RT-03 Analytics PDF for the whole family; RT-04 Tax report "Run in background" chip; RT-11 and RT-12 Add data and Add Investment as a pop-up then the whole page; RT-21 score card left space; RT-25 ranks; RT-31 locality fills from the PIN; RT-33 Data sources in the Profile menu; RT-34 news links; RT-36 compare from the watchlist; RT-14 no permanent New badges; plus a numbers pass (Home donut and Investments donut shares equal; gold and property totals).
