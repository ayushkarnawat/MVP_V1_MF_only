# Staging deploy guide: Gold and Real Estate (GRE), 11 Dec 2026

**FROZEN: tag `gre-rc` (branch `batch/gre`), commit `30f00c1e5796e55e17803d5d2168981007fb1c30`.** `batch/gre` is local to the owner's laptop and has never been pushed; the orchestrator pushes the branch and the tag only when the owner says so (the manager's step 2 cannot pass before that). Run by the manager's Claude at the owner's go; the owner's QA follows. Read `deploy-guide-standing-lessons.md` first (all 19 lessons; this guide applies 1, 4, 7, 10 to 12, 15, 16, 19).

**System:** the LeapSwitch VM behind `ls-redesign.unifolio.in`; admin site `admin.unifolio.in`. Nothing is done on AWS.

**Evidence on the release code:** full back-end run (before the review-round fixes) 13,154 passed, 19 failed: 13 GRE-caused (fixed, rerun 569 passed on those files), 2 pre-existing (`test_admin_modules_wiring`, `test_run4c_fixture_wide_golden_map`), 3 flaky (passed on rerun), 1 Windows-only (`test_watch_missed_runs`); after the fixes the touched suites pass (gold 111, networth/home/flags 599). Full front-end run 10,223 passed, 0 failed, then the round-2 and round-3 fixes were re-tested on the gold, real-estate, home, shell, profile and portfolio areas (2,833 passed) and the gold area again after the last change (113 passed); types 0 errors, lint 0 errors. Three Opus reviews: round 1 (back end, FIX BEFORE STAGING, fixed), round 2 (whole branch, FIX BEFORE STAGING, fixed), round 3 (whole build, PASS, five Low items, four fixed and one documented). Postgres-only tests were NOT run by the orchestrator: they are the manager's job (Step 10 and the tests section).

## One-screen summary
- **What:** a new asset layer next to mutual funds: Gold (ETF, SGB, physical, rough entry) and Real Estate (properties, loans, rent, Ready Reckoner, index estimates), reminders, a data-sources page, the Home allocation and net worth with assets, the "Add data" menu. Both features are **OFF by default** (flags `gold` and `real_estate`); an MF-only account must see no change except the accepted items in "Intended changes for MF-only users" below.
- **Migrations (all additive):** 0085 to 0096 on top of Scorer V2's 0084 (twelve files; the ledger is `mf-migration-ledger.md`, section "Gold and Real Estate program"). Head: `0096` (`0096_gre_reminder_state`).
- **New cron jobs:** `gold-rate-daily` (07:00), `asset-reminders-daily` (08:00), `sgb-notices-weekly` (Mondays 07:00), `pin-directory-monthly` (1st, 07:00). All four are in `deploy/leapswitch/crontab.leapswitch`.
- **IMAGE FIX, the big one:** `backend/data/` is now COPYed into the image (`backend/Dockerfile`, `COPY data ./data`) and mounted in `deploy/leapswitch/docker-compose.yml` (`../../backend/data:/app/data:ro`). Migration 0090 reads `data/stamp_duty_rules.json`; without the folder it fails. **The image must be rebuilt** (step 7) and `/app/data` checked (step 7) before any `alembic upgrade`.
- **Order that cannot change:** backup, code, build and `/app/data` check, rehearsal on a copy of the database, migrate, deploy, one-off loaders (Delhi Ready Reckoner, SGB series, RBI notices), the metals job once with a backfill, crontab, then flags and consent, then the checks.
- **Owner words needed (GATE):** backup, build, rehearsal, migrate, deploy, each loader, the metals backfill, crontab, switching flags on, publishing the consent text, the retire-migration step (step 14).
- **Not in this release:** the Scorer V2 V1-retirement (`sv2-retire-rc`) is NOT part of `gre-rc`; see step 14 for how and when it follows.

## Terminals
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, the Postgres-only tests (step 7c), curl from outside |
| V | SSH on the VM: `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything else |
| B | Chrome on the manager's laptop, signed in to the owner's test account; a second window signed in to `admin.unifolio.in` as the Owner | the checks |

Rules: one command at a time, show its output; stop at every STOP; GATE steps need the owner's yes; never print `.env` values or `DATABASE_URL`; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked; `</dev/null` on every `docker compose run` or `exec` (lesson 10); `docker compose run --rm -T` (never `exec`) for app code that needs `DATABASE_URL` (lesson 15).

## What this release changes (read before you start)
Back end (asset services and APIs `/gold`, `/real-estate`, assets consent, reminders, metals engine), front end (Gold and Real Estate screens, Home, Investments, Profile data sources, Add data menu), 12 migrations, four cron jobs, reference data files, and **no new secret and no new `.env` setting**.

### Intended changes for MF-only users (the owner accepted these, 11 Dec)
An account with both flags off still sees these; do not report them as bugs. Check them in step 13, row GRE-20.
1. **Portfolio family totals change for anyone holding a gold fund**, because those funds are now classed as gold: fixture family 5212 becomes 4202 and member 3012 becomes 2002 (the fixture's gold-fund value leaves the equity and debt totals).
2. The real-estate class label is now **"Real Estate (property and REITs)"**.
3. Gold or silver fund-of-funds and REIT fund-of-funds are **reclassified by name** on the Home fallback path.
4. **Portfolio Mutual Funds XIRR shows no value** for anyone holding a gold fund (gold funds are excluded from that comparison).
5. Home values are **rounded half-up to paise**.

## Step 1 (needs a person, before the day)
1. **Owner:** draft the **asset tracking consent text** (Admin, Content, Consent texts, document type `asset_tracking`). It is published on the day (step 12). No asset API answers anyone until a version is published AND the user has accepted that exact version (`get_asset_user` returns 403 `asset_consent_required`).
2. **Owner:** name the test account(s) that get the flags. The account id (a UUID) is read from the `users` table in step 12.
3. **Owner:** decide the backfill window for gold rates (step 10; default one year back, see there).
4. No DNS or bucket change in this release.

## Step 2 (A): the tag
```bash
git fetch origin --tags --force && git rev-parse 'gre-rc^{commit}' && git ls-remote origin 'refs/tags/gre-rc' 'refs/tags/gre-rc^{}'
```
Must print one commit that equals the commit named in the prompt. STOP if the tag is missing (the orchestrator has not pushed it yet) or differs.

## Step 3 (V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
df -h / | tail -1
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo crontab -l > ~/crontab.before-gre.$(date +%F); grep -nE '^(CRON_TZ|RUN|RECORD_WRAP)=' ~/crontab.before-gre.*
ls /opt/unifolio-redesign/backend/data 2>&1 | head
```
Expected: branch `leapswitch-redesign`; no status lines; at least 12 GB free (the deploy refuses under 10; propose removals, wait, never `--force`; lesson 12: `sudo docker builder prune -a -f` before the rehearsal, with the owner's yes). Record HEAD as `<baseline>` and Alembic as `<BASE_REV>`; both are the rollback point. Record the crontab path.

| `alembic current` | Meaning | What to do |
|---|---|---|
| `0084 (head)` | Scorer V2 deployed (`sv2-rc`) | This guide as written: twelve migrations, 0085 to 0096. |
| `0083 (head)` | Explore deployed, Scorer V2 not | `gre-rc` contains `sv2-rc`, so 0084 comes with it. Ask the owner first: Scorer V2 then also needs its own steps (`2026-12-09-staging-deploy-guide-scorer-v2.md`, steps 9 to 13: input check, dry run, real runs, Admin review, switching the score on). Do not skip them silently. TO CONFIRM with the owner. |
| `0085` | `sv2-retire-rc` is deployed (its 0085 is the V1 drop, NOT `0085_gre_spine`) | **STOP.** The two chains collide; do nothing until the owner and the orchestrator decide. |
| anything lower, or something not in the table | an older release | STOP and ask. |

TO CONFIRM: which of these the VM shows (the last deploy record that exists in the repo is `2026-12-04-staging-deploy-record-mf-release.md`, Alembic 0069; Debt, Explore and Scorer V2 each have a guide but no record in this checkout). The manager reads the truth in this step.

## Step 4 (V): backup. GATE
`sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh < /dev/null; echo backup_exit=$?` then list the bucket's `postgres/` prefix: today's dump must be there with a non-zero size (lesson 1: the listing, not the log). Keep the file name: it is the database rollback.

## Step 5 (V): switch the code
```bash
cd /opt/unifolio-redesign && git fetch origin --tags --force && git checkout -B leapswitch-redesign gre-rc && git rev-parse HEAD </dev/null
```
Must equal the commit in the prompt.

## Step 6 (V): settings
No new `.env` setting or secret. Copy `.env` anyway so rollback is uniform: `sudo cp -p "$(readlink -f deploy/leapswitch/.env)" /root/env.before-gre.$(date +%F)`. Confirm `ENVIRONMENT=staging`: `sudo grep -c '^ENVIRONMENT=staging' deploy/leapswitch/.env` prints `1` (the flags are read per environment; a wrong value would put the flags on the wrong row).

## Step 7 (V): build the back end and check `/app/data`. GATE
This is the IMAGE FIX. The image must be rebuilt: the old image has no `data` folder.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest </dev/null
sudo docker tag leapswitch-backend:latest leapswitch-backend:before-gre </dev/null
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null
sudo docker compose run --rm -T backend ls -l /app/data </dev/null
```
Lesson 16: `deploy.sh` takes `:previous` from the running container's image, so tagging `before-gre` by hand is safe; do not retag `:previous`.
Expected: `build_exit=0`; one head, `0096`; `ls -l /app/data` shows **four files**: `stamp_duty_rules.json`, `sgb_series.csv`, `pin_index_city_map.json`, `delhi_circle_rates.csv`. (In this compose file the folder is also bind-mounted read-only from the checkout, so it exists even if the image copy failed: also prove the image copy with `sudo docker run --rm --entrypoint ls leapswitch-backend:latest -l /app/data`; TO CONFIRM that the entrypoint override works with this image's `docker-entrypoint.sh`, otherwise read `sudo docker history leapswitch-backend:latest | grep -i data`.) **STOP** if any file is missing: migration 0090 would fail half-way.
`app/data/rbi_gold_annual.csv` (used by the metals backfill) is inside `app/`, so it is in the image already.

## Step 7a (V): rehearse on a copy of the database. GATE
Two throw-away databases; **never point any test at the staging database** (`DB_NAME` in `.env`). Check disk first (`df -h /`) and the database size; STOP if the copy leaves under 5 GB free.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" gre_rehearsal && pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" gre_rehearsal' </dev/null; echo copy_exit=$?
sudo docker compose run --rm -T -e DB_NAME=gre_rehearsal backend alembic upgrade head </dev/null; echo up_exit=$?
sudo docker compose run --rm -T -e DB_NAME=gre_rehearsal backend alembic downgrade <BASE_REV> </dev/null; echo down_exit=$?
sudo docker compose run --rm -T -e DB_NAME=gre_rehearsal backend alembic upgrade head </dev/null; echo up2_exit=$?
```
Expected: all four exits `0`. **STOP** on any other result. `<BASE_REV>` is `0084` in the normal case. The downgrade drops every asset and reference table the program added (rehearsal copy only, no loss that matters): it proves 0085 to 0096 reverse in order. The two `ALTER TYPE` migrations have a no-op downgrade (a Postgres enum value cannot be dropped), so after the downgrade the enum keeps `asset_tracking`: that is expected.

### Postgres-only checks on the rehearsal copy (migration rules that SQLite cannot prove)
Run on `gre_rehearsal` after the second upgrade:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d gre_rehearsal -c "SELECT enumlabel FROM pg_enum e JOIN pg_type t ON t.oid=e.enumtypid WHERE t.typname IN (\$\$consentpurpose\$\$,\$\$consentdocumenttype\$\$) AND enumlabel=\$\$asset_tracking\$\$"' </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d gre_rehearsal -c "SELECT conname, confdeltype FROM pg_constraint WHERE conname IN (\$\$fk_property_rr_zone_ref\$\$,\$\$fk_gold_details_sgb_series\$\$)"' </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d gre_rehearsal -c "SELECT count(*) FROM stamp_duty_rules"' </dev/null
```
Expected: two enum rows (0088 for `consentpurpose`, 0091 for `consentdocumenttype`; both written with `ADD VALUE IF NOT EXISTS`, so a rerun is harmless); `fk_property_rr_zone_ref` with `confdeltype = n` (SET NULL, 0092) and `fk_gold_details_sgb_series` with `confdeltype = r` (RESTRICT, 0093); `stamp_duty_rules` has rows (the provisional Maharashtra seed from 0090). The SQL uses `$$` quoting so it survives the shell; if the shell eats it, paste the query into an interactive `psql`. Report the outputs.

## Step 7b (A): the Postgres-only tests, on the manager's laptop. GATE
(Convention of the Scorer V2 guide, 9 Dec: these run on the laptop against a throw-away Postgres.) **Never point a test at the staging database.** In the repo at `gre-rc`:
```bash
docker run --rm -d --name gre-pg -p 55433:5432 -e POSTGRES_PASSWORD=test -e POSTGRES_DB=gre_test postgres:16
export TEST_DATABASE_URL='postgresql+psycopg2://postgres:test@localhost:55433/gre_test'   # TO CONFIRM driver prefix against backend/requirements.txt and an existing functional_postgres file
cd backend
DATABASE_URL="$TEST_DATABASE_URL" alembic upgrade head      # TO CONFIRM the settings variable name (alembic/env.py reads settings.database_url from app config)
python -m pytest tests/services/metals/test_postgres.py tests/functional_postgres/test_assets_cascade.py tests/functional_postgres/test_explore_fit_consent.py -q -p no:cacheprovider
cd .. && sh deploy/leapswitch/tests/test-run-job.sh
docker stop gre-pg
```
What each proves: `tests/services/metals/test_postgres.py` is 0086 (JSONB columns, round trip, `disclosure_batch_id` set to NULL when a batch goes: `test_postgres_migration_round_trip`, `test_postgres_disclosure_batch_fk_set_null`); `tests/functional_postgres/test_assets_cascade.py` is account deletion removing every new asset table in order (the spine has no cascading foreign keys by design) and the share-sum rules (`test_postgres_account_deletion_removes_every_new_table`, `test_postgres_share_sum_rules_and_null_external_owners`); `test_explore_fit_consent.py` is the older `ALTER TYPE` (0077). Expected: all pass, none skipped for "TEST_DATABASE_URL required". **STOP** on a failure or a skip; report the first failing line. Known, not new (lesson 11): the `security_account` seed failures and the swap-lock test in `functional_postgres` if the whole folder is run; run only the files above. No test file exists for the 0088 / 0091 enum values or the 0092 / 0093 delete rules themselves; the catalog queries in step 7a are their check. Drop the rehearsal database when done (below).

Drop the throw-away database (by this exact name only):
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'dropdb -U "$POSTGRES_USER" gre_rehearsal' </dev/null
```

## Step 7c (V): migrate staging. GATE
Outside 02:00 to 03:30 and 05:40 to 07:00 IST (daily jobs hold locks).
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend alembic upgrade head </dev/null; echo migrate_exit=$?
sudo docker compose run --rm -T backend alembic current </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\dt asset*"' </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT key, environment, \"on\" FROM feature_flags WHERE key IN ($$gold$$,$$real_estate$$) ORDER BY 1,2"' </dev/null
```
Expected: `migrate_exit=0`; current `0096 (head)`; the asset tables exist; six flag rows (`gold` and `real_estate` for local, staging and production), all `on = f` (migration 0087 seeds them off). A failed migration: report, do not retry; a half-applied migration is the owner's decision (rollback below).

## Step 8 (V): deploy. GATE
Detached so a dropped connection cannot stop it (lesson 1):
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/gre-deploy.log 2>&1; echo $? > /tmp/gre-deploy.exit' &
```
When `/tmp/gre-deploy.exit` exists it must contain `0`. Then the admin site and the proxy:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
ls -l ../../frontend/dist-admin/admin.html
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null
```
Report any "Refusing to start" line. After the deploy re-check `/app/data` in the running container: `sudo docker compose exec -T backend ls /app/data </dev/null` (no `DATABASE_URL` needed, so `exec` is fine here).

## Step 9 (V): front-end text proof
Search every built file, not only the index's list (lesson 2). Each count must be at least 1:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
for p in 'Ready Reckoner reference' 'already in your mutual fund holdings' 'Ready Reckoner'; do printf '%s: ' "$p"; sudo docker compose exec -T caddy sh -c "grep -rlF '$p' /srv/frontend-redesign/assets | wc -l" </dev/null; done
```
TO CONFIRM: the exact visible strings (the back-end sentence 'This fund is already in your mutual fund holdings.' is in `backend/app/api/gold.py`; the front-end labels come from the front-end packets). If a phrase is not found, report it; the owner judges.

## Step 10 (V): one-off loaders and the first gold rates. GATE each
Run every command as `sudo docker compose run --rm -T backend python <script> </dev/null` from `/opt/unifolio-redesign/deploy/leapswitch`. The scripts live in `backend/scripts/jobs/`.

**10a. Delhi Ready Reckoner (real table, owner-signed-off 11 Dec).** Loads the 16-row owner-checked circle-rate CSV; with no argument it reads `data/delhi_circle_rates.csv` (in the image since the image fix).
```bash
sudo docker compose run --rm -T backend python scripts/jobs/load_rr_delhi.py </dev/null; echo rr_exit=$?
```
Options (read from the script): `--csv /path/to/file.csv` (or the CSV as a positional argument), `--fy 2026-27` (default). Re-running is safe; it replaces by the same keys (TO CONFIRM by running twice on the rehearsal copy, or read `load()` in the script). Check afterwards: `SELECT count(*) FROM rr_rates` and report it (TO CONFIRM the expected number against the CSV: the loader's own return value is a fixed 16, which is not proof). A Delhi property must show the real table and **no "illustrative" hint**; the front end shows that hint only when `rr_source` is `placeholder`.

**10b. SGB series (the reviewed tranches).** No network. Reads `data/sgb_series.csv`:
```bash
sudo docker compose run --rm -T backend python scripts/jobs/load_sgb_series.py </dev/null; echo sgb_exit=$?
```
Prints `SGB series: <n> changed`. Option `--csv`. Owner rule: only tranches with a confirmed price and subscription window load; issue dates not confirmed are derived and flagged. Report the count; a second run must print `0 changed`.

**10c. RBI gold anchors (SGB notices).** The metals engine calibrates against RBI SGB redemption notices. The crontab line `sgb-notices-weekly` does this weekly, but the first run on a fresh database should be by hand: `load_sgb_notices.py [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--file notice.html --source-url URL]`. With no `--from` it starts at the month of the latest stored anchor, or **1 Jan 2015 when none exists** (a long crawl of the RBI site, one request per month). It needs outbound access to the RBI site from the VM. TO CONFIRM with the owner: the full crawl, or `--from` a date a few months before the backfill window start in 10d (for example `--from 2025-06-01`). Run:
```bash
sudo docker compose run --rm -T backend python scripts/jobs/load_sgb_notices.py --from 2025-06-01 </dev/null; echo notices_exit=$?
```
Exit 0 prints `METAL_ANCHOR_COUNTS {year: n}` in the log. Exit 1 means a fetch or parse failure: report the log, do not retry blindly (the parser was written against real notices only in part; see the orchestrator handoff, section 5, "Real RBI notice check").

**10d. First gold rates, with a backfill.** **Gold shows NO valuation until this job has run once.** `refresh_metal_rates_daily.py` reads the AMFI NAVAll file, writes the verified gold ETF NAVs into the **mutual fund NAV table** (`nav_history`), copies disclosure backing, calibrates against the anchors, re-fits the drift once a quarter and stores the four purities (24k, 22k, 18k, 14k). Arguments: `--on YYYY-MM-DD` (the date to compute; default yesterday IST), `--backfill-from YYYY-MM-DD` (also builds history from this date up to `--on`, using the RBI annual statistics CSV in the image; earliest allowed 2007-01-01), `--file` (a local NAVAll text instead of downloading), `--annual-file`.
- **The target date must be a weekday on which AMFI's current NAVAll file has a row dated exactly that day.** The default (yesterday) works on a Tuesday to Saturday morning. If yesterday is a weekend the job exits 0 silently and does **nothing, not even the backfill**; then pass `--on <the last weekday>`. A weekday market holiday finds no NAV for that date and exits 1 ("No gold ETF NAV dated the requested date"): this is the one that emails once; choose another `--on`.
- **Window:** at least back to the earliest SGB or ETF purchase date a tester will use; default one year. TO CONFIRM with the owner (it also decides the earliest valuation a tester can see). Example for a run on 11 Dec 2026 with the NAVAll file of 10 Dec:
```bash
sudo docker compose run --rm -T backend python scripts/jobs/refresh_metal_rates_daily.py --on 2026-12-10 --backfill-from 2025-12-01 </dev/null; echo gold_exit=$?
```
Expected: exit 0 (exit 1 with `METAL_RATE_LOW_CONFIDENCE` means the rates were stored but flagged; report it, the owner judges). Then confirm the rates: 
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT purity_code, max(rate_date), count(*) FROM metal_rates WHERE metal=$$gold$$ GROUP BY 1 ORDER BY 1"' </dev/null
```
The query must show four purities with the latest date equal to `--on` and a count that grows with the backfill window. Show it in Admin Jobs too (`gold-rate-daily` appears after the crontab step).

**10e. Property price-index (NHB RESIDEX) loader: do not run in this deploy unless the owner asks.** `load_price_index.py --city CODE NAME [--city ...] [--expected-quarter YYYY-MM-DD]` needs the city ids from the NHB portal and outbound access; it prints `price-index-quarterly inserted=<n>` or `PRICE_INDEX_ALERT price_index_quarterly_failed` (exit 1). Without it the property **index estimate stays empty** (the "estimated value" falls back to what the user typed). TO CONFIRM with the owner whether any city is wanted for the QA (and which ids). The setting `re.nhb_link_ratio_by2018_to_by2024` needs no value: the code derives it from the stored quarters when it is unset.

**10f. Other jobs you may be asked about:** `refresh_pin_directory_monthly.py [--csv path]` (PIN directory; see step 11); `send_monthly_reminders.py` is an older MF job, untouched.

## Step 11 (V): scheduled jobs. GATE
The file's paths begin `/opt/unifolio/`; the checkout on this VM is `/opt/unifolio-redesign/`:
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.gre
diff ~/crontab.before-gre.* ~/crontab.gre
```
Show the diff. **Expected additions (and nothing else except path or wording moves):**
```
0 7 * * * $RUN gold-rate-daily scripts/jobs/refresh_metal_rates_daily.py
0 8 * * * $RUN asset-reminders-daily scripts/jobs/asset_reminders_daily.py
0 7 * * 1 $RUN sgb-notices-weekly scripts/jobs/load_sgb_notices.py
0 7 1 * * $RUN pin-directory-monthly scripts/jobs/refresh_pin_directory_monthly.py
```
STOP if a line present before is gone. Also check that the crontab on the VM does not still carry hand edits from 4 Dec (`RECORD_WRAP` with `sh`, the commented `vault-inbox-worker` line): the repo's file already has those fixed (mf-rc2); a hand edit that the repo does not have will show in the diff, show it to the owner. After the yes: `sudo crontab ~/crontab.gre && sudo crontab -l | grep -c '\$RUN'`.

What each job does and how it exits (read from the scripts):
- **`gold-rate-daily` (07:00).** Computes yesterday. Weekend target: exit 0 silently (so Sunday and Monday morning runs do nothing and Friday's rate comes on Saturday morning). Weekday market holiday: no AMFI NAV for that date, exit 1, one failure email (expected, once). Low-confidence rates: stored, exit 1, email. It writes gold ETF NAVs into the MF NAV table.
- **`asset-reminders-daily` (08:00).** No weekend skip. Prints `ASSET_REMINDER_ALERT failed=<n>` and **exits 1 if any account failed**, so the cron wrapper emails. Prints a `JOB_SUMMARY`.
- **`sgb-notices-weekly` (Mondays 07:00).** Stores new RBI anchors only (never closes a holding). Exit 1 on any fetch or parse failure.
- **`pin-directory-monthly` (1st, 07:00).** **Exits 0 with an INFO line when there is no CSV**, by design, so the cron stays quiet. **The PIN lookup and the property price estimate stay EMPTY until an operator seeds `backend/data/pin_directory.csv` (India Post data) or passes `--csv`.** Say so to the owner and the testers: the add-property PIN auto-fill and the index estimate will show nothing until then. TO CONFIRM: whether the owner has the CSV; nothing in this release ships it.

**Lesson 15: run each new wrapped job once by hand the way cron runs it, and show its Admin Jobs record.** Use the crontab's own line (the `$RUN` is `run-job.sh`):
```bash
sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/run-job.sh asset-reminders-daily scripts/jobs/asset_reminders_daily.py </dev/null; echo exit=$?
sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/run-job.sh pin-directory-monthly scripts/jobs/refresh_pin_directory_monthly.py </dev/null; echo exit=$?
```
Note: `ASSET_REMINDER_ALERT`, `PRICE_INDEX_ALERT` and `METAL_RATE_LOW_CONFIDENCE` are not in `run-job.sh`'s ATTENTION_PATTERN (lesson 17); these jobs email only through their non-zero exit, which they all use. TO CONFIRM with the orchestrator whether they should be added before the freeze. (`gold-rate-daily` was run in step 10d with the same code; run it through the wrapper only on a weekday morning, or skip.) Expected: both exit 0 and show a row in Admin, Jobs.

## Step 12: flags, consent and the owner's test account
**12a (A or V): find the owner's test account id.** On the VM: `sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT id, email FROM users ORDER BY created_at DESC LIMIT 10"' </dev/null` (TO CONFIRM the column names). Never print other users' emails to the report.

**12b (owner, Admin site): the flags.** Keys, scope: `gold` and `real_estate` are **feature flags**, per environment (this VM is `ENVIRONMENT=staging`, so edit the **staging** column; production is a different row and needs a second Owner to approve), with an optional allow-list of **account ids**. `assets.minors_enabled` is also registered as a flag (off; **minors' gold is out of the first release**: leave it off). Staging flag changes are approved by the person who sets them. Recommended: **allow-list the owner's test account only**, leave the global switch off, so every other account stays MF-only. In the Admin site: Settings and flags, Flags, `gold` and `real_estate` rows (labelled "Gold" and "Real estate"). TO CONFIRM: that the Flags page lets the owner enter an account id (the page's code creates flags with an empty allow-list in the shown form: `frontend/src/admin/features/flags/FlagsPage.tsx`); if it cannot, the API accepts it: `POST /admin/api/flags` with `{"key":"gold","environment":"staging","on":false,"allow_list":["<account uuid>"],"reason":"..."}` (needs an admin session; the owner or the orchestrator does this in the browser, never with a pasted cookie). A flag change takes up to 60 seconds (cache). **Global on** (everyone) is the owner's decision; if given, set `on: true`.
Effect when a flag is off: the asset API answers **404** (enforced server side) and `/me` tells the browser not to show the screens.

**12c (owner, Admin site): publish the consent text.** Admin, Content, Consent texts: publish the `asset_tracking` document (first line is the title, the rest is the text). Until one is published every asset route answers 403 `asset_consent_required`. Each user then accepts it once in the app (the Gold or Real estate entry shows the consent screen first).

**12d: warn testers** (spec 12.E.1): **withdrawing the asset consent deletes that account's gold and real estate data immediately and for good**; the account, other consents and mutual fund data stay.

## Step 13: the owner, in the browser (Terminal B)
Use the owner's test account (flags on, consent accepted) and a second plain MF-only account (flags off). Chrome, light and dark, synthetic data only.

| ID | Where | What you should see | Result |
|---|---|---|---|
| GRE-01 | Sign in as the test account | Consent screen first; after accepting, Gold and Real estate appear (Investments, "+ Add data" menu) | |
| GRE-02 | Gold: add an ETF | Added once; value follows the stored rate | |
| GRE-03 | Gold: add an SGB | Series picked from the list; maturity and interest dates shown; a date outside the subscription window is refused | |
| GRE-04 | Gold: add physical gold, rough entry | The line reads "about N g left" with N the correct remainder after the entered sales; value uses the daily rate and purity | |
| GRE-05 | Gold: physical gold "Estimated cost" | Falls back to the invested amount (the estimate fields do not exist yet; see known gaps) | |
| GRE-06 | Gold dashboard, stale price | After 3 business days without a rate the stale-price state shows (setting `gold.stale_business_days`); no crash | |
| GRE-07 | Add a gold fund that is already held as an MF folio | The message "This fund is already in your mutual fund holdings." (HTTP 409) | |
| GRE-08 | Real estate: add a property with a loan and rent | Saved; net value, yield and loan outstanding shown; "Under construction" badge in indigo | |
| GRE-09 | Property in Delhi: Ready Reckoner | The real table value shows; **no "illustrative" hint** | |
| GRE-10 | Property in Maharashtra: stamp duty | A figure from the provisional rule set (no source URL; the owner knows) | |
| GRE-11 | Property with no PIN directory | PIN lookup and the index estimate are empty (expected until a `pin_directory` CSV is seeded) | |
| GRE-12 | Home | Allocation and net worth include the assets; without assets the Home looks as before; rounding to paise | |
| GRE-13 | Investments rows | Gold and property rows with the right class labels | |
| GRE-14 | "+ Add data" menu | Lists the asset entries only for accounts with the flags | |
| GRE-15 | `/profile/data-sources` | The page opens and lists the sources | |
| GRE-16 | Reminders settings | The new kinds appear with the approved wording ("In-app", "Email"); changes save | |
| GRE-17 | Withdraw the asset consent (test account) | Asset data is deleted at once; Home returns to MF-only; MF data untouched | |
| GRE-18 | Delete a test account that has assets | Account and asset rows go (the Postgres test covers the order); no error | |
| GRE-19 | The MF-only account (flags off) | `/me` shows no asset flags; the Gold and Real estate routes answer 404 (check in the network tab); screens and menus unchanged | |
| GRE-20 | MF-only account holding a gold fund | The accepted changes only: family total moves as the summary lists, "Real Estate (property and REITs)" label, no Mutual Funds XIRR value | |
| GRE-21 | Admin | Job rows for the four new jobs; the flags rows show the change in the journal of actions | |

Report the browser console errors (none expected) and every row's result to the owner.

## Step 14 (V): the Scorer V2 retirement migration, AFTER GRE. GATE, only on the owner's word
`sv2-retire-rc` (`76a0db91fce96f798928dbb3f6e9ec73e97ca38d`, migration `0085_sv2_retire_v1_drop_fund_scores`, drops `fund_scores`) was deliberately left out of `gre-rc`. **Its number 0085 collides with `0085_gre_spine`.** It must be **renumbered after 0096 BEFORE it is deployed**: the orchestrator rebuilds it as `0097` with `revision = "0097"` and `down_revision = "0096"`, bumps `HEAD_REVISION` in `tests/test_migrations.py`, runs the migration tests, cuts a new tag (name TO CONFIRM, for example `sv2-retire-rc2`) and gives the manager the commit. Rules for the manager: never deploy the old `sv2-retire-rc` tag on top of GRE (two heads, the migration fails); `alembic heads` must show exactly one head, `0097`, before the build is used; then repeat the Scorer V2 guide's step 14 (fresh backup, rebuild, rehearsal copy, migrate, deploy, checks) with the new tag. TO CONFIRM: whether the owner wants this in the same sitting.

## Rollback (only on the owner's yes)
**Code:** `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign <baseline>`; restore `.env` from step 6's copy; `sudo docker tag leapswitch-backend:before-gre leapswitch-backend:latest`; `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy </dev/null`; reinstall `~/crontab.before-gre.*` (`sudo crontab <file>`). **First switch the features off**: flags `gold` and `real_estate` off in Admin (kill switch) hides every asset screen at once without touching data.
**Database.** The older code is not proven to run on the new schema; the new tables are additive, so the older code normally ignores them, but test it. Not safely reversible:
- **0085 to 0087, 0089 to 0096 downgrades drop whole tables** (all assets, rates, reference data, reminders). Never downgrade after testers entered data unless the owner accepts the loss.
- **0087's downgrade also deletes** the deliveries, notifications and preferences of the four new reminder kinds.
- **0088 and 0091 (`ALTER TYPE ... ADD VALUE`) cannot be reversed** (their downgrades are no-ops); the enum values stay. Harmless to older code.
- **0090 downgrade drops `pin_directory` and `stamp_duty_rules`.**
- **0092 and 0093** drop their foreign keys first (batch alter), then the tables. A rollback below 0093 while gold holdings point at SGB series loses those links.
- The restore of step 4's dump is the owner's decision and loses everything entered since.
**Loaders:** a failed `load_rr_delhi.py`, `load_sgb_series.py` or `load_sgb_notices.py` leaves its reference table partly filled at worst; fix the cause and run it again (they replace by key); a failed `refresh_metal_rates_daily.py` leaves the previous rate as the last good one (the engine shows it as stale); none of them touches user data. Correcting loaded rows by hand is the owner's decision.

## Deploy record to create (filled by the executing Claude)
Create `Docs/orchestration/2026-12-11-staging-deploy-record-gre.md` the way `2026-12-04-staging-deploy-record-mf-release.md` is written: a table of steps with exit codes and counts, then "What differed from the guide", "Where everything is", "Not done / not checked". Include: date and time, baseline and new HEAD, Alembic before and after, backup file name and size, the `/app/data` listing, the rehearsal exits, the catalog query outputs, Postgres test counts and every failing name, each loader's output, the first gold rate result and the rate query, the crontab diff and the first by-hand runs, the flag and consent steps, every GRE-01 to GRE-21 result, anything not checked, and exactly what (if anything) was done on AWS.

### Stop-and-ask rules (from the previous guides, unchanged)
Stop and ask at every STOP, every GATE and every difference from this guide. Never `--force` a deploy that refuses on disk. Never retry a failed migration. Never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked. Never print `.env` values, `DATABASE_URL` or other users' emails. Disk removals only with the owner's yes (build cache first). A Postgres-only test failure: report, do not continue as 4 Dec did unless the owner says so. Where the guide says TO CONFIRM, read the code or the VM, say what you found, and wait if it changes the plan; do not invent.

## Known gaps and owner items (not bugs; tell testers)
- **Primary button colour:** stays `#22C55E` (white text on it measures 2.28:1). Owner decision, 11 Dec; do not flag it again.
- **Property reminder Keep and Snooze are no-ops** (no endpoint yet).
- **Gold redemption question** and the **unit-split "report" control** have no endpoint.
- **Unit-split confirmation has no data source:** nothing creates corporate-action rows (`scheme_corporate_actions`), so the feature is inert; confirmation stays admin-only (spec 12.B.1).
- **No rent-renewal reminder label** in the UI.
- **Loan lender and "I know the balance"** are not available.
- **Ready Reckoner "Difference" amount** and **per-owner value shares** need new back-end fields.
- **Physical gold "Estimated cost"** needs the preview fields `estimated_cost` and `formula`; until then the screen falls back to the invested amount.
- **SGB payment correction raises only** (a lower amount returns 422; to revisit). **Per-family reminder cap is not built** (platform-wide, shown read-only).
- **Maharashtra stamp-duty rows are provisional** (third-party guide, no source URL). **Delhi Ready Reckoner** is real and owner-signed-off; the test fixtures keep their hand-made 140000 rate.
- **PIN directory and index estimate are empty** until an operator supplies the India Post CSV (step 11).
- **Approved wording:** reminders "In-app" and "Email"; the indigo info colour on the "Under construction" badge; the C-R labels (Buyer kind, Area kind, Male, Female, Joint, Urban, Rural, Metro cess); all new back-end error messages.
- **Minors' gold is out of the first release** (`assets.minors_enabled` stays off).
- **Open from earlier releases that still apply:** the `test_admin_modules_wiring` failure and the Windows-only `test_watch_missed_runs` failure (see the top); the 4 Dec Postgres-test failures (lesson 11) if the whole `functional_postgres` folder is run.

## Prompt for the manager's Claude
Copy this block whole.

```text
You are the manager's Claude. Deploy the Unifolio Gold and Real Estate (GRE) release to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), branch leapswitch-redesign, then fetch tags.
Tag: gre-rc. Confirm it with `git fetch origin --tags --force && git rev-parse 'gre-rc^{commit}'`. The commit must equal 30f00c1e5796e55e17803d5d2168981007fb1c30. If the tag is missing or differs, STOP and tell me.
Guide: Docs/orchestration/2026-12-11-staging-deploy-guide-gre.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Step 3 shows the VM's Alembic revision: if it is not 0084, follow the table or STOP and ask me. If it is 0085, STOP.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every GATE ask me and wait for my clear yes. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Put </dev/null on every docker compose run or exec; use `docker compose run --rm -T`, never `exec`, for app code that needs the database.
THE IMAGE MUST BE REBUILT (step 7) and /app/data must hold four files before any alembic upgrade (migration 0090 reads data/stamp_duty_rules.json).
Run the Postgres-only tests yourself on this laptop against a throw-away Postgres (step 7b). Run the one-off loaders in step 10 only after my yes for each. Do not run the sv2-retire migration (step 14) unless I say so, and never the old sv2-retire-rc tag.
The features stay OFF for everyone except the account I name in step 12; I publish the consent text myself. Where the guide says TO CONFIRM, read the code or the VM, tell me, and wait if it changes the plan. In steps 12 and 13 I am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each row before moving on.
When finished, write Docs/orchestration/2026-12-11-staging-deploy-record-gre.md as the guide says and report what differed.
```

## Notes added after the last Opus review (11 Dec)
- `/profile/data-sources` has no link anywhere in the app: testers open it by typing the address (row GRE-15). It redirects to `/profile` when both flags are off.
- Known gap: a manual gold fund entry is hidden whenever any folio of the same fund exists, even a fully redeemed one (the folio table has no units column). Re-adding the same fund by hand then returns 409. There is no gold delete route yet.
