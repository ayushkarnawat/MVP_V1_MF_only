# Staging deploy guide: MF new features release (DRAFT, DO NOT RUN)

**Status: draft.** Waiting for: migration numbering, the three unscheduled notification jobs, the final full test runs, and the `mf-rc` tag. Values marked `<...>` are filled in when the tag is frozen. Read `deploy-guide-standing-lessons.md` first.

**Not reviewed:** the owner chose to skip the final whole-release code review (3 Dec 2026). Merge resolutions, sign-in and access between families have had no independent read since the merge.

## Terminals

| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, DNS checks, curl from outside |
| V | SSH session on the VM: `ssh deploy@ls-redesign.unifolio.in` | everything else |

Rules: one command at a time, show its output; stop at every STOP; GATE steps need the owner's yes; never print `.env` values; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked.

## What this release changes
Back end, front end, a new admin site at `admin.unifolio.in`, 15 database migrations (0055 to 0069), new settings and secrets, new scheduled jobs, one new object storage bucket.

## Step 1 (needs a person, before the day)
1. **DNS:** add an A record `admin.unifolio.in` pointing at the same address as `ls-redesign.unifolio.in`. Terminal A check: `dig +short admin.unifolio.in` equals `dig +short ls-redesign.unifolio.in`. Caddy cannot get a certificate until this is true.
2. **Bucket:** in CloudPe object storage create a private bucket for Vault documents, separate from the backup and CAS buckets, with **no expiry rule**. The existing `OBJECT_STORAGE_*` credentials must be able to read, write and delete in it.

## Step 2 (A): the tag
`git fetch origin --tags && git ls-remote origin 'mf-rc^{}'` must print `<mf-rc commit>`. STOP if not.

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

## Step 7 (V): build the back end, then migrate. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
old=$(sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest); sudo docker tag "$old" leapswitch-backend:before-mf
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads
sudo docker compose run --rm -T backend alembic upgrade head; echo migrate_exit=$?
sudo docker compose run --rm -T backend alembic current
```
Expected: one head, `<head id>`; `migrate_exit=0`; current equals the head. STOP otherwise (a failed migration: report, do not retry).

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

Terminal V, Postgres-only tests, on a throw-away database (standing lesson 7): `<exact commands and test list, written at freeze>`.

## Step 13: the owner, in the browser
1. Admin, Content, Consent texts: publish the new Vault consent version. Users accept it again.
2. QA list: `<written at freeze>`.
3. Features behind switches stay off until the owner turns them on in Admin.

## Later, not part of this deploy: email forwarding to the Vault
Needs a mail domain, SES receiving, an S3 bucket with a short lifecycle rule, an SQS queue with a dead-letter queue, and IAM rights for the VM's AWS keys; then `VAULT_INBOX_DOMAIN`, `VAULT_INBOUND_BUCKET`, `VAULT_INBOUND_QUEUE_URL`. Until then the forwarding switch stays off. On first use check the Outlook menu names in the setup steps against a real account.

## Known limits to tell testers
Index funds, ETFs, aggressive hybrid and arbitrage funds show "We can't work out tax for this fund yet." (waiting for the CA).

## Rollback (only on the owner's yes)
Code: `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign <baseline>`, restore `.env` from step 6's copy, `sudo docker tag leapswitch-backend:before-mf leapswitch-backend:latest`, `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy`, reinstall `~/crontab.before-mf.*`.
Database: the older code is not proven to run on the new schema. If it does not, restoring step 4's dump is the owner's decision, and loses everything entered since.

## Record (filled by the executing Claude)
Date and time, baseline and new HEAD, migration result, deploy exit, check outputs, anything that differed, the owner's QA result.
