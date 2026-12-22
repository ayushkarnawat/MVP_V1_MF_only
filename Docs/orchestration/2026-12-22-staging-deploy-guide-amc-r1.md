# Staging deploy guide: AMC pipelines Release 1, 22 Dec 2026

> **ON HOLD (22 Dec 2026). Do not run this guide.** The owner decided to stage all three releases together before 31 December, with one combined guide that comes later. If you have already started, stop at the next GATE and tell the owner how far you are.

**Tag: `amc-r1-rc1` = `40847faeb93c55f6b4a4f1286379c5007863fe56` (branch `leapswitch-redesign`, pushed). Alembic head moves `0100` to `0101`: seven rows added to `admin_reminders`, no table or column changed.** Staging now runs `qa3-rc1` (`305578e4b064cd1eb9e373f5819ef9edcbb9b84b`, Alembic `0100`).

**When: by 29 Dec 2026. Last chance: before the 02:20 run on 31 Dec**, with Part D done the same day. From 1 January the holdings job looks for December, and SBI's and LIC's November files can then only be loaded by hand, until 14 January.

**Run by the manager's Claude, start to finish, in one go.** Stop only at a STOP or a GATE. At the end write ONE report (see "Final report"). Plan: `Docs/orchestration/2026-11-27-amc-data-pipelines-plan.html`, sections 15A and 15B.

## One-screen summary
- **What changes:**
  - SBI's November holdings load (its date is now read), and LIC's second file loads too. A second file only fills funds that are still missing.
  - Any fund house can be loaded by hand, including Bajaj, Angel One, Trust and WhiteOak. Files loaded by hand are kept in the archive bucket.
  - A bad file no longer wipes good holdings: the old rows stay and the reason is stored.
  - The holdings job runs on days 1 to 25, not 1 to 20.
  - Seven dated reminder emails (31 Dec to 2 Feb) go to the alert recipients.
- **One migration (0101), one changed cron line, no new `.env` name.** `OPS_ALERT_EMAIL` must hold the three team addresses (C1).
- **Data work in this guide:** one holdings job run (Part D) and a reload of the 21 Dec files (Part E).
- **No screen changes**, except that Fund X-Ray's "not available" text is now right for by-hand fund houses that have other funds loaded.
- **Not in this release:** the date check inside files, the new alerts, the server browser, the Collector. Until the date check is live the importer trusts the date we type, so E2 checks the files first.

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, Postgres-only tests, copying files |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome on `admin.unifolio.in` and the app | the checks in Part F |

Rules: one command at a time, show its output. Put `</dev/null` on every `docker compose run` or `exec` (C1's test email is the one exception). Never print `.env` values or `DATABASE_URL`. **Never delete or move `/opt/unifolio`.** `.env` is a symlink: never use `sed -i` on it. Never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked. Never use `--force` on the deploy script. Never put a fund house's file into git. Mask e-mail addresses in anything you paste back. In the report call the system "LeapSwitch VM behind ls-redesign". Do not deploy between 02:00 and 07:30 IST: the audit, holdings and recompute jobs run then.

## Part A (terminal A): prove it before touching the VM
**A1. The tag.**
```bash
git fetch origin --tags && git rev-parse "amc-r1-rc1^{commit}"   # must equal 40847faeb93c55f6b4a4f1286379c5007863fe56
git merge-base --is-ancestor qa3-rc1 amc-r1-rc1 && echo qa3-rc1-contained
```
STOP if the hash differs or the second line is missing.

**A2. Migration on a throw-away Postgres database (never staging).** On an empty database with the `pg_trgm` extension available: `alembic upgrade head`, `alembic downgrade 0100`, `alembic upgrade head`. Expect no error, head `0101`, and `select count(*) from admin_reminders where key like 'amc-%'` gives 7, then 0, then 7. Drop the database.
(Already done on the owner's laptop for `0100 -> 0101 -> 0100 -> 0101` alone. The full chain from empty was not possible there: no `pg_trgm`.)

**A3. Postgres-only tests**, at the tag, from `backend/` with `TEST_DATABASE_URL` pointing at a throw-away database:
```bash
python -m pytest tests/functional_postgres -q -p no:cacheprovider; echo exit=$?
python -m pytest tests/scripts/test_audit_disclosures.py tests/scripts/test_audit_pipelines_status.py -q -p no:cacheprovider; echo exit=$?
```
Report the counts and every failure name. Compare with your `qa3-rc1` run: the same failures are not from this release. STOP on a new one.

**A4. Known failures of the full back-end suite** (14,255 passed; these three also fail without this release): `test_allocation_shares_agree`, `test_dump_wire_samples` (individual-fund samples), and the cron snapshot test (Windows only). No need to repeat the full suite.

## Part B (terminal V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
df -h / | tail -1; sudo crontab -l > ~/crontab.before-amc-r1
cd /opt/unifolio-redesign && git fetch origin --tags && git merge-base --is-ancestor HEAD "amc-r1-rc1^{commit}" && echo contained || echo NOT-contained
```
Expect hash `305578e4...`, a clean tree, Alembic `0100`, all containers up, at least 10 GB free, `contained`. Under 10 GB: `sudo docker builder prune -a -f`, and say so. STOP on `NOT-contained` or another hash.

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
**C1. The three addresses. GATE.** This prints a number, never an address:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend python -c "import os; print('recipients', len({a.strip() for a in os.environ.get('OPS_ALERT_EMAIL','').split(',') if a.strip()}))" </dev/null
```
Expect `recipients 3`. If not, the manager opens `.env` with `sudo nano .env` and sets `OPS_ALERT_EMAIL=first,second,third` (no spaces). Run it again.
Then, with the manager's yes (it sends one real email to all three):
```bash
echo "Test before AMC Release 1. Nothing is wrong." | sudo docker compose run --rm -T backend python scripts/send_job_failure_alert.py amc-release-1-test ATTENTION; echo exit=$?
```
Expect `exit=0`, and all three people confirm it arrived. If the mail service refuses an address, it refuses the whole email: that address must be verified in Amazon SES first. This does not block the deploy, but it must be fixed before 31 Dec or the reminders reach nobody.

**C2. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`. Then list the bucket's `postgres/` prefix: today's dump must be there, size above zero. Keep the file name.

**C3. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-amc-r1 HEAD && git rev-parse before-amc-r1
git checkout -B "<VM_BRANCH from B>" amc-r1-rc1 && git rev-parse HEAD && git status --short
```
`HEAD` must equal `40847faeb93c55f6b4a4f1286379c5007863fe56`.

**C4. Build, and keep a rollback image.**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker tag "$(sudo docker inspect -f '{{.Image}}' "$(sudo docker compose ps -q backend </dev/null)")" leapswitch-backend:before-amc-r1
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null    # one head: 0101
```

**C5. Migration. GATE.** The app stays up: this only adds seven rows, and the code now running ignores them.
```bash
sudo docker compose run --rm -T backend alembic upgrade head </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select key, earliest_date, recipient, sent_at from admin_reminders order by 2"' </dev/null
```
Expect `Running upgrade 0100 -> 0101`, `0101 (head)`, and seven `amc-` rows from 2026-12-31 to 2027-02-02 with recipient `team` and an empty `sent_at`. If the upgrade fails, nothing was applied: STOP and report.

**C6. Deploy. GATE.** Detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/amc-r1-deploy.log 2>&1; echo $? > /tmp/amc-r1-deploy.exit' &
```
When `/tmp/amc-r1-deploy.exit` exists it must say `0`. This also builds the Admin site. Then:
```bash
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null
for i in 1 2 3; do curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health; done
curl -s -o /dev/null -w '%{http_code}\n' https://ls-redesign.unifolio.in; curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in
```
Expect every code `200` and no traceback in the log. Leave the old link `ls-staging.unifolio.in` as it is.

**C7. Cron. GATE: show the diff first.**
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.amc-r1
diff ~/crontab.before-amc-r1 ~/crontab.amc-r1
```
Expect **one** changed line: `portfolio-disclosures-daily` from `45 5  1-20 * *` to `45 5  1-25 * *`. STOP if anything else differs, and show it. After the yes: `sudo crontab ~/crontab.amc-r1 && sudo crontab -l | grep portfolio-disclosures-daily`.

**C8. Prove the job that sends the reminders.**
```bash
sudo ./scripts/run-job.sh admin-audit-verify-daily scripts/jobs/verify_admin_audit.py </dev/null; echo exit=$?
```
Expect `exit=0`, `chain_ok=1`, and no "Reminder delivery failed". Before 31 Dec it sends no reminder. On or after 31 Dec it sends the first one at once: that is correct.

## Part D: load SBI and LIC (same day, before 1 January)
Runs the normal holdings job once, recorded in Admin. It can take several minutes, so run it detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup ./scripts/run-job.sh portfolio-disclosures-daily scripts/jobs/refresh_portfolio_disclosures_daily.py > /tmp/amc-r1-holdings.log 2>&1 </dev/null; echo $? > /tmp/amc-r1-holdings.exit' &
```
When the exit file exists:
```bash
cat /tmp/amc-r1-holdings.exit
grep -E "PORTFOLIO_DISCLOSURE_(OUTCOME|ALERT)" /tmp/amc-r1-holdings.log | grep -E "SBI|LIC|Groww|Zerodha|AlphaGrep|amc=ALL"
grep "refresh_portfolio_disclosures_daily:" /tmp/amc-r1-holdings.log
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < ~/houses.sql | tee ~/houses.after-job.txt
```
- **Pass:** SBI has `written` above 0, LIC has `files` = 2 (it had 1), and no house has fewer `written` than in `houses.before.txt`.
- An email that lists fund houses still waiting for a hand upload is expected.
- Groww, Zerodha and AlphaGrep may still be missing. Report their lines; they are loaded by hand later.
- **If SBI or LIC did not load:** paste their lines in full and tell the owner the same day. Do not rerun in a loop. One more run the next morning is fine: cron does it at 05:45 until 25 Dec. After 25 Dec repeat the command above by hand, last on 31 Dec.

## Part E: load the 21 December files again
Why: the originals are now kept in storage, and the funds that failed the weight check (Mahindra 26, Bandhan 4) get their real total recorded. A bad file can no longer remove good holdings. **If time is short, Part E can be done on another day up to 14 January. Part D cannot wait.**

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

**E5. Houses that had no way in: Bajaj Finserv, Angel One, Trust, WhiteOak.** Not part of this run unless the files are at hand. A person downloads each house's **30 November monthly portfolio** from its own site by 14 January. Then the same three steps: a folder, E2, and `load` with the name `Bajaj Finserv Mutual Fund`, `Angel One Mutual Fund`, `Trust Mutual Fund` or `WhiteOak Capital Mutual Fund`. If Part D did not load them, also `Groww Mutual Fund`, `Zerodha CASE Mutual Fund` and `AlphaGrep Mutual Fund`.

**E6. Factsheets once more. Owner's or manager's yes, before 31 Dec.** The factsheet job ran only on 10 Dec, so a house that published later was missed.
```bash
sudo sh -c 'nohup ./scripts/run-job.sh fund-managers-monthly scripts/jobs/refresh_fund_managers_monthly.py > /tmp/amc-r1-factsheets.log 2>&1 </dev/null; echo $? > /tmp/amc-r1-factsheets.exit' &
```
Report the exit code and the summary line. Some houses block our server; an email naming them is expected.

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

**F3. Admin (terminal B).** Jobs: `portfolio-disclosures-daily` shows days 1 to 25 and today's run. Today: no new failure from this release.

**F4. The next morning**, after the 06:30 IST recompute: open the fund page of one SBI and one LIC equity fund. Holdings are dated 30 November 2026. Home opens normally for the test account. Then run the `status.py` line of Part B again into `~/status.after.txt`, and send it with `~/status.before.txt`.

## Rollback (only on the owner's word)
Order matters: the database step needs the new code's migration file.
1. **Pause the holdings job if anything was loaded by hand (Part E).** The old code can replace those rows and wipe good ones on a failed re-read. `crontab ~/crontab.before-amc-r1` with the `portfolio-disclosures-daily` line commented out, installed with `sudo crontab`.
2. Database: leaving it at `0101` is safe, the old code ignores the seven rows' new kind. To remove them: `sudo docker compose run --rm -T backend alembic downgrade 0100 </dev/null`, **before** step 3. Upgrading again later clears what was sent, so due reminders go out a second time.
3. Code: `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" before-amc-r1`, `sudo docker tag leapswitch-backend:before-amc-r1 leapswitch-backend:latest`, then `sudo docker compose up -d --force-recreate backend worker </dev/null`. The front end has no change to undo.
4. A full database restore (`restore.sh`) is the last resort and needs the owner.

## Final report (one message, in ONE code block)
1. Part A: tag hash, migration up, down, up, test counts and failure names. 2. Hash on the VM, Alembic head, health codes, containers, backup file name. 3. C1: number of recipients, and whether all three got the test email. 4. The cron diff and C8's result. 5. Part D: exit code, the SBI, LIC, Groww, Zerodha and AlphaGrep lines, the summary line. 6. Part E: files per house, any file taken out and why, each load's result line, the storage counts, E6's result. 7. Part F: the before and after table, the number of rows still waiting, and what F4 showed (or "due tomorrow"). 8. Anything that differs from this guide, with the exact line. 9. Which gates were approved, by whom and when. Mask all e-mail addresses.
