# Staging deploy guide: QA fixes release, 17 Dec 2026

**Tag: `qa-fixes-rc1` = `8492aff02655918e6090a1d49ba0b4e4344c2e39` (branch `release/qa-fixes`). Alembic head `0099`. Staging now runs `staging-rc8` (Alembic `0097`).** The branch is `staging-rc8` (rc7 + Vault withdrawal + Tax rules page and partial totals) with the whole QA-fixes build merged on top, plus the export-address fix. So this tag contains everything that is live. Do not deploy any older tag.

**Run by the manager's Claude, start to finish, in one go.** Everything that can be checked or fixed is in this guide, so nothing needs a second round. Stop only at a STOP or a GATE. At the end write ONE report (see "Final report").

## One-screen summary
- **What changes for users:** the QA fixes (Scorer card and wording, Home wealth numbers and gold/real-estate bars, Add Data and Add Investment pop-ups, What-If typing, Journal opening view, Documents tab inside Profile, Contacts suggestions, ARN name fill, gold cost estimate by purchase date, Maharashtra stamp duty with dates, "New" badges removed, news links, Explore wording and table fixes, admin Email "Sent only" and Reference counts).
- **Migrations (both additive, both reversible):** `0098_admin_reminders` (a small reminders table with two seeded rows: the Scorer insight-line reminder and its fallback) and `0099_stamp_duty_rule_source` (two columns on the stamp-duty rules plus refreshed Maharashtra rows; Pune rows ship switched off until sign-off).
- **Export fix (the blocker):** the document-style reports (Tax report, family or single member) failed at once because the print page was never given its job id. Fixed in `backend/app/services/export/render.py`. Also new: when an export fails, the log now carries one line `export diag: ...` listing refused requests (path and status only) and page errors. **Analytics "Export PDF" also failed on staging and is not explained by the same cause**: step 11 checks it and the `export diag` line names the reason if it still fails.
- **One-off data jobs in this guide:** gold-rate backfill (owner approved, 17 Dec), expense-ratio (TER) re-pull, the SBI Liquid November check. Two are GATE steps.
- **No cron change.** The reminder check runs inside the existing `admin-audit-verify-daily` job.
- **Not in this release:** tax-engine rules waiting on the CA, the Returns-column rule, real-estate dashboard speed-up, making `ter-daily` fail loudly (all listed in the plan's "after staging").

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, Postgres-only tests, front-end checks |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome signed in as the owner's test account, plus a window on `admin.unifolio.in` | the owner's checks |

Rules (the lessons from earlier deploys): one command at a time, show its output; `sudo docker compose ...` with `</dev/null` on every `run` or `exec`; never print `.env` values or `DATABASE_URL`; **never delete or move `/opt/unifolio`** (it is the main clone behind the live checkout); the deploy refuses to start under 10 GB free, so free space, never force; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked; run long steps detached with `nohup`; a failed backup stops everything (check the exit code, then list the bucket); GATE = ask the owner in chat and wait for a clear yes.

## Part A (terminal A): everything to prove BEFORE touching the VM
**A1. The tag.**
```bash
git fetch origin --tags --force && git rev-parse "qa-fixes-rc1^{commit}"   # must equal 8492aff02655918e6090a1d49ba0b4e4344c2e39
git merge-base --is-ancestor staging-rc8 qa-fixes-rc1 && echo rc8-contained
git merge-base --is-ancestor 1680b5cf qa-fixes-rc1 && echo rc7-contained
git ls-remote origin refs/tags/qa-fixes-rc1
```
STOP if the hash differs, either "contained" line is missing, or the tag is not on origin.

**A2. Migrations and Postgres-only tests on a throw-away Postgres 16** (never point a test at the staging database). In a clean checkout of the tag on the laptop:
```bash
docker run --rm -d --name qa-pg -p 55434:5432 -e POSTGRES_PASSWORD=test -e POSTGRES_DB=qa_test postgres:16
export TEST_DATABASE_URL='postgresql+psycopg2://postgres:test@localhost:55434/qa_test'
cd backend
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade 0097; echo up97=$?
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head; echo up_head=$?
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic current
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic downgrade 0097; echo down=$?
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head; echo up_again=$?
docker exec qa-pg psql -U postgres -d qa_test -c "SELECT key, sent_at FROM admin_reminders ORDER BY key"
docker exec qa-pg psql -U postgres -d qa_test -c "SELECT area_kind, needs_signoff, count(*) FROM stamp_duty_rules WHERE state_code='MH' GROUP BY 1,2 ORDER BY 1,2"
```
All four exits 0 and `current` shows `0099 (head)`. Expect 2 reminder rows with empty `sent_at`, and `urban` rows with `needs_signoff = t`, `metro_cess` rows `f`. Then every Postgres-only test file (the convention of the earlier guides):
```bash
python -m pytest $(grep -rl TEST_DATABASE_URL tests --include='*.py' | sort) -q -p no:cacheprovider
python -m pytest tests/api/admin/test_audit_routes.py tests/api/admin/test_email_log_routes.py -q -p no:cacheprovider
cd .. && sh deploy/leapswitch/tests/test-run-job.sh; docker stop qa-pg
```
Report the counts. A failure: STOP and report the test name and error (do not edit code). If a failure is one of the known base ones from earlier releases, say so by name.

**A3. Front end, native WSL copy** (not the Windows-mounted folder): `npm ci`, `npx tsc -b`, `npm run build`, `npm run build:admin`. All exit 0. (Both builds also run on the VM at deploy; this proves them first.)

**A4. The export address fix and the failure log, on the laptop**: from `backend`: `python -m pytest tests/core/test_print_url_job.py tests/services/export -q`. Expect all passed.

## Part B (terminal V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
df -h / | tail -1; sudo crontab -l > ~/crontab.before-qafix.$(date +%F)
git -C /opt/unifolio-redesign merge-base --is-ancestor HEAD qa-fixes-rc1 2>/dev/null; cd /opt/unifolio-redesign && git fetch origin --tags --force && git merge-base --is-ancestor HEAD "qa-fixes-rc1^{commit}" && echo contained || echo NOT-contained
```
Expect: Alembic `0097`, all containers up, at least 10 GB free, `contained`. Note the VM branch name (used in B3). STOP on `NOT-contained` or low disk (free space first, report what you removed).

## Part C: the switch
**C1. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`, then list the bucket's `postgres/` prefix: today's dump must be there with a size above zero. Keep the file name: it is the database rollback.

**C2. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-qafix HEAD && git rev-parse before-qafix
git checkout -B "<VM_BRANCH from Part B>" qa-fixes-rc1 && git rev-parse HEAD && git status --short
```
`HEAD` must equal `8492aff02655918e6090a1d49ba0b4e4344c2e39`. Settings: no new `.env` values in this release. **Do not print `.env`.**

**C3. Build the back end and keep a rollback image.**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest </dev/null && sudo docker tag leapswitch-backend:latest leapswitch-backend:before-qafix </dev/null
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null   # one head: 0099
sudo docker compose run --rm -T backend ls /app/data </dev/null | head
```

**C4. Rehearse the migrations on a copy of staging's database. GATE.**
```bash
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" qa_rehearsal && pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" qa_rehearsal' </dev/null
sudo docker compose run --rm -T -e DB_NAME=qa_rehearsal backend alembic upgrade head </dev/null; echo up=$?
sudo docker compose run --rm -T -e DB_NAME=qa_rehearsal backend alembic downgrade 0097 </dev/null; echo down=$?
sudo docker compose run --rm -T -e DB_NAME=qa_rehearsal backend alembic upgrade head </dev/null; echo up2=$?
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d qa_rehearsal -c "SELECT key, sent_at FROM admin_reminders"' </dev/null
sudo docker compose exec -T postgres sh -c 'dropdb -U "$POSTGRES_USER" qa_rehearsal' </dev/null
```
All three exits 0, two reminder rows. STOP otherwise.

**C5. Migrate staging. GATE.** `sudo docker compose run --rm -T backend alembic upgrade head </dev/null; echo migrate_exit=$?` then `alembic current` must show `0099`.

**C6. Deploy. GATE.** Detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/qafix-deploy.log 2>&1; echo $? > /tmp/qafix-deploy.exit' &
```
When `/tmp/qafix-deploy.exit` exists it must say `0`. Report any "Refusing to start" line. Then the admin site and the proxy:
```bash
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null
```
Health: `curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health` three times (200 each), plus the app, the tester link and `admin.unifolio.in` (200). Zero tracebacks in the backend log.

## Part D: data jobs
**D1. Gold rate backfill. Owner approved 17 Dec (decisions.md). GATE still applies: say what you are about to run.** The daily gold job was never scheduled before 16 Dec, so 24k has no rates from 10 Oct to 10 Dec. The job rebuilds from the stored gold ETF NAV history (complete for the gap):
```bash
sudo docker compose run --rm -T backend python scripts/jobs/refresh_metal_rates_daily.py --backfill-from 2026-10-10 </dev/null; echo gold_exit=$?
```
Exit 0 expected (exit 1 with `METAL_RATE_LOW_CONFIDENCE` or a NAV-break warning: rates are stored but flagged; report the lines, do not retry). Windows that span a unit split stay empty by design. Then show the gap closed, per purity, with the months:
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT purity_code, to_char(rate_date,$$YYYY-MM$$) m, count(*) FROM metal_rates WHERE metal=$$gold$$ AND rate_date >= $$2026-10-01$$ GROUP BY 1,2 ORDER BY 1,2"' </dev/null
```
Report which days in Oct to Dec are still missing per purity (a list is enough).

**D2. SBI Liquid, November 2026 disclosure (read-only).** The newest loaded month for SBI Liquid is 31 Oct 2026. Re-run the query used on 17 Dec (plan, as-of date, holdings rows for SBI Liquid; `scheme_holdings` has no `scheme_id`, it joins through `batch_id` to `disclosure_batches`: read `\d disclosure_batches` first and use the real columns). Report the newest as-of date and the last three runs of `portfolio-disclosures-daily` (05:45 on days 1 to 20, Admin Jobs). Load nothing.

**D3. Expense ratios (TER). GATE.** November is 81% empty and December has no rows because AMFI answered 429 (the job logged success anyway). Ask the owner, then run once: `scripts/jobs/refresh_ter_daily.py --month 11-2026` and, after at least ten minutes, `--month 12-2026`. Report rows with a value versus empty for each month before and after. If AMFI answers 429 again, stop and report; do not loop.

## Part E: checks that prove the fixes
**E1. Reminders (read-only).** Run the audit job once by hand the way cron does and show its Admin Jobs record: `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/run-job.sh admin-audit-verify-daily scripts/jobs/verify_admin_audit.py </dev/null; echo exit=$?`. Then `SELECT key, sent_at FROM admin_reminders` must still show two rows with empty `sent_at` (the second month of scores is not published until about 22 Jan 2027). **Nothing may be emailed.**

**E2. Text proof.** Front end (each count at least 1):
```bash
for p in 'Mutual fund (CAS upload)' 'Amount to sell' 'Real estate (net of loans)'; do printf '%s: ' "$p"; sudo docker compose exec -T caddy sh -c "grep -rlF '$p' /srv/frontend-redesign/assets | wc -l" </dev/null; done
```
Back end (the gold estimate labels live in the service, each count at least 1): `sudo docker compose exec -T backend sh -c "grep -rlF 'rate for the month' app/services/gold | wc -l; grep -rlF 'rate on 1 July' app/services/gold | wc -l; grep -rlF 'daily rate' app/services/gold | wc -l" </dev/null`. Report any 0.

**E3. Stamp duty (read-only API check, owner's test login not needed):** the rules table: `SELECT area_kind, property_kind, buyer_kind, duty_pct, effective_from, needs_signoff FROM stamp_duty_rules WHERE state_code='MH' ORDER BY 1,2,3` shows 18 rows with `metro_cess` residential male at 5 and female at 4, and the `urban` rows switched off.

## Part F: the export check (the blocker). Needs the owner for about five minutes
Ask the owner to start these three exports in Terminal B, one after the other, and say when each finishes or fails: **(1)** Mutual Funds, Tax & Gains, "Create report" for ONE member; **(2)** the same for the whole family; **(3)** Analytics, "Export PDF". After each one run:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose logs --since 3m backend </dev/null | grep -E "export (finished|timing|diag)" | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/***@***/g' | tail -6
```
- **Pass:** `export finished: status=ready` with `pdf_bytes` above 0 and no `export diag` line. Ask the owner to open the PDF and confirm it has the right member name and not-empty tables.
- **Fail:** copy the `export finished` line, the `export timing` line and the `export diag` line (it lists each refused request as `status path`, blocked requests, and page errors). Then, at once and without asking: `bash scripts/qa-fixes-print-diagnosis3.sh 10 2>&1 | tee /tmp/qa-fixes-print-diagnosis3.txt` (read-only; fetch the script from `origin/leapswitch-redesign` if it is not in the checkout). Put all of it in the final report. **Do not fix anything.** One failing export must not stop Parts D, E or G.

## Part G: report back to the owner for their re-test
Say these are the screens to re-check against `Docs/orchestration/2026-12-15-qa-ui-mockups.html`: Scorer card (Explore fund page), Home wealth cards and the gold and real-estate bars, Add Investment and Add Data pop-ups (background stays), What-If typing, Journal opening view, Profile Documents tab, Contacts (suggestions and ARN name), gold cost estimate, Maharashtra stamp duty, Explore news links and tables, admin Email "Sent only", the three exports. The visual match to the mockups can only be checked on staging, by the owner.

## Rollback (only on the owner's word)
Code: `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" before-qafix`, then `docker tag leapswitch-backend:before-qafix leapswitch-backend:latest` and recreate backend, worker and caddy. Database: both migrations downgrade cleanly (`alembic downgrade 0097` in the container); the full restore is the C1 dump through `restore.sh`, and only with the owner's yes.

## Final report (one message)
1. Part A results (counts, exit codes). 2. Hash on the VM, Alembic head, health codes. 3. Each Part D result with the numbers asked for. 4. Part E outputs. 5. Part F: for each of the three exports, pass or the three log lines. 6. Anything that differed from this guide, in plain words (the honest list). 7. The deploy record saved as `Docs/orchestration/2026-12-17-staging-deploy-record-qa-fixes.md` (commit and push to `leapswitch-redesign`).
