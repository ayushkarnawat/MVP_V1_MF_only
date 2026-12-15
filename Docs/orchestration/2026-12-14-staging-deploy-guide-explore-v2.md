# Staging deploy guide: Explore release, v2 (new baseline), 14 Dec 2026


**DEPLOYED (14 Dec 2026, evening):** the Explore deploy was done from `explore-rc3` (`efe54cad9214d570137b3344749d1b5b036cf7c4`); the VM is on branch `leapswitch-redesign` at `efe54cad`, Alembic `0083`. The next deploy is the Explore re-deploy from `explore-rc4` (section "NEXT" just below), then Scorer V2 (`sv2-rc4`, `2026-12-14-staging-deploy-guide-scorer-v2-v2.md`). The `sv2-rc3`/`gre-rc3`/`sv2-retire-rc2` chain named further down is superseded by `sv2-rc4`/`gre-rc4`/`sv2-retire-rc3` (15 Dec).

## UPDATE TO rc5 (code only, plus recreating postgres for `shm_size`), 15 Dec 2026

**Staging is past this guide** (it ran `sv2-rc4`, Alembic 0084, and `gre-rc4`, 0096, was being deployed on 15 Dec), so the Explore speed fix reaches staging through **`gre-rc5`**: follow the section "UPDATE TO rc5" at the top of `2026-12-14-staging-deploy-guide-gre-v2.md`. Do not check out `explore-rc5` or `sv2-rc5` on a VM that runs `gre-rc4`: they lack GRE, so the ancestor check prints `NOT contained`.

**Tag `explore-rc5`, commit `e95a1dd6670d38cd0daa126263d93d1c61f0fb5e`, Alembic head `0083` (no migration).** It is `explore-rc4` (`2d8fcb6c…`) + `explore-perf-rc4` (`c05f6ff65b064c3109b9379af00b2cc61ef7c0cc`, branch `fix/explore-metrics-perf`) + the source-watch registry fix `70675a2e` (branch `fix/rc4-source-watch-archive-host`). There was no text conflict. `explore-perf-rc4` changes only the back end and both `docker-compose.yml` files:
- an index-friendly J2 (`explore-metrics`) price loader with no parallel workers per pool;
- `explore_metrics.py --pool 'CATEGORY:PLAN'` to re-run named pools;
- `shm_size: 1gb` on the `postgres` service, which needs a postgres container **recreate** (`sudo docker compose up -d postgres`; the volume stays, never `down -v`), then a check that `/dev/shm` shows `1.0G`;
- a laptop-only synthetic data seeder.

No front-end change. Sv2 equivalent: `sv2-rc5` (`b4ce0be577b3b505a81fcfa9483d623385a3e714`, head 0084) = `sv2-rc4` + `explore-rc5`.

**Evidence on `explore-rc5` (15 Dec 2026, developer machine, WSL, Python 3.14, Node 20):** one head `0083`. **Migrations** on a fresh throw-away `postgres:16`: `upgrade 0071`, `0071 -> head`, `downgrade 0071`, `upgrade head`: all exit 0. **Back end** (391 files: `tests/services/explore` incl. the new `test_metrics_prices.py`, `admin`, `fund_page`, `analytics`, `source_watch`, `tests/api`, `tests/scripts` incl. `test_explore_metrics_failed.py` and `test_dump_wire_samples.py`, `test_migrations.py`, `test_admin_modules_wiring.py`): **6,868 passed, 4 failed, 34 skipped, 3 xfailed**: only the 3 known `test_admin_privacy` failures and the date-dependent `test_export_ca_fund_metrics.py::test_a_fresh_factsheet_figure_is_shown_as_the_screen_does` (fails on `explore-rc3` alone). The source-watch registry test now passes. Wire samples current. **Postgres-only** (39 files incl. the new `test_metrics_prices_pg.py`, migrated to head first): **348 passed, 0 failed.** **Front end** (`src/admin`, `src/features/explore`): 1,667 passed, 2 failed (known `watchlist`/`watchlist_held` golden byte checks); type check clean; oxlint 0 errors; `build:admin` exit 0. **Admin smoke:** 533 ok, 0 FAIL, plain and with `--blocklist`.

## NEXT: Explore re-deploy from `explore-rc4` (15 Dec 2026; code and front end only, no migration)

**Tag `explore-rc4` (branch `integration/explore-rc4`), commit `2d8fcb6c84dbff42b0156fae53368061c6b53c1d`, Alembic head `0083` (unchanged: no migration).** It is `explore-rc3` (`efe54cad…`, live) with three fix tags merged (no text conflict; each was cut from `explore-rc3`) plus one test-only commit:
- `admin-rc7` (`027225cc9f17ae62f5b76b4f6f26404b9cc1d08e`): every admin CSS class renamed from `ad-` to `ufa-` (ad blockers such as uBlock Origin, AdBlock Plus and Brave Shields apply EasyList, which hides `.ad-sidebar`, `.ad-card`, `.ad-btn`, `.ad-table` and more, so the admin side menu and pages vanished for anyone with a blocker), a working top search (pages, settings, fund houses, users), settings, users and Content & consents fixes, small admin back-end changes. Front end (admin bundle) and back end.
- `explore-data-rc4` (`a96347d3cf16e2684a1283caeceb470b6b08329f`): NSE index P/E for Nifty LargeMidcap 250 and Smallcap 250 (the 76 `VALUATION_ALERT`s of the 15 Dec record: the NSE endpoint names them differently), and a real reader for the holdings-history backfill (`--source bucket|public|both`; step 10 item 10 below). Back end only.
- `explore-history-rc4` (`fddd13e29717f0880647ba34b648d95f15b8debe`): an honest notice on funds with too little price history (`history_status` on short rows from the back end, `ShortHistoryNote` in the front end). Back end and front end.
- `2d8fcb6c`: `test_explore_data_rc4_pg.py` migrates its database to head in its fixture (in one run of every Postgres-only file it failed after `test_consent_trigger_postgres.py` left the database at base; test-only).

**Evidence on `explore-rc4` (15 Dec 2026, developer machine, WSL, Python 3.14, Node 20):** Alembic one head `0083`. **Migrations** on a fresh throw-away `postgres:16`: `upgrade 0071`, `0071 -> head` (0083), `downgrade 0071`, `upgrade head`: all exit 0. **Back end, the areas the three fixes touch** (384 files: `tests/services/explore`, `admin`, `fund_page`, `analytics`, `tests/api`, `tests/scripts` including `test_dump_wire_samples.py`, `test_migrations.py`, `test_admin_modules_wiring.py`; chunks of 20): **6,667 passed, 4 failed, 34 skipped, 3 xfailed.** The 4, none from this merge: the 3 known `test_admin_privacy` failures, and `tests/scripts/test_export_ca_fund_metrics.py::test_a_fresh_factsheet_figure_is_shown_as_the_screen_does`, which fails the same way on `explore-rc3` alone (date-dependent: its factsheet reference period is 30 Sep 2026). `test_wire_samples_are_current` passes (no sample regeneration needed). **Postgres-only** (every file that reads `TEST_DATABASE_URL`, 38 files, database migrated to head first): **342 passed, 0 failed** after the test-only commit (before it: 340 passed, the 2 new `test_explore_data_rc4_pg.py` tests failed on test order and passed alone). **Front end** (`src/admin`, `src/features/explore`; 178 files): 1,667 passed, 2 failed, both known (the `watchlist`/`watchlist_held` backend-golden byte checks); type check clean; oxlint 0 errors (87 warnings); `npm run build:admin` exit 0. **Admin smoke** (`node frontend/e2e/admin-smoke.mjs --dist dist-admin`, headless Chromium, every Owner page at 1280x720, 1920x1080 and 1024x768, top search, a setting change, the Vault consent path): **533 ok, 0 FAIL**; with `--blocklist easylist_general_hide.txt` (EasyList's cosmetic list applied as `display:none`): **533 ok, 0 FAIL**. **Known on this tag (found later, in the full back-end run on `gre-rc4`):** `tests/services/source_watch/test_source_watch_registry.py::test_every_outside_address_in_app_is_in_the_registry` fails on `explore-rc4` and `sv2-rc4` (passes on `explore-rc3`): `explore-data-rc4`'s backfill builds a synthetic `https://archive.invalid/<file>` only to reuse the file-name date parser (never fetched), and the registry's ignore list lacked it. Test-only, no runtime effect; fixed by `70675a2e` (branch `fix/rc4-source-watch-archive-host`), which is in `gre-rc4` and `sv2-retire-rc3`. The tags `explore-rc4`/`sv2-rc4` were already pushed and are not moved.

**Baseline:** the VM as the 15 Dec record left it: branch `leapswitch-redesign` at `explore-rc3` = `efe54cad9214d570137b3344749d1b5b036cf7c4`, Alembic `0083`. If Scorer V2 (or anything later) was already deployed, do NOT use this section: deploy `sv2-rc4` and the later rc4 tags instead (each contains `explore-rc4`; see `2026-12-14-manager-prompts-explore-scorer-v2.md`).

**Steps (use the main guide's commands with `TAG=explore-rc4`; skip what is marked skip):**
1. Step 2: the hash must equal `2d8fcb6c84dbff42b0156fae53368061c6b53c1d`; add `git merge-base --is-ancestor efe54cad9214d570137b3344749d1b5b036cf7c4 "$TAG^{commit}" && echo explore-rc3-contained` to the four ancestor lines; all five print.
2. Step 3 (read-only): expected HEAD `efe54cad…`, `0083 (head)`, `contained`. Skip the partition-count queries (0072 is already applied). Disk at least 10 GB free after `sudo docker builder prune -a -f`.
3. Step 4 backup: run it (cheap; the rollback point).
4. Step 5 with the bookmark `before-explore-rc4` instead of `before-explore`.
5. Step 6: no `.env` change at all (no new setting; `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` is already set). Root copy of `.env` as `/root/env.before-explore-rc4.<date>` only.
6. Step 7 build (tag the old image `before-explore-rc4`); one head, `0083`.
7. Step 7a: skip the rehearsal copy (no migration). Run the Postgres-only tests as written (migrate `mf_pgtests` to head first); all expected to pass, STOP on any failure (`test_explore_data_rc4_pg.py` is new in this tag).
8. Step 7b: skip (no migration); only confirm `alembic current` is `0083 (head)`.
9. Step 8 deploy as written (`deploy-redesign.sh --full`, then `npm run build:admin`, then recreate caddy, backend, worker).
10. Step 9, plus three new proofs: `grep -rl 'ufa-sidebar' frontend/dist-admin/assets | wc -l` at least 1; `grep -rlE '\.ad-(sidebar|main|content|card|btn|table|hint|ban)\b' frontend/dist-admin/assets | wc -l` must be `0`; the short-history notice: `grep -rl 'long-period returns and risk numbers are not shown yet' frontend/dist/assets | wc -l` at least 1 (the sentence lives in `frontend/src/features/explore/exploreCopy.ts`, `states.shortHistory`). Run each grep through the same `alpine` container pattern as step 9.
11. Step 10: only item 7's index part and item 10. Item 7: run `valuation-monthly` once by hand (`--dry-run` first, then on the owner's yes) and report whether the Nifty LargeMidcap 250 and Smallcap 250 `VALUATION_ALERT`s are gone. Item 10: the holdings-history backfill, now with a real reader (see item 10 below).
12. Step 11 crontab: no change expected (no new job); show `sudo crontab -l | grep -c '\$RUN'` (42) and change nothing.
13. Step 13 checks, and in Chrome **with an ad blocker on** (uBlock Origin or Brave Shields): the admin side menu, Today, Rules & settings and Content & consents are visible; the top search finds a page ("vault"), a setting key ("score") and a test user. A fund with under 60 price rows shows the short-history notice instead of empty charts.
**Rollback:** `git checkout -B "<VM_BRANCH>" before-explore-rc4` (= `explore-rc3`), the `.env` copy, `sudo docker tag leapswitch-backend:before-explore-rc4 leapswitch-backend:latest`, `deploy-redesign.sh`, recreate backend, worker, caddy, rebuild the admin bundle. No database step (no migration). Holdings-history rows committed by item 10 are reversed only with `--undo <run_id>`.
**Record:** `Docs/orchestration/<deploy day>-staging-deploy-record-explore-rc4.md`, same format as the 15 Dec record.
**Replaces `2026-12-08-staging-deploy-guide-explore.md` and its tag `explore-rc`. Do NOT deploy `explore-rc` (`9878e4b5`): it was cut before the debt fix rounds and the MF fix rounds, so checking it out on the VM would silently roll back the 26 debt fixes of `debt-rc2`/`debt-rc3` and the `mf-rc3`/`mf-rc4` fixes (admin never blank, Journal and Vault fixes, Caddy `no-cache` on page HTML).**

**FROZEN: tag `explore-rc3` (branch `integration/explore-rc3`), commit `efe54cad9214d570137b3344749d1b5b036cf7c4`.** Do NOT deploy `explore-rc2` (`95703755…`) any more: the VM now runs `mf-rc6`, which `explore-rc2` does not contain, so checking it out would roll back the `mf-rc5`/`mf-rc6` admin and SEBI-parser fixes. `explore-rc3` is `fix/explore-pg-fixes` (= `explore-rc2` plus the Postgres test-rig fixes and the fixed 0072 downgrade) with `mf-rc6` (`5ccea0535e995bf231bbac4fc1cb855a91a676bc`, which contains `mf-rc5`, `mf-rc4` and `debt-rc3`) merged on top (no text conflict), plus two commits: the short-query typo tie-break in Explore search (below) and the two admin wire samples regenerated after the merge (`admin_jobs.json`, `admin_settings.json`, which `mf-rc6` had built without Explore's six jobs and `explore.*` settings). The tag name is a variable: the manager confirms it with `git rev-parse explore-rc3` (step 2) and every later step uses `$TAG`. Run by the manager's Claude at the owner's go; the owner's QA follows. Read `deploy-guide-standing-lessons.md` first (lessons 1 to 19 apply; the ones that bite here are named in the steps).

**Tag status (14 Dec 2026, evening):** the annotated tag `explore-rc3` (`efe54cad9214d570137b3344749d1b5b036cf7c4`) was created and pushed after the tests in the evidence paragraph passed. It is the first of four tags deployed one after another, each containing the one before: `explore-rc3` (this guide), `sv2-rc3` (Scorer V2), `gre-rc3` (Gold and Real Estate), `sv2-retire-rc2` (V1 retirement, last). STOP at step 2 if the tag differs from this hash.

**Search typo fix (owner-approved, 14 Dec):** a 3 or 4 letter fund name typed with two neighbouring letters swapped (`danw` for Dawn) shares almost no trigrams with the real name, so it fell below funds that only matched the query's other words. For queries of up to three words, each word of 3 to 6 letters now gets a bounded Damerau-Levenshtein distance (a swap counts 1; at most 1 edit up to 4 letters, 2 for 5 or 6) that ranks near misses first among the fuzzy-only matches; exact, prefix and all-words matches rank exactly as before. On Postgres, swapped-letter spellings of those words (at most 12) are also matched in SQL, so a fund trigram similarity misses can still be found. SQLite keeps no fuzzy fallback. Code: `backend/app/services/explore/search.py`; unit tests `tests/services/explore/test_search_typo.py`. The two Postgres typo tests that failed on `explore-rc2` (`test_postgres_typos_in_first_five`, `test_x2_search_metrics_pg`) now pass unchanged.

**System:** the LeapSwitch VM behind `ls-redesign.unifolio.in` (lesson 14). Nothing is done on AWS in this release; SSH goes straight to `deploy@ls-redesign.unifolio.in` (no bastion).
**Baseline (what the VM runs now):** code at `mf-rc6` = `5ccea0535e995bf231bbac4fc1cb855a91a676bc` (branch `fix/admin-rc6`; contains `mf-rc5` = `2631f587…`, `mf-rc4` = `54811409…` and `debt-rc3` = `f2f42fe3…`), **Alembic `0071`**. Step 3 reads the truth:

| VM at step 3 | What to do |
|---|---|
| HEAD `5ccea053…`, Alembic `0071 (head)`, ancestor check prints `contained` | This guide as written. Migrations **0072 to 0083, twelve**. |
| Anything else (another HEAD, Alembic other than `0071`, or the ancestor check prints `NOT contained`) | **STOP** and tell the owner. A HEAD that `explore-rc3` does not contain means this deploy would remove code that is live. |

## One-screen summary
- **What:** Explore (search, fund page with nine tabs, categories, fund houses, screener, compare, stocks, watchlist, score card built but OFF), on top of everything already live (`debt-rc3`, `mf-rc3`, `mf-rc4`). Back end, front end, no new secret, no new required `.env` setting. One optional `.env` line: `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`.
- **Disk:** the backend rebuild needs about **10 GB free** (`deploy.sh` refuses under 10 GB; **never `--force`**). Recent deploys started under that (9.2 GB on 7 Dec, 10 GB on 4 Dec, 9 GB on the `mf-rc2` day): run `sudo docker builder prune -a -f` first (regenerable build cache only) and re-check `df -h /`. Do not delete images, volumes or the owner's files without the owner's yes per item.
- **Hard deadline:** migration 0072 creates the 2027 and 2028 price and transaction partitions; it must be on the VM **before 06:00 IST on 2 Jan 2027** (the first daily job that writes a 2027 date). If this release slips into late December, tell the owner at once.
- **Migrations (all additive):** 0072 2027 and 2028 price and transaction partitions (Postgres only; **hard deadline before 06:00 IST on 2 Jan 2027**); 0073 `scheme_holdings_history`; 0074 `sector_map`; 0075 `scheme_facts`; 0076 search columns on `schemes` plus the `pg_trgm` index; 0077 consent enum value; 0078 `explore_fund_metrics`; 0079 `fund_score_v2` (empty); 0080 `user_watchlist` plus five notification kinds; 0081 three valuation tables; 0082 `fund_news_items`; 0083 index on `user_watchlist(scheme_id)`.
- **New jobs (crontab):** `explore-nav-topup` (J1, 06:17), `explore-metrics` (J2, 06:45), `explore-freshness` (J4, 08:30), `valuation-monthly` (21st, 07:15), `scheme-facts-extract` (Sunday 03:00), `partition-guard-yearly` (December, 07:30). The three debt jobs are already installed (7 Dec).
- **Order that cannot change:** migrations before code; search-column backfill; price gap repair (X1-8); then set `explore.gap_repair_done`; only then J2 can run. J1 needs five nights of watching, so the guide ends with observation days.
- **Stays OFF:** `explore.score_visible` and every `explore.rank_visible.*` (Scorer V2 and the owner's sign-off switch them on, not this deploy). The methodology page shows nothing while the score is off.
- **Owner words needed (GATE steps):** backup, build, migrate, deploy, every public download (AMFI top-up, NSE P/E, price gap repair, fund-house files), crontab, the archive bucket.
- **Time window:** run step 7b outside 02:00 to 03:30 IST and 05:40 to 07:00 IST (a daily job holds locks then).

**Evidence on `explore-rc3` (14 Dec 2026, evening, developer machine, WSL, Python 3.14, Node 20):** Alembic: one linear chain, single head `0083`. **Full back-end suite** (without `tests/functional_postgres` and the `xlwt` file; 627 files run as parallel shards): **11,123 passed, 3 failed, 38 skipped, 4 xfailed**. The 3 are the known `test_admin_privacy` failures (`test_erasure_closes_only_after_cascade`, `test_delete_job_cascades_new_dependents_and_closes`, `test_erasure_completion_rolls_back_if_audit_fails`; they fail the same way on `mf-rc4` and on `explore-rc` alone). `test_dump_wire_samples::test_wire_samples_are_current` failed on the bare merge (stale `admin_jobs`/`admin_settings` samples) and passes after the regeneration commit; the 3 `test_factsheet_retention` order-dependent failures of `explore-rc2` did not occur. **Full front-end suite: 9,831 passed, 1 failed, 37 skipped (988 files)**; the one failure is the known date-wording scan flagging `VaultPage.tsx` (fails on `mf-rc4` alone); type check clean; oxlint 0 errors (83 warnings). The five other front-end failures listed for `explore-rc2` below did not occur. `test-run-job.sh` all ok; `test-deploy.sh` 85 passed, 1 failed (the known `STOCK_FUNDAMENTALS_ALERT bse_file_unusable` email case). **Postgres-only tests, every file that reads `TEST_DATABASE_URL` (37 files: all of `tests/functional_postgres` plus `test_migrations.py`, `test_search.py`, `test_admin_models.py`, `test_request_guard.py` and the three script tests), throw-away `postgres:16`, database migrated to head first: 340 passed, 0 failed, 0 errors, 0 skipped.** **Migrations on a fresh Postgres:** `upgrade 0071`, then `0071 -> head` (0083), then **the 0072 round trip `downgrade 0071` and `upgrade head` again: all exit 0.** The 0072 downgrade now works (commit `709466bd`: it detaches the partitions before dropping them).

**Earlier evidence on `explore-rc2` (integration run, 14 Dec 2026, developer machine; superseded):** Alembic: one linear chain, single head `0083` (parsed from `backend/alembic/versions`). Conflict files equal `gre-rc2`'s except the `SCORER_V2_ALERT` line (that belongs to `sv2-rc`). Full back-end suite (WSL, Python 3.14, without `tests/functional_postgres` and the `xlwt` file): **11,093 passed, 6 failed, 38 skipped, 4 xfailed**. The 6: `tests/services/admin/test_admin_privacy.py` (3: `test_erasure_closes_only_after_cascade`, `test_delete_job_cascades_new_dependents_and_closes`, `test_erasure_completion_rolls_back_if_audit_fails`), which fail the same way on `mf-rc4` and on `explore-rc` alone (not from the merge; they look date-dependent), and `test_factsheet_retention.py::test_save_failure_does_not_change_parse_result` (3 params), which pass when run alone (order-dependent). Full front-end suite: **9,845 passed, 6 failed** (988 files); type check clean; oxlint 0 errors (83 warnings). The 6: the `watchlist`/`watchlist_held` backend-golden byte checks (the two fixture copies already differ inside `explore-rc`), the Home and News golden-fixture checks (fail on `explore-rc` and on `mf-rc4` alone), the date-wording scan flagging `VaultPage.tsx` (fails on `mf-rc4` alone), and `SignInPage` focus (passes alone: timing under load). `deploy/leapswitch/tests/test-run-job.sh` all ok; `test-deploy.sh` 85 passed, 1 failed (`STOCK_FUNDAMENTALS_ALERT bse_file_unusable` email case), which fails the same way on `mf-rc4` and `gre-rc2`. **Postgres-only tests (`tests/functional_postgres`, throw-away `postgres:16` container on the laptop, fresh empty database): 14 failed, 54 passed, 29 errors on `explore-rc2`; the identical failing set (same names) on `explore-rc` alone; `mf-rc4` alone: 73 passed, 0 failed.** So the merge added no Postgres failure, but `explore-rc` brought them, and they are not "known". Causes seen: (a) 32 errors/failures `operator class "gin_trgm_ops" does not exist`: older tests build the whole model in a private schema without `public` on the search path, and Explore's model now carries a trigram index (test rig, not the app; pre-creating `pg_trgm` does not help because the per-test schema hides it); (b) **migration 0072's downgrade fails on Postgres**: `cannot drop table transactions_2028 because other objects depend on it` (FK `transaction_imports_transaction_id_transaction_date_fkey`), seen in the 0044/0046/0053/0018/0027/0045/0022 round-trip tests that step below 0072; (c) single failures in `test_mfc_quota_concurrency` (x3), `test_partitioning::test_household_members_one_self_row_per_user_on_postgres` (duplicate phone `+919000000001`), `test_x2_search_metrics_pg`, `test_explore_fund_metrics_pg` (trigram), not analysed further. **The tag was therefore NOT created on 14 Dec; see "Tag status" at the top.**

**Earlier evidence on `explore-rc` (developer machine, from handoffs 5 and 6):** integration gates X1 to X4 static checks passed on `35a86645` (306 back-end gate tests, 294 front-end gate tests, type check clean). After the Opus fixes (8 Dec, late) the owner waived the single full back-end and full front-end runs (decision 17): instead the Explore-scoped runs passed on the final commit: back end 1666 passed, 1 skipped (`tests/services/explore`, Explore and watchlist API tests, events, scripts); front end 2293 passed in 240 files (`src/features/explore`, `src/styles`, `src/lib`, `src/features/auth`, `src/components/info`) and type check clean. An earlier full front-end run on `batch/x4` before the Opus fixes: 9639 passed, 1 failed (the date-wording scan, since allowed for `exploreCopy.ts`). **So the full suites have not run on the final code: the manager runs the full back-end and front-end suites on the VM (step 7a and the front-end build step) and reports any failure outside Explore.** **Reviewed:** Codex reviews A to E, Sonnet G1 reviews per card, the final Opus review R1 to R4 (outcome: 53 findings, all High and the agreed Medium items fixed, the rest listed in `Docs/orchestration/2026-12-08-explore-opus-review-triage.md`). **Not verified:** the migrations and all Postgres-only tests on PostgreSQL (step 7a), anything on real data, the real browser, every timing target.

## Terminals

| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, curl from outside |
| V | SSH session on the VM: `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything else |
| V2 | A second SSH session on the VM | the memory sampler in step 10 item 5 only |
| B | Chrome on the manager's laptop, signed in to a test account | timings and the private-window checks |

Rules: one command at a time, show its output; stop at every STOP; GATE steps need the owner's yes; never print `.env` values or `DATABASE_URL`; never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked; every `docker compose run` or `exec` inside a piped script gets `</dev/null` (lesson 10). If SSH times out while HTTPS still answers, it is the CloudPe security-group allowlist for the laptop's public IP, not a VM fault (`2026-11-09-runbook-staging-network-and-access.md`, section 4); never click Detach on the VM's Networking tab. In each terminal start with `TAG=explore-rc3`.

## Step 1 (no person needed beforehand)
1. Confirm with the owner: this release reaches public websites from the VM (AMFI NAV file, NSE P/E archive, fund-house sites) and the owner has said go.
2. **Raw-file bucket (decision needed).** `scheme-facts-extract` and the raw-file archive do nothing when `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` is empty (the code logs "skipped: no document bucket configured"), and without them the Scheme Details tab and the new holdings history stay thin. CHECK: the bucket name, that it is private and exists, and that the existing `OBJECT_STORAGE_*` credentials can read, write and list it (the Vault bucket `unifolio-staging-vault` is a different bucket and must not be reused). The owner decides before the day; if not created, skip step 6 item 2 and say so in the record.
3. Ask the owner for the date and time window (see the summary).

## Step 2 (A): the tag
```bash
git fetch origin --tags --force && git rev-parse "$TAG^{commit}" && git ls-remote origin "refs/tags/$TAG" "refs/tags/$TAG^{}"
```
The hash must equal `efe54cad9214d570137b3344749d1b5b036cf7c4`. STOP if not. (`--force` on `fetch` only refreshes local tag copies; it never moves anything on origin.) Then prove the tag holds what is live:
```bash
git merge-base --is-ancestor 5ccea0535e995bf231bbac4fc1cb855a91a676bc "$TAG^{commit}" && echo mf-rc6-contained
git merge-base --is-ancestor 2631f587dd68c8ee10c8c12503a2f932177008ef "$TAG^{commit}" && echo mf-rc5-contained
git merge-base --is-ancestor 54811409cb96f41b7288886b953b28a2c44ee160 "$TAG^{commit}" && echo mf-rc4-contained
git merge-base --is-ancestor f2f42fe383e59a85a5bc840c12051e4ed19a4a49 "$TAG^{commit}" && echo debt-rc3-contained
```
All four lines must print. STOP if any is missing.

## Step 3 (V): pre-flight, read-only
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
df -h / | tail -1
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo crontab -l > ~/crontab.before-explore.$(date +%F); grep -c '\$RUN' ~/crontab.before-explore.*
cd /opt/unifolio-redesign && git fetch origin --tags --force && git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
```
Expected: HEAD `5ccea0535e995bf231bbac4fc1cb855a91a676bc` (`mf-rc6`); no status lines; `alembic current` is `0071 (head)`; the last line prints `contained`. Record the branch name printed by the first command as `<VM_BRANCH>` (CHECK: read it, do not assume; `fix/admin-rc6` and `leapswitch-redesign` are both possible), HEAD as `<baseline>` and the Alembic value as `<BASE_REV>` (`0071`); they are the rollback point. Any other HEAD, any other revision, or `NOT contained`: STOP (see the table above). **Disk (lesson 12):** `sudo docker builder prune -a -f`, then `df -h /`: at least 10 GB free before step 7 (the rebuild refuses under 10; never `--force`), and enough for the rehearsal copy in step 7a (database about 3.1 GB on 7 Dec). Under that: report, and free more only with the owner's yes per item.

Database checks for migrations 0072 and 0076 (Opus carry-overs from X0-1 and X1-1):
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\timing on" -c "SELECT count(*) FROM nav_history_default;" -c "SELECT count(*) FROM transactions_default;" -c "SELECT count(*) FROM pg_stat_activity WHERE state = '"'"'idle in transaction'"'"';" -c "SELECT count(*) FROM nav_history_default WHERE nav_date >= '"'"'2027-01-01'"'"';" -c "SELECT count(*) FROM transactions_default WHERE txn_date >= '"'"'2027-01-01'"'"';" -c "SELECT rolsuper FROM pg_roles WHERE rolname = current_user;" -c "SELECT count(*) FROM pg_available_extensions WHERE name = '"'"'pg_trgm'"'"';"' </dev/null
```
Expected: both default-partition counts return in about a minute at most (record the times: the migration scans them three times under a lock); idle-in-transaction `0`; the two 2027 counts `0` (the migration stops if the default partition already holds 2027 or 2028 rows); `rolsuper` `t` or the role is otherwise allowed to create extensions; `pg_trgm` `1`. CHECK: the date column names `nav_date` and `txn_date` in this query against the schema (if a column name errors, report it, read the model, and re-run; do not guess further). STOP on an idle-in-transaction session (wait, report) or any 2027 row (report: the owner decides).

## Step 4 (V): backup. GATE
`sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh < /dev/null; echo backup_exit=$?`, then list the bucket's `postgres/` prefix (lesson 1): today's dump with a non-zero size. Keep its name; it is the database rollback point.

## Step 5 (V): switch the code
```bash
cd /opt/unifolio-redesign && git fetch origin --tags --force
git merge-base --is-ancestor HEAD "$TAG^{commit}" && echo contained || echo 'NOT contained'
git branch -f before-explore HEAD && git rev-parse before-explore
git checkout -B "<VM_BRANCH>" "$TAG" && git rev-parse HEAD && git status --short
```
Only if the second line prints `contained` (STOP otherwise). **Why the ancestor check matters:** `git checkout -B` moves the branch to the tag whatever it pointed at before, so any live commit the tag does not contain would silently disappear from the VM. `contained` proves the tag holds the live `mf-rc6` code (and everything under it) plus Explore, so nothing live is rolled back. The `before-explore` branch is a local bookmark of the old HEAD for the rollback (it is never pushed). **Never** check out `explore-rc`, `explore-rc2` or `sv2-rc`/`sv2-rc2` (the old tags): they lack the `mf-rc5`/`mf-rc6` fixes. The printed hash must equal the one in step 2; no status lines.

## Step 6 (V): settings
1. Root-only copy of `.env`: `sudo cp -p "$(readlink -f deploy/leapswitch/.env)" /root/env.before-explore.$(date +%F)`. Confirm `sudo grep -c '^ENVIRONMENT=staging' deploy/leapswitch/.env` prints `1`.
2. **GATE (only if step 1 item 2 gave a bucket):** with `sudoedit`, add one line `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET=<bucket from step 1>`. Never print the file. CHECK: that the backend and worker containers receive `.env` through compose's `env_file` (the code reads `os.environ` directly); step 8's log check shows whether the setting took effect.
3. No other `.env` change: no new secret, no new required setting.
4. Explore's own settings live in Admin, Settings, and keep their defaults: `explore.score_visible`, `explore.rank_visible.home`, `.category`, `.screener`, `.compare`, `.fund_page` all false; `explore.gap_repair_done` false (set in step 10); `explore.backfill_min_depth` 60. The debt release's `risk_free.*`, `debt.*`, `scenario.*` settings already live on the VM are not touched, and the scenario flag stays off.

## Step 7 (V): build the back end. GATE
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
old=$(sudo docker image inspect -f '{{.Id}}' leapswitch-backend:latest); sudo docker tag "$old" leapswitch-backend:before-explore
sudo docker compose build backend </dev/null; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null
```
Expected: `build_exit=0` and one head, `0083`. The image runs Python 3.12: a 3.14-only call fails here but not on a laptop, so every new job is run once by hand in step 10 and step 11.

## Step 7a (V): rehearse on a copy, then the Postgres-only tests. GATE
Two throw-away databases. **Never point a test at the staging database** (`DB_NAME` in `.env`). Check `df -h /` and the database size first; STOP if the copy would leave under 5 GB free.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" mf_rehearsal && pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" mf_rehearsal' </dev/null; echo copy_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic upgrade head </dev/null; echo up_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic downgrade <BASE_REV> </dev/null; echo down_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_rehearsal backend alembic upgrade head </dev/null; echo up2_exit=$?
```
Expected: all four exits `0` (substitute `<BASE_REV>` = `0071`). Record the time of the first `upgrade` (0072 scans the default partitions). If it fails with "canceling statement due to lock timeout", re-run: nothing was created (5-second lock timeout in 0072). A "Cannot create partitions ... holds N rows" error: STOP. On the copy, also confirm 2027 rows land in the right partition:
```bash
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d mf_rehearsal -c "SELECT tableoid::regclass, count(*) FROM nav_history WHERE nav_date >= '"'"'2027-01-01'"'"' GROUP BY 1;"' </dev/null
```
Expected: no rows now (no 2027 data yet); the partition list is checked by `test_x0_partitions_pg.py` below.

**Postgres-only tests (the manager runs these; the image holds no tests, so they are mounted).** Lesson 7 and 11 apply.
```bash
sudo docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" mf_pgtests' </dev/null
sudo docker compose run --rm -T -e DB_NAME=mf_pgtests -e ENVIRONMENT=development \
  -v /opt/unifolio-redesign/backend/tests:/app/tests:ro -v /opt/unifolio-redesign/backend/pytest.ini:/app/pytest.ini:ro -v /opt/unifolio-redesign/Docs:/Docs:ro \
  backend sh -c 'TEST_DATABASE_URL="$DATABASE_URL" python -m pytest tests/functional_postgres -q -p no:cacheprovider' </dev/null; echo pytest_exit=$?
sudo docker compose run --rm -T -e DB_NAME=mf_pgtests -e ENVIRONMENT=development \
  -v /opt/unifolio-redesign/backend/tests:/app/tests:ro -v /opt/unifolio-redesign/backend/pytest.ini:/app/pytest.ini:ro -v /opt/unifolio-redesign/Docs:/Docs:ro \
  backend sh -c 'TEST_DATABASE_URL="$DATABASE_URL" python -m pytest tests/services/explore/test_search.py::test_postgres_typos_in_first_five tests/services/explore/test_x2_search.py -q -p no:cacheprovider' </dev/null; echo pytest2_exit=$?
```
The first command runs every file in `tests/functional_postgres`, including the Explore ones: `test_x0_partitions_pg.py` (0072), `test_x1_scheme_search_columns.py` and `test_search_index_pg.py` (0076 and the trigram index), `test_x1_nav_topup_pg.py` (J1), `test_explore_fund_metrics_pg.py`, `test_x2_search_metrics_pg.py` and `test_metrics_job_pg.py` (J2), `test_x2_list_gaps_pg.py`, `test_explore_watchlist_pg.py` (0080, 0083), `test_x4_valuation_tables_pg.py` (0081), `test_explore_fit_consent.py` (0077), and the debt ones (`test_debt_p1_columns_pg.py`, `test_debt_p3_migration.py`, `test_tbill_load_pg.py`) and older ones. The second runs the trigram typo test and the thirty-name search test. Never print `DATABASE_URL`. Report counts and every failing name. The `Docs` mount is there because some tests read fixtures under `/Docs/CAS Files/synthetic/` (7 Dec debt record). The 4 Dec failures (`security_account` seed, concurrent-swap lock test) were fixed in `mf-rc2` and did not occur on 7 Dec (73 passed). **Migrate `mf_pgtests` to head before the two pytest commands** (some files, for example `test_search_index_pg.py`, read the migrated `transactions` table and fail on an empty database): `sudo docker compose run --rm -T -e DB_NAME=mf_pgtests backend alembic upgrade head </dev/null; echo pgtests_migrate_exit=$?`. **Expect every test to pass:** on `explore-rc3` all 340 tests of the 37 Postgres-only files passed on the developer machine (evidence above); the 14 failures and 29 errors seen on `explore-rc2` were the test rig and the 0072 downgrade, both fixed in this tag, and the two typo tests now pass. Any failure: STOP and report its name. **The rehearsal downgrade (`alembic downgrade 0071`) is now expected to succeed** (the 0072 downgrade detaches the partitions before dropping them; proven on a fresh Postgres on 14 Dec, evening). It still refuses to drop a 2027 or 2028 partition that holds rows (none exist before 1 Jan 2027). If `down_exit` is non-zero: STOP, report the message, the owner decides. **STOP** on any other failure or on tests skipped for "Postgres unavailable"; a file clearly missing from the mount: report, the owner decides; a test not present in the tag: say so, do not invent one.
Drop both databases (exact names only):
```bash
sudo docker compose exec -T postgres sh -c 'dropdb -U "$POSTGRES_USER" mf_rehearsal; dropdb -U "$POSTGRES_USER" mf_pgtests' </dev/null
```

## Step 7b (V): migrate staging, migrations before code. GATE
Only inside the time window (summary). Then:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend alembic upgrade head </dev/null; echo migrate_exit=$?
sudo docker compose run --rm -T backend alembic current </dev/null
sudo docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT inhrelid::regclass FROM pg_inherits WHERE inhparent IN ('"'"'nav_history'"'"'::regclass, '"'"'transactions'"'"'::regclass) ORDER BY 1;"' </dev/null
```
Expected: `migrate_exit=0`; current `0083 (head)`; the partition list includes `nav_history_2027`, `nav_history_2028`, `transactions_2027`, `transactions_2028`. A failed migration: report, do not retry (except the lock-timeout case above).
Then the **2027 row test**: ask the owner for the yes, then in one transaction insert one throw-away row dated 2027-06-30 into `nav_history` for any existing `scheme_id`, show which partition it landed in, and `ROLLBACK`. CHECK: the exact column list of `nav_history` (read it with `\d nav_history` first); do not commit the row.

## Step 8 (V): deploy. GATE
Detached (lesson 1):
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'nohup sh ./scripts/deploy-redesign.sh --full > /tmp/explore-deploy.log 2>&1; echo $? > /tmp/explore-deploy.exit' &
```
`/tmp/explore-deploy.exit` must contain `0`. Then the admin site and the proxy:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker run --rm -v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c "npm run build:admin"
ls -l ../../frontend/dist-admin/admin.html
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null
```
Read `sudo docker compose logs --tail 40 backend </dev/null` and report any "Refusing to start" line. The front-end build runs inside `deploy-redesign.sh --full`; a build error stops it (the `npm run build` check of the orchestrator is this).

## Step 9 (V): front-end text proof
Search **all** built files (lesson 2). Each must be found in at least one:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
for s in 'Type at least 2 letters to search' 'Explore at a glance' 'Key numbers against similar funds' 'Compare selected'; do printf '%s: ' "$s"; sudo docker run --rm -v "$(pwd)/../../frontend/dist:/d:ro" alpine sh -c "grep -rl \"$s\" /d/assets | wc -l"; done
```
Each count is at least 1. Wording differs in the build: report the nearest wording's count, the owner judges.

## Step 10 (V): new data, in this order. GATE each
Public downloads need the owner's yes first. Every script runs the way cron runs it where a job exists (lesson 15).
1. **Search columns backfill** (idempotent): `sudo docker compose run --rm -T backend python scripts/backfill_scheme_search_columns.py </dev/null; echo exit=$?`. Expect exit 0. CHECK: the script prints no count; confirm afterwards with `SELECT count(*) FILTER (WHERE search_key IS NULL), count(*) FROM schemes WHERE is_active;` through `psql` (first number should be 0 or only inactive-looking rows; report it).
2. **Price top-up J1 once** (reads AMFI once): `sudo ./scripts/run-job.sh explore-nav-topup scripts/jobs/explore_nav_topup.py </dev/null; echo exit=$?`. Expect 0 and an `ok` record in Admin, Jobs. (`run-job.sh` needs the registry; if it refuses before the crontab is installed, do step 11 first for this line and come back.)
3. **X1-8 gap repair, dry run then the real run** (public downloads, one request at a time; expect about 128 funds listed, 128 stale diversified-equity Growth rows were counted on 3 Dec):
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend python scripts/jobs/backfill_scheme_nav_history.py --dry-run </dev/null | tail -5
sudo sh -c 'nohup docker compose run --rm -T backend python scripts/jobs/backfill_scheme_nav_history.py > /tmp/gap-repair.log 2>&1 </dev/null; echo $? > /tmp/gap-repair.exit' &
```
Show the "Needs backfill: N" line first; run only after the yes. When `/tmp/gap-repair.exit` exists it must contain `0`; the last log line reads "complete, X/Y schemes backfilled". Re-run the dry run: it should list far fewer or none. **Then, and only then,** the owner (or the manager on the owner's word) sets `explore.gap_repair_done` to true in Admin, Settings. J2 refuses to start while it is false.
4. **Stored-results rebuild:** `sudo docker compose run --rm -T backend python scripts/run_analytics_recompute.py --all </dev/null`. Expect `failed 0`.
5. **J2 once, timed, with memory sampled.** In V2 start the sampler first: `while true; do sudo docker stats --no-stream --format '{{.Name}} {{.MemUsage}}'; sleep 10; done | tee ~/j2-mem.log`. In V:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
time sudo ./scripts/run-job.sh explore-metrics scripts/jobs/explore_metrics.py </dev/null; echo j2_exit=$?
```
Targets: under 15 minutes and under 1 GB peak (the plan's own numbers; X3 adds the similar-funds step, record the total). Stop the sampler; the peak is the highest `MemUsage` of the container that ran the job (CHECK: the run container's name in the sampler output; `compose run` names it `leapswitch-backend-run-...`). Admin, Jobs shows an `ok` record. A refusal line `EXPLORE_METRICS_ALERT refused=...` means gap repair or fresh prices are missing: do not force it. A failed pool night writes its own failed row (owner decision 7): confirm by reading Admin, Jobs.
6. **J4 once:** `sudo ./scripts/run-job.sh explore-freshness scripts/jobs/explore_freshness_check.py </dev/null; echo exit=$?` Expect 0.
7. **Valuation: P/E backfill dry run (public NSE downloads; NSE depth is unverified).** `sudo docker compose run --rm -T backend python scripts/backfill_stock_pe.py --dry-run --months 3 </dev/null`. Show the output (months the reader could not read are reported, nothing is invented). Then the owner's yes for `--commit --months 36` (no undo: the upserts are shared with the monthly job); report the coverage by month. Then `valuation-monthly` once by hand: `sudo ./scripts/run-job.sh valuation-monthly scripts/jobs/valuation_monthly.py --dry-run </dev/null` first (a dry run with funds but no staged stock rows can still raise the `stock_pe_file_missing` alert: known), then without `--dry-run` on the owner's yes. Check one real month against a published NSE value by hand and report fund P/E coverage counts (under 60% shows no fund P/E, by design).
8. **News:** the existing `refresh_news.py` job also fills `fund_news_items` (migration 0082). Run its dry run first, then live: CHECK: the dry-run flag and the registry name of the news job (read `crontab.leapswitch` for the `refresh_news.py` line), then check two real funds' News tab and that the Home news feed is unchanged.
9. **Raw files and scheme facts (only if the bucket was set):** run the next monthly or the daily portfolio-disclosure job once (`portfolio-disclosures-daily`, public downloads, the owner's yes) and show one raw file under the bucket's prefix; then `sudo ./scripts/run-job.sh scheme-facts-extract scripts/jobs/scheme_facts_extract.py </dev/null; echo exit=$?`. Hand-check 5 funds' Scheme Details (exit load, minimum SIP, benchmark) against the fund house's own factsheet: the extractor was tested only on fixtures, real text mostly has no colon after the label (X0 carry-over e). Report the extracted count and the five comparisons.
10. **36-month holdings history backfill.** **From `explore-rc4` on (15 Dec), the reader is wired; use this paragraph, not the old one after it.** The script takes `--source bucket|public|both` (default `bucket`): `bucket` reads the raw files the daily disclosure job kept in `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` (`portfolio-disclosures/<amc>/<yyyy-mm>/`; the bucket has only existed since 14 Dec, so it holds little history yet); `public` downloads the fund house's own monthly files through the daily job's locator for each old month (only files dated in that month), with `--pace-seconds` (default 2) before every request; `both` tries the bucket first, then the site. Files go through the daily job's own parser, matcher and sum check; months every disclosing fund already holds are not fetched. **The owner has approved downloading up to 36 months from fund-house sites, subject to rate limits.** Rules: **one fund house at a time; a dry run for each house first; pace 2 s (`--pace-seconds 2`, never lower); never inside 02:00 to 03:30 IST or 05:40 to 07:00 IST** (nightly jobs and the disclosure job). Per house: `sudo docker compose run --rm -T backend python scripts/backfill_holdings_history.py --amc <key> --months 36 --source both --pace-seconds 2 --dry-run </dev/null`. Read the JSON: `reader_configured` must be `true` and `source` `both`; a `source_unavailable` list (for example "bucket: PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET is not set") must be reported. Show the months found and the funds matched; on the owner's yes the same command with `--commit` instead of `--dry-run`; keep the printed `run_id` in the record (`--undo <run_id>` reverses that run; commits are all-or-nothing per run). Then the next house. A house that answers 403/429 or keeps failing: stop that house, report it, move on only on the owner's word (the 15 Dec record lists 8 houses whose sites already refuse the daily job, for example WhiteOak 403). CHECK: the `--amc` keys (the daily job's registry keys; read `--help` or the registry, do not guess). **Old text (`explore-rc3`, kept for the record):** Dry run per fund house: `sudo docker compose run --rm -T backend python scripts/backfill_holdings_history.py --amc <key> --months 36 --dry-run </dev/null`. **Read the JSON's `reader_configured` first:** as written, the script run from the command line uses an unconfigured reader and reports `reader_configured: false` and status `no_archive` (X0 carry-over g and i). CHECK: whether the final tag wires the AMC archive intake; if `reader_configured` is `false`, STOP this item, report it, and record "holdings history backfill not run: reader not wired" in the record. When configured: dry run one house, the owner's yes, `--commit`, then the printed `run_id` kept in the record (`--undo <run_id>` reverses it), then the next house.
11. **Sector map proposal:** `sudo docker compose run --rm -T backend python scripts/propose_sector_map.py --output /tmp/sector-map-proposal.csv </dev/null` (read-only, writes a file). The owner reviews the CSV before anything is applied. CHECK: where the approved mapping is applied (the script only exports; the table is edited through Admin, Reference data per `services/admin/reference.py`).

## Step 11 (V): crontab. GATE
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.explore
diff ~/crontab.before-explore.* ~/crontab.explore
```
Show the diff. It must add exactly these six lines (the three debt lines `tbill-series-daily`, `classify-funds-daily`, `peer-median-daily` are already installed and must stay): `explore-nav-topup` (`17 6 * * *`), `explore-metrics` (`45 6 * * *`), `explore-freshness` (`30 8 * * *`), `valuation-monthly` (`15 7 21 * *`), `scheme-facts-extract` (`0 3 * * 0`), `partition-guard-yearly` (`30 7 * 12 *`); STOP if a line present before is gone. After the yes: `sudo crontab ~/crontab.explore && sudo crontab -l | grep -c '\$RUN'` (the earlier count plus six). Install before the next 06:17 slot or expect "did not start" emails (lesson 15c). Then run **each new wrapped job once by hand the way cron runs it** and show its Admin record (lesson 15a): the three not already run in step 10 are `partition-guard-yearly` (`sudo ./scripts/run-job.sh partition-guard-yearly scripts/jobs/partition_guard.py </dev/null`; outside December it should find the 2027 and 2028 partitions present and stay quiet) and `scheme-facts-extract` and `valuation-monthly` if skipped earlier. The next morning check the 01:00 backup record (lesson 15d) and the 06:17, 06:45, 08:30 records.

## Step 12: observation days (after the deploy, no downtime)
- **J1:** five nights with an `ok` record and the newest stored price date equal to AMFI's date (read from Admin, Jobs and `max(nav_date)`). If a night is missed, report it: X3-6 (a second gap repair) is built only if J1 is seen to miss nights.
- **J2:** five nights `ok`; each run's duration and, on the first night, memory; the `explore-freshness` record `ok` each morning (an `EXPLORE_METRICS_ALERT` or `FUND_MANAGER_ALERT amc=Explore` email names the problem).
- **21st of the month, 07:15 IST:** the first scheduled `valuation-monthly` run; the owner may ask to retune the day once real NSE file timing is seen.
- **First Sunday 03:00:** `scheme-facts-extract` record.
- **Partitions:** `partition-guard-yearly` is quiet in December because the partitions exist; if it emails, act before 06:00 IST on 2 Jan 2027.

## Step 13: checks
Terminal A:
```bash
curl -s -o /dev/null -w 'site=%{http_code}\n' https://ls-redesign.unifolio.in/
curl -s -o /dev/null -w 'api=%{http_code}\n' https://ls-staging-api.unifolio.in/health
curl -s -o /dev/null -w 'admin=%{http_code}\n' https://admin.unifolio.in/
curl -s -o /dev/null -w 'old=%{http_code}\n' https://ls-staging.unifolio.in/
curl -s -o /dev/null --max-time 8 -w 'direct=%{http_code}\n' http://ls-redesign.unifolio.in:8000/health
curl -s -o /dev/null -w 'explore_no_login=%{http_code}\n' https://ls-staging-api.unifolio.in/explore/search?q=ab
```
Expected: the first four `200`; `direct` `000`; `explore_no_login` is `401` (every Explore route needs a login; CHECK: if it answers 200, STOP and report). `ls-staging` shares this back end: check it still signs in and shows holdings.
Terminal V: `sudo docker compose logs --tail 80 backend </dev/null | grep -ci 'traceback'` should be `0`.

**Timings (Terminal B, Chrome DevTools, Network, "Waiting for server response"; signed in to a test account that has a portfolio, after step 10 item 5):**
| What | Target | How |
|---|---|---|
| Category page list (`/explore/categories/<key>/funds`) | under 300 ms | three loads of the largest category, report the median |
| Cold fund page (first open of a fund not opened before, empty cache): `overview`, `calc-series`, `portfolio-fit` and the first tab's sections | report each; the owner judges | one never-opened fund, one held fund |
| Held-set check on the search and summary calls | under 50 ms (X1-3 target) | CHECK: the X1-3 measurement compares `held_scheme_ids` with `compute_holdings` for one large household; the handoff gives no script for the VM, so report the `search` request time with and without the held fund instead and say which |
| `GET /explore/home` | under 100 ms, else add the 5-minute in-process cache (X2 carry-over e) | five loads |
| Search `/explore/search?q=` after typing 2 letters | report | five queries |

## Step 14: the owner and the manager, by hand, in Chrome (light and dark), test family with synthetic statements
**Private-window checks** (a new account with no upload, then an account with one imported statement): sign in, Explore is in the sidebar; search; open a never-held fund (no "You already hold this fund", no fit card without consent); open a held fund; open `/explore/watchlist`; open `/explore/methodology` (the score is OFF, so the route shows nothing or not-found).

| ID | Where | What you should see | Result |
|---|---|---|---|
| EX-01 | Search, 30 real fund names (owner supplies the list; CHECK: the committed `backend/tests/services/explore/fixtures/scheme_names.csv` is the test's invented-name sample, not the real list) | The expected fund among the first five; typos, `dir`, `cumulative`, `reg` spellings still find it; two plans of one fund collapse to one row | |
| EX-02 | A held fund, then a not-held fund | "You already hold this fund" (held) or the fit card (not held, after the consent line); the consent text is the approved one | |
| EX-03 | Fund page, nine tabs | Overview, Portfolio, Performance, Risk, AUM and Flows, Expenses, Fund Manager, News, Scheme Details show data or a stated reason; no blank panel; no rank, score or report-card rank anywhere | |
| EX-04 | Performance tab | Growth of Rs 10,000, Returns table, rolling stats, scenarios card below them; the SIP and lumpsum calculator moves in under 50 ms with no extra request | |
| EX-05 | Portfolio tab | Month picker greys months we do not hold with the reason; holdings changes; sectors and rotation; stock names link to the stock page | |
| EX-06 | Category page and fund-house page | Seven groups on Explore home; lists open under 300 ms; the same fund shows the same 3-year return in the list and on its fund page | |
| EX-07 | Screener and Compare | Filters apply; compare tray holds up to 3; Top 10 weight and Manager rows present; "Compare selected (n of 3)" on the watchlist | |
| EX-08 | Stock page (from a holdings row) | Funds holding the stock, eight columns, no sorting | |
| EX-09 | Watchlist | Add and remove a fund as a second account; the first account's list is not visible; a second remove does nothing (204) | |
| EX-10 | A fund with under 3 years of prices | "Too new" or a stated reason, never a number from too few points | |
| EX-11 | Risk, Expenses, Manager, News | Terms have the approved one-line tips (R-squared, volatility as decided 8 Dec); expense history table; the manager card has no photo or LinkedIn; news matched to the fund (noise check on real headlines, owner judges) | |
| EX-12 | Home | Existing Home numbers unchanged for an equity-only family; Home Explore sections per decision (portfolio card unchanged) | |
| EX-13 | Admin, Jobs | The six new jobs listed with `ok` records; a failed night would show its own row | |
| EX-14 | Admin, Settings | The `explore.*` flags all off except `gap_repair_done` on | |
| EX-15 | The old site `ls-staging.unifolio.in` | Signs in, holdings unchanged | |

**Hand spot-checks on real or synthetic data (owner-set pass or fail):**
1. **X1, ten households' overlap.** Ten test families: the "how this fund fits your portfolio" overlap for a chosen fund equals the hand calculation (the household's look-through weights against the fund's holdings; method in the X1-4 handoff `2026-12-07-explore-h1-5-fit-handoff.md`). CHECK: which ten households exist on staging (the synthetic CAS set in `Docs/CAS Files/synthetic/pdfs/` is the source); the developer-machine gate used the fixture set, so report the families you used.
2. **X2, 20 funds and the seven-group mapping.** Pick 20 funds across categories: each list row's values (return, risk, cost, size) equal the same fund's page. Then check every SEBI category sits in the group approved on 7 Dec (`2026-12-07-explore-od4-od6-drafts-for-owner.md`: Retirement and Children's in Hybrid; debt index funds and debt ETFs in Index & ETFs; foreign-index ETFs in International).
3. **Search sample** (EX-01), **P/E month check** (step 10 item 7), **Scheme Details five-fund check** (step 10 item 9).

## Owner-only items
- **Methodology text:** the owner reads `backend/app/content/explore_score_methodology.md` once (decision 10, 8 Dec) and signs off; counsel reads the band words before the commercial launch. It stays hidden while `explore.score_visible` is false.
- **Consent text:** the owner publishes the fit card's consent text where the app reads it (Admin, Content, Consent texts: the Vault consent publishing from the MF release is a separate pending item in `2026-11-19-combined-qa-checklist.md`). CHECK: whether Explore's `explore_portfolio_fit` consent needs a published version in Admin or ships as seed text.
- Turning on `explore.score_visible` or any `explore.rank_visible.*`: Scorer V2's release and the owner's sign-off; not this deploy.
- The raw-file bucket choice (step 1), the real search names (EX-01), the sector-map CSV review, and every public-download yes.

## Known open items (not bugs; tell testers)
From handoff 6 section 3 and the earlier handoffs:
- ScoreCard: a malformed change value shows "unchanged" (should show nothing). Low.
- Stock-name links render "Coming soon" until the stock route is live; verify it is live on staging (the route `/explore/stocks/:isin` is wired in this build).
- Watchlist star is not in search rows (a listbox option cannot hold a second control).
- OverlapChip has no integration mount in its packet (X1-19).
- Three oxlint `only-export-components` warnings (RowLimitedData, MonthPicker, SearchGroups).
- Growth chart has no category line (no stored series; the legend says "Not available yet.").
- Category median tile shows a dash (S14 decision); in-list search on category pages is deferred.
- J2: `cat_rank` can disagree with J2's `cat_size`; `stale_vs_pool` shares the `flags` column with Scorer flags; per-pool re-scan cost. Low.
- Stock page: out-of-range `?page` shows the empty state with no pager. Watchlist: a busy row uses `disabled`, the per-star error repeats. Compare: `Link` not `AppLink` in the tray. News matching by house plus manager is broad by design. Valuation: a dry run with funds but no staged stock rows still alerts `stock_pe_file_missing`.
- The watchlist ships WITHOUT "what changed" lines and without the manager-change alert (owner decision 18a: they were built from other households' events; to be rebuilt from reference data later). The 0080 downgrade deletes watchlist rows.
- AMC notices and addenda are a hand-entered list later (no feed). Tax rates are not shown on Scheme Details (S20).
- Fund-house archive coverage: 10 houses need a monthly hand import and 5 have no factsheet (Priority 1 in `DEFERRED_FEATURES.md`), so holdings history and scheme facts are thin for them.
- The holdings-history backfill has no fund-house intake wired on `explore-rc3`; `explore-rc4` wires it (`--source bucket|public|both`, step 10 item 10).
- Opus-review fixes (merged in the final tag): stale-benchmark Overview crash (glance, growth, returns), fund-size unit on the Overview tile, member scope on lists, J2 and news failure alerts, freshness check, IST dates in list routes, Scorer flags hidden with the score switch, screener `size_min` bound, AUM-flows screen-reader table, search keyboard fixes, compare-tray logout clearing and focus, Fit overlay and green-label tokens. Left as known (owner decisions 18c to 18h and the triage doc): S25 glance differences (no day-change headline, empty sub-lines, calculator tile at the bottom), fund-house search rows inert, calculator copy-link/journal/What-If actions not shown, `/explore/search` placeholder page, unapproved pager words. **Measure on the VM (performance, not yet seen on real data):** J2 run time and memory; a cold Overview and Risk tab for the largest category; a 100-fund watchlist; cold fund page (Performance and Portfolio panels fetch while hidden); compare tray names call. Fix only if over budget (category page 300 ms, held set 50 ms).

## Rollback (only on the owner's yes)
Code: `cd /opt/unifolio-redesign && git checkout -B "<VM_BRANCH>" <baseline>` (`<baseline>` is `5ccea053…`, `mf-rc6`, from step 3, also kept as the local branch `before-explore` in step 5: rolling back to it keeps the debt and MF fixes; never to `explore-rc`, `explore-rc2`, `debt-rc`, `mf-rc2` or `mf-rc4`), restore `.env` from step 6's copy, `sudo docker tag leapswitch-backend:before-explore leapswitch-backend:latest` (the backend image the VM runs today), `cd deploy/leapswitch && sudo sh ./scripts/deploy-redesign.sh && sudo docker compose up -d --force-recreate backend worker caddy </dev/null`, reinstall `~/crontab.before-explore.*`. The migrations are additive, so the older code runs on the new schema; do nothing to the database unless asked.
Database, only if a downgrade is asked: step down in steps, never blind. 0083 to 0081 drop an index and tables (the valuation and news tables lose their data); **0080's downgrade deletes the five watchlist notification kinds' deliveries, notifications and preferences and drops `user_watchlist` (loses watchlist rows)**; 0072's downgrade refuses to drop a partition that holds rows (after the first 2027 day, partitions stay); on an empty-partition database it now works (fixed in this tag, proven on a fresh Postgres), but after 1 Jan 2027 treat going below 0072 as restore-only; never go below `0071` (the debt release's migrations are live and older than this release). When in doubt restore step 4's dump instead, which loses everything entered since. The owner decides. Switch the Explore data off first by leaving the flags as they are: the front end hides unready tabs.

## Record (filled by the executing Claude)
Date and time, baseline and new HEAD, Alembic before and after, timing of the 0072 default-partition counts and of the rehearsal upgrade, Postgres test counts and failing names, deploy exit, bucket decision, search-column backfill count, gap repair "Needs backfill" before and after, `explore.gap_repair_done` set by whom and when, J1, J2 (duration, peak memory), J4 records, P/E dry-run months and coverage, holdings-history backfill status and run ids, sector-map CSV, the new crontab diff, timings table, check outputs, ATTENTION emails, anything that differed, the owner's QA and spot-check results.

## Prompt for the manager's Claude
Copy this block whole (the same text is in `2026-12-14-manager-prompts-explore-scorer-v2.md`).

```text
You are the manager's Claude. Deploy the Unifolio Explore release (v2, new baseline) to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=explore-rc3. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse explore-rc3^{commit}`. The commit must equal efe54cad9214d570137b3344749d1b5b036cf7c4. If it differs, STOP and tell me. Do NOT use the old tags explore-rc (9878e4b5) or explore-rc2 (95703755): they lack the mf-rc5/mf-rc6 fixes that are live.
VM baseline: code at mf-rc6 = 5ccea0535e995bf231bbac4fc1cb855a91a676bc (contains mf-rc5, mf-rc4 and debt-rc3), Alembic 0071. This deploy runs migrations 0072 to 0083; the new head is 0083. If step 3 shows anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-explore (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-explore-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md (lessons 1 to 19). Do not use the older 2026-12-08 Explore guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every step marked GATE, ask me and wait for my clear yes before running it. Every public download (AMFI, NSE, fund-house files) needs my yes first. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests (step 7a) yourself, on the VM, as the guide says (migrate the test database to head first); all are expected to pass, so STOP on any failure. Put </dev/null on every docker compose run or exec. Use `docker compose run --rm -T`, never `exec`, for app code. Disk: prune the Docker build cache first (`sudo docker builder prune -a -f`); the rebuild needs about 10 GB free; never use --force; anything else freed only with my yes per item. Run each new job once by hand the way cron runs it and show its Admin record. Install the crontab only after showing the diff and getting my yes.
Time window: run the migration step outside 02:00 to 03:30 IST and 05:40 to 07:00 IST. The 2027 partitions (migration 0072) must exist before 06:00 IST on 2 Jan 2027.
Where the guide says CHECK, do not guess: read the code or the VM, tell me what you found, and wait if it changes the plan. Where it says TO BE FILLED, tell me; do not invent.
Keep explore.score_visible and every explore.rank_visible.* OFF. Set explore.gap_repair_done to true only after the price gap repair finished with exit 0 and I said so.
When done, write the deploy record as Docs/orchestration/2026-12-xx-staging-deploy-record-explore.md in the format of 2026-12-04-staging-deploy-record-mf-release.md: what ran, every result, what differed from the guide, what was not checked. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```
