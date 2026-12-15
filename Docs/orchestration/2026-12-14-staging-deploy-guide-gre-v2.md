# Staging deploy guide: Gold and Real Estate (GRE), v2, 14 Dec 2026

**Replaces `2026-12-11-staging-deploy-guide-gre.md` and its tags `gre-rc` (`30f00c1e`) and `gre-rc2` (`c1ccd87d`). Deploy neither: both lack `mf-rc5`/`mf-rc6`, the Explore fixes and the Scorer V2 merge on the new base, so checking either out on the VM would roll back live code.**

**FROZEN (15 Dec 2026): tag `gre-rc4` (branch `integration/gre-rc4`), commit `9a80f9b4ad3961c649ca22f02ead585e400be31b`, Alembic head `0096`.** It is `gre-rc3` (below) with `sv2-rc4` (`c39e440d5a35bfb11d09d06d3b18ffae946840b3`, which contains `explore-rc4` = `2d8fcb6c…`: the admin ad-blocker class rename `ad-` to `ufa-`, the admin search/settings/users/content fixes, the NSE index P/E names, the holdings-history backfill reader and the short-history notice; and `sv2-rc3`) merged on top, **no text conflict**, plus one commit that regenerates the admin wire sample `admin_flags.json` (`admin-rc7` dumped it before GRE's `gold` and `real_estate` flags existed), and the merged branch `fix/rc4-source-watch-archive-host` (`70675a2e`: the source-watch registry's ignore list gains the backfill's synthetic `archive.invalid` host; without it `test_every_outside_address_in_app_is_in_the_registry` fails on `explore-rc4` and `sv2-rc4`; test-registry only, no runtime change). No GRE admin page used `ad-` classes, so nothing else needed renaming. Use `gre-rc4`, not `gre-rc3`: `gre-rc3` lacks the `explore-rc4` fixes, so deploying it after `sv2-rc4` would roll them back (`NOT contained` at step 3). Every `gre-rc3`/`sv2-rc3` mention below is history unless the line says rc4.

**Evidence on `gre-rc4` (15 Dec 2026, developer machine, WSL, Python 3.14, Node 20):** one head `0096`; `HEAD_REVISION` `0096`. **Migrations** on a fresh throw-away `postgres:16`: `0071` up to `0096`, down to `0071`, up to `0096` again, all exit 0. **Full back end** (702 files, chunks of 20, run on `b21154a4`, the merge before the registry fix): **12,196 passed, 9 failed, 36 skipped, 4 xfailed.** The 9: the 3 known `test_admin_privacy` failures; the 3 `test_factsheet_retention.py::test_save_failure_does_not_change_parse_result` cases (test-order leak, pass alone); `test_portfolio_disclosure_client.py::test_run4c_fixture_wide_golden_map` (environment); `test_export_ca_fund_metrics.py::test_a_fresh_factsheet_figure_is_shown_as_the_screen_does` (fails on `explore-rc3` alone: date-dependent); and `test_source_watch_registry.py::test_every_outside_address_in_app_is_in_the_registry`, the one new failure (from `explore-data-rc4`), fixed by `70675a2e`; on the tagged commit `tests/services/source_watch` passes in full and `test_wire_samples_are_current` passes alone (it fails only when run after other tests in one process: the known settings-registration order leak). **Postgres-only** (every file that reads `TEST_DATABASE_URL`, 43 files, database migrated to head first): **370 passed, 0 failed.** **Front end** (`src/admin`, `src/features/explore`, `gold`, `real-estate`, `home`; 281 files): 2,699 passed, 4 failed, all inherited (fail the same way on `gre-rc3`): the `watchlist`/`watchlist_held` golden byte checks and the Home and News golden-fixture checks; type check clean; oxlint 0 errors (94 warnings); `build:admin` exit 0. **Admin smoke** (headless Chromium, every Owner page incl. Scorer review, three widths, search, setting change, Vault consent): **563 ok, 0 FAIL**, and the same with `--blocklist` (EasyList). Not re-run on this tag: the shell tests (`test-run-job.sh`, `test-deploy.sh`; no deploy script changed since `gre-rc3`).

**Superseded (14 Dec): tag `gre-rc3` (branch `integration/gre-rc3`), commit `68530f846c8307db5a6954e925f68ec73651650a`.** It is `gre-rc2` (`c1ccd87d6167cb8c6d2426b36b179112c075fab7`, branch `batch/gre`, unchanged) with `sv2-rc3` (`db8bc1ac0613f7fa9624adc17a0f3962b09c26d3`, which contains `explore-rc3` and `mf-rc6`) merged on top (no text conflict), plus the `run-job.sh` GRE alert-pattern fix, the regenerated admin wire samples `admin_jobs.json` and `admin_sources_all.json`, and a one-line test fix (the Today provider order now lists `scorer_v2`, registered since SB-9; the `mf-rc6` wiring test predated it). Pushed (branch and tag). The tag name is a variable: the manager confirms it with `git rev-parse gre-rc3` (step 2); every later step uses `$TAG`. Run by the manager's Claude at the owner's go; the owner's QA follows. Read `deploy-guide-standing-lessons.md` first (all 19 lessons; this guide applies 1, 4, 7, 10 to 12, 15, 16, 17, 19).

**Deploy order (each tag contains the one before):** `explore-rc4` (Explore re-deploy, Alembic stays 0083), `sv2-rc4` (0084), **`gre-rc4` (this guide, 0085 to 0096)**, then `sv2-retire-rc3` (0097, V1 retirement, last; `2026-12-14-staging-deploy-guide-retire-v1.md`).

**System:** the LeapSwitch VM behind `ls-redesign.unifolio.in`; admin site `admin.unifolio.in`. Nothing is done on AWS.

**Evidence on `gre-rc3` (14 Dec 2026, evening, developer machine, WSL, Python 3.14, Node 20):** **Migrations** on a fresh throw-away `postgres:16`: `0071` up to `0096`, down to `0071`, up to `0096` again, all exit 0. **Full back end** (699 files, run in chunks of 20): **12,143 passed, 8 failed, 36 skipped, 4 xfailed.** The 8: the 3 known `test_admin_privacy` failures (as on `mf-rc4`, `explore-rc3`, `sv2-rc3`); `test_portfolio_disclosure_client.py::test_run4c_fixture_wide_golden_map` (environment, a cached AMFI file); the 3 cases of `test_factsheet_retention.py::test_save_failure_does_not_change_parse_result`, which pass alone (test-order leak in the chunk); and `test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent`, a stale expectation inherited from `sv2-rc2`/`sv2-rc3` (the Scorer V2 Today provider exists, the test's list lacked it), fixed by the last commit of this tag and passing after it. **Postgres-only** (every file that reads `TEST_DATABASE_URL`, 42 files, database migrated to head first): **368 passed, 0 failed.** **Full front end** (1,085 files): **10,264 passed, 2 failed**, both known: the `VaultPage.tsx` date-wording scan, and the `StatBand` loading test, which is timing-flaky (passed 1 of 2 runs alone). Type check clean; oxlint 0 errors (90 warnings). **Shell tests:** `test-run-job.sh` 39 ok, 0 not ok (3 new GRE alert cases); `test-deploy.sh` 85 passed, 1 failed (the known `STOCK_FUNDAMENTALS_ALERT bse_file_unusable` case, as on `explore-rc3`). Ancestors checked: `mf-rc6`, `explore-rc3`, `sv2-rc3`, `gre-rc2`.

**Earlier evidence on the GRE code (`gre-rc`, 11 Dec; superseded):** full back-end run (before the review-round fixes) 13,154 passed, 19 failed: 13 GRE-caused (fixed, rerun 569 passed on those files), 2 pre-existing (`test_admin_modules_wiring`, `test_run4c_fixture_wide_golden_map`), 3 flaky (passed on rerun), 1 Windows-only (`test_watch_missed_runs`); after the fixes the touched suites pass (gold 111, networth/home/flags 599). Full front-end run 10,223 passed, 0 failed, then the round-2 and round-3 fixes were re-tested on the gold, real-estate, home, shell, profile and portfolio areas (2,833 passed) and the gold area again after the last change (113 passed); types 0 errors, lint 0 errors. Three Opus reviews: round 1 (back end, FIX BEFORE STAGING, fixed), round 2 (whole branch, FIX BEFORE STAGING, fixed), round 3 (whole build, PASS, five Low items, four fixed and one documented). Postgres-only tests were NOT run by the orchestrator: they are the manager's job (Step 10 and the tests section).

## UPDATE TO rc5 (code only, plus recreating postgres for `shm_size`), 15 Dec 2026

**Use this after the `gre-rc4` deploy has finished and its record exists.** `gre-rc5` = `gre-rc4` + `sv2-rc5` (= `sv2-rc4` + `explore-rc5`; `explore-rc5` = `explore-rc4` + `explore-perf-rc4` (`c05f6ff65b064c3109b9379af00b2cc61ef7c0cc`) + the source-watch registry fix `70675a2e`) + `gre-notices-rc4` (`2fea02ef25b0b31a78a872c920b3eb05a8a3ae4d`, branch `fix/gre-rbi-notices`, cut from `gre-rc4`). No text conflict at any step; no wire sample changed. **Tag `gre-rc5`, commit `3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9`, Alembic head `0096` (no migration).** The V1 retirement stays last, now as `sv2-retire-rc4` (retire guide).

**What changes:** back end only, plus both `docker-compose.yml` files. (1) The nightly `explore-metrics` job (J2, cron 06:45) reads each fund's 36-month price window as an index range scan, with no parallel workers; on staging one pool's statement took 6+ minutes, the night 79 minutes, and the legacy "Income (no plan)" pool failed with DiskFull (Docker's 64 MB `/dev/shm`). On synthetic staging-size data the job went from 43 minutes to 1 min 15 s, with byte-identical rows. (2) `explore_metrics.py --pool 'CATEGORY:PLAN'` (repeatable) re-runs only named pools (the failure log prints the argument). (3) The `postgres` service gets `shm_size: 1gb`, which only takes effect when the container is **recreated** (the data volume stays). (4) `backend/scripts/perf/seed_explore_synthetic.py`: a throw-away dataset generator for laptops. **Never run it against staging.** (5) Test-only: `test_explore_data_rc4_pg.py` migrates to head itself, and the source-watch registry ignores the backfill's synthetic `archive.invalid` host. (6) `gre-notices-rc4`: the RBI SGB notice parser reads the real notice wording ("closing gold price", holiday asides, two tranches in one sentence, final-redemption windows); `load_sgb_notices.py` skips an unreadable notice (`SGB_NOTICE_UNPARSED`, one `SGB_NOTICE_ALERT unparsed=N of M` summary) instead of stopping, and fails storing nothing when no notice parsed or more than 25% are unreadable; `deploy/leapswitch/scripts/run-job.sh` adds `SGB_NOTICE_ALERT` to its attention pattern (emails); 16 real notices as fixtures. `run-job.sh` is a host script read from the checkout, so step 5's checkout applies it. No front-end change, no `.env` change, no new cron line (`sgb-notices-weekly` stays Monday 07:00).

**Evidence on `gre-rc5` (15 Dec 2026, developer machine, WSL, Python 3.14, Node 20):** one head `0096`. Migrations on a fresh throw-away `postgres:16`: `upgrade 0071`, `0071 -> head`, `downgrade 0071`, `upgrade head`: all exit 0 (run before the `gre-notices-rc4` merge, which has no migration). **Full back end** (703 files, before the notices merge): **12,213 passed, 8 failed, 36 skipped, 4 xfailed**: only known failures (3 `test_admin_privacy`, the date-dependent `test_export_ca_fund_metrics` fresh-factsheet test, `test_run4c_fixture_wide_golden_map`, 3 order-dependent `test_factsheet_retention`). **After merging `gre-notices-rc4`:** `tests/services/metals`, `tests/scripts/test_load_sgb_notices.py`, `tests/services/source_watch`: 301 passed, 2 skipped; `deploy/leapswitch/tests/test-run-job.sh`: 39 ok, 0 not ok; wire samples current. **Postgres-only** (final tree): 44 files, 376 passed, 0 failed. **Front end** (`src/admin`, `explore`, `gold`, `real-estate`, `home`): 2,699 passed, 4 failed (known watchlist and Home/News goldens, which also fail on `gre-rc3`); type check clean; oxlint 0 errors; `build:admin` exit 0. **Admin smoke:** 563 ok, 0 FAIL, plain and `--blocklist`. The notices merge changes no front-end file.

**`sv2-rc5` evidence:** one head `0084`; migrations round trip all exit 0; targeted back end (412 files) 7,083 passed, 7 failed (known: 3 `test_admin_privacy`, fresh-factsheet, `run4c` golden, `test_admin_modules_wiring`, order-dependent wire samples; wire samples pass alone); Postgres-only 350 passed, 0 failed; front end 2,850 passed, 3 failed (known watchlist goldens and `FundScoreSection`); tsc, oxlint, `build:admin` clean; smoke 563 ok plain and `--blocklist`.

**Steps** (`TAG=gre-rc5`; the numbered main steps above, with these differences):
1. **Step 2:** the hash must equal `3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9`. Ancestor lines: `9a80f9b4ad3961c649ca22f02ead585e400be31b` (`gre-rc4`), `b4ce0be577b3b505a81fcfa9483d623385a3e714` (`sv2-rc5`), `e95a1dd6670d38cd0daa126263d93d1c61f0fb5e` (`explore-rc5`), `c05f6ff65b064c3109b9379af00b2cc61ef7c0cc` (`explore-perf-rc4`), `2fea02ef25b0b31a78a872c920b3eb05a8a3ae4d` (`gre-notices-rc4`); all print.
2. **Step 3:** expected HEAD `9a80f9b4…` (`gre-rc4`), `0096 (head)`, `contained`. Anything else: STOP. Also check `/dev/shm` before: `sudo docker compose exec -T postgres df -h /dev/shm </dev/null` (expect `64M` now).
3. **Step 4: backup.** GATE, as written.
4. **Step 5:** bookmark `before-gre-rc5`.
5. **Step 6:** no `.env` change; root copy `/root/env.before-gre-rc5.<date>` only.
6. **Step 7:** build. GATE. Tag the old image `before-gre-rc5`. One head, `0096`. Skip the `/app/data` check (unchanged).
7. **Steps 7a, 7c:** skip (no migration); confirm `alembic current` is `0096 (head)`. **Step 7b** (laptop, throw-away Postgres): run every Postgres-only file as written (new: `tests/functional_postgres/test_metrics_prices_pg.py`). All are expected to pass.
8. **Recreate postgres for `shm_size`.** GATE. Outside 02:00 to 03:30 IST and 05:40 to 07:00 IST, and with no job running (`ps aux | grep -c '[r]un-job'` is `0`, or wait).
   ```bash
   cd /opt/unifolio-redesign/deploy/leapswitch
   sudo docker compose up -d postgres </dev/null; echo pg_recreate_exit=$?
   sudo docker compose exec -T postgres df -h /dev/shm </dev/null
   sudo docker compose exec -T postgres pg_isready </dev/null
   ```
   Expected: compose reports postgres `Recreated`, `/dev/shm` shows `1.0G`, `pg_isready` accepting. The volume is reused; nothing is deleted. Never `docker compose down -v`. If `/dev/shm` still shows 64M: STOP (the compose file on the VM is not the tag's).
9. **Step 8:** deploy as written (`deploy-redesign.sh --full`, then `npm run build:admin`, then recreate caddy, backend, worker). Backend and worker reconnect after step 8 of this list; a few seconds of failed requests in the logs during the postgres recreate are expected.
10. **Step 9:** skip (no front-end change); only check the site and admin answer 200 (step 13's first curl lines).
11. **J2 once by hand, timed.** GATE. Only if `explore.gap_repair_done` is true (Admin, Settings; if false, J2 refuses by design: report it). `time sudo ./scripts/run-job.sh explore-metrics scripts/jobs/explore_metrics.py </dev/null`; report the duration, the Admin Jobs record, and any failed pool. A failed pool can be re-run alone with `--pool '<label as printed>'` on the owner's yes.
11a. **SGB notices once by hand.** GATE (owner's yes). The 15 Dec `sgb-notices-weekly` run stored no anchors. `time sudo ./scripts/run-job.sh sgb-notices-weekly scripts/jobs/load_sgb_notices.py --from 2025-06-01 </dev/null` (the arguments the 15 Dec run used); report the exit code, the number of anchors stored, and any `SGB_NOTICE_ALERT` / `SGB_NOTICE_UNPARSED` lines. An alert with exit 0 is allowed (at most 25% unreadable); a failed run stores nothing: report it, do not retry.
12. **Step 11:** no crontab change (show the `$RUN` count, change nothing). **Step 13:** the curl checks and `traceback` count as written.

**Rollback:** `git checkout -B "<VM_BRANCH>" before-gre-rc5` (= `gre-rc4`), the `.env` copy, `sudo docker tag leapswitch-backend:before-gre-rc5 leapswitch-backend:latest`, `deploy-redesign.sh`, recreate backend, worker, caddy. No database step. Rolling back the compose file brings `/dev/shm` back to 64 MB at the next postgres recreate (harmless apart from the J2 risk). **Record:** `Docs/orchestration/<deploy day>-staging-deploy-record-gre-rc5.md`.

## One-screen summary
- **What:** a new asset layer next to mutual funds: Gold (ETF, SGB, physical, rough entry) and Real Estate (properties, loans, rent, Ready Reckoner, index estimates), reminders, a data-sources page, the Home allocation and net worth with assets, the "Add data" menu. Both features are **OFF by default** (flags `gold` and `real_estate`); an MF-only account must see no change except the accepted items in "Intended changes for MF-only users" below.
- **Migrations (all additive):** 0085 to 0096 on top of Scorer V2's 0084 (twelve files; the ledger is `mf-migration-ledger.md`, section "Gold and Real Estate program"). Head: `0096` (`0096_gre_reminder_state`).
- **New cron jobs:** `gold-rate-daily` (07:00), `asset-reminders-daily` (08:00), `sgb-notices-weekly` (Mondays 07:00), `pin-directory-monthly` (1st, 07:00). All four are in `deploy/leapswitch/crontab.leapswitch`.
- **IMAGE FIX, the big one:** `backend/data/` is now COPYed into the image (`backend/Dockerfile`, `COPY data ./data`) and mounted in `deploy/leapswitch/docker-compose.yml` (`../../backend/data:/app/data:ro`). Migration 0090 reads `data/stamp_duty_rules.json`; without the folder it fails. **The image must be rebuilt** (step 7) and `/app/data` checked (step 7) before any `alembic upgrade`.
- **Order that cannot change:** backup, code, build and `/app/data` check, rehearsal on a copy of the database, migrate, deploy, one-off loaders (Delhi Ready Reckoner, SGB series, RBI notices), the metals job once with a backfill, crontab, then flags and consent, then the checks.
- **Owner words needed (GATE):** backup, build, rehearsal, migrate, deploy, each loader, the metals backfill, crontab, switching flags on, publishing the consent text, the retire-migration step (step 14).
- **Baseline:** the VM after the Scorer V2 deploy: code at `sv2-rc4` = `c39e440d5a35bfb11d09d06d3b18ffae946840b3`, Alembic `0084`.
- **Not in this release:** the V1 retirement is NOT part of `gre-rc4`; it follows as the last deploy (`sv2-retire-rc3`, step 14).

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
In each terminal start with `TAG=gre-rc4`.
```bash
git fetch origin --tags --force && git rev-parse "$TAG^{commit}" && git ls-remote origin "refs/tags/$TAG" "refs/tags/$TAG^{}"
```
The commit must equal `9a80f9b4ad3961c649ca22f02ead585e400be31b`. STOP if the tag is missing or differs. Then prove the tag holds everything live:
```bash
git merge-base --is-ancestor c39e440d5a35bfb11d09d06d3b18ffae946840b3 "$TAG^{commit}" && echo sv2-rc4-contained
git merge-base --is-ancestor 2d8fcb6c84dbff42b0156fae53368061c6b53c1d "$TAG^{commit}" && echo explore-rc4-contained
git merge-base --is-ancestor 68530f846c8307db5a6954e925f68ec73651650a "$TAG^{commit}" && echo gre-rc3-contained
git merge-base --is-ancestor db8bc1ac0613f7fa9624adc17a0f3962b09c26d3 "$TAG^{commit}" && echo sv2-rc3-contained
git merge-base --is-ancestor efe54cad9214d570137b3344749d1b5b036cf7c4 "$TAG^{commit}" && echo explore-rc3-contained
git merge-base --is-ancestor 5ccea0535e995bf231bbac4fc1cb855a91a676bc "$TAG^{commit}" && echo mf-rc6-contained
```
All six lines must print. STOP if any is missing.

## Step 3 (V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
df -h / | tail -1
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo crontab -l > ~/crontab.before-gre.$(date +%F); grep -nE '^(CRON_TZ|RUN|RECORD_WRAP)=' ~/crontab.before-gre.*
ls /opt/unifolio-redesign/backend/data 2>&1 | head
cd /opt/unifolio-redesign && git fetch origin --tags --force && git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
```
Expected: HEAD `c39e440d5a35bfb11d09d06d3b18ffae946840b3` (`sv2-rc4`); record the branch name printed first as `<VM_BRANCH>` (read it, do not assume; the earlier guides left the branch they found checked out); no status lines; the last line prints `contained` (**STOP on `NOT contained`**: this deploy would remove live code); at least 12 GB free (the deploy refuses under 10; propose removals, wait, never `--force`; lesson 12: `sudo docker builder prune -a -f` before the rehearsal, with the owner's yes). Record HEAD as `<baseline>` and Alembic as `<BASE_REV>`; both are the rollback point. Record the crontab path.

| `alembic current` | Meaning | What to do |
|---|---|---|
| `0084 (head)` and HEAD `c39e440d5a35bfb11d09d06d3b18ffae946840b3` | Scorer V2 deployed (`sv2-rc4`) | This guide as written: twelve migrations, 0085 to 0096. |
| `0084 (head)` and HEAD `db8bc1ac0613f7fa9624adc17a0f3962b09c26d3` | the older `sv2-rc3` deployed (without the `explore-rc4` fixes) | **STOP and ask the owner.** `gre-rc4` contains `sv2-rc3`, so the ancestor check passes and this guide works, but the Explore guide's "NEXT" section items 10, 11 and 13 (front-end proofs, index P/E re-run, holdings-history backfill, ad-blocker check) then also have to be run after this deploy. |
| `0083 (head)` | Explore deployed, Scorer V2 not | **STOP.** Scorer V2 deploys first with its own guide (`2026-12-14-staging-deploy-guide-scorer-v2-v2.md`); do not fold it into this deploy. |
| `0085` | the old `sv2-retire-rc` was deployed (its 0085 is the V1 drop, NOT `0085_gre_spine`) | **STOP.** The two chains collide; do nothing until the owner and the orchestrator decide. |
| anything lower, or something not in the table | an older release | STOP and ask. |

## Step 4 (V): backup. GATE
`sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh < /dev/null; echo backup_exit=$?` then list the bucket's `postgres/` prefix: today's dump must be there with a non-zero size (lesson 1: the listing, not the log). Keep the file name: it is the database rollback.

## Step 5 (V): switch the code
```bash
cd /opt/unifolio-redesign && git fetch origin --tags --force
git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
git branch -f before-gre HEAD && git rev-parse before-gre
git checkout -B "<VM_BRANCH>" "$TAG" && git rev-parse HEAD && git status --short
```
Only if the second line prints `contained` (STOP otherwise): `git checkout -B` moves the branch whatever it held, so only the ancestor check proves no live commit is dropped. `before-gre` is a local bookmark of the old HEAD (`sv2-rc4`) for the rollback; it is never pushed. The printed hash must equal step 2's; no status lines. Never check out `gre-rc`, `gre-rc2`, `gre-rc3`, `sv2-retire-rc` or `sv2-retire-rc2`.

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
Expected: `build_exit=0`; one head, `0096`; `ls -l /app/data` shows **four files**: `stamp_duty_rules.json`, `sgb_series.csv`, `pin_index_city_map.json`, `delhi_circle_rates.csv`. (In this compose file the folder is also bind-mounted read-only from the checkout, so it exists even if the image copy failed: also prove the image copy with `sudo docker run --rm --entrypoint ls leapswitch-backend:latest -l /app/data`; `--entrypoint` replaces the image's `ENTRYPOINT ["/app/docker-entrypoint.sh"]` (`backend/Dockerfile` line 20), so the script does not run; if the command still errors, read `sudo docker history leapswitch-backend:latest | grep -i data` instead (`COPY data ./data` is line 14).) **STOP** if any file is missing: migration 0090 would fail half-way.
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
(Convention of the Scorer V2 guide, 9 Dec: these run on the laptop against a throw-away Postgres.) **Never point a test at the staging database.** In the repo at `$TAG` (`git checkout --detach "$TAG"` in a clean checkout of the laptop repo):
```bash
docker run --rm -d --name gre-pg -p 55433:5432 -e POSTGRES_PASSWORD=test -e POSTGRES_DB=gre_test postgres:16
export TEST_DATABASE_URL='postgresql+psycopg2://postgres:test@localhost:55433/gre_test'   # confirmed: psycopg2-binary is the driver in requirements.txt, and every Postgres test uses this prefix
cd backend
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head      # confirmed: alembic/env.py reads settings.database_url, which pydantic fills from DATABASE_URL
python -m pytest tests/services/metals/test_postgres.py tests/functional_postgres/test_assets_cascade.py tests/functional_postgres/test_explore_fit_consent.py -q -p no:cacheprovider
python -m pytest $(grep -rl TEST_DATABASE_URL tests --include='*.py' | sort) -q -p no:cacheprovider   # every Postgres-only file; on gre-rc4: 43 files, 370 passed
cd .. && sh deploy/leapswitch/tests/test-run-job.sh
docker stop gre-pg
```
What each proves: `tests/services/metals/test_postgres.py` is 0086 (JSONB columns, round trip, `disclosure_batch_id` set to NULL when a batch goes: `test_postgres_migration_round_trip`, `test_postgres_disclosure_batch_fk_set_null`); `tests/functional_postgres/test_assets_cascade.py` is account deletion removing every new asset table in order (the spine has no cascading foreign keys by design) and the share-sum rules (`test_postgres_account_deletion_removes_every_new_table`, `test_postgres_share_sum_rules_and_null_external_owners`); `test_explore_fit_consent.py` is the older `ALTER TYPE` (0077). Expected: all pass, none skipped for "TEST_DATABASE_URL required". **STOP** on a failure or a skip; report the first failing line. The second pytest line runs every Postgres-only file; on the developer machine all passed on `gre-rc3` (evidence at the top), so any failure there is new: STOP and report it. No test file exists for the 0088 / 0091 enum values or the 0092 / 0093 delete rules themselves; the catalog queries in step 7a are their check. Drop the rehearsal database when done (below).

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
**Alert patterns (fixed in `gre-rc3`):** on `gre-rc2` the tokens `ASSET_REMINDER_ALERT`, `PRICE_INDEX_ALERT` and `METAL_RATE_LOW_CONFIDENCE` were missing from `run-job.sh`'s `ATTENTION_PATTERN` (lesson 17), so a run that printed one of them and still exited 0 (for example `PRICE_INDEX_ALERT missing_previously_loaded_quarter`) emailed nobody. `gre-rc3` adds the three tokens to `deploy/leapswitch/scripts/run-job.sh`, and `deploy/leapswitch/tests/test-run-job.sh` checks that each one sends the attention email on a successful exit. Check on the VM after step 5: `grep -c 'ASSET_REMINDER_ALERT' /opt/unifolio-redesign/deploy/leapswitch/scripts/run-job.sh` prints `1`. Non-zero exits still email through the failure path as before. (`gold-rate-daily` was run in step 10d with the same code; run it through the wrapper only on a weekday morning, or skip.) Expected: both exit 0 and show a row in Admin, Jobs.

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

## Step 14: the V1 retirement is a separate, later deploy
Not in this guide. Stop after step 13 and report. The retirement is the tag `sv2-retire-rc3` (`113803cc889fa4e19015633d1e2e8c43c9a856d9` = `sv2-retire-rc2` with `gre-rc4` merged; built on `gre-rc4`), migration `0097_sv2_retire_v1_drop_fund_scores` (`down_revision = "0096"`), and has its own guide: `2026-12-14-staging-deploy-guide-retire-v1.md` (fresh backup first, the owner's explicit yes, rollback = restore). The owner decides when; it is not run in the same sitting unless the owner says so after step 13 passed. **Never deploy the old `sv2-retire-rc` (`76a0db91…`)**: its `0085` collides with `0085_gre_spine` and it lacks live code; nor `sv2-retire-rc2` (`4a02b5ac…`): it lacks the `explore-rc4` fixes.

## Rollback (only on the owner's yes)
**Code:** `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" before-gre` (the bookmark of step 5, = `<baseline>`, `sv2-rc4`; never `gre-rc`, `gre-rc2`, `gre-rc3`, `sv2-rc3` or anything older, which would drop live fixes); restore `.env` from step 6's copy; `sudo docker tag leapswitch-backend:before-gre leapswitch-backend:latest`; `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy </dev/null`; reinstall `~/crontab.before-gre.*` (`sudo crontab <file>`). **First switch the features off**: flags `gold` and `real_estate` off in Admin (kill switch) hides every asset screen at once without touching data.
**Database.** The older code is not proven to run on the new schema; the new tables are additive, so the older code normally ignores them, but test it. Not safely reversible:
- **0085 to 0087, 0089 to 0096 downgrades drop whole tables** (all assets, rates, reference data, reminders). Never downgrade after testers entered data unless the owner accepts the loss.
- **0087's downgrade also deletes** the deliveries, notifications and preferences of the four new reminder kinds.
- **0088 and 0091 (`ALTER TYPE ... ADD VALUE`) cannot be reversed** (their downgrades are no-ops); the enum values stay. Harmless to older code.
- **0090 downgrade drops `pin_directory` and `stamp_duty_rules`.**
- **0092 and 0093** drop their foreign keys first (batch alter), then the tables. A rollback below 0093 while gold holdings point at SGB series loses those links.
- The restore of step 4's dump is the owner's decision and loses everything entered since.
**Loaders:** a failed `load_rr_delhi.py`, `load_sgb_series.py` or `load_sgb_notices.py` leaves its reference table partly filled at worst; fix the cause and run it again (they replace by key); a failed `refresh_metal_rates_daily.py` leaves the previous rate as the last good one (the engine shows it as stale); none of them touches user data. Correcting loaded rows by hand is the owner's decision.

## Deploy record to create (filled by the executing Claude)
Create `Docs/orchestration/<YYYY-MM-DD>-staging-deploy-record-gre.md`, with the real date of the deploy day (for example `2026-12-16-staging-deploy-record-gre.md`; not the 11 Dec guide date), the way `2026-12-04-staging-deploy-record-mf-release.md` is written: a table of steps with exit codes and counts, then "What differed from the guide", "Where everything is", "Not done / not checked". Include: date and time, baseline and new HEAD, Alembic before and after, backup file name and size, the `/app/data` listing, the rehearsal exits, the catalog query outputs, Postgres test counts and every failing name, each loader's output, the first gold rate result and the rate query, the crontab diff and the first by-hand runs, the flag and consent steps, every GRE-01 to GRE-21 result, anything not checked, and exactly what (if anything) was done on AWS.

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
- **Open from earlier releases that still apply:** see the evidence at the top for the known back-end and front-end failures on `gre-rc4` (and `gre-rc3`).

## Remaining TO CONFIRM items (for the orchestrator to resolve before the day, or the manager on the day)
1. Step 9: the exact visible front-end strings for the text proof.
2. Step 10a: that a second `load_rr_delhi.py` run replaces rows by key, and the expected `rr_rates` count (the loader returns a fixed 16).
3. Step 10c: full RBI notice crawl from 2015, or `--from` a few months before the backfill window (owner).
4. Step 10d: the gold-rate backfill window (owner; default one year).
5. Step 10e: whether any NHB RESIDEX city is wanted for QA, and its ids (owner).
6. Step 11: whether the owner has the India Post PIN CSV (nothing ships it).
7. Step 12a: the `users` column names in the id query.
8. Step 12b: that the Admin Flags page accepts an account id in the allow-list (else the `POST /admin/api/flags` route in the browser).
Closed in this version: the driver prefix and `DATABASE_URL` name in step 7b, the `--entrypoint` check in step 7, the Alembic baseline in step 3 (`0084`), the alert patterns in step 11, the retirement tag name (`sv2-retire-rc3`, 15 Dec).

## Prompt for the manager's Claude
Copy this block whole.

```text
You are the manager's Claude. Deploy the Unifolio Gold and Real Estate (GRE) release to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=gre-rc4. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse gre-rc4^{commit}`. The commit must equal 9a80f9b4ad3961c649ca22f02ead585e400be31b. If the tag is missing or differs, STOP and tell me. Do NOT use the old tags gre-rc (30f00c1e), gre-rc2 (c1ccd87d) or gre-rc3 (68530f84): they lack fixes that are live.
VM baseline: the Scorer V2 deploy done, so code at sv2-rc4 = c39e440d5a35bfb11d09d06d3b18ffae946840b3 and Alembic 0084. This deploy runs migrations 0085 to 0096; the new head is 0096. If step 3 shows Alembic 0083 (Scorer V2 not deployed yet), 0085 or anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-gre (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-gre-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Do not use the older 2026-12-11 GRE guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every GATE ask me and wait for my clear yes. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Put </dev/null on every docker compose run or exec; use `docker compose run --rm -T`, never `exec`, for app code that needs the database.
THE IMAGE MUST BE REBUILT (step 7) and /app/data must hold four files before any alembic upgrade (migration 0090 reads data/stamp_duty_rules.json).
Run the Postgres-only tests yourself on this laptop against a throw-away Postgres (step 7b). Run the one-off loaders in step 10 only after my yes for each. The V1 retirement is not part of this deploy (it has its own guide and comes last); never deploy the old sv2-retire-rc or sv2-retire-rc2 tags.
The features stay OFF for everyone except the account I name in step 12; I publish the consent text myself. Where the guide says TO CONFIRM, read the code or the VM, tell me, and wait if it changes the plan. In steps 12 and 13 I am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each row before moving on.
When finished, write Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-gre.md as the guide says (the real date, not 2026-12-11) and report what differed. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## Notes added after the last Opus review (11 Dec)
- `/profile/data-sources` has no link anywhere in the app: testers open it by typing the address (row GRE-15). It redirects to `/profile` when both flags are off.
- Known gap: a manual gold fund entry is hidden whenever any folio of the same fund exists, even a fully redeemed one (the folio table has no units column). Re-adding the same fund by hand then returns 409. There is no gold delete route yet.
