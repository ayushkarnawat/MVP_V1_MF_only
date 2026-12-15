# Staging deploy guide: retire the V1 fund scorer (`sv2-retire-rc4`, migration 0097), 14 Dec 2026 (tag updated 15 Dec, rc5 chain)

**FROZEN (15 Dec 2026, rc5 chain): tag `sv2-retire-rc4` (branch `integration/sv2-retire-rc4`), commit `5c0510f52639ec45959b4d959ed73ee5bf97b764`, Alembic head `0097`.** It is `sv2-retire-rc3` (below) with `gre-rc5` (`3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9` = `gre-rc4` + `sv2-rc5` + `gre-notices-rc4`, which brings `explore-perf-rc4`: the J2 speed fix, `--pool` re-runs, Postgres `shm_size: 1gb`; and the RBI SGB notice parser fix with `SGB_NOTICE_ALERT`) merged on top, no text conflict, no sample regeneration. The retirement itself is unchanged. Use `sv2-retire-rc4`: `sv2-retire-rc3` lacks the speed fix, so deploying it after `gre-rc5` would roll it back (`NOT contained`).

**Evidence on `sv2-retire-rc4` (15 Dec 2026):** one head `0097`; `HEAD_REVISION` `0097`. Migrations on a fresh throw-away `postgres:16`: `upgrade 0071`, `0071 -> head`, `downgrade 0071`, `upgrade head`: all exit 0 (run before the `gre-notices-rc4` merge, which has no migration). **Back end** (450 files: api, analytics, fund_page, home, admin, explore, export, source_watch, scripts and every top-level test, before the notices merge): **7,870 passed, 8 failed**: the same known set as `gre-rc5`. **After merging `gre-rc5` with the notices fix:** metals, `test_load_sgb_notices.py`, source_watch, `test_no_legacy_scorer.py`, `test_retire_v1_migration.py`, `test_admin_modules_wiring.py`: 310 passed, 2 skipped; wire samples current. **Postgres-only** (final tree): 44 files, 376 passed, 0 failed. **Front end** (admin, explore, analytics, individual-fund, mutual-funds, home, print, lib, `no-legacy-scorer.guard.test.ts`): 5,739 passed, 6 failed (known: watchlist and Home/News goldens, `StatBand`, the `dataDates` 'as of' scan); tsc clean; oxlint 0 errors; `build:admin` exit 0. **Admin smoke:** 563 ok, plain and `--blocklist`.

**Superseded (15 Dec, rc4 chain): tag `sv2-retire-rc3` (branch `integration/sv2-retire-rc3`), commit `113803cc889fa4e19015633d1e2e8c43c9a856d9`, Alembic head `0097`.** It is `sv2-retire-rc2` (below) with `gre-rc4` (`9a80f9b4ad3961c649ca22f02ead585e400be31b`, which contains `sv2-rc4` and `explore-rc4`: the admin ad-blocker class rename, the admin search/settings/users/content fixes, the NSE index P/E names, the holdings-history backfill reader, the short-history notice) merged on top (twice: once at `b21154a4`, then again after the source-watch registry fix `70675a2e` joined `gre-rc4`), **no text conflict**, no sample regeneration needed. The retirement content (what it removes, the migration) is unchanged. Use `sv2-retire-rc3`, not `sv2-retire-rc2`: `sv2-retire-rc2` lacks the `explore-rc4` fixes, so deploying it after `gre-rc4` would roll them back (`NOT contained` at step 3).

**Evidence on `sv2-retire-rc3` (15 Dec 2026, developer machine, WSL, Python 3.14, Node 20):** one head `0097`; `HEAD_REVISION` `0097`. **Migrations** on a fresh throw-away `postgres:16`: `0071` up to `0097`, down to `0071`, up to `0097` again, all exit 0. **Postgres-only** (43 files, database migrated to head first): **370 passed, 0 failed.** **Back end, the areas the retirement and the rc4 fixes touch** (449 files: `tests/api`, `tests/services` for analytics, fund page, home, admin, explore, export, source watch, `tests/scripts`, and every root `tests/test_*.py` including `test_no_legacy_scorer.py`, `test_retire_v1_migration.py` and `test_migrations.py`; chunks of 20): **7,854 passed, 8 failed, 31 skipped, 3 xfailed**, all known: the 3 `test_admin_privacy` failures, the 3 `test_factsheet_retention` cases (order leak), `test_run4c_fixture_wide_golden_map` (environment), `test_export_ca_fund_metrics.py::test_a_fresh_factsheet_figure_is_shown_as_the_screen_does` (date-dependent, fails on `explore-rc3` alone). `test_wire_samples_are_current` passes alone (no regeneration needed). The full back-end suite was run once on `gre-rc4` (see that guide). **Front end** (`src/admin`, `src/features/explore`, `analytics`, `individual-fund`, `mutual-funds`, `home`, `src/print`, `src/lib`, and `no-legacy-scorer.guard.test.ts`; 573 files): 5,739 passed, 6 failed, all known: the `watchlist`/`watchlist_held` golden byte checks, the Home and News golden-fixture checks (fail on `gre-rc3` too), the `StatBand` loading test (timing-flaky), the date-wording scan in `dataDates.test.ts` (flags `VaultPage.tsx`); the guard test passes; type check clean; oxlint 0 errors (94 warnings); `build:admin` exit 0. **Admin smoke** (headless Chromium, every Owner page incl. Scorer review, three widths): **563 ok, 0 FAIL**, and the same with `--blocklist` (EasyList).

**Superseded (14 Dec): tag `sv2-retire-rc2` (branch `integration/sv2-retire-rc2`), commit `4a02b5ac454e398d30ec03de3accc7be51189e42`.** It is `gre-rc3` (`68530f846c8307db5a6954e925f68ec73651650a`) plus the four V1-retirement commits of the old `sv2-retire-rc` (`d2753c77` SB-16 back end, `41e61ebb` SF-6 front end, `a23e150a` SF-6 test follow-ups, `9544ae72` migration rename; the five merge commits of that branch only brought in `batch/sv2`, which `gre-rc3` already holds) cherry-picked on top, and one commit that renumbers the migration to **`0097_sv2_retire_v1_drop_fund_scores`** (`down_revision = "0096"`, `HEAD_REVISION = "0097"`), and one test fix (the fund-page route test now counts 14 routes, as the V1 `/score` route is gone). **Never deploy the old `sv2-retire-rc` (`76a0db91…`)**: it sits on the old base and its `0085` collides with `0085_gre_spine`.

**This is the LAST deploy:** after `sv2-rc4` (0084), `gre-rc4` (0085 to 0096) and the code-only `gre-rc5` update (stays 0096; GRE guide, "UPDATE TO rc5"), this (0097). The owner wants V1 retired, last, after every earlier check passed. Run by the manager's Claude at the owner's explicit yes; read `deploy-guide-standing-lessons.md` first.

**System:** the LeapSwitch VM behind `ls-redesign.unifolio.in`; admin site `admin.unifolio.in`. Nothing is done on AWS.

**Baseline:** the VM after the GRE rc5 update: code at `gre-rc5` = `3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9`, **Alembic `0096`**. Anything else at step 3: STOP. (HEAD `9a80f9b4…` = `gre-rc4`, the rc5 update not done: STOP and ask the owner. The tag contains `gre-rc4`, so this guide would work, but the postgres recreate for `shm_size` and the J2 check of the GRE guide's "UPDATE TO rc5" items 8 and 11 would then still be owed.)

## What this removes (read before you start; nothing here can be undone by a downgrade)
- **Database (migration 0097):** deletes the cached `analytics_sections` rows of section `ranking` whose payload still carries a V1 `composite_score` (they are rebuilt without it by the next analytics recompute), then **drops the `fund_scores` table** (the V1 scores). Its downgrade recreates an **empty** `fund_scores`; the scores and the deleted cache rows come back only by restoring the backup of step 4. Rows of the old `score` analytics section stay in `analytics_sections` but nothing reads them any more (harmless).
- **Back end:** `app/services/analytics/scorer.py` (V1 scorer), `app/services/fund_page/score.py`, the V1 response models (`FundScoreRow`, `PortfolioScoreSummary`, `FundRanking`, `AggregatePortfolioScoreResponse`), the `FundScore` model; the routes **`GET /analytics/funds/{scheme_id}/score`** and **`GET /fund-page/{scheme_id}/score`**; the `score` section of the analytics recompute; the V1 parts of Home (`home/worth.py`, `home/stored.py`); `scripts/measure_fund_page_staging.py`'s V1 step; the `fund_scores` line in `clean-db.sh` and `scripts/clean-staging-db.sh`. A guard test (`tests/test_no_legacy_scorer.py`) fails if any V1 symbol returns.
- **Front end:** the old Fund Quality Scorer (`FundScoreCard`, `FundScoreDetailModal`, `ScoreExplainer`, `ScorerSection`, `fundScoreVerdicts`, `tierStyle`, `ScorerGroup` and `otherLogic`'s V1 parts on Other Analytics, the old individual-fund `ScoreCard`), the V1 score fetch in `individual-fund/api.ts`, the V1 rows in the print view and the mobile analytics view. A guard test (`no-legacy-scorer.guard.test.ts`) fails if any returns.
- **Stays:** everything of Scorer V2 (`fund_score_v2`, `/analytics/fund-scores`, `/explore/funds/{id}/score`, the Scorer review admin page, the PDF "Fund scores" page, which reuses the key name `fund_scores` for the V2 table), Category Average Comparison, Performance Ranking, the PDF export, Gold and Real Estate, Explore.
- **Tests removed with the code:** the V1 test files (`test_scorer.py`, `test_analytics_scorer_route.py`, `test_fund_page_score.py`, `test_debt_score.py`, `test_x2_metrics_score.py` and the V1 front-end component tests). `test_debt_score.py` and `test_x2_metrics_score.py` tested the debt and Explore-metric inputs of the V1 fund-page score only; Scorer V2 has its own tests.
- **No flag, no `.env` setting, no cron line** changes. No secret.

**Review (14 Dec): nothing in GRE, Explore or Scorer V2 still reads V1.** Searched on the tag: no `compute_fund_score`, `FundScoreRow`, `PortfolioScoreSummary`, `FundRanking`, `FundScore` model or `fund_scores` table use in `backend/app`, `backend/scripts`, `deploy` or `scripts` (the only `fund_scores` names left are the V2 PDF key in `api/export.py` and `services/export/render.py`); the remaining front-end score calls are all V2 (`/analytics/fund-scores`, `/explore/funds/{id}/score`). The two guard tests pass. What WOULD break: anyone or anything calling the two removed routes (old browser tabs get 404 for the old score card, which no longer exists in the new build), a hand-written query against `fund_scores`, and a restore of an older code tag on top of the 0097 schema (older code imports the `FundScore` model; going back means restoring the dump).

**Evidence on `sv2-retire-rc2` (14 Dec 2026, evening, developer machine):** **Migrations** on a fresh throw-away `postgres:16`: `0071` up to `0097`, down to `0071`, up to `0097` again, all exit 0. **Postgres-only** (42 files, database migrated to head first): **368 passed, 0 failed.** **Back end, the areas the retirement touches** (433 files: `tests/api`, `tests/services` for analytics, fund page, home, admin, explore, export, `tests/scripts`, plus the root `tests/test_*.py` files including `test_no_legacy_scorer.py` and `test_retire_v1_migration.py`): **7,607 passed, 9 failed, 31 skipped, 3 xfailed** in the chunked run. Two of the 9 were real: `test_fund_page_routes.py` still counted 15 fund-page routes after the V1 `/score` route went; fixed by the last commit (count 14), then that file passes. The other 7 are known and not from this change: the 3 `test_admin_privacy` failures, `test_run4c_fixture_wide_golden_map` (environment), and the 3 `test_factsheet_retention` cases (pass alone; test-order leak). The root files: 129 passed, 2 skipped. **Front end** (`src/features/analytics`, `individual-fund`, `mutual-funds`, `explore`, `home`, `debt`, `src/lib`, `src/admin`, `src/print`, `src/app`, `src/components` and the guard test): 6,255 + 32 passed, 1 failed (the known `VaultPage.tsx` date-wording scan). Type check clean; oxlint 0 errors (90 warnings). Ancestors checked: `mf-rc6`, `explore-rc3`, `sv2-rc3`, `gre-rc3`.

## Step 1: the owner's explicit yes
Ask the owner, in these words: "This drops the old V1 fund scores table and the old Fund Quality Scorer for good; the only way back is restoring today's backup, which also loses anything entered after it. Go?" Proceed only on a clear yes. Confirm the GRE deploy record exists and its checks passed; if not: STOP.

## Step 2 (A): the tag
`TAG=sv2-retire-rc4` in every terminal.
```bash
git fetch origin --tags --force && git rev-parse "$TAG^{commit}" && git ls-remote origin "refs/tags/$TAG" "refs/tags/$TAG^{}"
git merge-base --is-ancestor 3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9 "$TAG^{commit}" && echo gre-rc5-contained
git merge-base --is-ancestor 113803cc889fa4e19015633d1e2e8c43c9a856d9 "$TAG^{commit}" && echo sv2-retire-rc3-contained
git merge-base --is-ancestor c05f6ff65b064c3109b9379af00b2cc61ef7c0cc "$TAG^{commit}" && echo explore-perf-rc4-contained
git merge-base --is-ancestor 2fea02ef25b0b31a78a872c920b3eb05a8a3ae4d "$TAG^{commit}" && echo gre-notices-rc4-contained
git merge-base --is-ancestor 9a80f9b4ad3961c649ca22f02ead585e400be31b "$TAG^{commit}" && echo gre-rc4-contained
git merge-base --is-ancestor c39e440d5a35bfb11d09d06d3b18ffae946840b3 "$TAG^{commit}" && echo sv2-rc4-contained
git merge-base --is-ancestor 2d8fcb6c84dbff42b0156fae53368061c6b53c1d "$TAG^{commit}" && echo explore-rc4-contained
git merge-base --is-ancestor 4a02b5ac454e398d30ec03de3accc7be51189e42 "$TAG^{commit}" && echo sv2-retire-rc2-contained
git merge-base --is-ancestor 68530f846c8307db5a6954e925f68ec73651650a "$TAG^{commit}" && echo gre-rc3-contained
git merge-base --is-ancestor db8bc1ac0613f7fa9624adc17a0f3962b09c26d3 "$TAG^{commit}" && echo sv2-rc3-contained
git merge-base --is-ancestor efe54cad9214d570137b3344749d1b5b036cf7c4 "$TAG^{commit}" && echo explore-rc3-contained
git merge-base --is-ancestor 5ccea0535e995bf231bbac4fc1cb855a91a676bc "$TAG^{commit}" && echo mf-rc6-contained
```
The hash must equal `5c0510f52639ec45959b4d959ed73ee5bf97b764`; all twelve lines print. STOP otherwise.

## Step 3 (V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
df -h / | tail -1
cd deploy/leapswitch && sudo docker compose run --rm -T backend alembic current </dev/null
cd /opt/unifolio-redesign && git fetch origin --tags --force && git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
cd deploy/leapswitch && sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT count(*) AS v1_rows FROM fund_scores;" -c "SELECT count(*) AS v2_rows FROM fund_score_v2;" -c "SELECT count(*) AS ranking_rows FROM analytics_sections WHERE section = '"'"'ranking'"'"';"' </dev/null
```
Expected: HEAD `3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9` (`gre-rc5`); record the branch as `<VM_BRANCH>`; no status lines; `0096 (head)`; `contained`. Record the three counts (V1 rows are about to be deleted; V2 rows must be non-zero if the Scorer V2 runs happened). Disk: `sudo docker builder prune -a -f`, then at least 10 GB free (never `--force`). Anything else: STOP.

## Step 4 (V): fresh backup. GATE
`sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh < /dev/null; echo backup_exit=$?`, then list the bucket's `postgres/` prefix: **today's dump, taken now, after the GRE deploy**, non-zero size. Write its exact name in the record: **it is the only rollback for the database.** No backup listed: STOP.

## Step 5 (V): switch the code
```bash
cd /opt/unifolio-redesign && git fetch origin --tags --force
git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
git branch -f before-retire HEAD && git rev-parse before-retire
git checkout -B "<VM_BRANCH>" "$TAG" && git rev-parse HEAD && git status --short
```
Only on `contained` (STOP otherwise; `git checkout -B` moves the branch whatever it held). `before-retire` is a local bookmark of `gre-rc5` (never pushed). The printed hash equals step 2's.

## Step 6 (V): settings
`sudo cp -p "$(readlink -f deploy/leapswitch/.env)" /root/env.before-retire.$(date +%F)`. No `.env` change.

## Step 7 (V): build. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
old=$(sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest); sudo docker tag "$old" leapswitch-backend:before-retire
sudo docker compose build backend </dev/null; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null
```
Expected: `build_exit=0`; exactly one head, `0097`. Two heads or any `0085` other than `0085_gre_spine`: STOP.

## Step 7a (V): rehearse on a copy. GATE
As the GRE guide's step 7a, with the name `retire_rehearsal`: copy the database, `alembic upgrade head` (exit 0), then on the copy `SELECT to_regclass('fund_scores');` must be empty (NULL) and `SELECT count(*) FROM fund_score_v2;` must equal step 3's V2 count. Then `alembic downgrade 0096` (exit 0; recreates an empty `fund_scores`) and `alembic upgrade head` (exit 0). Drop `retire_rehearsal` by that exact name. STOP on any non-zero exit.

## Step 7b (A): tests on the laptop (throw-away Postgres). GATE
In the laptop repo at `$TAG`, with a throw-away `postgres:16` (as the GRE guide's step 7b; `TEST_DATABASE_URL='postgresql+psycopg2://…'`; `DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head` first):
```bash
cd backend
python -m pytest tests/test_retire_v1_migration.py tests/test_no_legacy_scorer.py tests/test_migrations.py -q -p no:cacheprovider
python -m pytest $(grep -rl TEST_DATABASE_URL tests --include='*.py' | sort) -q -p no:cacheprovider
```
Expected: all pass (developer-machine result in the evidence above). STOP on a failure.

## Step 8 (V): migrate. GATE
Outside 02:00 to 03:30 and 05:40 to 07:00 IST.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend alembic upgrade head </dev/null; echo migrate_exit=$?
sudo docker compose run --rm -T backend alembic current </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT to_regclass('"'"'fund_scores'"'"') AS v1_table;" -c "SELECT count(*) FROM fund_score_v2;"' </dev/null
```
Expected: `migrate_exit=0`; `0097 (head)`; `v1_table` empty; the V2 count unchanged from step 3. A failure: report, do not retry.

## Step 9 (V): deploy. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/retire-deploy.log 2>&1; echo $? > /tmp/retire-deploy.exit' &
```
`/tmp/retire-deploy.exit` contains `0`. Then `npm run build:admin` and `sudo docker compose up -d --force-recreate caddy backend worker </dev/null` exactly as in the GRE guide's step 8; read the last 40 backend log lines (no "Refusing to start", no traceback).

## Step 10 (V): stored results
`sudo docker compose run --rm -T backend python scripts/run_analytics_recompute.py --all </dev/null` (rebuilds the `ranking` rows the migration deleted, without V1 data). Expect `failed 0`.

## Step 11: checks (A and B)
1. `curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health` is `200`.
2. The two V1 routes are gone: `curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/analytics/funds/00000000-0000-0000-0000-000000000000/score` and the same for `/fund-page/00000000-0000-0000-0000-000000000000/score` answer `404` (an unknown route is 404 before any login check; CHECK: if either answers 401 instead, the route still exists: STOP and report). The V2 routes answer: `/analytics/fund-scores?scope=combined` and `/explore/funds/<id>/score` (200, or the stated "unavailable" shape when the score switch is off).
3. With `explore.score_visible` ON (as Scorer V2 left it): the fund page Unifolio Fund Score card, the Home chip and "Worth a look" card, Other Analytics "Fund scores" table, the mobile list, the Insights band-change line and Admin Scorer review all work exactly as in the Scorer V2 guide's step 13.
4. The old Fund Quality Scorer is gone everywhere: Other Analytics shows Cost, Fund scores, Category and Ranking groups only; no old score card or tier badge on any fund page; Category Average Comparison and Performance Ranking still show.
5. PDF export with Other Analytics ticked: downloads, ends with the V2 "Fund scores" page.
6. Gold and Real Estate (flagged test account) and Explore pages still open; Home totals unchanged against the GRE record.
7. Browser console: no errors. `sudo docker compose logs --tail 80 backend </dev/null | grep -ci traceback` is `0`.

## Rollback (only on the owner's yes): restore, not downgrade
The V1 data cannot come back through Alembic. **Database:** restore step 4's dump with the standard `restore.sh` procedure (the owner runs it or says so explicitly; it loses everything entered after the dump). **Code:** `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" before-retire` (= `gre-rc5`), `.env` from step 6, `sudo docker tag leapswitch-backend:before-retire leapswitch-backend:latest`, `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy </dev/null`. **Order:** restore the database first, then the code (the `gre-rc3` code imports the `FundScore` model and expects the `fund_scores` table). Never run `gre-rc3` on the 0097 schema, and never `alembic downgrade 0096` as a "rollback" (it gives back an empty table, not the scores).

## Record (filled by the executing Claude)
`Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-retire-v1.md`: the owner's yes (time and words), baseline and new HEAD, Alembic before and after, backup file name and size, the step 3 and step 8 counts, rehearsal exits, test counts, deploy exit, recompute result, every check in step 11, anything that differed or was not checked, and exactly what (if anything) was done on AWS.

## Prompt for the manager's Claude
The same text is in `2026-12-14-manager-prompts-explore-scorer-v2.md`, prompt 4.
