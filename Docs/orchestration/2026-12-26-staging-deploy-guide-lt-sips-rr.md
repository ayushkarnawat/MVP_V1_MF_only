# Staging deploy guide: load times, stopped SIPs and Rule Radar together, 26 Dec 2026

**Tag: `lt-sips-rr-rc1` = `27b3e3a590613d159d40404aef8fcb563153f72b` (pushed). Alembic head moves `0102` to `0104`:** two new tables (`page_speed`, `reg_items`) and eight new rows in `admin_reminders`. No existing column changes, no new `.env` name. **The cron file changes: three new jobs, one job at a new time (Part F).** **Staging must already run the AMC release `amc-all-rc1` (`dbb3e70d9c07af7728e6274dba8d560439c93c68`, Alembic `0102`), and that release must have been checked.** If not, do not start.

(This guide replaces `2026-12-24-staging-deploy-guide-lt-sips.md`. The tags `lt-sips-rc1` and `lt-sips-rc2` are older: do not deploy them.)

**Run by the manager's Claude, start to finish.** Stop only at a STOP or a GATE. At the end write ONE report (see "Final report"). Everything needed is in the repo. Plans: `Docs/orchestration/2026-11-17-batch-a4-load-times-investigation-report.html` and `Docs/orchestration/2026-12-18-rule-radar-plan.html`.

## One-screen summary
- **Faster pages:** saved prices are used instead of a download, one fast XIRR calculator, fewer database questions, compressed replies, a smaller first load.
- **PDF report:** much smaller logos, and four long lists set closer together. No row and no percentage is left out.
- **SIPs:** each SIP is followed by its own dates and shows as **Stopped after three missed payments**, measured against the newest statement. The Journal uses the same limit.
- **Rule Radar:** seven public pages of SEBI, RBI, Income Tax and AMFI are read every 2 hours in the daytime; a title that concerns us sends one email. New Admin page "Rule radar". A Friday list, eight dated reminders, and a short email on days when fund house files arrive.
- **Data jobs no longer fail quietly:** fund size, expense ratios, gold bond notices, contacts and fund categories now end with an error, and so an email, when a file has nothing usable.
- **Admin:** a new page "Page speed".
- **Caddy:** a missing file under `/assets/` now answers 404 instead of the page.
- **Numbers on screen stay the same.** What may differ is listed in E4.

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, tests |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome on the app and on `admin.unifolio.in` | the checks in Part E |

**Order matters:** Parts A to E are load times and SIPs, Part F is Rule Radar. The new cron lines go in only in Part F, so that no new job disturbs the timings of Part E.

Rules: one command at a time, show its output. Put `</dev/null` on every `docker compose run` or `exec`, except where the command reads a file or a here-document. Never print `.env` values, `DATABASE_URL` or a session token. **Never delete or move `/opt/unifolio`.** Never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked. Never use `--force` on the deploy script. Never put a real statement into git or the report. Mask e-mail addresses. In the report call the system "LeapSwitch VM behind ls-redesign". **Do not start between 02:00 and 07:30 IST, nor while a job is running** (09:00, 10:30, 14:00): the timings would be wrong.

## Part A (terminal A): prove it before touching the VM
**A1. The tag.**
```bash
git fetch origin --tags && git rev-parse "lt-sips-rr-rc1^{commit}"   # must equal 27b3e3a590613d159d40404aef8fcb563153f72b
git merge-base --is-ancestor amc-all-rc1 lt-sips-rr-rc1 && echo amc-contained
git worktree add ../lt-rc1 lt-sips-rr-rc1 && cd ../lt-rc1 && git rev-parse HEAD
```
STOP if a hash differs or the second line is missing. A2 to A4 run in `../lt-rc1/backend`, with the same Python environment as your AMC run (`requirements.txt` has not changed). This guide itself is on the branch `leapswitch-redesign`, not in the tag.

**A2. A throw-away Postgres 16 on the manager's laptop (never staging),** with the `pg_trgm` extension. The normal `postgres:16` Docker image has it. Use the way you used for the AMC release, or this (the password is only for this throw-away container):
```bash
docker run -d --rm --name lt-pg -e POSTGRES_PASSWORD=throwaway -p 127.0.0.1:55999:5432 postgres:16
until docker exec lt-pg pg_isready -U postgres; do sleep 1; done
for d in lt_mig lt_new lt_old; do docker exec lt-pg createdb -U postgres $d; done
```
**Migrations,** from `backend/` at the tag, with `DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/lt_mig` set for these commands only: `alembic upgrade head`, `alembic downgrade 0102`, `alembic upgrade head`. Expect no error and head `0104`. After each step `docker exec lt-pg psql -U postgres -d lt_mig -tc "select to_regclass('page_speed'), to_regclass('reg_items')"` gives both names, two empty fields, both names. (On the owner's laptop only the steps from `0102` to `0104` could be tested, up, down and up: they worked. The whole chain from empty needs `pg_trgm`, so it is tested here.)

**A3. The Postgres-only tests. This is their only full run: the owner's laptop has no complete Postgres.** About 120 tests, about 5 minutes, from `backend/` at the tag:
```bash
TEST_DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/lt_new python -m pytest tests/functional_postgres -q -p no:cacheprovider 2>&1 | tee ~/pg.new.txt | tail -30
```
- All pass, or a few are skipped: go on. `test_page_speed_pg.py` must be among the passed.
- Then the Rule Radar tests, with the same `TEST_DATABASE_URL` in front: `python -m pytest tests/services/reg_watch tests/scripts/test_reg_watch_poll.py -q -p no:cacheprovider`. **All must pass and none may be skipped.** STOP otherwise.
- **Any failure or error:** run the same tests on the AMC release, in a second worktree, against the other database, and compare:
```bash
git worktree add ../lt-base amc-all-rc1 && cd ../lt-base/backend
TEST_DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/lt_old python -m pytest tests/functional_postgres -q -p no:cacheprovider 2>&1 | tee ~/pg.old.txt | tail -30
diff <(grep -E '^(FAILED|ERROR)' ~/pg.old.txt | cut -d' ' -f1-2 | sort) <(grep -E '^(FAILED|ERROR)' ~/pg.new.txt | cut -d' ' -f1-2 | sort)
```
  A line that starts with `>` is new in this release: **STOP** and send it with its error text. The same failures in both runs are not from this release: list them in the report and go on.
- **Do not start Part C before this step is finished.** Afterwards: `docker stop lt-pg` (this removes the container), and `git worktree remove ../lt-base` if you made it. Keep `../lt-rc1` until the report is written.

**A4. The full back-end suite, in the background while you go on with Part B:** `python -m pytest tests -q -p no:cacheprovider`, during the day. On the owner's laptop (26 Dec, Windows) everything passed except one test. That one is the cron snapshot test (`test_watch_missed_runs`), which cannot pass with Windows paths; in WSL it must pass. Finish it before C5. STOP on any other failure.

## Part B (terminal V): pre-flight and the "before" numbers
**B1. State. GATE.**
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
df -h / | tail -1; sudo crontab -l > ~/crontab.before-lt
cd /opt/unifolio-redesign && git fetch origin --tags && git merge-base --is-ancestor HEAD "lt-sips-rr-rc1^{commit}" && echo contained || echo NOT-contained
```
Expect branch `leapswitch-redesign`, hash `dbb3e70d...`, a clean tree, Alembic `0102`, all containers up, at least 10 GB free, `contained`. Under 10 GB: `sudo docker builder prune -a -f`, and say so. **STOP on `NOT-contained` or another hash:** staging then has something this release does not contain, and the owner's Claude must make a new tag.
Ask the manager: "Was the AMC release checked, with no open problem?" Go on only after a yes.

**B2. The measuring scripts,** copied from the new tag into the running container's `/tmp` (the app is not touched):
```bash
mkdir -p ~/lt && cd /opt/unifolio-redesign
for f in measure_pages measure_release_staging measure_export_staging; do git show lt-sips-rr-rc1:backend/scripts/$f.py > ~/lt/$f.py; done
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

**B6. Do the seven regulator pages open from this server?** Only public pages, no database. Skip this if you already ran it for the owner; then put that output in the report.
```bash
cd /opt/unifolio-redesign && git show origin/leapswitch-redesign:Docs/orchestration/rr-reference/check_pages_from_server.py > ~/lt/rr-check.txt
cd deploy/leapswitch && sudo docker compose run --rm -T --no-deps backend python - < ~/lt/rr-check.txt | tee ~/lt/rr-check.out.txt
```
If a page fails, run it once more after five minutes. **A page that refuses is never a STOP:** the watcher skips it and reads the others. Do not try to work around a refusal (no proxy, no other browser name). F3 says what to do.

## Part C: the switch
**C1. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`. Then list the bucket's `postgres/` prefix: today's dump must be there, size above zero. Keep the file name.

**C2. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-lt-sips-rr HEAD && git rev-parse before-lt-sips-rr
git checkout -B leapswitch-redesign lt-sips-rr-rc1 && git rev-parse HEAD && git status --short
```
`HEAD` must equal `27b3e3a590613d159d40404aef8fcb563153f72b`.

**C3. The web server settings, checked before they are used:**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T --no-deps caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile </dev/null 2>&1 | tail -2
```
Expect `Valid configuration`. STOP otherwise.

**C4. Build, and keep a rollback image.**
```bash
sudo docker tag "$(sudo docker inspect -f '{{.Image}}' "$(sudo docker compose ps -q backend </dev/null)")" leapswitch-backend:before-lt-sips-rr
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null    # one head: 0104
```

**C5. Migration. GATE.** Part A must be finished. The app stays up: two new tables, which the running code ignores.
```bash
sudo docker compose run --rm -T backend alembic upgrade head </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
```
Expect `0102 -> 0103`, `0103 -> 0104` and `0104 (head)`. If it fails: STOP and report. **From here on, do not leave the VM on the old code: go on with C6 the same day.** The old code cannot send the eight new reminders properly (the first is due on 4 January).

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
curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in/admin/api/radar
grep -l "What regulators published" /opt/unifolio-redesign/frontend/dist-admin/assets/*.js
```
Expect `200` five times, then `401` twice (signed out), one file name, and no traceback. Leave the old link `ls-staging.unifolio.in` as it is.

**C7. The web server, from outside.**
```bash
A=$(curl -s https://ls-redesign.unifolio.in/ | grep -o '/assets/[^"]*\.js' | head -1); echo "$A"
curl -sI "https://ls-redesign.unifolio.in$A" | grep -iE '^HTTP|cache-control'
curl -sI https://ls-redesign.unifolio.in/assets/not-there.js | grep -iE '^HTTP|cache-control'
curl -sI https://ls-redesign.unifolio.in/portfolio | grep -iE '^HTTP|cache-control|strict-transport'
```
Expect: `200` with `max-age=31536000, immutable`; `404` without that header; `200` with `no-cache` and the `strict-transport` line. Compressed API replies are checked in E4. STOP if the page itself (`/portfolio`) is not `no-cache`.

**C8. Cron:** not yet, the new lines come in Part F. `sudo crontab -l | diff ~/crontab.before-lt - && echo same` must print `same`.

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

**E6. The next morning after 07:30 IST** (go on with Part F today)**:** `sudo docker compose logs --since 8h backend worker 2>&1 </dev/null | grep -c Traceback`, and Home and Overview open with yesterday's prices. If the number is not 0, paste the last traceback.


## Part F: Rule Radar (after E1 to E5, the same day)
**F1. The tables.** Save the question once, it is used again:
```bash
cat > ~/lt/radar.sql <<'SQL'
select source, count(*) as items, count(*) filter (where baseline) as first_run, count(emailed_at) as mailed from reg_items group by 1 order by 1;
select key, earliest_date, sent_at is not null as sent from admin_reminders where key like 'radar-%' order by 1;
SQL
radar() { sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < ~/lt/radar.sql; }
cd /opt/unifolio-redesign/deploy/leapswitch && radar
```
Expect one item (`package`), and eight reminders from `radar-date-2027-01-04` to `radar-date-2027-12-06`, none sent. (After 4 January 2027 the first one is sent the next morning. That is correct.)

**F2. The first run, by hand, before cron can start it.** It saves what is on the pages today and must not mail old titles:
```bash
sudo ./scripts/run-job.sh reg-watch-poll scripts/jobs/reg_watch_poll.py </dev/null; echo exit=$?
radar
sudo ./scripts/run-job.sh reg-watch-poll scripts/jobs/reg_watch_poll.py </dev/null; echo exit=$?
```
- First run: `exit=0` and a line `JOB_SUMMARY {"emailed":1,"new":135,"pages_ok":7,"pages_total":7}`. On 26 Dec, from the owner's laptop: 135 items in 26 seconds. `new` may differ by a few. **`emailed` is 1:** one mail that a newer statement reader (casparser 1.5.1 or later) is out. That is correct, and nobody should upgrade it.
- `radar`: seven sources plus `package`, and `mailed` is 0 for all seven.
- Second run: `"emailed":0`, and `new` 0 (or 1 or 2 if something was published in between; then that title may be mailed, which is correct).
- **STOP if the first run mails more than one message.** Do not install cron then.

**F3. If pages did not open** (`pages_ok` below 7):
| `pages_ok` | What to do |
|---|---|
| 1 to 6 | Go on. Name the pages that failed (B6's output shows them). The owner's Claude switches them off in the next small change. Until then they show up in the daily "degraded" mail. |
| 0 | The job ends with an error and would mail every 2 hours. In F4 put a `#` in front of the two `reg-watch-` lines, say so in the report, and go on with the rest. |

**F4. Cron. GATE: show the diff first.**
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.lt-rr
diff ~/crontab.before-lt ~/crontab.lt-rr
```
Expect exactly this, and nothing else:
| Job | Before | After |
|---|---|---|
| `reg-watch-poll` | none | `5 7-23/2 * * *` |
| `reg-watch-weekly` | none | `30 17 * * 5` |
| `amc-arrivals-daily` | none | `20 9 1-25 * *` |
| `aaum-quarterly` | `0 6 1 1,4,7,10 *` | `30 9 * * 1` |

STOP if anything else differs, and show it. After the yes: `sudo crontab ~/crontab.lt-rr && sudo crontab -l | grep -cE "^[0-9].* (reg-watch-poll|reg-watch-weekly|amc-arrivals-daily|aaum-quarterly)"`, which must print `4` (`2` if F3 said so). The missed-run watcher may send one summary mail for a new job's slot of the last two hours: harmless.

**F5. Three jobs that now speak up.** One at a time. Not between 02:00 and 07:30, nor while the same job runs:
```bash
q() { sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select reference_period, count(*) from scheme_aaum group by 1 order by 1 desc limit 3"' </dev/null; }
q
sudo ./scripts/run-job.sh aaum-quarterly scripts/jobs/refresh_aaum_quarterly.py </dev/null; echo exit=$?
q
sudo ./scripts/run-job.sh classify-funds-daily scripts/jobs/classify_funds_daily.py </dev/null; echo exit=$?
sudo ./scripts/run-job.sh ter-daily scripts/jobs/refresh_ter_daily.py </dev/null; echo exit=$?
```
Expect `exit=0` three times. The newest quarter of the fund sizes should be the one that ended on 30 September 2026 (or later). **If one ends with `exit=1`, that is the new alarm doing its work, not a fault of the deploy:** paste its `ALERT` line, do not run it again, go on. The owner's Claude looks at it.

**F6. On the screen (terminal B, an owner account in Admin; the manager looks).** Light and dark.
1. The menu has "Rule radar" with a number. The page shows four tiles, "Last read ... 7 of 7 pages OK", and the tabs Needs a decision, Action, Dates ahead, Everything published.
2. "Dates ahead" lists the dates from F1. "Everything published" lists about 135 titles, with "Show more".
3. Open one title: the item view opens. "Copy for Claude" shows "Copied". Close it. **Do not press Action needed, Noted or Not relevant:** the owner decides on these.
4. "Check now": the button waits, then the time after "Last read" is new. No mail arrives, unless something new was published.
5. The app, Explore: the group "Life Cycle" is there. Every other group shows the same as before.
6. The one mail from F2 arrived at the usual alert addresses.

**F7. The next days (a short note to the owner is enough).** After each Monday 09:30: Admin, Jobs shows `aaum-quarterly` as OK. From 1 January, 09:20, on days when fund house files arrived: one mail "arrived today", and its counts match Admin, Data pipelines on three days. On a day without files there is no mail.

Clean up: `rm -f ~/lt/*.py; unset QA_EMAIL`. Keep the text files until the owner has read the report.

## Rollback (only on the owner's word)
1. **Cron first:** `sudo crontab ~/crontab.before-lt`.
2. **Then the database, before the code.** The old code does not know the eight Rule Radar reminders: it would put the whole text in the subject line, and the mail service may refuse that. This deletes `page_speed`, `reg_items` with every decision, and those reminders; nothing else. The app is away until step 3 is done (some minutes):
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo docker compose stop backend worker </dev/null
sudo docker compose run --rm -T backend alembic downgrade 0102 </dev/null && sudo docker compose run --rm -T backend alembic current </dev/null
```
   Expect `0102`. If it fails: `sudo docker compose start backend worker </dev/null`, STOP and report.
3. Code: `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign before-lt-sips-rr`, then `cd deploy/leapswitch`, `sudo docker tag leapswitch-backend:before-lt-sips-rr leapswitch-backend:latest`, `sudo docker compose up -d --force-recreate backend worker </dev/null` (the app is back), `sudo ./scripts/deploy-redesign.sh` (builds the old app and Admin site), `sudo docker compose up -d --force-recreate caddy </dev/null`.
4. Browsers that opened the new version load the old one on the next visit, because the page itself is never kept.
5. A full database restore (`restore.sh`) is the last resort and needs the owner.

## Final report (one message, in ONE code block)
1. Part A: tag hash, migration up, down, up; the Rule Radar tests; **the Postgres-only tests: passed, failed, skipped, and the name and error line of every failure**; the full suite's counts and failure names. 2. B1's state, B5's numbers, whether D1 ran. 3. Hash on the VM, Alembic head, health codes, containers, backup file name, C7's lines, B6's output. 4. E3's table, both complete tables of `measure`, and the PDF seconds before and after. 5. The SIP `diff` with a reason for each line. 6. What the manager saw in E4 and E5. 7. Rule Radar: F1 and F2 output, number of mails, pages that failed, the cron diff, F5's lines, what the manager saw in F6. 8. E6 and F7, or "due" with the date. 9. Anything that differs from this guide, with the exact line. 10. Which gates were approved, by whom and when. Mask all e-mail addresses; no session token.
