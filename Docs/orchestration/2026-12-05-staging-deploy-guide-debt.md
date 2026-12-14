# Staging deploy guide: debt funds release, 5 Dec 2026

**FROZEN: tag `debt-rc` (branch `batch/debt-candidate`), commit `d2be5d75a21ec16504084c6ad1ae38f11d996e3b`.** Run by the manager's Claude at the owner's go; the owner's QA follows. Read `deploy-guide-standing-lessons.md` first (lessons 1 to 15 apply; the ones that bite this release are named in the steps).

**System:** the LeapSwitch VM behind `ls-redesign.unifolio.in` (lesson 14). Nothing is done on AWS in this release.
**Baseline:** the tag the VM runs now is `mf-rc2` = `0408153f06a79c8d875e9166c51bf90b992bb6d6`, Alembic `0069 (head)` (read from the 4 Dec deploy record; step 3 re-checks it).

**Evidence on the release code (developer machine):** front end 848 test files, 8,428 tests passed (2 skipped, 1 todo), type check clean, build ok, wire check clean. Back end: the last full run (before the final fix round) had 9,807 passed, 107 skipped, 4 expected failures and 3 failures: the T-bill test `test_mismatched_release_date_is_not_cached` and `test_watch_missed_runs[False]` (both known, not this release) and the wire-sample freshness test (a date dependence, fixed since). After the Opus fix round, the touched back-end areas (5,635 tests across tax, reports, analytics, dashboard, fund page, admin, classification, scripts) and the whole `tests/api` folder passed except those two known tests. The full back-end suite was NOT run again on the final commit. Migrations 0070 and 0071 pass on SQLite; PostgreSQL is step 7a.

**Not verified:** the migrations and the Postgres-only tests on PostgreSQL (step 7a does that), the real browser, the 1D rate check on real data, anything on staging. **Reviewed:** G1 adversarial review on every Codex task, G2 on the front end, two whole-branch Sonnet reviews and one Opus whole-build review; every finding was fixed or is listed under "Known limits".

## Terminals

| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, curl from outside |
| V | SSH session on the VM: `ssh deploy@ls-redesign.unifolio.in` | everything else |

Rules: one command at a time, show its output; stop at every STOP; GATE steps need the owner's yes; never print `.env` values; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked; every `docker compose run` or `exec` inside a piped script gets `</dev/null` (lesson 10).

## What this release changes
Back end and front end only. **Two database migrations (0070, 0071)**, both additive: debt columns on the fund-holding and reported-valuation tables (0070); peer statistics and a fund-class log (0071). **No new secret, no new `.env` setting.** New Admin settings (defaults are fine): `risk_free.series`, `risk_free.max_age_days`, `debt.peer_min_funds`, `debt.computed_min_coverage`, `debt.stale_nav_days`, and the `scenario.*` assumption family. **Three new scheduled jobs**: `tbill-series-daily` (06:10), `classify-funds-daily` (06:20), `peer-median-daily` (06:25). **The scenario hypotheticals flag stays OFF** (the finance advisers have not approved the numbers). One new alert word, `TBILL_SERIES_STALE`, emails on a successful run.

## Step 1 (no person needed beforehand)
Nothing to create. Confirm with the owner: they know the first monthly portfolio run and a ten-to-fifteen minute RBI download (steps 10 and 11) reach public websites from the VM.

## Step 2 (A): the tag
`git fetch origin --tags && git ls-remote origin refs/tags/debt-rc` must print one line whose commit equals `d2be5d75a21ec16504084c6ad1ae38f11d996e3b`. STOP if not.

## Step 3 (V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
df -h / | tail -1
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo crontab -l > ~/crontab.before-debt.$(date +%F); grep -c '\$RUN' ~/crontab.before-debt.*
```
Expected: branch `leapswitch-redesign`; no status lines; `alembic current` is `0069 (head)`; HEAD is `0408153f…` (`mf-rc2`). Record HEAD as `<baseline>`; it is the rollback point. Disk: at least 12 GB free (the deploy refuses under 10; propose removals and wait, never `--force`). **Disk plan (lesson 12):** run `sudo docker builder prune -a -f` before the rehearsal. STOP on anything else.

## Step 4 (V): backup. GATE
`sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh < /dev/null; echo backup_exit=$?`, then list the bucket's `postgres/` prefix (lesson 1): today's dump must be there with a non-zero size. Keep its name; it is the database rollback point.

## Step 5 (V): switch the code
```bash
cd /opt/unifolio-redesign && git fetch origin --tags && git checkout -B leapswitch-redesign debt-rc && git rev-parse HEAD
```
The printed hash must equal `d2be5d75a21ec16504084c6ad1ae38f11d996e3b`.

## Step 6 (V): settings
No `.env` change. Confirm `ENVIRONMENT=staging` is still set: `sudo grep -c '^ENVIRONMENT=staging' deploy/leapswitch/.env` prints `1`. Take the root-only copy anyway: `sudo cp -p "$(readlink -f deploy/leapswitch/.env)" /root/env.before-debt.$(date +%F)`.

## Step 7 (V): build the back end. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
old=$(sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest); sudo docker tag "$old" leapswitch-backend:before-debt
sudo docker compose build backend </dev/null; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null
```
Expected: `build_exit=0` and one head, `0071`. The image runs Python 3.12: a Python-3.14-only call fails here but not on a developer laptop, so every new job is run once by hand in step 11.

## Step 7a (V): rehearse on a copy, then the Postgres-only tests. GATE
Two throw-away databases. **Never point any test at the staging database** (`DB_NAME` in `.env`). Check disk first; STOP if the copy would leave under 5 GB free.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" mf_rehearsal && pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" mf_rehearsal' </dev/null; echo copy_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic upgrade head </dev/null; echo up_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic downgrade 0069 </dev/null; echo down_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic upgrade head </dev/null; echo up2_exit=$?
```
Expected: all four exits `0`. STOP otherwise.

**Postgres-only tests (the manager runs these; the image holds no tests, so they are mounted):**
```bash
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" mf_pgtests' </dev/null
sudo docker compose run --rm -T -e DB_NAME=mf_pgtests -e ENVIRONMENT=development \
  -v /opt/unifolio-redesign/backend/tests:/app/tests:ro -v /opt/unifolio-redesign/backend/pytest.ini:/app/pytest.ini:ro \
  backend sh -c 'TEST_DATABASE_URL="$DATABASE_URL" python -m pytest tests/functional_postgres -q -p no:cacheprovider' </dev/null; echo pytest_exit=$?
```
This runs, among the rest, the debt ones: `test_debt_p1_columns_pg.py` (migration 0070 constraints), `test_debt_p3_migration.py` (0071), `test_lookthrough_postgres.py`, `test_migration_0047.py`, `test_tbill_load_pg.py`. Then the segregation, TDS, tax and scenario tests against PostgreSQL the same way:
```bash
sudo docker compose run --rm -T -e DB_NAME=mf_pgtests -e ENVIRONMENT=development \
  -v /opt/unifolio-redesign/backend/tests:/app/tests:ro -v /opt/unifolio-redesign/backend/pytest.ini:/app/pytest.ini:ro \
  backend sh -c 'TEST_DATABASE_URL="$DATABASE_URL" python -m pytest tests/services/tax tests/services/dashboard tests/services/analytics/test_scenario_engine.py tests/api/test_tds_xirr_route.py tests/api/test_scenario_settings_route.py tests/api/test_holdings_segregation_route.py -q -p no:cacheprovider' </dev/null; echo pytest2_exit=$?
```
Never print `DATABASE_URL`. Report the counts and every failing test name. Known, not new in this release (4 Dec record, lesson 11): the `security_account` seed and the concurrent-swap lock tests in `functional_postgres`. **STOP** on any other failure or on tests skipped for "Postgres unavailable"; a test file that is clearly missing from the mount: report it and let the owner decide. If a test that does not exist in the tag is named here, say so rather than inventing it.
Drop both databases (exact names only):
```bash
sudo docker compose exec -T postgres sh -c 'dropdb -U "$POSTGRES_USER" mf_rehearsal; dropdb -U "$POSTGRES_USER" mf_pgtests' </dev/null
```

## Step 7b (V): migrate staging. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend alembic upgrade head </dev/null; echo migrate_exit=$?
sudo docker compose run --rm -T backend alembic current </dev/null
```
Expected: `migrate_exit=0`; current `0071 (head)`. A failed migration: report, do not retry.

## Step 8 (V): deploy. GATE
Detached (lesson 1):
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/debt-deploy.log 2>&1; echo $? > /tmp/debt-deploy.exit' &
```
`/tmp/debt-deploy.exit` must contain `0`. Then the admin site and the proxy:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
ls -l ../../frontend/dist-admin/admin.html
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
```
Read `sudo docker compose logs --tail 40 backend` and report any "Refusing to start" line.

## Step 9 (V): front-end text proof
Search **all** built files (lesson 2), not the index's list. Each must be found in at least one file:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
for s in 'Your debt' 'Includes an opening balance' 'Debt profile' 'Segregated'; do printf '%s: ' "$s"; sudo docker run --rm -v "$(pwd)/../../frontend/dist:/d:ro" alpine sh -c "grep -rl \"$s\" /d/assets | wc -l"; done
```
Each count is at least 1. If a string differs in the built wording, report the count of the nearest wording and let the owner judge.

## Step 10 (V): new data, in this order. GATE each
Public downloads: the owner's yes first.
1. **Stored results rebuild:** `sudo docker compose run --rm -T backend python scripts/run_analytics_recompute.py --all </dev/null`. Expect `failed 0`.
2. **T-bill series backfill** (RBI, about 10 to 15 minutes, one request per second; run detached):
```bash
sudo sh -c 'cd /opt/unifolio-redesign/deploy/leapswitch && nohup docker compose run --rm -T backend python scripts/tbill_backfill.py --discover > /tmp/tbill-backfill.log 2>&1 </dev/null; echo $? > /tmp/tbill-backfill.exit' &
```
When `/tmp/tbill-backfill.exit` exists it must contain `0`; report the last line of the log (rows loaded). RBI may return 403 or time out from this address: report it, do not retry in a loop.
3. **The three new jobs, once, the way cron runs them (lessons 15 and the 3.12 note in step 7):**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo ./scripts/run-job.sh tbill-series-daily scripts/jobs/tbill_series_daily.py </dev/null; echo tbill_exit=$?
sudo ./scripts/run-job.sh classify-funds-daily scripts/jobs/classify_funds_daily.py </dev/null; echo classify_exit=$?
sudo ./scripts/run-job.sh peer-median-daily scripts/jobs/peer_median_daily.py </dev/null; echo peer_exit=$?
```
All three exit `0`, and each has an `ok` record in Admin, Jobs. `classify-funds-daily` writes the first rows of the fund-class log; the Admin "Classes changed" list may be long on the first run: report the count.
4. **Classification before-and-after:** the owner reads `Docs/orchestration/2026-12-05-debt-classification-report.md` (made offline from the AMFI snapshot on the developer machine; it needs no VM step). It also answers whether the 84 `Other Scheme - Index Funds` funds landing in "other" are acceptable. On the VM, report only the number of rows Admin, Reference data, "Classes changed" shows after item 3.

## Step 11 (V): crontab. GATE
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.debt
diff ~/crontab.before-debt.* ~/crontab.debt
```
Show the diff: it must add exactly the three lines for `tbill-series-daily`, `classify-funds-daily` and `peer-median-daily`; STOP if a line present before is gone. After the yes: `sudo crontab ~/crontab.debt && sudo crontab -l | grep -c '\$RUN'` (the count is the earlier count plus 3). Install it now, before the 06:10 slot, or expect "did not start" emails (lesson 15c).

## Step 12 (V): the first monthly portfolio run. GATE (owner's yes: it downloads from fund-house websites)
Debt data (ratings, yields, maturities, footers) arrives only with a portfolio disclosure run (Q8). Run once, detached, the way cron runs it:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup ./scripts/run-job.sh portfolio-disclosures-daily scripts/jobs/refresh_portfolio_disclosures_daily.py > /tmp/pd-run.log 2>&1 </dev/null; echo $? > /tmp/pd-run.exit' &
```
It can take a long time and may fail for the fund houses staging cannot reach (Priority 1 in `DEFERRED_FEATURES.md`); report the result and the Admin record, not a retry. Then rebuild stored results once more (step 10, item 1). Debt QA rows marked "needs real data" wait for this run; before it, only the "no file yet" and "file late" states can be checked.
Expected ATTENTION emails here are normal: `DEBT_FILE_NO_RATING_COLUMN` or `DEBT_FOOTER_MISSING_MANY` name a fund house whose file lacks the column or footer (QA row DB-12). Report which houses.

## Step 13: checks
Terminal A:
```bash
curl -s -o /dev/null -w 'site=%{http_code}\n' https://ls-redesign.unifolio.in/
curl -s -o /dev/null -w 'api=%{http_code}\n' https://ls-staging-api.unifolio.in/health
curl -s -o /dev/null -w 'admin=%{http_code}\n' https://admin.unifolio.in/
curl -s -o /dev/null -w 'old=%{http_code}\n' https://ls-staging.unifolio.in/
curl -s -o /dev/null --max-time 8 -w 'direct=%{http_code}\n' http://ls-redesign.unifolio.in:8000/health
```
Expected: the first four `200`; `direct` `000`. `ls-staging` shares this back end: check it still signs in and shows holdings.
Terminal V: `sudo docker compose logs --tail 80 backend </dev/null | grep -ci 'traceback'` should be `0`; the next morning check the 01:00 backup record and that the three new jobs have `ok` records from their 06:10, 06:20 and 06:25 slots.

## Step 14: the owner, in the browser
1. **The scenario flag stays off.** Do not turn on `scenario_hypotheticals` in Admin until the finance advisers approve the numbers (maker and checker on the `scenario.*` settings in Admin, Settings). To test the debt scenarios, the owner may switch it on for a test account only, with invented assumptions, then back off.
2. QA, in Chrome, light and dark, on a test family with synthetic statements and, for the debt rows, after step 12:

| ID | Where | What you should see | Result |
|---|---|---|---|
| DB-01 | Home and Mutual Funds Overview, equity-only family | Exactly the numbers seen before this release; no debt card | |
| DB-02 | Overview, a family with an Equity Savings fund | Donut shows it under Hybrid; Holdings chip reads `Hybrid` | |
| DB-03 | A debt index fund and a gilt ETF | Chip `Debt`, type `Target maturity` / `Government`, not "Other" | |
| DB-04 | A family with an arbitrage fund | Allocation shows `Arbitrage (cash-like)` by default; the switch shows it as equity; no switch without an arbitrage fund | |
| DB-05 | A fund not in any master | Chip `Debt` or `Other` with the "Decided from the fund's name" hover | |
| DB-06 | A corporate bond fund and a liquid fund (after step 12) | YTM and duration in the stat band; Debt profile, Credit quality, Maturity ladder, bond top holdings; the liquid fund uses days | |
| DB-07 | A fund whose latest file is late | The banner names the date; each number says where it comes from | |
| DB-08 | A debt fund and an equity fund | Debt fund shows "Not scored yet"; the equity fund page is unchanged | |
| DB-09 | Allocation tab | "Your debt" with the coverage line; member and family agree; the credit drill lists funds holding AA or lower; a member with no debt sees no card | |
| DB-10 | A debt fund's chart | Peer line with fund count and "not an index"; 6 to 9 funds "Small peer group"; fewer than 6 no line | |
| DB-11 | A liquid fund and a medium fund | Liquid: no Sharpe, with the reason; medium: Sharpe and modified duration (shown in years); the risk card names the T-bill series | |
| DB-12 | Email | An ATTENTION email names a fund house whose file lacks a rating column or footer (if step 12 produced one) | |
| DB-13 | Admin, Reference data | "Classes changed" lists renames; an approved override changes the class the next day | |
| DB-14 | Admin, Today | The T-bill line; after stopping the job longer than `risk_free.max_age_days` an ATTENTION email names `TBILL_SERIES_STALE` (optional, do not stop the job on staging without the owner) | |
| DB-15 | Planning, scenarios (test account, flag on) | Per-fund table with moves and a total in rupees; `+1%` to `+2%` doubles the rate move; a fund with no duration shows the assumption label; the rate switch keeps the table on screen while it refreshes | |
| DB-16 | Planning, the IL&FS window | Funds that existed use their own NAV; a later fund shows the stand-in label; frozen schemes still "frozen"; equity-only households unchanged | |
| DB-17 | A family with a side pocket | Main fund and pocket costs add to the original; the pocket's gain is not 100%; the drawer shows the worked split; two pockets of one fund read "Segregated - 1" and "- 2" | |
| DB-18 | A matured FMP, a held FMP, a wound-up scheme | Matured FMP under Sold funds or Closed holdings with payout, gain and XIRR; held FMP shows "Matures <date>"; wound-up scheme shows the chip and recoveries as redemptions | |
| DB-19 | A dividend with TDS | Returns use the gross amount, on Home, the fund page and the benchmark comparison alike; the TDS appears once | |
| DB-20 | A fund with no price | The banner; the fund is absent from the totals and the totals say so | |
| DB-21 | A family with an opening balance | The totals strip says "Includes an opening balance"; the holdings table and the fund page agree | |
| DB-22 | Tax & Gains | A debt unit bought before and after 1 April 2023 lands in different classes | |
| DB-23 | Export report (PDF) of a family with debt | Look-Through section shows "Your debt"; Overview shows the not-counted banner and Closed holdings when present; the printed XIRR table shows the opening-balance note when it applies. An equity-only family's PDF is unchanged except the cover date (lesson 3) | |

## Known limits to tell testers
- **Owner or CA decisions still open (not changed by this release):** (1) Conservative Hybrid funds are taxed as `hybrid` although their 75 to 90 percent debt mix would make them `specified` for units bought on or after 1 April 2023; (2) on the generic Index Funds and Other ETFs headings a written disclosure decides the class before the fund's name (a Nifty 50 index fund can show as Hybrid, an S&P 500 fund as hybrid tax class, a silver ETF holding some cash loses its gold class): `test_generic_headings_use_mix_before_name` encodes this order; (3) the finance advisers' check of the debt scenario numbers; (4) credit-note, PRC and riskometer wording; (5) the 1D rate-check tolerance, 0.01 or 0.05.
- Intended changes testers may notice: index funds, ETFs, aggressive hybrids and arbitrage funds move from tax class "other" to equity-oriented; equity Sharpe ratios use the T-bill series; TDS on dividend payouts is added back into returns; arbitrage funds have no score; close-ended or interval funds with a price older than 30 days show as not counted.
- A factsheet's stray "as on" date in a later month can still outrank an earlier month's footer.
- The peer-median line is rebuilt from price history on each fund-page request (the stored series is not read yet): a slow first load on large categories.
- Risk bands (Low, Typical, High) split the lowest-to-highest range of the peer group into thirds; they are not true percentiles, so one outlier can stretch them (owner decision 5 Dec).
- The debt scenario numbers are estimates and the flag is off; credit spreads are shown in their own table and carry no note yet; PRC and riskometer have no explanatory copy yet.
- The fund page Performance and scenario engine read many peers per request; expect a slower first load on a large category (Opus review, not blocking).
- The "Unknown headings" tab in Admin shows nothing yet; the class-change table's last column is a date (deferred).
- The printed debt card shows its default view only and a "Why?" button on the printed banner does nothing (print-only cosmetic).
- Closed-holdings cost labels (A4) are not in this release (owner held it).
- Debt bars at 34% or more of a type look full (scaling decision pending).

## Rollback (only on the owner's yes)
Code: `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign <baseline>`, restore `.env` from step 6's copy, `sudo docker tag leapswitch-backend:before-debt leapswitch-backend:latest`, `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy </dev/null`, reinstall `~/crontab.before-debt.*`.
Database: the migrations are additive, so the older code runs on the new schema; do nothing unless asked. **If a downgrade is asked for:** 0071 downgrades to 0070 cleanly; **0070's downgrade refuses once any debt metric rows exist** (after step 12), so then restore step 4's dump instead, which loses everything entered since. The owner decides.

## Record (filled by the executing Claude)
Date and time, baseline and new HEAD, migration result, Postgres test counts and failing names, deploy exit, T-bill backfill rows, the three job records, the classification report line count, ATTENTION emails received, check outputs, anything that differed, the owner's QA result.
