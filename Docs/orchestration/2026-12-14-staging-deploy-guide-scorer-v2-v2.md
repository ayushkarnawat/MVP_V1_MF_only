# Staging deploy guide: Scorer V2 (the monthly Unifolio Fund Score), v2 (new baseline), 14 Dec 2026

**Replaces `2026-12-09-staging-deploy-guide-scorer-v2.md` and its tags `sv2-rc` and `sv2-retire-rc`. Do NOT deploy `sv2-rc` (`56265869`) or `sv2-retire-rc` (`76a0db91`): both were cut before the debt fix rounds and the MF fix rounds, so checking either out on the VM would silently roll back the 26 debt fixes of `debt-rc2`/`debt-rc3` and the `mf-rc3`/`mf-rc4` fixes.**

**FROZEN (15 Dec 2026): tag `sv2-rc4` (branch `integration/sv2-rc4`), commit `c39e440d5a35bfb11d09d06d3b18ffae946840b3`, Alembic head `0084`.** It is `sv2-rc3` (below) with `explore-rc4` (`2d8fcb6c84dbff42b0156fae53368061c6b53c1d` = `explore-rc3` + `admin-rc7` + `explore-data-rc4` + `explore-history-rc4`; see the Explore v2 guide's "NEXT" section) merged on top, plus one commit that regenerates the admin wire sample `admin_me.json` (the Owner's permission list now includes `scorer.review`). **Conflicts (resolved by hand):** `backend/app/services/explore/lists.py` (kept Scorer V2's `scores_visible()` and added the short-history `nav_counts` read), `frontend/src/admin/lib/adminNav.ts` and its test (kept `admin-rc7`'s "Content & consents" label and hidden unbuilt Data pipelines, kept Scorer V2's "Scorer review" entry: 17 modules). **In the merge commit:** the Scorer review page's CSS classes renamed `ad-` to `ufa-` (as `admin-rc7` did for every other admin page; otherwise ad blockers hide its cards, buttons and table), and `frontend/e2e/admin-smoke.mjs` lists Scorer review in the Owner's menu and opens the page (its `/scorer-v2/held` call answered with an empty list). Use `sv2-rc4`, not `sv2-rc3`: `sv2-rc3` lacks the three Explore fixes and the ad-blocker fix, so deploying it after `explore-rc4` would roll them back (step 3's ancestor check would print `NOT contained`). Every `sv2-rc3` mention below is history unless the line says `sv2-rc4`.

**Evidence on `sv2-rc4` (15 Dec 2026, developer machine, WSL, Python 3.14, Node 20):** one head `0084`; `HEAD_REVISION` `0084`. **Migrations** on a fresh throw-away `postgres:16`: `upgrade 0071`, `0071 -> head`, `downgrade 0071`, `upgrade head`: all exit 0. **Back end** (405 files: `tests/services/explore`, `admin`, `fund_page`, `analytics`, `tests/api`, `tests/scripts`, `test_migrations.py`, `test_admin_modules_wiring.py`; chunks of 20): **6,882 passed, 7 failed, 29 skipped, 3 xfailed**, all known: the 3 `test_admin_privacy` failures; `test_export_ca_fund_metrics.py::test_a_fresh_factsheet_figure_is_shown_as_the_screen_does` (fails on `explore-rc3` alone, date-dependent); `test_portfolio_disclosure_client.py::test_run4c_fixture_wide_golden_map` (environment: a cached AMFI file); `test_dump_wire_samples.py::test_wire_samples_are_current` (passes alone after the regeneration commit: the test-order leak described below); `test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent` (the stale Today list, fixed in `gre-rc3`/`gre-rc4`). **Postgres-only** (40 files, database migrated to head first): **344 passed, 0 failed.** **Front end** (`src/admin`, `src/features/explore`, `individual-fund`, `analytics`; 290 files): 2,850 passed, 3 failed, all known (the `watchlist`/`watchlist_held` golden byte checks; `FundScoreSection ... aborts_on_unmount`); type check clean; oxlint 0 errors (87 warnings); `build:admin` exit 0. **Admin smoke** (headless Chromium, every Owner page incl. Scorer review, three widths): **563 ok, 0 FAIL**, and the same with `--blocklist` (EasyList). **Known on this tag (found later on `gre-rc4`):** `test_source_watch_registry.py::test_every_outside_address_in_app_is_in_the_registry` fails (the backfill's synthetic `archive.invalid` host, inherited from `explore-rc4`; test-only; fixed in `gre-rc4` by `70675a2e`).

**Superseded (14 Dec): tag `sv2-rc3` (branch `integration/sv2-rc3`), commit `db8bc1ac0613f7fa9624adc17a0f3962b09c26d3`.** It is `sv2-rc2` (`013c25e07fff30d6f896f130e7edc39b27d3c9f8` = `explore-rc2` + `sv2-rc`) with `explore-rc3` (`efe54cad9214d570137b3344749d1b5b036cf7c4`, which contains `mf-rc6` = `5ccea053…`) merged on top, no text conflict, plus one commit that regenerates the admin wire sample `admin_jobs.json` (it now lists `scorer-v2-monthly`). It does **not** contain any V1 retirement. Do NOT deploy `sv2-rc2` any more: it lacks `mf-rc5`/`mf-rc6`. The tag name is a variable: the manager confirms it with `git rev-parse sv2-rc3` (step 2); every later step uses `$TAG`. **V1 retirement is no longer part of this guide** (see step 14): it is done last, with the tag `sv2-retire-rc2`, after Gold and Real Estate.

**Tag status (15 Dec 2026):** the annotated tag `sv2-rc4` (`c39e440d5a35bfb11d09d06d3b18ffae946840b3`) was created and pushed after the tests above passed. Deploy order: `explore-rc4` (Explore re-deploy, no migration), then this (`0084`), then `gre-rc4` (`0085` to `0096`), then `sv2-retire-rc3` (`0097`); each tag contains the one before. STOP at step 2 if the tag differs from this hash.

**System:** the LeapSwitch VM behind `ls-redesign.unifolio.in`. Nothing is done on AWS. Admin site: `admin.unifolio.in`.
**Baseline:** the VM after the Explore re-deploy (`2026-12-14-staging-deploy-guide-explore-v2.md`, section "NEXT"): code at `explore-rc4` = `2d8fcb6c84dbff42b0156fae53368061c6b53c1d`, **Alembic `0083`**. Step 3 reads the truth:

| VM at step 3 | What to do |
|---|---|
| HEAD `2d8fcb6c…` (`explore-rc4`), Alembic `0083 (head)`, ancestor check prints `contained` | This guide as written. One new migration, `0084`. |
| HEAD `efe54cad…` (`explore-rc3`: the Explore re-deploy not done yet), Alembic `0083 (head)`, `contained` | STOP and ask the owner. Preferred: do the `explore-rc4` re-deploy first. If the owner says deploy `sv2-rc4` straight away, this guide works as written (the tag contains `explore-rc4`), but afterwards also run the Explore guide's "NEXT" section items 10, 11 and 13 (front-end proofs, the index P/E re-run, the holdings-history backfill, the ad-blocker check). |
| Alembic `0071` (Explore NOT deployed yet; HEAD `5ccea053…`, `mf-rc6`) | STOP. Ask the owner. Deploy Explore first with its own guide; do not fold Scorer into it. |
| Anything else, or the ancestor check prints `NOT contained` | STOP and tell the owner: this deploy would remove code that is live. |

## One-screen summary
- **What:** Scorer V2: a monthly 0 to 100 score for diversified equity funds, five bands (Excellent, Good, Average, Below Average, Weak), shown on the fund page (with a closed Risk diagnostics block), Home ("Worth a look" chip, weak-fund and band-drop cards), Other Analytics ("Fund scores" table), the mobile analytics list, the PDF export (last page), Insights (band change) and Explore. A new Admin page, **Scorer review**, lists scores that moved more than 15 points so the owner can publish them or keep the old ones. The score stays OFF until step 13.
- **Disk:** the backend rebuild needs about **10 GB free** (`deploy.sh` refuses under 10 GB; **never `--force`**). Run `sudo docker builder prune -a -f` first (regenerable build cache only) and re-check `df -h /`; free anything else only with the owner's yes per item.
- **Partition deadline (from Explore):** the 2027 and 2028 partitions (migration 0072) must be on the VM **before 06:00 IST on 2 Jan 2027**; step 3 confirms they exist.
- **Migration (additive):** `0084_sv2_score_hold_columns` adds `held_reason` and `published_at` to `fund_score_v2`. No new secret, no new `.env` setting.
- **New job:** `scorer-v2-monthly`, crontab `0 8 22 * *` (22nd, 08:00 IST: after `valuation-monthly` on the 21st, whose P/E rows the score needs). Alert lines `SCORER_V2_ALERT ...` in the cron wrapper email you for held scores, data gaps, a failed group or a missing risk-free rate.
- **Order that cannot change:** backup, migrate, deploy, input check, dry run, real run (two months, oldest first), Admin review, crontab, then switch the score ON, then the checks.
- **Postgres-only tests are run by the manager on the manager's laptop in step 7a** (owner decision, 9 Dec).
- **V1 retirement is not in this guide:** it is done LAST, after Gold and Real Estate, with the tag `sv2-retire-rc3` and its own guide `2026-12-14-staging-deploy-guide-retire-v1.md` (see step 14).
- **Owner words needed (GATE):** backup, build, migrate, deploy, the real job runs, crontab, switching the score ON.

**Evidence on `sv2-rc3` (14 Dec 2026, evening, developer machine, WSL, Python 3.14, Node 20):** Alembic: one linear chain, single head `0084`; `HEAD_REVISION` in `tests/test_migrations.py` is `0084`. **Back-end tests of the areas the merges touched** (412 files: `tests/services/explore`, `admin`, `analytics`, `fund_page`, `home`, `tests/api`, `tests/scripts`, `test_migrations.py`; run in chunks of 20 files): **7,135 passed, 5 failed, 29 skipped, 3 xfailed.** The 5, none from this merge: the 3 known `test_admin_privacy` failures (as on `mf-rc4` and `explore-rc3`); `test_portfolio_disclosure_client.py::test_run4c_fixture_wide_golden_map` (environment: it ran only because an earlier test cached a fresh AMFI file, as on `sv2-rc2`); `test_dump_wire_samples.py::test_wire_samples_are_current`, which passes alone and fails only after `tests/scripts/test_audit_pipelines_status.py` in the same process (that test makes the debt settings, for example `debt.computed_min_coverage`, register, so the settings sample gains rows: a test-order leak present since the admin samples were added, not a stale sample). The merge first made `admin_jobs.json` stale (no `scorer-v2-monthly`); the regeneration commit fixed it. **Front-end tests** (`src/admin`, `src/features/explore`, `analytics`, `individual-fund`, `mutual-funds`, `home`, `src/lib`, `src/print`; 569 files): 5,768 passed, 3 failed, all known (`FundScoreSection ... aborts_on_unmount` cleanup timeout, as on `sv2-rc`; a `StatBand` loading test that passes alone; the `VaultPage.tsx` date-wording scan); `src/admin` again after the sample regeneration: 307 passed. Type check clean; oxlint 0 errors (83 warnings). **Postgres-only, every file that reads `TEST_DATABASE_URL` (39 files, including `test_scorer_v2_persist.py` and `test_scorer_v2_monthly.py`), throw-away `postgres:16`, database migrated to head first: 342 passed, 0 failed.** **Known, found later on `gre-rc3`:** `tests/test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent` fails on this tag (and on `sv2-rc2`): its expected Today provider list lacks `scorer_v2`, which this release registers on purpose. A stale test, not a product fault; fixed in `gre-rc3`. If you run it here, expect that one failure. **Migrations on a fresh Postgres:** `upgrade 0071`, `0071 -> head` (0084), then the 0072 round trip (`downgrade 0071`, `upgrade head`): all exit 0. The full suites were run on `explore-rc3` (below this tag) and on `gre-rc3` (above it); see those guides.

**Earlier evidence on `sv2-rc2` (integration run, 14 Dec 2026, developer machine; superseded):** Alembic: one linear chain, single head `0084`. Conflict files identical to `gre-rc2`'s. Full front-end suite: **9,955 passed, 6 failed** (1,006 files); type check clean; oxlint 0 errors (83 warnings). The 6: the same five as on `explore-rc2` (all present before the merge, see the Explore v2 guide) plus the known `FundScoreSection ... aborts_on_unmount` cleanup timeout listed below. `test-run-job.sh` all ok (includes the two `SCORER_V2_ALERT` cases); `test-deploy.sh` the same single known failure as `mf-rc4`. Full back-end suite (WSL, Python 3.14, without `tests/functional_postgres` and the `xlwt` file): **11,335 passed, 8 failed, 33 skipped, 4 xfailed**. The 8: the same 6 as on `explore-rc2` (3 `test_admin_privacy`, failing on `mf-rc4` and `explore-rc` alone; 3 `test_factsheet_retention`, pass alone); `test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent` (fails the same way on `sv2-rc` alone); `test_portfolio_disclosure_client.py::test_run4c_fixture_wide_golden_map`, which normally skips without a saved AMFI file and ran here only because an earlier test in the same run wrote a fresh `backend/.cache/amfi_navall/nav_all.txt` (via `scheme_universe.py`'s cache), so it compared against a different NAV file (environment, not the merge). Postgres-only, throw-away `postgres:16` on the laptop: the two step-7a files (`test_scorer_v2_persist.py`, `test_scorer_v2_monthly.py`) **2 passed**; the whole `functional_postgres` folder 14 failed, 56 passed, 29 errors, the same failing names as on `explore-rc2` and `explore-rc` (inherited from Explore: trigram operator class in private test schemas, and **migration 0072's downgrade failing on Postgres** because `transaction_imports` has a foreign key into the new partitions). See the Explore v2 guide's evidence. **The tag was therefore NOT created on 14 Dec; see "Tag status".**

**Earlier evidence on `sv2-rc` (developer machine):** Wave gates and one Opus whole-branch review (R2) done; the R2 findings were fixed. Final front-end run on `sv2-rc`: 9,913 passed, 2 failed (the cleanup hang below, and a `StatBand` loading test that passes alone: timing under load). Backend: a full run before the last small changes passed except the known Windows temp-folder failures; the last full run was stopped at 36% by the owner's decision (9 Dec), with targeted runs covering every later change. The step 7a Postgres tests and the first real run are therefore the real proof. Known, not bugs: test `test_tbill_series_async::test_mismatched_release_date_is_not_cached` fails on Windows temp folders (also on the base branch); `FundScoreSection.test.tsx > does_not_show_old_diagnostics_when_scheme_changes_and_aborts_on_unmount` times out in test cleanup (component verified).

## Terminals
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, the Postgres tests (step 7a), curl from outside |
| V | SSH on the VM: `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything else |
| B | Chrome on the manager's laptop, signed in to a test account; a second window signed in to `admin.unifolio.in` as the Owner | the checks |

Rules: one command at a time, show its output; stop at every STOP; GATE steps need the owner's yes; never print `.env` values or `DATABASE_URL`; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked; `</dev/null` on every `docker compose run` or `exec`; use `docker compose run --rm -T` for app code; read `deploy-guide-standing-lessons.md` first.

## Step 1: before anything
1. Confirm with the owner that the release can go and which time window. Avoid 02:00 to 03:30 and 05:40 to 07:00 IST (daily jobs hold locks).
2. Ask the owner which two month-ends to score in step 10 (default: the last two complete months, for example 31 Oct and 30 Nov 2026).

## Step 2 (A): the tag
```bash
git fetch origin --tags --force && git rev-parse "$TAG^{commit}" && git ls-remote origin "refs/tags/$TAG" "refs/tags/$TAG^{}"
```
The hash must equal `c39e440d5a35bfb11d09d06d3b18ffae946840b3`. STOP if not. Then prove the tag holds what is live:
```bash
git merge-base --is-ancestor 2d8fcb6c84dbff42b0156fae53368061c6b53c1d "$TAG^{commit}" && echo explore-rc4-contained
git merge-base --is-ancestor db8bc1ac0613f7fa9624adc17a0f3962b09c26d3 "$TAG^{commit}" && echo sv2-rc3-contained
git merge-base --is-ancestor efe54cad9214d570137b3344749d1b5b036cf7c4 "$TAG^{commit}" && echo explore-rc3-contained
git merge-base --is-ancestor 5ccea0535e995bf231bbac4fc1cb855a91a676bc "$TAG^{commit}" && echo mf-rc6-contained
git merge-base --is-ancestor f2f42fe383e59a85a5bc840c12051e4ed19a4a49 "$TAG^{commit}" && echo debt-rc3-contained
```
All five lines must print. STOP if any is missing.

## Step 3 (V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
df -h / | tail -1
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo crontab -l > ~/crontab.before-sv2.$(date +%F)
cd /opt/unifolio-redesign && git fetch origin --tags --force && git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
cd deploy/leapswitch && sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT inhrelid::regclass FROM pg_inherits WHERE inhparent IN ('"'"'nav_history'"'"'::regclass, '"'"'transactions'"'"'::regclass) ORDER BY 1;"' </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT date_trunc('"'"'month'"'"', as_of_date) m, count(*) FROM fund_pe_monthly GROUP BY 1 ORDER BY 1 DESC LIMIT 6;"' </dev/null
```
Expected: HEAD `2d8fcb6c84dbff42b0156fae53368061c6b53c1d` (`explore-rc4`; `efe54cad…` = `explore-rc3` only on the owner's word, see the table above); no status lines; `alembic current` is `0083 (head)`; the ancestor line prints `contained`; the partition list includes `nav_history_2027`, `nav_history_2028`, `transactions_2027`, `transactions_2028` (if not: STOP, the 2 Jan 2027 deadline is at risk). Anything else: see the table above. Record the branch name as `<VM_BRANCH>` (the Explore deploys left `leapswitch-redesign` checked out; read it, do not assume), HEAD as `<baseline>`. **Disk:** `sudo docker builder prune -a -f`, then `df -h /`: at least 10 GB free before step 7 (never `--force`). **P/E check:** the last query must list the two months chosen in step 1 and the three before each (the score needs fund P/E for 3 months ending at the scored month). If a month is missing: STOP, tell the owner (`valuation-monthly` has to run first, a public download that needs the owner's yes). CHECK: the exact column name of the date in `fund_pe_monthly` (`\d fund_pe_monthly`); fix the query, do not guess.

## Step 4 (V): backup. GATE
`sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh < /dev/null; echo backup_exit=$?`, then list the bucket's `postgres/` prefix: today's dump with a non-zero size. Keep its name: it is the database rollback point.

## Step 5 (V): switch the code
```bash
cd /opt/unifolio-redesign && git fetch origin --tags --force
git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
git branch -f before-sv2 HEAD && git rev-parse before-sv2
git checkout -B "<VM_BRANCH>" "$TAG" && git rev-parse HEAD && git status --short
```
Only if the second line prints `contained` (STOP otherwise): `git checkout -B` moves the branch whatever it held, so only an ancestor check proves no live commit is dropped. `before-sv2` is a local bookmark of the old HEAD for the rollback (never pushed). **Never** check out `sv2-rc`, `sv2-rc2`, `sv2-retire-rc`, `explore-rc` or `explore-rc2`: they lack live fixes. The printed hash must equal step 2's; no status lines.

## Step 6 (V): settings
`sudo cp -p "$(readlink -f deploy/leapswitch/.env)" /root/env.before-sv2.$(date +%F)`. No `.env` change. In Admin, Settings, confirm `explore.score_visible` is **false** (it stays false until step 13).

## Step 7 (V): build the back end. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
old=$(sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest); sudo docker tag "$old" leapswitch-backend:before-sv2
sudo docker compose build backend </dev/null; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null
```
Expected: `build_exit=0`, one head, `0084`.

## Step 7a (A): the Postgres-only tests, on the manager's laptop. GATE
These need a real Postgres. **Never point a test at the staging database.** On the laptop, in the repo at `$TAG`, start a throw-away Postgres (for example `docker run --rm -d --name sv2-pg -p 55432:5432 -e POSTGRES_PASSWORD=test -e POSTGRES_DB=sv2_test postgres:16`). There is no `functional_postgres/conftest.py`: each test reads `TEST_DATABASE_URL` itself and skips when it is unset. Then:
```bash
export TEST_DATABASE_URL='postgresql+psycopg2://postgres:test@localhost:55432/sv2_test'
cd backend
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head   # alembic/env.py reads settings.database_url
python -m pytest tests/functional_postgres/test_scorer_v2_persist.py tests/functional_postgres/test_scorer_v2_monthly.py -q -p no:cacheprovider
cd .. && sh deploy/leapswitch/tests/test-run-job.sh
```
Expected: all pass. A failure: STOP and report the first failing line; do not retry blindly. Stop the throw-away Postgres afterwards (`docker stop sv2-pg`).

## Step 7b (V): migrate. GATE
Inside the time window:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend alembic upgrade head </dev/null; echo migrate_exit=$?
sudo docker compose run --rm -T backend alembic current </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\d fund_score_v2"' </dev/null
```
Expected: `migrate_exit=0`; current `0084 (head)`; `fund_score_v2` has `held_reason` and `published_at`. A failed migration: report, do not retry.

## Step 8 (V): deploy. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/sv2-deploy.log 2>&1; echo $? > /tmp/sv2-deploy.exit' &
```
`/tmp/sv2-deploy.exit` must contain `0`. Then the admin site and the proxy:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
sudo docker compose logs --tail 40 backend </dev/null
```
Report any "Refusing to start" line.

## Step 9 (V): front-end text proof
Search all built files for each phrase; each count at least 1:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
for s in 'Unifolio Fund Score' 'Risk diagnostics' 'Band change' 'Scorer review' 'waiting for your review' 'Moved from'; do printf '%s: ' "$s"; sudo docker run --rm -v "$(pwd)/../../frontend/dist:/d:ro" -v "$(pwd)/../../frontend/dist-admin:/a:ro" alpine sh -c "grep -rl \"$s\" /d/assets /a 2>/dev/null | wc -l"; done
```
Report the nearest wording for any zero; the owner judges.

## Step 10 (V): the first run. GATE each
All three commands read from the live database. Replace `<M1>` with the older and `<M2>` with the newer month-end from step 1 (format `2026-10-31`).
1. **Input check (read-only):**
   `sudo docker compose run --rm -T backend python scripts/scorer_v2_input_check.py --as-of <M2> </dev/null`
   Expected: PASS for every input of the last 3 month-ends. Any FAIL: STOP and show it (the table lists which input is missing).
2. **Dry run (writes nothing):**
   `sudo docker compose run --rm -T backend python scripts/jobs/scorer_v2_monthly.py --as-of <M2> --dry-run </dev/null`
   Show the summary and the report to the owner (band spread per category, flags per component, peer counts). **GATE: the owner says "run it".**
3. **Real runs, older month first** (so the second month has a published score to compare with and the review step has something to show):
   `sudo docker compose run --rm -T backend python scripts/jobs/scorer_v2_monthly.py --as-of <M1> </dev/null`, then the same with `<M2>`. Each prints a JOB_SUMMARY line; record it. Exit 0 expected; a non-zero exit names the failed groups: STOP and report.
   The first month publishes everything (nothing to compare with). The second month may hold some funds that moved more than 15 points; a `SCORER_V2_ALERT held=<n>` line is normal.
4. Database check: `SELECT status, count(*) FROM fund_score_v2 GROUP BY 1;` Expected: PUBLISHED rows for both months, plus HELD rows only if step 3 said so.

## Step 11 (V): crontab. GATE
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.sv2
diff ~/crontab.before-sv2.* ~/crontab.sv2
```
The diff must add exactly one line: `scorer-v2-monthly` (`0 8 22 * *`). STOP if a line present before is gone. After the yes: `sudo crontab ~/crontab.sv2 && sudo crontab -l | grep -c scorer-v2-monthly` prints `1`. Also confirm the cron wrapper has the new alert pattern: `sudo grep -c 'SCORER_V2_ALERT' /opt/unifolio-redesign/deploy/leapswitch/scripts/run-job.sh` prints `1`.

## Step 12 (B): Admin review
In the Owner's Admin window: open **Scorer review** (new sidebar entry). If step 10 held funds: the page lists them (fund, plan, last published, new score, move, why held). 
1. Select one row, click **Keep old scores**, type a reason, confirm. The list drops it; the row's old score still shows to users.
2. Select another and **Publish selected** with a reason; confirm. Then open **Admins & audit**: one audit record per action (kind `scorer.keep`, `scorer.publish`, with your reason).
3. If nothing was held, the page shows its empty state; the Today page has no "scores waiting" line. That is a valid outcome: tell the owner.
4. Sign in as a non-owner Admin role: the Scorer review entry is not shown, and `/admin/scorer-review` shows "Not allowed".

## Step 13: switch the score ON, then the checks. GATE
**Owner's yes first.** In Admin, Settings, set `explore.score_visible` to **true**. Then in Chrome (a test family with real holdings; light and dark; 1280 px and 375 px):
1. **Fund page** (Mutual Funds, a held equity fund): the Unifolio Fund Score card beside the stat band: score to one decimal and the band word as a coloured chip; rank line "Rank {r} of {n} · {category}, {plan} plans · as of {date}"; seven bars; weights line; "How is this calculated" opens the methodology; a closed **Risk diagnostics** block that opens to eight rows. A debt fund, an IDCW fund (says "Scored on the Growth plan of this fund") and a fund with a short history (provisional line) each show their own message, never a blank card.
2. **Home:** the chip beside a held fund, and, when a fund is Weak or moved down a band, the "Worth a look" card with its sentence; the link opens the fund.
3. **Other Analytics:** the "Fund scores" table (count line, bands, scores, rank, change, not-scored reasons); a row opens the fund; no total or portfolio row anywhere.
4. **Mobile** (375 px): the list under Analytics; no horizontal scroll with a long fund name.
5. **Insights** on a fund page: the "Moved from {previous} to {band} this month" line appears for a fund whose band changed.
6. **PDF export** (Export, include Other Analytics): the PDF ends with a **Fund scores** page and a Contents entry for it; export again with the section unticked: no page.
7. **Explore:** a category page shows score columns; a fund's Explore page shows the same score and band as the portfolio page.
8. **Held fund:** a fund kept in step 12 shows its **old** score, with its held line ("Score held since {date} while new data is checked"), never a blank score.
9. **Switch test:** set `explore.score_visible` back to **false**: the card, the Home chip and cards, the Fund scores table, the mobile list, the Insights line and the PDF page all disappear with no empty box; set it **true** again.
10. Report the browser console errors (none expected) and the Admin Jobs page row for `scorer-v2-monthly` (shows the 22nd schedule and the two manual runs).

## Step 14: V1 retirement is NOT done here
Stop after step 13 and report. The V1 retirement (dropping the old `fund_scores` table and the old Fund Quality Scorer) is done **last**, after the Gold and Real Estate deploy, with the tag `sv2-retire-rc3` (migration `0097`, on top of GRE's `0096`) and its own guide: `2026-12-14-staging-deploy-guide-retire-v1.md`. **Never deploy the old `sv2-retire-rc` (`76a0db91…`)**: it sits on the old base (it would roll back live fixes) and its migration number `0085` collides with `0085_gre_spine`.

## Rollback (only on the owner's yes)
Code: `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" <baseline>` (`<baseline>` is `2d8fcb6c…`, `explore-rc4`, from step 3, also kept as the local branch `before-sv2`; never `explore-rc3`, `explore-rc`, `explore-rc2`, `sv2-rc`, `sv2-rc2`, `sv2-rc3` or anything older, which would drop live fixes), restore `.env` from step 6's copy, `sudo docker tag leapswitch-backend:before-sv2 leapswitch-backend:latest`, `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy </dev/null`, reinstall `~/crontab.before-sv2.*`. Switch the score off first: `explore.score_visible` false hides every V2 surface. Database: `0084` only added two nullable columns, so the older code runs on the new schema; do nothing to the database unless asked. Never step below 0071 (the debt release is live and older); going below 0072 is restore-only once any 2027 row exists.

## Owner-only items
The yes at every GATE; the two month-ends; which held scores to publish or keep; switching the score ON; the wording check in step 9. The V1 retirement is a separate, later deploy (its own guide).

## Known open items (not bugs)
- The Admin Scorer review page shows a draft "could not save" line also when the list fails to load (minor).
- Older held rows from an earlier month are not reachable in Admin; the next monthly run handles them (minor).
- Fund rows open the Explore fund page; both show the same card (minor).

## Record (filled by the executing Claude)
Date and time, baseline and new HEAD, Alembic before and after, Postgres test counts, the P/E check output, the input check, dry-run report and both JOB_SUMMARY lines, held counts, the crontab diff, Admin review results with audit entries, every check result in step 13 (light, dark, 375 px), anything that differed, anything not checked, and exactly what (if anything) was done on AWS.

## Prompt for the manager's Claude
Copy this block whole (the same text is in `2026-12-14-manager-prompts-explore-scorer-v2.md`).

```text
You are the manager's Claude. Deploy the Unifolio Scorer V2 release (the monthly fund score, v2 on the new baseline) to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=sv2-rc4. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse sv2-rc4^{commit}`. The commit must equal c39e440d5a35bfb11d09d06d3b18ffae946840b3. If it differs, STOP and tell me. Do NOT use the old tags sv2-rc (56265869), sv2-rc2 (013c25e0), sv2-rc3 (db8bc1ac) or sv2-retire-rc (76a0db91): they lack fixes that are live (sv2-rc3 lacks the explore-rc4 fixes: admin ad-blocker class rename, NSE index P/E names, holdings-history backfill reader, short-history notice).
VM baseline: the Explore re-deploy done, so code at explore-rc4 = 2d8fcb6c84dbff42b0156fae53368061c6b53c1d and Alembic 0083. This deploy runs one migration, 0084; the new head is 0084. If step 3 shows anything else (for example HEAD efe54cad = explore-rc3: the Explore re-deploy not done yet), or the ancestor check does not print "contained", STOP and ask me before anything else. Before `git checkout -B`, keep the old HEAD as the local branch before-sv2 (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-scorer-v2-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Do not use the older 2026-12-09 Scorer guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every step marked GATE, ask me and wait for my clear yes before running it. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests (step 7a) yourself on this laptop against a throw-away Postgres, as the guide says; STOP on any failure. Put </dev/null on every docker compose run or exec. Use `docker compose run --rm -T`, never `exec`, for app code. Disk: prune the Docker build cache first (`sudo docker builder prune -a -f`); the rebuild needs about 10 GB free; never use --force; anything else freed only with my yes per item.
Time window: run the migration step outside 02:00 to 03:30 IST and 05:40 to 07:00 IST. The 2027 partitions from the Explore release must already exist (they must be there before 06:00 IST on 2 Jan 2027).
Where the guide says CHECK, do not guess: read the code or the VM, tell me what you found, and wait if it changes the plan. Where it says <FILL>, tell me; do not invent.
Keep explore.score_visible OFF until step 13 and set it only after my yes. In step 12 and 13 I (the owner) am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each check before moving on.
The V1 retirement is NOT part of this deploy: it comes last, after Gold and Real Estate, with sv2-retire-rc3 and its own guide. Never deploy sv2-retire-rc or sv2-retire-rc2.
When done, write the deploy record as Docs/orchestration/2026-12-xx-staging-deploy-record-scorer-v2.md in the format of 2026-12-04-staging-deploy-record-mf-release.md: what ran, every result, what differed from the guide, what was not checked. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```
