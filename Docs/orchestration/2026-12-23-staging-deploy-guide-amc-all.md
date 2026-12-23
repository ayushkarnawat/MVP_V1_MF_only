# Staging deploy guide: AMC pipelines, all three releases, 23 Dec 2026

**Tag: `amc-all-rc1` = `dbb3e70d9c07af7728e6274dba8d560439c93c68` (branch `leapswitch-redesign`, pushed). Alembic head moves `0100` to `0102`:** 0101 adds seven reminder rows, 0102 adds two new tables (`pipeline_intakes`, `collector_devices`). No existing table changes. Staging now runs `qa3-rc1` (`305578e4b064cd1eb9e373f5819ef9edcbb9b84b`, Alembic `0100`). This guide replaces the Release 1 guide of 22 Dec, which was never run.

**When: as soon as possible. Last chance: before the 02:20 run on 31 Dec**, with Part D done the same day. From 1 January the holdings job looks for December, and SBI's and LIC's November files can then only be loaded by hand, until 14 January.

**Run by the manager's Claude, start to finish.** Stop only at a STOP or a GATE. At the end write ONE report (see "Final report") and then do the "Last step". Everything needed is in the repo, except the fund house files of 21 Dec (Part E) and the November factsheets (F3). Plan: `Docs/orchestration/2026-11-27-amc-data-pipelines-plan.html`.

## One-screen summary
- **New Admin page "Data pipelines":** the files due this month, upload, check, save, remove, history. It works by drag and drop, by picking up `Downloads/Unifolio`, or with the Collector (a Chrome side panel).
- **Holdings:** SBI's date and LIC's second file are read. Any house can be loaded by hand. A bad file no longer wipes good rows. A file for the wrong month is refused. Runs on days 1 to 25.
- **Factsheets:** tried daily on days 8 to 25, not once on day 10.
- **Alerts:** one plain line per fund house with the reason. Seven dated reminder emails, 31 Dec to 2 Feb.
- **Other jobs:** every job has a time limit; expense ratios load in full at 09:00; the gold rate fills its own gaps and has a second run at 10:30; fund scores are held when half or more of the expense ratios are missing.
- **Server browser** for HDFC factsheets and Bandhan's debt file: switched off in the deploy, switched on in Part G.
- **Explore:** the fund page shows the date of the newest price and the month of the fund size.
- **`.env`: two names to set** (`PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`, `COLLECTOR_EXTENSION_ORIGIN`), one to check (`OPS_ALERT_EMAIL`), one in Part G (`SERVER_BROWSER_ENABLED`).

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, tests, copying files |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome on `admin.unifolio.in` and the app | the checks in Part F |

Rules: one command at a time, show its output. Put `</dev/null` on every `docker compose run` or `exec`, except where the command reads a file, a here-document or a pipe. Never print `.env` values or `DATABASE_URL`. **Never delete or move `/opt/unifolio`.** `.env` is a symlink: edit it only with `sudo nano .env`, never `sed -i`. Never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked. Never use `--force` on the deploy script. Never put a fund house's file into git. Mask e-mail addresses in anything you paste back. In the report call the system "LeapSwitch VM behind ls-redesign". Do not deploy between 02:00 and 07:30 IST, nor while the 09:00 or 10:30 job is running.

## Part A (terminal A): prove it before touching the VM
**A1. The tag.**
```bash
git fetch origin --tags && git rev-parse "amc-all-rc1^{commit}"   # must equal dbb3e70d9c07af7728e6274dba8d560439c93c68
git merge-base --is-ancestor qa3-rc1 amc-all-rc1 && echo qa3-rc1-contained
```
STOP if the hash differs or the second line is missing.

**A2. Migrations on a throw-away Postgres database (never staging).** On an empty database with the `pg_trgm` extension available: `alembic upgrade head`, `alembic downgrade 0100`, `alembic upgrade head`. Expect no error and head `0102`. After each step `select count(*) from admin_reminders where key like 'amc-%'` gives 7, 0, 7, and `select to_regclass('pipeline_intakes'), to_regclass('collector_devices')` gives both names, both empty, both names. Drop the database.

**A3. Postgres-only tests**, at the tag, from `backend/` with `TEST_DATABASE_URL` pointing at a throw-away database:
```bash
python -m pytest tests/functional_postgres -q -p no:cacheprovider; echo exit=$?
python -m pytest tests/scripts/test_audit_disclosures.py tests/scripts/test_audit_pipelines_status.py tests/services/metals/test_postgres.py -q -p no:cacheprovider; echo exit=$?
```
Report the counts and every failure name. Compare with your `qa3-rc1` run: the same failures are not from this release. STOP on a new one.

**A4. The full back-end suite, in the background while you go on with Part B:** `python -m pytest tests -q -p no:cacheprovider`, run during the day (some Vault and holdings tests fail between 00:00 and 05:30 IST on any version). It last ran in full on the owner's laptop just before five small fixes (14,815 passed); after them only the tests around those fixes ran. Known failures, not from this release: `test_allocation_shares_agree`, `test_dump_wire_samples` (individual-fund samples), the two in `test_head_change_consent` (they fail only when certain older tests run before them), and the cron snapshot test on Windows. Finish it before C5. STOP on any other failure.

## Part B (terminal V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
df -h / | tail -1; sudo crontab -l > ~/crontab.before-amc-all
cd /opt/unifolio-redesign && git fetch origin --tags && git merge-base --is-ancestor HEAD "amc-all-rc1^{commit}" && echo contained || echo NOT-contained
```
Expect branch `leapswitch-redesign`, hash `305578e4...`, a clean tree, Alembic `0100`, all containers up, at least 10 GB free, `contained`. Under 10 GB: `sudo docker builder prune -a -f`, and say so. STOP on `NOT-contained`, another branch or another hash.

**Job time limits.** The new version stops a job that runs over its limit, so compare with the last 30 days first:
```bash
cd /opt/unifolio-redesign && git show amc-all-rc1:deploy/leapswitch/scripts/job-minutes.txt > ~/job-minutes.txt
cd deploy/leapswitch && sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -A -t -F " " -c "select job, ceil(max(extract(epoch from ended_at - started_at)) / 60)::int from job_executions where ended_at is not null and started_at > now() - interval '"'"'30 days'"'"' group by 1"' </dev/null > ~/job-longest.txt
awk 'NR==FNR {limit[$1]=$2; next} {l=($1 in limit)?limit[$1]:90; print ($2*2>l ? "CHECK" : "ok"), $1, "longest", $2, "limit", l}' ~/job-minutes.txt ~/job-longest.txt | sort
```
STOP if a job's longest run is at or over its limit: send that line to the owner, who changes the limit first. Other `CHECK` lines go in the report.

**One old index, for the record (change nothing, delete nothing):**
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select index_name, max(date) from benchmark_index_history group by 1 having max(date) < current_date - 30"' </dev/null
```
Expect one line that starts with `peer_median:`.

**The "before" picture.** Keep both files for Part F.
```bash
cat > ~/houses.sql <<'SQL'
select amc_name,
       count(*) filter (where status='written') as written,
       count(*) filter (where status='failed') as failed,
       count(*) filter (where status='awaiting_manual_upload') as waiting,
       count(distinct source_url) filter (where status='written') as files,
       count(*) filter (where cast(parse_errors as text) like '%kept_previous%') as kept_old
from disclosure_batches where as_of_date = '2026-11-30' group by amc_name order by amc_name;
SQL
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < ~/houses.sql | tee ~/houses.before.txt
sudo docker compose run --rm -T backend python scripts/audit_pipelines/status.py --target-month-end 2026-11-30 </dev/null > ~/status.before.txt 2>&1; echo exit=$?
```

## Part C: the switch
**C1. The settings. GATE.** This prints counts and yes or no, never a value:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend python - <<'PY'
import os
e = os.environ
print("recipients", len({a.strip() for a in e.get("OPS_ALERT_EMAIL", "").split(",") if a.strip()}))
for name in ("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "ADMIN_WORKER_TOKEN", "ADMIN_ORIGIN", "COLLECTOR_EXTENSION_ORIGIN"):
    print(name, "set" if e.get(name) else "EMPTY")
print("browser", e.get("SERVER_BROWSER_ENABLED", "unset"), "auto_save", e.get("INTAKE_AUTO_SAVE", "unset"))
PY
```
Expect `recipients 3`, the worker token and Admin origin `set`, browser and auto save `unset` or `false`. Then the manager opens `sudo nano .env`:
1. Add `COLLECTOR_EXTENSION_ORIGIN=chrome-extension://dfdemhcacobmhonmobdhhbjageibgfkd` (not a secret; no slash at the end, or the app refuses to start).
2. If the bucket is `EMPTY`: follow `Docs/orchestration/2026-12-14-disclosure-archive-bucket-steps.md`, steps B1 and C, then come back. **Uploads do not work without it:** two containers share the files through this bucket.
3. If recipients is not 3: `OPS_ALERT_EMAIL=first,second,third`, no spaces.
Leave `INTAKE_AUTO_SAVE` and `SERVER_BROWSER_ENABLED` off. Run the check again: both names `set`.
Then, with the manager's yes (it sends one real email to all three):
```bash
echo "Test before the AMC release. Nothing is wrong." | sudo docker compose run --rm -T backend python scripts/send_job_failure_alert.py amc-release-test ATTENTION; echo exit=$?
```
Expect `exit=0`, and all three people confirm it arrived. If the mail service refuses one address it refuses the whole email: verify that address in Amazon SES. This does not block the deploy, but fix it before 31 Dec or the reminders reach nobody.

**C2. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`. Then list the bucket's `postgres/` prefix: today's dump must be there, size above zero. Keep the file name.

**C3. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-amc-all HEAD && git rev-parse before-amc-all
git checkout -B leapswitch-redesign amc-all-rc1 && git rev-parse HEAD && git status --short
```
`HEAD` must equal `dbb3e70d9c07af7728e6274dba8d560439c93c68`.

**C4. Build, and keep a rollback image.**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker tag "$(sudo docker inspect -f '{{.Image}}' "$(sudo docker compose ps -q backend </dev/null)")" leapswitch-backend:before-amc-all
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null    # one head: 0102
```

**C5. Migrations. GATE.** The app stays up: only new rows and new tables, which the running code ignores.
```bash
sudo docker compose run --rm -T backend alembic upgrade head </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select key, earliest_date, recipient, sent_at from admin_reminders order by 2" -c "select count(*) from pipeline_intakes" -c "select count(*) from collector_devices"' </dev/null
```
Expect `0100 -> 0101`, `0101 -> 0102`, `0102 (head)`, seven `amc-` rows from 2026-12-31 to 2027-02-02 with recipient `team` and an empty `sent_at`, and two empty tables. If an upgrade fails: STOP and report.

**C6. Deploy. GATE.** Detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/amc-all-deploy.log 2>&1; echo $? > /tmp/amc-all-deploy.exit' &
```
When `/tmp/amc-all-deploy.exit` exists it must say `0`. This also builds the app and the Admin site. Then:
```bash
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null; sudo docker compose logs --tail 20 worker </dev/null
for i in 1 2 3; do curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health; done
curl -s -o /dev/null -w '%{http_code}\n' https://ls-redesign.unifolio.in; curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in
curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in/admin/api/pipelines/due
```
Expect `200` five times, then `401` for the last (signed out), and no traceback. Leave the old link `ls-staging.unifolio.in` as it is.

**C7. File storage, from both containers.** One small test file is written, read and deleted:
```bash
cat > ~/storage-test.py <<'PY'
import sys
sys.path.insert(0, "/app")
from app.services.intake.files import _storage
s = _storage(); name = "intake/deploy-test.txt"
s.save(name, b"ok"); print(type(s).__name__, s.read(name)); s.delete(name); print("deleted")
PY
for c in backend worker; do echo "== $c"; sudo docker compose exec -T $c sh /app/docker-entrypoint.sh python - < ~/storage-test.py; done
```
Expect `S3FileStorage b'ok'` and `deleted` twice. `LocalFileStorage` means the bucket setting did not reach that container: STOP. An access error on delete only: report it and go on (removed uploads would then stay in the bucket).

**C8. Cron. GATE: show the diff first.**
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.amc-all
diff ~/crontab.before-amc-all ~/crontab.amc-all
```
Expect exactly this, and nothing else:
| Job | Before | After |
|---|---|---|
| `gold-rate-daily` | `0 7 * * *` | same time, with `--early` |
| `gold-rate-daily-retry` | none | `30 10 * * *` |
| `ter-daily` | `20 6 * * *` | `0 9 * * *` |
| `fund-managers-monthly` | `0 6 10 * *` | `0 6 8-25 * *` |
| `manual-factsheets-check` | `0 6 15 * *` | removed (the factsheet job does it now) |
| `portfolio-disclosures-daily` | `45 5 1-20 * *` | `45 5 1-25 * *` |

STOP if anything else differs, and show it. After the yes: `sudo crontab ~/crontab.amc-all && sudo crontab -l | grep -cE "^[0-9].* (gold-rate-daily|ter-daily|fund-managers-monthly|portfolio-disclosures-daily)"`, which must print `5`.

**C9. Prove three jobs.**
```bash
sudo ./scripts/run-job.sh admin-audit-verify-daily scripts/jobs/verify_admin_audit.py </dev/null; echo exit=$?
sudo ./scripts/run-job.sh gold-rate-daily-retry scripts/jobs/refresh_metal_rates_daily.py </dev/null; echo exit=$?
sudo ./scripts/run-job.sh ter-daily scripts/jobs/refresh_ter_daily.py </dev/null; echo exit=$?
```
- Audit: `exit=0`, `chain_ok=1`, no "Reminder delivery failed". On or after 31 Dec it sends the first reminder at once: correct.
- Gold: `exit=0`. If today's rate is not out yet, report the line; the 10:30 run tries again.
- Expense ratios: `exit=0` and the summary line. It pauses between pages, so give it several minutes. If it fails, paste the summary and do not rerun in a loop.

## Part D: load SBI and LIC (same day, before 1 January)
Runs the normal holdings job once, recorded in Admin. It can take several minutes, so run it detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup ./scripts/run-job.sh portfolio-disclosures-daily scripts/jobs/refresh_portfolio_disclosures_daily.py > /tmp/amc-all-holdings.log 2>&1 </dev/null; echo $? > /tmp/amc-all-holdings.exit' &
```
When the exit file exists:
```bash
cat /tmp/amc-all-holdings.exit
grep -E "PORTFOLIO_DISCLOSURE_(OUTCOME|ALERT)" /tmp/amc-all-holdings.log | grep -E "SBI|LIC|Groww|Zerodha|AlphaGrep|amc=ALL"
grep "refresh_portfolio_disclosures_daily:" /tmp/amc-all-holdings.log
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < ~/houses.sql | tee ~/houses.after-job.txt
```
- **Pass:** SBI has `written` above 0, LIC has `files` = 2 (it had 1), and no house has fewer `written` than in `houses.before.txt`.
- An email that lists fund houses still waiting for a hand upload is expected.
- Groww, Zerodha and AlphaGrep may still be missing. Report their lines; they are loaded by hand later.
- **If SBI or LIC did not load:** paste their lines in full and tell the owner the same day. Do not rerun in a loop. One more run the next morning is fine: cron does it at 05:45 until 25 Dec. After 25 Dec there is no cron run left in December: repeat the command above by hand, last on 31 Dec.

## Part E: load the 21 December files again
Why: the originals are now kept in storage, and the funds that failed the weight check (Mahindra 26, Bandhan 4) get their real total recorded. **If time is short, Part E can be done on another day up to 14 January. Part D cannot wait.**

**E1. Folders (terminal A).** One folder per fund house, holding exactly the files used on 21 Dec, named `Edelweiss`, `Mahindra`, `Invesco`, `JM`, `ITI`, `HSBC`, `Bandhan`. Bandhan holds the 76 fund workbooks from `D:\nov-work\dl\bandhan` plus the debt workbook from `D:\nov-work\disc\Nov Monthly Disclosures`. Copy them, do not move them. Then `scp -r` the seven folders to `/home/deploy/nov-reload/` on the VM (create it first).

**E2. Check the dates inside the files. GATE.** Terminal V, read-only:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
for h in Edelweiss Mahindra Invesco JM ITI HSBC Bandhan; do echo "== $h"; sudo docker compose run --rm -T -v /home/deploy/nov-reload:/files:ro backend python scripts/audit_pipelines/print_file_dates.py /files/$h 2026-11-30 </dev/null 2>/dev/null | grep -v "^OK"; done
```
- `WRONG` or `FORTNIGHTLY`: take the file out of the folder and use the 30 November monthly one. **Known on the owner's laptop:** four Invesco files are October portfolios (`bse-sensex-etf.xlsx`, `gold-etf...`, `nifty-bank-etf.xlsx`, `rnifty...`). The right ones for three of them are called `invesco-india-bse-sensex-etf_nov_2026...`, `invesco-india-gold-exchange-traded-fund_nov_2026...` and `invesco-india-nifty-50-exchange-traded-fund_nov_2026...`. Three JM files are also October (Multi Asset Allocation, Small Cap, Aggressive Hybrid).
- `NO-DATE`: open the file and look. Load it only if it is the 30 November monthly portfolio.
- Expected file counts: Edelweiss 1, Mahindra 1, Invesco 52, JM 17, ITI 1, HSBC 44, Bandhan 77. Say if yours differ, and which funds. If an October file was among the 21 Dec uploads, say which: that fund shows October holdings as November until this reload.

**E3. Load, one house at a time**, after the manager's yes. Read each result before the next.
```bash
load() { sudo docker compose run --rm -T -e AMC="$1" -v "/home/deploy/nov-reload/$2:/files:ro" backend sh -c 'set --; for f in /files/*.xls*; do set -- "$@" --file "$f"; done; echo "files=$(($# / 2))"; exec python scripts/jobs/import_manual_portfolio_disclosures.py --amc "$AMC" --as-of 2026-11-30 "$@"' </dev/null; echo exit=$?; }
load "ITI Mutual Fund" ITI
load "Edelweiss Mutual Fund" Edelweiss
load "Mahindra Manulife Mutual Fund" Mahindra
load "Invesco Mutual Fund" Invesco
load "JM Financial Mutual Fund" JM
load "HSBC Mutual Fund" HSBC
load "Bandhan Mutual Fund" Bandhan
```
| House | 21 Dec: matched | 21 Dec: schemes_written |
|---|---|---|
| ITI | 21 | 114 |
| Edelweiss | 77 | 300 |
| Mahindra Manulife | 27 | 122 |
| Invesco | 52 | 254 |
| JM Financial | 17 | 149 |
| HSBC | 44 | 228 |
| Bandhan | 99 | 632 |

Expect `exit=0`, `unmatched=0`, and `matched` as in the table. `schemes_written` may differ by the funds that fail the weight check: report the number. One unreadable file stops its whole house and changes nothing: report the message, take that file out, load again. After 14 January the importer refuses 30 November files as too old: do not add `--allow-old` without the owner's yes.

**E4. Storage.** Count the kept files for each house (November):
```bash
sudo docker compose run --rm -T backend python - <<'PY'
import os
from app.services.analytics.portfolio_disclosure_client import build_s3_client
s3, bucket = build_s3_client(), os.environ["PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET"]
for slug in ("iti", "edelweiss", "mahindra-manulife", "invesco", "jm-financial", "hsbc", "bandhan"):
    prefix = f"portfolio-disclosures/{slug}-mutual-fund/2026-11/"
    print(slug, sum(len(p.get("Contents", [])) for p in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix)))
PY
```
Expect the file counts of E2 (a file that wrote nothing is not kept). Then remove only the copies made by E1, `rm -r /home/deploy/nov-reload`, and keep the originals on the laptop.

**E5. Houses that had no way in: Bajaj Finserv, Angel One, Trust, WhiteOak.** A person downloads each house's **30 November monthly portfolio** by 14 January and loads it on the new Admin page (Part F). If Part D did not load them, also Groww, Zerodha and AlphaGrep: with the script, as in E3, under the names `Groww Mutual Fund`, `Zerodha CASE Mutual Fund` and `AlphaGrep Mutual Fund`.

**E6. Factsheets once more. Owner's or manager's yes, before 31 Dec.** The factsheet job ran only on 10 Dec, so a house that published later was missed.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup ./scripts/run-job.sh fund-managers-monthly scripts/jobs/refresh_fund_managers_monthly.py > /tmp/amc-all-factsheets.log 2>&1 </dev/null; echo $? > /tmp/amc-all-factsheets.exit' &
```
Report the exit code and the summary line. Exit 1 and an email naming the houses that failed are expected: some block our server.

## Part F: checks
**F1. After Parts D and E.**
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < ~/houses.sql | tee ~/houses.after.txt
diff ~/houses.before.txt ~/houses.after.txt
```
No house may have fewer `written` than before. `kept_old` above 0 means a re-read failed and the good rows were kept: name the house.

**F2. The rows still waiting** (on 21 Dec: HSBC 54, JM 29, Bandhan 17, Invesco 14, Edelweiss 13):
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -A -F "|" -c "select b.amc_name, s.name, (select max(n.date) from nav_history n where n.scheme_id = s.id) as last_price from disclosure_batches b join schemes s on s.id = b.scheme_id where b.as_of_date = date '"'"'2026-11-30'"'"' and b.status = '"'"'awaiting_manual_upload'"'"' order by 1, 2"' </dev/null > ~/waiting.txt; wc -l ~/waiting.txt
```
Send `waiting.txt` with the report. An old last price means a closed fund.


**F3. Admin, the new page (terminal B, the owner, or the manager with an owner account).**
1. Menu, **Data pipelines**: November 2026 is shown with the houses still due. After Part E the seven houses loaded there are not due.
2. Open a house whose **factsheet** is still due, tab **Drop files**, drop its November file, wait for the check, press **Save**. The owner has all ten November factsheets. JM's and Bandhan's right files are the ones named "December 2026".
3. **History** shows the save with the owner's name. Admin, Jobs lists `pipeline-intake` runs with status ok.
4. If the check never ends: `sudo docker compose logs --tail 60 worker </dev/null`, and report it.
5. Load the other factsheets still due the same way.

**F4. Install the Collector (the Chrome side panel). Needs a person; about 5 minutes per laptop.** Do this once C6 to C9 have passed. It is needed on every laptop that will do the monthly round.

First, terminal A (WSL on the laptop where it is installed), unpack the ready-made version. It is in the repo, nothing has to be built:
```bash
git fetch origin
WINHOME="$(wslpath "$(cd /mnt/c && cmd.exe /c 'echo %USERPROFILE%' 2>/dev/null | tr -d '\r')")"; ls -d "$WINHOME/Downloads"
git show origin/leapswitch-redesign:Docs/orchestration/amc-collector/unifolio-collector-staging-1.0.0.zip > /tmp/collector.zip
sha256sum /tmp/collector.zip   # c3e2a521f0af17884ea28d8efd702aeadb161e7d0370d03188adb61b2c549634
mkdir -p "$WINHOME/Downloads/Unifolio" "$WINHOME/Downloads/Unifolio - Collector (staging)"
python3 -m zipfile -e /tmp/collector.zip "$WINHOME/Downloads/Unifolio - Collector (staging)"
ls "$WINHOME/Downloads/Unifolio - Collector (staging)"   # manifest.json must be in this list
```
STOP if the hash differs. If `Downloads` was moved to another place, ask the manager where Chrome saves files and use that folder.

**GATE: then show the manager this message, word for word, and wait for "done" or a problem:**

> **Staging is live. One step needs you: install the Collector in Chrome (about 5 minutes).** It is the side panel that picks up the fund house files you download.
> 1. In Chrome, open `chrome://extensions` and switch on **Developer mode** (top right).
> 2. If "Unifolio Collector (REHEARSAL)" or "Unifolio Chrome test" is in the list, remove it.
> 3. Click **Load unpacked** and choose the folder `Downloads\Unifolio - Collector (staging)`. Choose that folder itself, not one inside it. "Unifolio Collector" appears in the list.
> 4. Open `chrome://settings/content/pdfDocuments` and choose **Download PDFs**. Without this, factsheets open in a tab and are not picked up.
> 5. Open `https://admin.unifolio.in` and sign in. In the menu open **Data pipelines**, then the tab **Collector**, and press **Connect this browser**. It should say "This browser is connected until ..." with a date about 90 days away.
> 6. Click the puzzle icon next to the address bar, then **Unifolio Collector**. A panel opens on the right.
> 7. In the panel press **Choose folder**, pick `Downloads\Unifolio` (the plain one) and allow access. You should see the list of fund houses.
> 8. To try it: click a house that is still due, press **Start collecting**, open its page and download the file. When the check ends, read it and press **Save** only if the month and the number of schemes look right.
>
> Do not delete the folder `Unifolio - Collector (staging)`: Chrome runs the panel from there. Do not save over a house that is already loaded just to test: Remove cannot bring the earlier data back.
> The owner needs the same steps on their own laptop; they already have the folder. Please pass this message on.
> Reply "done", or tell me the step number and what you see.

If something fails:
| What the person sees | What to do |
|---|---|
| "Manifest file is missing or unreadable" | The wrong folder was chosen: pick the one that holds `manifest.json` |
| No "Data pipelines" in the menu | The account may not run pipelines: sign in with an owner account |
| "The Collector is not installed in this browser" | Reload the Admin page once. Then check that the extension is switched on, in the same Chrome profile |
| Connecting works, but the panel cannot load the list | Check C1's `COLLECTOR_EXTENSION_ORIGIN` line (no slash at the end) and recreate the backend as in C6 |
| A downloaded file does not appear | Press **Start collecting** first; check step 4; the file must land in `Downloads\Unifolio` |

If the manager cannot do it now, go on with the guide, write "Collector: not installed yet" in the report, and **show the same message again at the very end**. The deploy does not depend on it: **Drop files** on the Admin page works without the Collector.

**F5. Explore (terminal B).** A fund page shows a real price date, not simply today's, and the fund size reads "as on" with a month.

**F6. The next morning**, after the 06:30 IST recompute: open the fund page of one SBI and one LIC equity fund. Holdings are dated 30 November 2026. Home opens normally for the test account. Admin, Jobs: no job stopped by its time limit (exit 124). Then run the `status.py` line of Part B again into `~/status.after.txt`, and send it with `~/status.before.txt`.

## Part G: two last things (any day before 1 January)
**G1. Restore one backup into a throw-away database.** Nobody has ever tried one of our backups. It uses its own container and never touches staging's database.
```bash
sudo docker run -d --name restore-test --memory 1g -e POSTGRES_USER=restoretest -e POSTGRES_PASSWORD="$(openssl rand -hex 12)" -e POSTGRES_DB=restoretest postgres:16-alpine
cat > ~/restore-test.sh <<'SH'
set -eu
cd /opt/unifolio-redesign/deploy/leapswitch; . ./.env
s3() { aws --profile cloudpe --endpoint-url "$OBJECT_STORAGE_ENDPOINT_URL" s3 "$@"; }
f=$(s3 ls "s3://$BACKUP_BUCKET_NAME/postgres/" | sort | tail -1 | awk '{print $4}'); echo "dump $f"
s3 cp "s3://$BACKUP_BUCKET_NAME/postgres/$f" /root/restore-test.sql.gz --only-show-errors
docker exec restore-test createuser -U restoretest -s "$DB_USERNAME"
gunzip -c /root/restore-test.sql.gz | docker exec -i restore-test psql -q -v ON_ERROR_STOP=1 -U restoretest -d restoretest > /dev/null
q="select (select count(*) from schemes) schemes, (select count(*) from users) users, (select count(*) from nav_history) navs, (select version_num from alembic_version) alembic"
docker exec restore-test psql -U restoretest -d restoretest -c "$q"
docker compose exec -T postgres psql -U "$DB_USERNAME" -d "$DB_NAME" -c "$q" </dev/null
SH
sudo sh ~/restore-test.sh; echo restore_exit=$?
```
Expect `restore_exit=0` and nearly equal counts (staging moves on after the dump). It needs free disk of about the size of the database. Then remove only what this step made: `sudo docker rm -f -v restore-test; sudo rm /root/restore-test.sql.gz ~/restore-test.sh`.

**G2. Switch the server browser on. GATE, only after Parts D and F1 looked right.** In `sudo nano .env` set `SERVER_BROWSER_ENABLED=true`, then `sudo docker compose up -d --force-recreate backend worker </dev/null` and check health as in C6. It visits HDFC's and Bandhan's pages only inside the early morning jobs, and stops at any refusal. First real use: the January runs. To switch it off again, set `false`.

## Last step: tell the manager what people still have to do
After the final report, show the manager this list, leaving out what is already done:
> 1. **Collector:** installed and connected on your laptop and on the owner's (steps in F4).
> 2. **Factsheets for November** still due on the Data pipelines page: load them there. JM's and Bandhan's right files are named "December 2026". The owner has all ten.
> 3. **By 14 January:** the 30 November holdings of Bajaj Finserv, Angel One, Trust and WhiteOak, loaded on the same page.
> 4. **Test email:** all three people confirmed it arrived.
> 5. **Tomorrow after 06:30 IST:** the check in F6.
> 6. **If not done today:** Part E (by 14 January) and Part G (before 1 January).

If the Collector is not installed yet, show the F4 message again right after this list.

## Rollback (only on the owner's word)
Order matters: the database step needs the new code's migration files.
1. **Cron first:** `sudo crontab ~/crontab.before-amc-all`. If anything was loaded by hand (Parts E, F), comment out its `portfolio-disclosures-daily` line before installing it: the old code can replace those rows and wipe good ones on a failed re-read.
2. Database: leaving it at `0102` is safe, the old code ignores the new rows and tables. To remove them: `sudo docker compose run --rm -T backend alembic downgrade 0100 </dev/null`, **before** step 3. That deletes the upload history and the connected browsers; the holdings themselves stay.
3. Code: `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign before-amc-all`, then `cd deploy/leapswitch`, `sudo docker tag leapswitch-backend:before-amc-all leapswitch-backend:latest`, `sudo ./scripts/deploy-redesign.sh` (builds the old app and Admin site), then `sudo docker compose up -d --force-recreate caddy backend worker </dev/null`.
4. `.env`: the new names can stay, the old code ignores them.
5. A full database restore (`restore.sh`) is the last resort and needs the owner.

## Final report (one message, in ONE code block)
1. Part A: tag hash, migrations up, down, up, test counts and failure names. 2. Hash on the VM, Alembic head, health codes, containers, backup file name. 3. Job time limits: every `CHECK` line. The old index line. 4. C1: which settings were added (names only), number of recipients, whether all three got the test email. C7's output. 5. The cron diff and C9's three results. 6. Part D: exit code, the SBI, LIC, Groww, Zerodha and AlphaGrep lines, the summary line. 7. Part E: files per house, any file taken out and why, each load's result line, the storage counts, E6's result. 8. Part F: the before and after table, the rows still waiting, what the owner or manager saw on the new page and in Explore, on which laptops the Collector is installed and connected, and F6 (or "due tomorrow"). 9. Part G: the restore counts, and whether the server browser is on. 10. Anything that differs from this guide, with the exact line. 11. Which gates were approved, by whom and when. Mask all e-mail addresses.
