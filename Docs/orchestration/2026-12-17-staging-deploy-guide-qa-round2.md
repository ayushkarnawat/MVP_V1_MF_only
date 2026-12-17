# Staging deploy guide: QA round-2 fixes, 17 Dec 2026

**Tag: `qa-fixes-rc2` = `36a7d8f1dae94b14ff848be238dd5c7fedda85e8` (branch `release/qa-fixes-2`, pushed). Alembic head stays `0099`: there is NO migration in this release.** Staging now runs `qa-fixes-rc1` (`8492aff02655918e6090a1d49ba0b4e4344c2e39`).

**Run by the manager's Claude, start to finish, in one go.** Everything that can be checked or fixed is in this guide, so nothing needs a second round. Stop only at a STOP or a GATE. At the end write ONE report (see "Final report").

## One-screen summary
- **What changes for users:** the 22 round-2 fixes: the Family Analytics PDF failure diagnosis and the shared holdings request, the Tax PDF "Unrealised total" table and CA wording ("Rules v2026.1. Estimates only, not tax advice."), "Run in background" for the Tax report (chip in the top bar), Add data and Add Investment (member pop-up, then the whole page like before), held-fund stat band full width, plain flags "Expense ratio missing for now" / "P/E missing for now", "Not ranked yet" tooltips, one expense ratio with its month, news rows that open the source or the fund page, watchlist "compare" checkbox, one gold price date, calendar pickers on every Gold and Property date field, "Data sources" in the Profile menu, no permanent "New" badges, contacts titles, Home bar and Investments donut shares that add to 100.0, the Delhi-style duplicate valuation guard, PIN lookup data.
- **No migration, no new `.env` value, no cron change.**
- **Data steps in this guide:** load the PIN directory (new file), re-pull the November expense ratios (TER), rebuild the Scorer rankings after that. Step 0 is a read-only diagnosis whose findings may need a small fix before the switch.
- **Not in this release:** the Chain gold "estimated cost" and the family gold "down ₹213" month line (R2-14, held until Step 0 shows the numbers), tax-engine rules waiting on the CA, the CSP header (optional, section E4).
- **Known and accepted (do not "fix" on the VM):** a second background report started while one is running is not followed; re-saving the same property value with only a different note is dropped. The Home bar counts a gold fund under Mutual Funds while the Investments donut counts it under Gold: this is by the owner's decision (17 Dec).

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, Postgres-only tests, front-end checks |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome signed in as the owner's test account, plus a window on `admin.unifolio.in` | the owner's checks |

Rules: one command at a time, show its output; `sudo docker compose ...` with `</dev/null` on every `run` or `exec`; never print `.env` values or `DATABASE_URL`; **never delete or move `/opt/unifolio`**; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked; mask e-mail addresses in anything you paste back.

## Part A (terminal A): prove it before touching the VM
**A1. The tag.**
```bash
git fetch origin --tags --force && git rev-parse "qa-fixes-rc2^{commit}"   # must equal 36a7d8f1dae94b14ff848be238dd5c7fedda85e8
git merge-base --is-ancestor qa-fixes-rc1 qa-fixes-rc2 && echo rc1-contained
git ls-remote origin refs/tags/qa-fixes-rc2
```
STOP if the hash differs.

**A2. Postgres-only tests (the manager's laptop has the test Postgres).** From `backend/` with `TEST_DATABASE_URL` set:
`python -m pytest tests/functional_postgres -q -p no:cacheprovider; echo exit=$?`. Report the pass/fail counts and every failure name. Known failures that are NOT regressions (six Postgres-only ones from the MF release): list them if they appear and say they match the earlier list.

**A3. Front end.** From `frontend/` (WSL): `npx tsc -b && npx oxlint src && npx vitest run`. Expected: types clean, 0 lint errors, all tests pass (the last full run was 1,102 files and 10,338 tests, plus the folders this release changed afterwards).

**A4. The PIN file.** `python - <<'PY'` reading `backend/data/pin_directory.csv.gz` with `gzip` and `csv`: row count must be 165,627 lines (header excluded). Report it.

## Part B (terminal V): pre-flight and the read-only diagnosis (Step 0)
**B1. Pre-flight, read-only.**
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
df -h / | tail -1; sudo crontab -l > ~/crontab.before-qafix2.$(date +%F)
cd /opt/unifolio-redesign && git fetch origin --tags --force && git merge-base --is-ancestor HEAD "qa-fixes-rc2^{commit}" && echo contained || echo NOT-contained
```
Expect: Alembic `0099`, all containers up, at least 8 GB free (the old `before-qafix` image can be removed if short; say so), `contained`. Note the VM branch name. STOP on `NOT-contained`.

**B2. Step 0, read-only diagnosis. Change nothing here; one report.** Write each answer as numbers with their source table.
1. **Chain gold holding (R2-14):** purchase date, purity, price precision (day/month/year), the rate and its date used for the estimate, making-charge percent, stored invested and stored value. Say whether invested = grams x rate x (1 + making charge) holds with those numbers.
2. **Family gold "this month" (1 to 17 Dec 2026):** opening value, closing value, net money added, SGB interest, and the resulting gain. Show the arithmetic and say whether the shown "down ₹213" equals it.
3. **Parag Parikh Flexi Cap Direct Growth (R2-7):** its November `fund_score_v2` row (pool key, `rank`, `tier`, `score_as_of`), the number of funds sharing that pool, and the latest NAV date of this fund versus the latest NAV date in the pool.
4. **Expense ratio, plan check (R2-8):** for one Regular-plan fund and its Direct twin, the latest non-empty `scheme_ter` row of each (period and value), and what the fund page shows in "Fund at a glance" for each (use the app with the owner's test account if needed).
5. **Tax PDF total (R2-2):** after Part C, for one real member: the unrealised long-term, short-term and total on the Tax and Gains screen, then the same three numbers in the new PDF's "Unrealised total" table. They must match to the paisa. (Run this one after the deploy; list it in Part E.)

If items 1 to 3 show a stored-data fault (not a code fault), report it and do NOT edit data; the owner decides.

## Part C: the switch
**C1. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`, then list the bucket's `postgres/` prefix: today's dump must be there, size above zero. Keep the file name: it is the database rollback.

**C2. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-qafix2 HEAD && git rev-parse before-qafix2
git checkout -B "<VM_BRANCH from B1>" qa-fixes-rc2 && git rev-parse HEAD && git status --short
```
`HEAD` must equal `36a7d8f1dae94b14ff848be238dd5c7fedda85e8`. **Do not print `.env`.**

**C3. Build the back end and keep a rollback image.**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest </dev/null && sudo docker tag leapswitch-backend:latest leapswitch-backend:before-qafix2 </dev/null
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null   # one head: 0099
sudo docker compose run --rm -T backend ls -la /app/data/pin_directory.csv.gz </dev/null
```
The PIN file must be inside the image. No migration: `alembic current` stays `0099`.

**C4. Deploy. GATE.** Detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/qafix2-deploy.log 2>&1; echo $? > /tmp/qafix2-deploy.exit' &
```
When `/tmp/qafix2-deploy.exit` exists it must say `0`. Report any "Refusing to start" line. Then the admin site and the proxy:
```bash
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null
```
Health: `curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health` three times (200 each), plus the app and `admin.unifolio.in` (200). Zero tracebacks in the backend log. Leave the old link `ls-staging.unifolio.in` exactly as it is (owner decision).

## Part D: data jobs
**D1. Load the PIN directory. GATE: say what you are about to run.**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend python scripts/jobs/refresh_pin_directory_monthly.py </dev/null; echo pin_exit=$?
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select count(*), count(distinct pin) from pin_directory" -c "select pin, office_name, district, state from pin_directory where pin = '"'"'400001'"'"' limit 3"' </dev/null
```
Expect the log line `loaded 164890 offices`, counts 164890 and 19486, and PIN 400001 giving MUMBAI / MH (state spelled as the file has it). Re-running is safe (the job replaces its own rows). STOP if the exit is not 0.

**D2. Expense ratios (TER). GATE.** The job now exits non-zero and writes `ALERT ter-daily: <failed> of <total> pages failed` when AMFI refuses a page. Run once: `scripts/jobs/refresh_ter_daily.py --month 11-2026`. If it exits 1 with 429, do not loop: report the alert line and wait at least ten minutes before one retry; December (`--month 12-2026`) only after November succeeds. Report rows added, and for Parag Parikh Flexi Cap Direct Growth the latest ratio and month.

**D3. Rebuild the Scorer rankings (manager-owned, after D2).** Use the rankings rebuild the manager already has (the same one used for the Scorer V2 publication); report the run's counts. Then re-run Step 0 item 3 and say whether Parag Parikh now has a rank.

## Part E: checks that prove the fixes
**E1. Text proof.** Front end (each count at least 1):
```bash
for p in 'Run in background' 'Data sources' 'Open Portfolio tab' 'Estimates only, not tax advice' 'Expense ratio missing for now' 'No past holdings yet.'; do printf '%s: ' "$p"; sudo docker compose exec -T caddy sh -c "grep -rlF '$p' /srv/frontend-redesign/assets | wc -l" </dev/null; done
```
Back end: `sudo docker compose exec -T backend sh -c "grep -rlF 'tax rules version' app/services/reports | wc -l; grep -rlF 'ALERT ter-daily' scripts/jobs | wc -l" </dev/null` (each at least 1). Also report the count of front-end bundle files that still contain the text `newTag` (expect 0).

**E2. Allocation agrees (read-only, owner's test account in terminal B).** On Home, the wealth bar shares add to 100.0; on Investments the donut shares add to 100.0; the property total is the same on Home, Investments and the property page. The Mutual Funds share may differ between the bar and the donut when the account holds a gold fund (accepted, see summary). Report the numbers.

**E3. Tax PDF total (Step 0 item 5).** Compare screen and PDF as written in B2.5.

**E4. Optional, only with the owner's yes: CSP.** A report-only `Content-Security-Policy-Report-Only` header in Caddy for the app host (R2-22). Skip if the owner says nothing.

**E5. Optional, only with the owner's yes: the duplicate Delhi valuation.** The Delhi house (PIN 110001) has two identical 1 Jan 2026 purchase valuations of ₹1 crore saved three minutes apart. Show both rows (id, date, value, source, created_at) and delete only the newer one by id, inside a transaction you show before committing.

## Part F: the export check (needs the owner for about ten minutes)
Ask the owner to run, in terminal B, one after the other, and say when each finishes or fails: **(1)** Tax & Gains, "Create report", ONE member; **(2)** the same for the whole family; **(3)** Analytics, "Export PDF" for the whole family (this is the one that failed on 17 Dec); **(4)** Tax report, press "Run in background" while it builds, move to another page and say when the chip says "Your report is ready. Open". After each run:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose logs --since 3m backend </dev/null | grep -E "export (finished|timing|diag)" | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/***@***/g' | tail -6
```
- **Pass:** `export finished: status=ready` with `pdf_bytes` above 0 and no `export diag` line.
- **Fail:** copy the `export finished`, `export timing` and `export diag` lines. A diag line now ends with `pending <section ids>`: those are the sections that never reported ready. Then, at once and without asking: `bash scripts/qa-fixes-print-diagnosis3.sh 10 2>&1 | tee /tmp/qa-fixes-print-diagnosis4.txt` (read-only) and report both. Do not retry more than twice.

## Part G: report back to the owner for the re-test (QA round 3)
Screens to re-check against `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html`: RT-03 Analytics PDF (family), RT-04 background chip, RT-11/RT-12 Add data and Add Investment (pop-up for the member, then the whole page), RT-14 no permanent "New" badges, RT-21 score card (no empty left space), RT-25 ranks and tooltips, RT-27 old score pages gone, RT-31 locality fills from the PIN, RT-33 Data sources, RT-34 news links, RT-36 compare from the watchlist, plus a numbers pass (Home bar and Investments donut, property total).

## Rollback (only on the owner's word)
Code: `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" before-qafix2`, then `docker tag leapswitch-backend:before-qafix2 leapswitch-backend:latest` and recreate backend, worker and caddy. There is no migration to undo. The PIN rows are additive and can stay (or `delete from pin_directory`). The full database restore (`restore.sh` with the C1 dump) is for a data fault only and needs the owner's explicit word.

## Final report (one message)
1. Part A results (tag hash, Postgres-only test counts and failure names, front-end counts, PIN file row count). 2. Hash on the VM, Alembic head (`0099`), health codes. 3. Step 0 answers 1 to 4 with their numbers. 4. Each Part D result with the numbers asked for. 5. Part E outputs. 6. Part F: for each of the four exports, pass or the log lines. 7. Anything that differed from this guide, in plain words. Mask e-mail addresses and never include secrets.
