# Staging deploy guide: MF new features release, 3 Dec 2026

**FROZEN: tag `mf-rc` (branch `mf-candidate`).** Run by the manager's Claude at the owner's go; the owner's QA follows. Read `deploy-guide-standing-lessons.md` first.

**Evidence on the release code (developer machine):** front end 8,283 tests passed, 2 skipped, type check clean, build ok. Back end: the last full run (after migration numbering) had 8,891 passed, 106 skipped, 3 expected failures and 24 test failures, all since fixed and rerun in their own areas; the full back-end suite was NOT run again on the final code (owner, 3 Dec). Migrations 0055 to 0069 upgrade, downgrade and upgrade again on SQLite. **Not verified:** the migrations and Postgres-only tests on PostgreSQL (step 7a does that first), the real browser, anything on staging.

**Not reviewed:** the owner chose to skip the final whole-release code review (3 Dec 2026). Merge resolutions, sign-in and access between families have had no independent read since the merge.

## Terminals

| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, DNS checks, curl from outside |
| V | SSH session on the VM: `ssh deploy@ls-redesign.unifolio.in` | everything else |

Rules: one command at a time, show its output; stop at every STOP; GATE steps need the owner's yes; never print `.env` values; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked.

**Correction (4 Dec 2026, learned on this deploy):** if commands are sent as a script piped to ssh (`ssh host "bash -s" < script`), every `docker compose run` or `exec` line needs `</dev/null`, or it swallows the rest of the script as its input and the later lines silently never run (standing lesson 10).

## What this release changes
Back end, front end, a new admin site at `admin.unifolio.in`, 15 database migrations (0055 to 0069), new settings and secrets, new scheduled jobs, one new object storage bucket.

## Step 1 (needs a person, before the day)
1. **DNS:** add an A record `admin.unifolio.in` pointing at the same address as `ls-redesign.unifolio.in`. Terminal A check: `dig +short admin.unifolio.in` equals `dig +short ls-redesign.unifolio.in`. Caddy cannot get a certificate until this is true.
2. **Bucket:** in CloudPe object storage create a private bucket for Vault documents, separate from the backup and CAS buckets, with **no expiry rule**. The existing `OBJECT_STORAGE_*` credentials must be able to read, write and delete in it.

## Step 2 (A): the tag
`git fetch origin --tags && git ls-remote origin 'mf-rc^{}'` must print one commit, and it must equal the commit named in the prompt. STOP if not.

## Step 3 (V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
df -h / | tail -1
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}'
sudo docker compose run --rm -T backend alembic current
sudo crontab -l > ~/crontab.before-mf.$(date +%F); grep -nE '^(CRON_TZ|RUN|CHECK_MEM|BACKUP|RECORD_WRAP|HOST_STATS|SNAPSHOT|CHECK_DISK|NAV_DIGEST)=' ~/crontab.before-mf.*
```
Expected: branch `leapswitch-redesign`; no status lines; at least 12 GB free (the deploy refuses under 10; propose removals and wait, never `--force`); `alembic current` is `0054 (head)`. Record HEAD as `<baseline>`; it is the rollback point. Record the crontab paths. STOP on anything else.

## Step 4 (V): backup. GATE
`sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh < /dev/null; echo backup_exit=$?` and then list the bucket's `postgres/` prefix: today's dump must be there with a non-zero size.

## Step 5 (V): switch the code
```bash
cd /opt/unifolio-redesign && git fetch origin --tags && git checkout -B leapswitch-redesign mf-rc && git rev-parse HEAD
```

## Step 6 (V): new settings. GATE
Copy `.env` first: `sudo cp -p "$(readlink -f deploy/leapswitch/.env)" /root/env.before-mf.$(date +%F)`.
Add these lines with an editor (`sudoedit`). Generate each secret separately with `openssl rand -base64 32`; every value must differ from every other setting. Never print the file.

| Name | Value |
|---|---|
| `ADMIN_ORIGIN` | `https://admin.unifolio.in` |
| `ADMIN_FRONTEND_DIST` | `/opt/unifolio-redesign/frontend/dist-admin` |
| `ADMIN_HASH_PEPPER` | new secret |
| `ADMIN_WORKER_TOKEN` | new secret |
| `ADMIN_IP_ALLOWLIST` | leave empty on staging (recommended on for production) |
| `VAULT_MASTER_KEY` | new secret; keep an offline copy: losing it loses every Vault document |
| `VAULT_MASTER_KEY_VERSION` | `1` |
| `VAULT_HMAC_PEPPER` | new secret |
| `UNSUBSCRIBE_SECRET` | new secret |
| `VAULT_STORAGE_BACKEND` | `s3` |
| `VAULT_STORAGE_BUCKET_NAME` | the bucket from step 1 |

`VAULT_STORAGE_BACKEND` must not stay `local`: the container's disk is wiped on every deploy.
Leave `VAULT_INBOX_DOMAIN`, `VAULT_INBOUND_BUCKET`, `VAULT_INBOUND_QUEUE_URL` and `SES_FEEDBACK_TOPIC_ARN` unset (email forwarding is a later step, see the end).
Confirm `ENVIRONMENT=staging` is already set: `sudo grep -c '^ENVIRONMENT=staging' deploy/leapswitch/.env` prints `1`.

## Step 7 (V): build the back end. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
old=$(sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest); sudo docker tag "$old" leapswitch-backend:before-mf
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads
```
Expected: `build_exit=0` and one head, `0069`.

**Corrections (4 Dec 2026):**
- **Pause cron first.** `docker compose build` moves `:latest` at once, so from here until step 8 every cron job runs the NEW image against the OLD schema. Before the build, comment out the job lines (the step 3 copy is the record): `sed -E 's/^([0-9*])/# PAUSED \1/' ~/crontab.before-mf.* | sudo crontab - && sudo crontab -l | grep -c '^# PAUSED'`. Step 11 installs the new file right after step 8. (Alternative: build to a temporary tag and retag after step 7b; not used here.)
- **Rollback tag.** Building before `deploy.sh` used to make `deploy.sh` record the NEW image as `:previous` (it read `:latest`), so `rollback.sh` was a no-op. Fixed after `mf-rc`: `deploy.sh` now takes `:previous` from the running container and `rollback.sh` refuses a no-op. On code at `mf-rc` itself, after step 8 run `sudo docker tag leapswitch-backend:before-mf leapswitch-backend:previous` and check `sudo docker image inspect -f '{{.Id}}' leapswitch-backend:previous` equals `before-mf`'s id.

## Step 7a (V): rehearse on a copy of the database. GATE
This uses two throw-away databases. **Never point any test at the staging database** (`DB_NAME` in `.env`). Check disk first (`df -h /`) and the database size; STOP if the copy would leave under 5 GB free.

**Correction (4 Dec 2026):** the build in step 7 took free disk from 12 GB to 8.6 GB, under `deploy.sh`'s 10 GB floor. Before the copy, prune the build cache (safe; images, containers and volumes are untouched) and check again: `sudo docker builder prune -a -f && df -h / | tail -1` (standing lesson 12).
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" mf_rehearsal && pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" mf_rehearsal'; echo copy_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic upgrade head; echo up_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic downgrade 0054; echo down_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic upgrade head; echo up2_exit=$?
```
Expected: all four exits `0`. **STOP** on any other result.

Postgres-only tests, on an empty database (the image holds no tests, so they are mounted):
```bash
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" mf_pgtests'
sudo docker compose run --rm -T -e DB_NAME=mf_pgtests -e ENVIRONMENT=development \
  -v /opt/unifolio-redesign/backend/tests:/app/tests:ro -v /opt/unifolio-redesign/backend/pytest.ini:/app/pytest.ini:ro \
  backend sh -c 'TEST_DATABASE_URL="$DATABASE_URL" python -m pytest tests/functional_postgres -q -p no:cacheprovider'; echo pytest_exit=$?
```
Never print `DATABASE_URL`. Report the counts and every failing test name. (On 4 Dec, 6 failures here were the tests' own missing `notification_kinds` seed row `security_account`, not the release; fixed in the tests after `mf-rc`, standing lesson 11.) **STOP** on a failure or if tests were skipped for "Postgres unavailable". A failure that is clearly the container missing a repo file: report it and let the owner decide.

Drop both throw-away databases (by these exact names only):
```bash
sudo docker compose exec -T postgres sh -c 'dropdb -U "$POSTGRES_USER" mf_rehearsal; dropdb -U "$POSTGRES_USER" mf_pgtests'
```

## Step 7b (V): migrate staging. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend alembic upgrade head; echo migrate_exit=$?
sudo docker compose run --rm -T backend alembic current
```
Expected: `migrate_exit=0`; current `0069 (head)`. A failed migration: report, do not retry.

## Step 8 (V): deploy. GATE
Run detached so a dropped connection cannot stop it (standing lesson 1).
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/mf-deploy.log 2>&1; echo $? > /tmp/mf-deploy.exit' &
```
When `/tmp/mf-deploy.exit` exists it must contain `0`. Then the admin site and the proxy:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
ls -l ../../frontend/dist-admin/admin.html
sudo docker compose up -d --force-recreate caddy backend worker
sudo docker compose ps --format '{{.Service}} {{.Status}}'
```
The backend refuses to start if a secret is missing, short or repeated: read `sudo docker compose logs --tail 40 backend` and report the "Refusing to start" line.

**Corrections (4 Dec 2026):** after `mf-rc`, `deploy.sh` and `deploy-redesign.sh` build the admin bundle themselves (`npm run build:admin`), so the separate `build:admin` line above is only needed on `mf-rc`; the `ls` check stays. After `mf-rc` the `caddy` service no longer gets the whole `.env`, only the three domain variables, so recreating `caddy` (the `--force-recreate caddy` above) is required on that deploy. Go straight on to step 11 once this step passes: the registry now lists the new jobs, and until their crontab lines exist the watcher sends one round of "did not start" emails.

## Step 9 (V): first admin Owner. GATE
The owner gives the email address and name on the day.
`sudo docker compose run --rm -T backend python scripts/admin_bootstrap.py create-owner --email '<owner email>' --name '<owner name>'`
Expected: `Invited Owner created.` Sign in at `https://admin.unifolio.in` with the code sent by email.

## Step 10 (V): one-off data scripts. GATE each apply
Preview first, show the counts, apply only after the owner's yes, preview again.
```bash
sudo docker compose run --rm -T backend python scripts/backfill_source_layer.py          # preview
sudo docker compose run --rm -T backend python scripts/backfill_source_layer.py --apply
sudo docker compose run --rm -T backend python scripts/backfill_tds.py --dry-run
sudo docker compose run --rm -T backend python scripts/backfill_tds.py
```
Then rebuild stored results: `sudo docker compose run --rm -T backend python scripts/run_analytics_recompute.py --all`.

## Step 11 (V): scheduled jobs. GATE
The file's paths begin `/opt/unifolio/`. The new scripts exist only in the redesign checkout:
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.mf
diff ~/crontab.before-mf.* ~/crontab.mf
```
Show the diff. It should add only new jobs and path changes; STOP if a line present before is gone. After the yes: `sudo crontab ~/crontab.mf && sudo crontab -l | grep -c '\$RUN'`.

**Corrections (4 Dec 2026):**
1. Right after installing, take the snapshot the Admin drift view reads (otherwise it shows every new job missing until 09:00): `sudo sh /opt/unifolio-redesign/deploy/leapswitch/scripts/snapshot-crontab.sh`.
2. After `mf-rc` the `vault-inbox-worker` line is commented out on purpose while `VAULT_INBOUND_QUEUE_URL` is empty; a diff showing it commented is expected.
3. Run each new wrapped job once by hand **the way cron runs it** (as root, cron's bare environment, the script executed directly so a missing executable bit shows) and show its record in Admin, Jobs (standing lesson 15). At least:
```bash
S=/opt/unifolio-redesign/deploy/leapswitch/scripts
sudo env -i PATH=/usr/bin:/bin HOME=/root $S/record-wrap.sh host-stats sh $S/host-stats.sh </dev/null; echo exit=$?
sudo env -i PATH=/usr/bin:/bin HOME=/root $S/run-job.sh watch-missed-runs scripts/jobs/watch_missed_runs.py </dev/null; echo exit=$?
sudo env -i PATH=/usr/bin:/bin HOME=/root $S/run-job.sh admin-audit-verify-daily scripts/jobs/verify_admin_audit.py </dev/null; echo exit=$?
```
Expected: `exit=0` each, a `JOB_SUMMARY` line, and a new row per job in Admin, Jobs (host-stats shows a non-empty version). Jobs that email users (`notification-outbox`, `monthly-reminders`) or take a dump (`backup`) run by hand only on the owner's yes; check the 01:00 backup record the next morning.

## Step 12: checks
Terminal A:
```bash
curl -s -o /dev/null -w 'site=%{http_code}\n' https://ls-redesign.unifolio.in/
curl -s -o /dev/null -w 'api=%{http_code}\n' https://ls-staging-api.unifolio.in/health
curl -s -o /dev/null -w 'admin=%{http_code}\n' https://admin.unifolio.in/
curl -s -o /dev/null -w 'old=%{http_code}\n' https://ls-staging.unifolio.in/
curl -s -o /dev/null --max-time 8 -w 'direct=%{http_code}\n' http://ls-redesign.unifolio.in:8000/health
```
Expected: the first four `200`; `direct` must fail (`000`): the back end must be reachable only through Caddy.
Note: `ls-staging` shares this back end, so check that it still signs in and shows holdings.

## Step 13: the owner, in the browser
1. Admin, Content, Consent texts: publish the new Vault consent version. Users accept it again.
2. Features behind switches stay off until turned on in Admin; turn on the ones to test (not email forwarding).
3. QA, in Chrome, light and dark, on a test family with synthetic statements only:

| ID | Where | What you should see | Result |
|---|---|---|---|
| MF-01 | Sign in, Home | Existing holdings and totals unchanged; family data chip | |
| MF-02 | Upload a synthetic CAS | Imports once; uploading it again adds nothing twice | |
| MF-03 | Mutual Funds tabs | Tax & Gains, What-If, Journal and Vault open | |
| MF-04 | Tax & Gains | Figures or a plain reason; create the report and download it | |
| MF-05 | What-If | All five steps; no buy or sell advice | |
| MF-06 | Journal | New note, draft from a suggestion saved once, export PDF | |
| MF-07 | Vault | Upload a document, view, download, move, delete | |
| MF-08 | Profile | Family members add and remove; Folio health; Documents; Tax Information; notification settings | |
| MF-09 | Contacts | Add, edit, delete | |
| MF-10 | A second, separate account | Sees nothing of the first account's family, documents or notes | |
| MF-11 | Admin | Sign in by email code; journal of actions shows your changes; a normal account cannot sign in | |
| MF-12 | Emails | A notification email arrives and its unsubscribe link works | |
| MF-13 | Delete a test account | Its data and Vault documents go | |

## Later, not part of this deploy: email forwarding to the Vault
Needs a mail domain, SES receiving, an S3 bucket with a short lifecycle rule, an SQS queue with a dead-letter queue, and IAM rights for the VM's AWS keys; then `VAULT_INBOX_DOMAIN`, `VAULT_INBOUND_BUCKET`, `VAULT_INBOUND_QUEUE_URL`. Until then the forwarding switch stays off. On first use check the Outlook menu names in the setup steps against a real account.

## Known limits to tell testers
Index funds, ETFs, aggressive hybrid and arbitrage funds show "We can't work out tax for this fund yet." (waiting for the CA).

## Rollback (only on the owner's yes)
Code: `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign <baseline>`, restore `.env` from step 6's copy, `sudo docker tag leapswitch-backend:before-mf leapswitch-backend:latest`, `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy`, reinstall `~/crontab.before-mf.*`.
(After `mf-rc`, `rollback.sh` refuses when `:previous` is the image already running; tag the wanted image as `:previous` first.)
Database: the older code is not proven to run on the new schema. If it does not, restoring step 4's dump is the owner's decision, and loses everything entered since.

## Record (filled by the executing Claude)
Date and time, baseline and new HEAD, migration result, deploy exit, check outputs, anything that differed, the owner's QA result.
