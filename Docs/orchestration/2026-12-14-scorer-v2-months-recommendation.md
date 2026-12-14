# Scorer V2: which two month-ends to score first, and whether the P/E history is deep enough (14 Dec 2026)

For the orchestrator and the manager's Claude. Read from the code at `gre-rc2` (`c1ccd87d`, which contains `sv2-rc` and `explore-rc`) and from `2026-12-09-staging-deploy-guide-scorer-v2.md` (steps 1, 3 and 10). Read-only; nothing was run on the VM.

## Recommendation
**Score `2026-10-31` (M1) first, then `2026-11-30` (M2).** These are the last two complete month-ends on 14 Dec 2026, and the guide's default.

**Data these two months need:** fund P/E and benchmark index P/E for **Aug, Sep, Oct and Nov 2026**. That is four months, stored as `2026-08-01` to `2026-11-01`.

## Why four months, not "three before each"
- `scorer_v2/inputs.py`: `months = [anchor.replace(day=1) for anchor in month_ends[-3:]]`. This takes the **three month-ends ending at and including** the scored month. `_mean_three` returns nothing if any one of the three is missing.
  - M1 31 Oct needs Aug, Sep and Oct.
  - M2 30 Nov needs Sep, Oct and Nov.
  - Together that is Aug to Nov.
  - (The guide's step 3 says "the two months chosen and the three before each". Read it as "the three ending at each". The code includes the scored month itself.)
- A missing P/E does not crash the run. The relative-P/E part of the score becomes empty for that fund (`pipeline.py`, `relpe`). The input check (`scorer_v2_input_check.py`) then shows `fund_pe` or `index_pe` as FAIL, and the guide says STOP on any FAIL. So all four months must be present.
- Each scored month also needs TER rows for that month (`scheme_ter.reference_period = 2026-10-01` and `2026-11-01`), 85 monthly NAV points per full-history fund, the benchmark's total-return index (TRI) and the risk-free rate. The input check covers all of these.

## Is the NSE P/E history deep enough? Not yet on the VM, and there is one gap in the guides
- The VM is at Alembic 0071. The valuation tables (`stock_valuation_monthly`, `fund_pe_monthly`, `index_pe_monthly`) arrive with Explore (0081) and start **empty**.
- The Explore guide (step 10 item 7) runs `backfill_stock_pe.py --commit --months 36`. That stages **stock and index P/E only**: its report says `fund_pe: not_run`. It then runs `valuation-monthly` **once**, which with no argument computes only the previous complete month (Nov 2026).
- **Gap:** after Explore as written, `fund_pe_monthly` holds **only Nov 2026**. Aug, Sep and Oct have to be computed by hand, one month at a time, **after** the 36-month stock backfill:
  ```bash
  cd /opt/unifolio-redesign/deploy/leapswitch
  for m in 2026-08 2026-09 2026-10 2026-11; do sudo ./scripts/run-job.sh valuation-monthly scripts/jobs/valuation_monthly.py --month $m </dev/null; echo "$m exit=$?"; done
  ```
  Each run downloads that month's NSE file again (a public download: the owner's yes) and recomputes fund P/E from that month's holdings. Exit 1 with `VALUATION_ALERT stock_pe_file_missing` means NSE had no usable file for that month.
- **Holdings for those months exist.** Fund P/E for month M is computed from that month's `WRITTEN` disclosure batches (or `scheme_holdings_history`). Retention keeps each scheme's newest 6 calendar months. With November the newest, that is **Jun to Nov 2026**, so Aug to Nov are in the database. The November files were due by 10 Dec, and `portfolio-disclosures-daily` runs 1 to 20 Dec.
- **Expected partial gaps:** the 10 hand-import fund houses (Priority 1) may have no holdings for some months, so their funds get no fund P/E. That shows as `fund_pe` FAIL for those groups. The owner decides whether to accept it or wait for the hand imports.
- **NSE depth is unverified** (Explore guide: "NSE depth is unverified"). Four months back is a small ask, and the 36-month backfill dry run will show any month NSE cannot serve.

## Timing (the crontab)
- `valuation-monthly` runs on the **21st at 07:15** and computes the previous month. `scorer-v2-monthly` runs on the **22nd at 08:00** and scores the previous month-end (`default_as_of` = the last day of the previous month).
- If Scorer V2 is staged **before 22 Dec**, the 21/22 Dec crons recompute Nov and re-score 30 Nov. That is harmless: `persist.write_month` keeps rows already `PUBLISHED` or "owner kept".
- The next **new** month (31 Dec) is scored automatically on **22 Jan 2027**, using **Oct, Nov and Dec** P/E. Dec P/E is computed on 21 Jan.

## Fallback if Aug 2026 cannot be filled
Score **only 2026-11-30** (needs Sep to Nov). The cost: the first month publishes everything with nothing to compare against. The band-change cards and the Admin "moved more than 15 points" review then have nothing to show until 22 Jan 2027. Do **not** score Sep or Oct with missing P/E to "get two months". The guide's STOP-on-FAIL rule applies.

## Read-only checks the manager runs on the VM (after Explore is deployed)
Run in an interactive session: `sudo docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'`. Then paste these one at a time; all are SELECTs.
```sql
-- 1. Fund P/E per month (needs rows with pe for 2026-08-01 .. 2026-11-01)
SELECT month, count(*) AS funds, count(pe) AS with_pe, round(avg(coverage_pct), 2) AS avg_coverage
FROM fund_pe_monthly WHERE month >= DATE '2026-06-01' GROUP BY month ORDER BY month;

-- 2. Index P/E per benchmark (each benchmark used by a scored category needs all four months)
SELECT index_key, string_agg(to_char(month, 'YYYY-MM'), ',' ORDER BY month) AS months_with_pe
FROM index_pe_monthly WHERE month >= DATE '2026-08-01' AND pe IS NOT NULL GROUP BY index_key ORDER BY index_key;

-- 3. Stock P/E staged per month (the input to 1)
SELECT month, count(*) AS stocks, count(pe) AS with_pe
FROM stock_valuation_monthly WHERE month >= DATE '2026-06-01' GROUP BY month ORDER BY month;

-- 4. Holdings available per month (the other input to 1)
SELECT date_trunc('month', as_of_date)::date AS month, status::text AS status, count(DISTINCT scheme_id) AS schemes
FROM disclosure_batches WHERE as_of_date >= DATE '2026-06-01' GROUP BY 1, 2 ORDER BY 1, 2;

-- 5. TER for the two scored months
SELECT reference_period, count(*) FROM scheme_ter WHERE reference_period IN (DATE '2026-10-01', DATE '2026-11-01') GROUP BY 1 ORDER BY 1;
```
Then the definitive check, which also writes nothing (the guide's step 10 item 1), once per month:
```bash
sudo docker compose run --rm -T backend python scripts/scorer_v2_input_check.py --as-of 2026-10-31 </dev/null
sudo docker compose run --rm -T backend python scripts/scorer_v2_input_check.py --as-of 2026-11-30 </dev/null
```
Every input must show PASS. If `fund_pe` or `index_pe` fails, run the per-month loop above for the missing months (with the owner's yes), then check again.

## Change to make in the Scorer V2 guide (orchestrator)
- **Step 1 item 2:** name 31 Oct and 30 Nov 2026.
- **Step 3:** say "the four months Aug to Nov 2026 (the three ending at each scored month)".
- **Step 3 or 10:** add the per-month `valuation_monthly.py --month` loop for any month the P/E query lacks, as a GATE (public downloads).
- **Explore guide, step 10 item 7:** add the same loop for Aug to Oct right after the 36-month backfill, so that Scorer does not stop at its own step 3.
