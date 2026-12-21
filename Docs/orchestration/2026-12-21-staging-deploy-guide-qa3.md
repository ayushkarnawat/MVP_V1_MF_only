# Staging deploy guide: QA round 3 and stakeholder fixes, 21 Dec 2026

**Tag: `qa3-rc1` = `305578e4b064cd1eb9e373f5819ef9edcbb9b84b` (branch `leapswitch-redesign`, pushed). Alembic head moves `0099` to `0100`: ONE small migration (a new table `degraded_parts`, nothing else touched).** Staging now runs `nov-amc-rc1` (`37fbc28c8ef06a345f886a9041ffe77fb5f21335`, Alembic `0099`).

**Run by the manager's Claude, start to finish, in one go.** Stop only at a STOP or a GATE. At the end write ONE report (see "Final report"). Plan this release implements: `Docs/orchestration/2026-12-21-qa-stakeholder-fixes-plan.html`.

## One-screen summary
- **What changes for users:**
  - The Analytics "Export PDF" stops timing out (the print page no longer waits for the Fund scores section, which prints on its own last page).
  - The rupee sign is drawn by a one-glyph Manrope font on screen and in the PDF (no more block glyph).
  - Explore "Fund at a glance" no longer fails for the funds that have no stored expense ratio (Nippon India Large Cap and about 70 others).
  - Home allocation: funds with no holdings file are sorted by their fund category instead of all going to "Others", with a footnote and a "by category" tag; the Others pop-up has two groups.
  - Import summary: "New funds (N)" is a scrollable list, not one comma-joined line.
  - Tax and gains: the tiles show 20%, 12.5%, 4% cess and "Debt fund gains at your slab, N%" (they read the right fields now).
  - Caches: the holdings, peer, category-ranking and distributor caches carry a data version, so the three backend workers agree after an import (the -17.9% lifetime return). The browser cache is cleared after every successful write.
  - **New:** "Quietly failing parts": a guard that skips a failing tile now also records it; an hourly job emails the owner admins; Admin, Today has a new tile and lines.
- **One migration (0100), one new cron line (`degraded-digest-hourly`), no new `.env` value.**
- **No data load in this release.** The November by-hand imports are already done (`nov-amc-rc1` record). The Home allocation fix shows fully after the next nightly recompute (06:30 IST), see Part D.
- **Not in this release:** date labels on every number and the AMC data plan items (they live in the AMC plan, section V); rationalising features (out of scope).
- **Known and accepted (do not "fix" on the VM):** a repeated failure is recorded at most once per ten minutes per worker; the holdings fingerprint cannot see a plan-type or member-name change (the 15-minute cache time still applies); the Others pop-up has two groups, not three.

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, Postgres-only tests, front-end checks |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome signed in as the owner's test account, plus a window on `admin.unifolio.in` | the owner's checks |

Rules: one command at a time, show its output; `sudo docker compose ...` with `</dev/null` on every `run` or `exec`; never print `.env` values or `DATABASE_URL`; **never delete or move `/opt/unifolio`**; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked; mask e-mail addresses in anything you paste back; never use `--force` on the deploy script. Name the system in the report: "LeapSwitch VM behind ls-redesign" (nothing on AWS).

## Part A (terminal A): prove it before touching the VM
**A1. The tag.**
```bash
git fetch origin --tags --force && git rev-parse "qa3-rc1^{commit}"   # must equal 305578e4b064cd1eb9e373f5819ef9edcbb9b84b
git merge-base --is-ancestor nov-amc-rc1 qa3-rc1 && echo nov-amc-rc1-contained
git ls-remote origin refs/tags/qa3-rc1
```
STOP if the hash differs or the tag is not contained.

**A2. Postgres-only tests.** From `backend/` with `TEST_DATABASE_URL` set: `python -m pytest tests/functional_postgres -q -p no:cacheprovider; echo exit=$?`. Report the counts and every failure name. The six Postgres-only failures known from the MF release are not regressions: say if they match.

**A3. Migration on a throw-away Postgres database (never staging).** Create an empty database, run `alembic upgrade head`, then `alembic downgrade 0099`, then `alembic upgrade head` again. Expect no error, head `0100`, and the table `degraded_parts` with unique constraint `uq_degraded_parts_feature_kind_scope` and index `ix_degraded_parts_last_seen`. Drop the database afterwards.

**A4. Front end.** From `frontend/` (WSL): `npx tsc -b && npx oxlint src && npx vitest run`. Expected: types clean, 0 lint errors (95 old warnings), all tests pass (the last full run: 1,104 files and 10,364 tests).

**A5. Back end, known failures.** The full back-end suite on the laptop had three known failures that also fail on a clean checkout (`test_allocation_shares_agree` real-estate test, `test_dump_wire_samples` individual-fund drift, the cron-snapshot shell script test). Say if you see any other failure.

## Part B (terminal V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
df -h / | tail -1; sudo crontab -l > ~/crontab.before-qa3.$(date +%F)
cd /opt/unifolio-redesign && git fetch origin --tags --force && git merge-base --is-ancestor HEAD "qa3-rc1^{commit}" && echo contained || echo NOT-contained
```
Expect: Alembic `0099`, all containers up, at least 10 GB free (the deploy script refuses under 10 GB: if short, run `sudo docker builder prune -a -f` and say so), `contained`. Note the VM branch name. STOP on `NOT-contained`. Do not deploy while an import, a recompute or a job from the crontab is running (`sudo docker compose ps`, and the 06:30 IST recompute window).

## Part C: the switch
**C1. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`; then list the bucket's `postgres/` prefix: today's dump must be there, size above zero. Keep the file name: it is the database rollback.

**C2. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-qa3 HEAD && git rev-parse before-qa3
git checkout -B "<VM_BRANCH from B>" qa3-rc1 && git rev-parse HEAD && git status --short
```
`HEAD` must equal `305578e4b064cd1eb9e373f5819ef9edcbb9b84b`. Do not print `.env`.

**C3. Build the back end and keep a rollback image.**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest </dev/null && sudo docker tag leapswitch-backend:latest leapswitch-backend:before-qa3 </dev/null
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null    # one head: 0100
sudo docker compose run --rm -T backend sh -c 'ls scripts | grep -E "diagnose_qa_dec21|degraded_digest|data_date_census|diagnose_home_allocation"; ls scripts/jobs | grep degraded' </dev/null
```
Expect one head `0100` and the scripts listed (they are copied into the image with `COPY scripts`).

**C4. Migration. GATE.** This is the only step with a short stop.
```bash
sudo docker compose stop backend worker </dev/null
sudo docker compose run --rm -T backend alembic upgrade head </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
```
Expect one line `Running upgrade 0099 -> 0100` and `0100 (head)`. If it fails, nothing was applied (one transaction): report the error, do NOT continue with the back end stopped; bring the old containers back (`sudo docker compose up -d backend worker`, the `before-qa3` image is still tagged) and STOP.

**C5. Deploy. GATE.** Detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/qa3-deploy.log 2>&1; echo $? > /tmp/qa3-deploy.exit' &
```
When `/tmp/qa3-deploy.exit` exists it must say `0`. Report any "Refusing to start" line. Then the admin site and the proxy:
```bash
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null
```
Health: `curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health` three times (200 each), plus the app and `admin.unifolio.in` (200). Zero tracebacks in the backend log. Leave the old link `ls-staging.unifolio.in` as it is.

## Part D: cron job and recompute
**D1. Install the new cron line. GATE: show the diff first.**
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.qa3
diff ~/crontab.before-qa3.* ~/crontab.qa3
```
**Expected addition (and nothing else except path or wording moves):** `10 * * * * $RUN degraded-digest-hourly scripts/jobs/degraded_digest.py`. STOP if a line present before is gone, or a hand edit appears that the repo does not have: show it to the owner. After the owner's yes: `sudo crontab ~/crontab.qa3`, then `sudo crontab -l | grep degraded`.

**D2. Prove the new job runs once (read-only on an empty table).**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend sh /app/docker-entrypoint.sh python scripts/jobs/degraded_digest.py </dev/null; echo exit=$?
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select count(*) from degraded_parts"' </dev/null
```
Expect exit 0 and a summary with `rows_emailed=0` (no rows yet, so no email). Then open Admin, Jobs: `degraded-digest-hourly` is listed with its schedule.

**D3. Stored allocation recompute.** The Home allocation sorting uses fund lists stored in the nightly analytics sections. Sections computed before this deploy may lack them, so the full effect shows after the next `analytics-recompute-all` (06:30 IST). **Option, owner's yes needed (it is the same job the cron runs, heavy for a few minutes):** run `scripts/run_analytics_recompute.py --all` once now through `run-job.sh analytics-recompute-all`. Otherwise do nothing and re-run Part E item 5 after 06:30 IST tomorrow.

## Part E: checks that prove the fixes
**E1. Text proof.** Front end, all built files (each count at least 1):
```bash
for p in 'scroll for more' 'Names as in your statement' 'sorted by fund category' 'Looked through from holdings' 'Funds sorted by category' 'Debt fund gains at your slab, ' 'left out of these shares'; do printf '%s: ' "$p"; sudo docker compose exec -T caddy sh -c "grep -rlF '$p' /srv/frontend-redesign/assets | wc -l" </dev/null; done
sudo docker compose exec -T caddy sh -c "ls /srv/frontend-redesign/assets | grep -ci 'rupee'" </dev/null
```
Expect the rupee font files to be present (4 per bundle at least; report the number). Back end:
`sudo docker compose exec -T backend sh -c "grep -rlF 'value_not_in_peer_list' app/services/explore | wc -l; grep -rlF 'Quietly failing parts' app/services/admin | wc -l; ls alembic/versions | grep -c degraded_parts" </dev/null` (each at least 1).

**E2. Explore overview: read-only script, same way as the earlier VM rounds.** Through the entrypoint, with `sudo` and `< /dev/null`, as in the earlier VM rounds: `python -I /app/scripts/diagnose_qa_dec21.py --scheme-id 119492d1-3468-4fd0-b104-c33ecb72cd24`, with just `--scheme-id` (part B for the account with most folios runs too: read-only, ignore it). Before: 72 of 144 funds failed. **Expect `failed: 0`** (or a short list with a different error: paste it in full). The summary line "FAILED funds" check may still print counts of funds without a stored expense ratio: that is data, not an error.

**E3. Lifetime return, three workers.** Owner in terminal B, account `e1e8c6ed` (family value about ₹96,46,790): Performance, lifetime return. Reload the page six times: the number must be the same every time (about +9.3% a year) and never negative. Report what it shows.

**E4. The alert chain. GATE for the email (it emails the real owner admin addresses).** Owner opens "Fund at a glance" for Nippon India Large Cap and two other funds that used to fail. Then:
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select feature, kind, count(*) as places, sum(count) as times, max(last_seen) from degraded_parts group by 1,2 order by 1,2"' </dev/null
```
Expect rows for `Explore overview` / `value_not_in_peer_list` if those funds still lack a stored ratio (an empty table is also fine: it means the funds now have their value in the peer list). Admin, Today shows the tile "Quietly failing parts" and its lines. With the owner's yes, run `degraded_digest.py` once as in D2: expect `rows_emailed` above 0 and ONE email to the owner admins ("Unifolio: ... quietly failing"); say it arrived.

**E5. Home allocation (owner, terminal B, the account where Others was large: Prateek's family and his member with Invesco and Mahindra funds).** After the November imports Invesco and Mahindra funds have holdings files, so Others should already be small. Check, and say what you see: the donut classes add to 100; Equity is close to the member's real share; if any fund is still placed by its fund category, the footnote "N% sorted by fund category, not holdings. Holdings as on <month> or later." is shown and those funds carry "by category" in the pop-up; the Others pop-up has the two groups. If the screen has not changed, repeat after the recompute (D3) before calling it a failure.

**E6. Tax and gains (owner).** FY 2026-27, a member with sales: the tiles read "Equity STCG at 20%", "Incl. 4% cess", the estimate card shows "LTCG above ₹1,25,000 at 12.5%", "Cess 4%", and "Debt fund gains at your slab, N%" when a slab is set. No tile shows "0%".

**E7. Rupee sign (owner, real browser).** Home wealth number, Investments and Tax tiles show a proper ₹, not a block. In Chrome DevTools, Elements, Computed, "Rendered Fonts" for a big bold rupee amount lists "Unifolio Rupee". Report a screenshot of one big amount.

**E8. Import summary (owner, only if a test statement is at hand).** Add a statement with new funds for a test member: the dialog shows "New funds (N)", a scrolling list after 6 rows with "scroll for more", and the line "Names as in your statement. Amounts and units are in Portfolio.". Skip if no statement is at hand and say so.

## Part F: the export check (needs the owner for about ten minutes)
Ask the owner to run, in terminal B, one after the other, and say when each finishes or fails: **(1)** Analytics, "Export PDF", ONE member, all sections; **(2)** the same for the whole family with all sections selected (this is the one that failed on 20 Dec with `pending analytics-scores`); **(3)** Tax and Gains, "Create report", one member and then the whole family. After each, in terminal V:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose logs --since 3m backend </dev/null | grep -E "export (finished|timing|diag)" | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/***@***/g' | tail -6
```
- **Pass:** `export finished: status=ready` with `pdf_bytes` above 0 and no `export diag ... pending` line. The owner opens the PDF: the last page is "Fund scores" when the scope has ready scores, and every ₹ is a proper rupee sign.
- **Fail:** copy the `export finished`, `export timing` and `export diag` lines (the diag line ends with `pending <section ids>`), then at once and read-only: `bash scripts/qa-fixes-print-diagnosis3.sh 10 2>&1 | tee /tmp/qa3-print-diagnosis.txt`, and report both. Do not retry in a loop.
- A failed export also adds a row to `degraded_parts` (feature "PDF export"): say if you see one.

## Part G: report back to the owner for the re-test
Screens to re-check, with the plan's expected result: Analytics PDF (both scopes), Explore fund pages (Nippon India Large Cap, Edelweiss Mid Cap, Kotak Multi Cap), Home allocation (donut, footnote, both pop-up groups), Performance lifetime return (stable across reloads), Tax and gains tiles, the rupee sign on the three screens where it was a block, the import summary list, Admin, Today (tile and lines), Admin, Jobs (new job).

## Rollback (only on the owner's word)
Code: `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" before-qa3`, then `docker tag leapswitch-backend:before-qa3 leapswitch-backend:latest`, rebuild the front end through `deploy-redesign.sh --full` or recreate backend, worker and caddy, and restore the old crontab: `sudo crontab ~/crontab.before-qa3.<date>`. The new table `degraded_parts` is additive and may stay; the old code ignores it. To remove it: `alembic downgrade 0099` (stop backend and worker first). The full database restore (`restore.sh`) is a last resort and needs the owner.

## Final report (one message)
1. Part A results (tag hash, Postgres-only test counts and failure names, migration up/down on the throw-away database, front-end counts). 2. Hash on the VM, Alembic head (`0100`), health codes, container list. 3. Part D: the cron diff, the first job run, the recompute choice. 4. Part E, each item with the numbers or text asked for (E2 as pasted output, E3 the six readings, E4 the query output and whether the email arrived, E5 to E8 what the owner saw). 5. Part F: for each export, pass or fail with the log lines. 6. Anything that differs from this guide, with the exact line. 7. Which gates the owner approved and when. Mask all e-mail addresses.
