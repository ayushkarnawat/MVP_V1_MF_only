# Staging deploy guide: load times and stopped SIPs, 24 Dec 2026

> **Do not run this guide (26 Dec 2026).** Load times and stopped SIPs go to staging together with Rule Radar, with the guide `2026-12-26-staging-deploy-guide-lt-sips-rr.md`.

**Tag: `lt-sips-rc2` = `f62498e277f3a50779094777393e082317a6b32d` (pushed). Alembic head moves `0102` to `0103`:** one new, empty table (`page_speed`). No existing table changes, no new `.env` name, no cron change. **Staging must already run the AMC release `amc-all-rc1` (`dbb3e70d9c07af7728e6274dba8d560439c93c68`, Alembic `0102`), and that release must have been checked.** If not, do not start.

(The tag `lt-sips-rc1` also exists. Do not use it: its measuring script stops at the SIP list.)

**Run by the manager's Claude, start to finish.** Stop only at a STOP or a GATE. At the end write ONE report (see "Final report"). Everything needed is in the repo. Plan: `Docs/orchestration/2026-11-17-batch-a4-load-times-investigation-report.html`.

## One-screen summary
- **Faster pages:** saved prices are used instead of a download, one fast XIRR calculator, fewer database questions, compressed replies, a smaller first load.
- **PDF report:** much smaller logos, and four long lists set closer together. No row and no percentage is left out.
- **SIPs:** each SIP is followed by its own dates and shows as **Stopped after three missed payments**, measured against the newest statement. The Journal uses the same limit.
- **Admin:** a new page "Page speed".
- **Caddy:** a missing file under `/assets/` now answers 404 instead of the page.
- **Numbers on screen stay the same.** What may differ is listed in E4.

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, tests |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome on the app and on `admin.unifolio.in` | the checks in Part E |

Rules: one command at a time, show its output. Put `</dev/null` on every `docker compose run` or `exec`, except where the command reads a file or a here-document. Never print `.env` values, `DATABASE_URL` or a session token. **Never delete or move `/opt/unifolio`.** Never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked. Never use `--force` on the deploy script. Never put a real statement into git or the report. Mask e-mail addresses. In the report call the system "LeapSwitch VM behind ls-redesign". **Do not start between 02:00 and 07:30 IST, nor while a job is running** (09:00, 10:30, 14:00): the timings would be wrong.

## Part A (terminal A): prove it before touching the VM
**A1. The tag.**
```bash
git fetch origin --tags && git rev-parse "lt-sips-rc2^{commit}"   # must equal f62498e277f3a50779094777393e082317a6b32d
git merge-base --is-ancestor amc-all-rc1 lt-sips-rc2 && echo amc-contained
git worktree add ../lt-rc1 lt-sips-rc2 && cd ../lt-rc1 && git rev-parse HEAD
```
STOP if a hash differs or the second line is missing. A2 to A4 run in `../lt-rc1/backend`, with the same Python environment as your AMC run (`requirements.txt` has not changed). This guide itself is on the branch `leapswitch-redesign`, not in the tag.

**A2. A throw-away Postgres 16 on the manager's laptop (never staging),** with the `pg_trgm` extension. The normal `postgres:16` Docker image has it. Use the way you used for the AMC release, or this (the password is only for this throw-away container):
```bash
docker run -d --rm --name lt-pg -e POSTGRES_PASSWORD=throwaway -p 127.0.0.1:55999:5432 postgres:16
until docker exec lt-pg pg_isready -U postgres; do sleep 1; done
for d in lt_mig lt_new lt_old; do docker exec lt-pg createdb -U postgres $d; done
```
**Migrations,** from `backend/` at the tag, with `DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/lt_mig` set for these commands only: `alembic upgrade head`, `alembic downgrade 0102`, `alembic upgrade head`. Expect no error and head `0103`. After each step `docker exec lt-pg psql -U postgres -d lt_mig -tc "select to_regclass('page_speed')"` gives the name, empty, the name. (On the owner's laptop only step `0102` to `0103` could be tested, up, down and up: it worked. The whole chain from empty needs `pg_trgm`, so it is tested here.)

**A3. The Postgres-only tests. This is their only full run: the owner's laptop has no complete Postgres.** About 120 tests, about 5 minutes, from `backend/` at the tag:
```bash
TEST_DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/lt_new python -m pytest tests/functional_postgres -q -p no:cacheprovider 2>&1 | tee ~/pg.new.txt | tail -30
```
- All pass, or a few are skipped: go on. `test_page_speed_pg.py` must be among the passed.
- **Any failure or error:** run the same tests on the AMC release, in a second worktree, against the other database, and compare:
```bash
git worktree add ../lt-base amc-all-rc1 && cd ../lt-base/backend
TEST_DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/lt_old python -m pytest tests/functional_postgres -q -p no:cacheprovider 2>&1 | tee ~/pg.old.txt | tail -30
diff <(grep -E '^(FAILED|ERROR)' ~/pg.old.txt | cut -d' ' -f1-2 | sort) <(grep -E '^(FAILED|ERROR)' ~/pg.new.txt | cut -d' ' -f1-2 | sort)
```
  A line that starts with `>` is new in this release: **STOP** and send it with its error text. The same failures in both runs are not from this release: list them in the report and go on.
- **Do not start Part C before this step is finished.** Afterwards: `docker stop lt-pg` (this removes the container), and `git worktree remove ../lt-base` if you made it. Keep `../lt-rc1` until the report is written.

**A4. The full back-end suite, in the background while you go on with Part B:** `python -m pytest tests -q -p no:cacheprovider`, during the day. On the owner's laptop (24 Dec, Windows): 16,024 passed, 1 failed. That one is the cron snapshot test (`test_watch_missed_runs`), which cannot pass with Windows paths; in WSL it must pass. Finish it before C5. STOP on any other failure.

## Part B (terminal V): pre-flight and the "before" numbers
**B1. State. GATE.**
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
df -h / | tail -1; sudo crontab -l > ~/crontab.before-lt
cd /opt/unifolio-redesign && git fetch origin --tags && git merge-base --is-ancestor HEAD "lt-sips-rc2^{commit}" && echo contained || echo NOT-contained
```
Expect branch `leapswitch-redesign`, hash `dbb3e70d...`, a clean tree, Alembic `0102`, all containers up, at least 10 GB free, `contained`. Under 10 GB: `sudo docker builder prune -a -f`, and say so. **STOP on `NOT-contained` or another hash:** staging then has something this release does not contain, and the owner's Claude must make a new tag.
Ask the manager: "Was the AMC release checked, with no open problem?" Go on only after a yes.

**B2. The measuring scripts,** copied from the new tag into the running container's `/tmp` (the app is not touched):
```bash
mkdir -p ~/lt && cd /opt/unifolio-redesign
for f in measure_pages measure_release_staging measure_export_staging; do git show lt-sips-rc2:backend/scripts/$f.py > ~/lt/$f.py; done
cd deploy/leapswitch && for f in ~/lt/*.py; do sudo docker compose cp "$f" backend:/tmp/; done
```
Then the manager types the sign-in address of the **QA household** (invented data only, never a real person's account); it is not shown:
```bash
read -rs QA_EMAIL && export QA_EMAIL && echo ok
```

**B3. The "before" numbers.** Restarting empties the memory, so the first run is a true first visit. The app is away for about 20 seconds: ask the manager first.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
measure() { sudo --preserve-env=QA_EMAIL docker compose exec -T -e PYTHONPATH=/app -e QA_EMAIL backend /app/docker-entrypoint.sh python /tmp/measure_release_staging.py "$@" </dev/null; }
sudo docker compose restart backend </dev/null; sleep 30
measure --repeat 1 | tee ~/lt/first.before.txt
measure --repeat 10 --sips | tee ~/lt/again.before.txt
```
Both must end with `temporary session deleted`. A page that says `HTTP 404` or `HTTP 422` (Gold, Real Estate, Tax without data) is noted, not a STOP.

**B4. One full PDF, before.** About 3 to 5 minutes:
```bash
sudo --preserve-env=QA_EMAIL docker compose exec -T -e PYTHONPATH=/app -e QA_EMAIL backend /app/docker-entrypoint.sh sh -c 'python /tmp/measure_export_staging.py --quick --mint-session-for-email "$QA_EMAIL"' </dev/null | tee ~/lt/pdf.before.txt
```

**B5. Folios without a "last seen" date.** The new SIP rule uses it:
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select count(*) as folios, count(*) filter (where last_seen_as_of is null) as without_date, count(*) filter (where units_check = '"'"'differs'"'"') as differs from folios"' </dev/null
```
Note the three numbers. If `without_date` is not 0, do D1.

## Part C: the switch
**C1. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`. Then list the bucket's `postgres/` prefix: today's dump must be there, size above zero. Keep the file name.

**C2. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-lt-sips HEAD && git rev-parse before-lt-sips
git checkout -B leapswitch-redesign lt-sips-rc2 && git rev-parse HEAD && git status --short
```
`HEAD` must equal `f62498e277f3a50779094777393e082317a6b32d`.

**C3. The web server settings, checked before they are used:**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T --no-deps caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile </dev/null 2>&1 | tail -2
```
Expect `Valid configuration`. STOP otherwise.

**C4. Build, and keep a rollback image.**
```bash
sudo docker tag "$(sudo docker inspect -f '{{.Image}}' "$(sudo docker compose ps -q backend </dev/null)")" leapswitch-backend:before-lt-sips
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null    # one head: 0103
```

**C5. Migration. GATE.** Part A must be finished. The app stays up: one new table, which the running code ignores.
```bash
sudo docker compose run --rm -T backend alembic upgrade head </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
```
Expect `0102 -> 0103` and `0103 (head)`. If it fails: STOP and report.

**C6. Deploy. GATE.** Detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/lt-deploy.log 2>&1; echo $? > /tmp/lt-deploy.exit' &
```
When `/tmp/lt-deploy.exit` exists it must say `0`. Then:
```bash
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null; sudo docker compose logs --tail 20 worker </dev/null
for i in 1 2 3; do curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health; done
curl -s -o /dev/null -w '%{http_code}\n' https://ls-redesign.unifolio.in; curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in
curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in/admin/api/page-speed
```
Expect `200` five times, then `401` (signed out), and no traceback. Leave the old link `ls-staging.unifolio.in` as it is.

**C7. The web server, from outside.**
```bash
A=$(curl -s https://ls-redesign.unifolio.in/ | grep -o '/assets/[^"]*\.js' | head -1); echo "$A"
curl -sI "https://ls-redesign.unifolio.in$A" | grep -iE '^HTTP|cache-control'
curl -sI https://ls-redesign.unifolio.in/assets/not-there.js | grep -iE '^HTTP|cache-control'
curl -sI https://ls-redesign.unifolio.in/portfolio | grep -iE '^HTTP|cache-control|strict-transport'
```
Expect: `200` with `max-age=31536000, immutable`; `404` without that header; `200` with `no-cache` and the `strict-transport` line. Compressed API replies are checked in E4. STOP if the page itself (`/portfolio`) is not `no-cache`.

**C8. Cron:** nothing changes. `sudo crontab -l | diff ~/crontab.before-lt - && echo same` must print `same`.

## Part D: data
**D1. Only if B5 showed folios without a date.** First without `--apply`, which changes nothing, and show its output:
```bash
sudo docker compose run --rm -T backend python scripts/backfill_source_layer.py </dev/null
```
GATE. After a yes, the same with `--apply`. Then B5 again.

**D2. One analytics rebuild for the QA household,** so that the stored sections come from the new code: sign in as the QA household and import its newest synthetic statement again. Note how many seconds the analytics cards take to appear.

## Part E: checks
**E1. The "after" numbers.** Wait until D2's rebuild is over. The scripts are in the image now, but `/tmp` is new, so copy them again:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && for f in ~/lt/*.py; do sudo docker compose cp "$f" backend:/tmp/; done
sudo docker compose restart backend </dev/null; sleep 30
measure --repeat 1 | tee ~/lt/first.after.txt
measure --repeat 10 --sips | tee ~/lt/again.after.txt
diff <(sed -n '/^SIPs/,$p' ~/lt/again.before.txt) <(sed -n '/^SIPs/,$p' ~/lt/again.after.txt)
```
If `measure` or `QA_EMAIL` is gone (new terminal), repeat those lines of B2 and B3.

**E2. Three full PDFs in a row:** run B4's command three times, into `~/lt/pdf.after1.txt`, `2` and `3`. All must be ready. Report the seconds of each. **STOP if one fails or takes longer than before.**

**E3. Targets.** Fill in this table for the report:
| What | Target | Before | After |
|---|---|---|---|
| Overview, first visit / again | 3 s / 2 s | | |
| Portfolio, first visit / again | 3 s / 2 s | | |
| Every other page, first visit / again | 3 s / 2 s | | |
| Analytics ready after an import (D2) | 30 s | not measured | |
| Full PDF (slowest of three) | 60 s, never over 120 s | | |

A page that is **slower** than before is reported on its own line. A missed target is not a STOP.

**E4. On the screen (terminal B, the QA household; the manager looks).** Light and dark.
1. Overview, Portfolio, Holdings, Explore fund page, Gold: they open and show the same amounts as before. Prices, dates and percentages may only differ if a new price arrived in between. The **number of active SIPs and the monthly SIP total** (Overview, Portfolio, Home) may differ for the reasons in point 2.
2. Overview, SIPs: compare with E1's `diff`. **Every line of that diff must have one of these reasons:** three payments missed (now Stopped); a quarterly SIP between payments (now Active); a changed amount or day followed as one SIP; a bounced payment not counted; two SIPs that were one row; one SIP whose payment day moves and that was counted twice (`x2` becomes `x1`). A line without a reason goes in the report exactly as it is.
3. "This Month": a payment that is due but not covered by a statement yet has the tag "Expected". The Stopped tab shows "Last paid" with a date.
4. Download the full PDF: the logos are sharp, and the lists Common Holdings, All Stocks, Top Holdings by Fund and Top Fund Pairs are complete and readable.
5. Chrome, F12, Network: reload the Overview and click a reply from `ls-staging-api` that is larger than 1 kB. Its response headers show `content-encoding: zstd` or `gzip`. The downloaded PDF has no such header.
6. Leave a tab of the app open from before the deploy and click on another page: it opens (it may reload itself once).

**E5. Admin, "Page speed"** (an owner account): the page opens and lists parts after a minute or two. The numbers are small on the first day.

**E6. The next morning after 07:30 IST:** `sudo docker compose logs --since 8h backend worker 2>&1 </dev/null | grep -c Traceback`, and Home and Overview open with yesterday's prices. If the number is not 0, paste the last traceback.

Clean up: `rm -r ~/lt/*.py; unset QA_EMAIL`. Keep the text files until the owner has read the report.

## Rollback (only on the owner's word)
1. Code: `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign before-lt-sips`, then `cd deploy/leapswitch`, `sudo docker tag leapswitch-backend:before-lt-sips leapswitch-backend:latest`, `sudo ./scripts/deploy-redesign.sh` (builds the old app and Admin site), then `sudo docker compose up -d --force-recreate caddy backend worker </dev/null`.
2. Database: leave it at `0103`; the old code ignores the new table. The old code cannot run `alembic` commands against `0103`; to go back fully, run `sudo docker compose run --rm -T backend alembic downgrade 0102 </dev/null` **before** step 1.
3. Browsers that opened the new version load the old one on the next visit, because the page itself is never kept.
4. A full database restore (`restore.sh`) is the last resort and needs the owner.

## Final report (one message, in ONE code block)
1. Part A: tag hash, migration up, down, up; **the Postgres-only tests: passed, failed, skipped, and the name and error line of every failure**; the full suite's counts and failure names. 2. B1's state, B5's numbers, whether D1 ran. 3. Hash on the VM, Alembic head, health codes, containers, backup file name, C7's lines. 4. E3's table, both complete tables of `measure`, and the PDF seconds before and after. 5. The SIP `diff` with a reason for each line. 6. What the manager saw in E4 and E5. 7. E6, or "due tomorrow". 8. Anything that differs from this guide, with the exact line. 9. Which gates were approved, by whom and when. Mask all e-mail addresses; no session token.
