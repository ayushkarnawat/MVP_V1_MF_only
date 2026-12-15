# Manager prompts: Explore, Scorer V2, Gold and Real Estate, V1 retirement on the new staging baseline (14 Dec 2026, evening; rc4 chain 15 Dec)

Prompts for the manager's Claude (1 is done; 1b, 2, 3, 4 remain), run strictly in this order, one deploy at a time. Each tag contains the one before it and the code the VM runs at that moment, so no deploy can roll back a live fix. Start a prompt only after the previous deploy's record shows the VM at the "Alembic after" value of the row above.

| # | Release | Tag (variable) | Commit | Guide | VM baseline before | Alembic after |
|---|---|---|---|---|---|---|
| 1 | Explore (DONE, deployed 14 Dec) | `TAG=explore-rc3` | `efe54cad9214d570137b3344749d1b5b036cf7c4` | `Docs/orchestration/2026-12-14-staging-deploy-guide-explore-v2.md` | `mf-rc6` `5ccea053…` (contains `mf-rc5`, `mf-rc4`, `debt-rc3`), Alembic `0071` | `0083` |
| 1b | Explore re-deploy: three fixes (code and front end, no migration) | `TAG=explore-rc4` | `2d8fcb6c84dbff42b0156fae53368061c6b53c1d` | same guide, section "NEXT: Explore re-deploy from `explore-rc4`" | `explore-rc3` `efe54cad…`, Alembic `0083` | `0083` (unchanged) |
| 2 | Scorer V2 | `TAG=sv2-rc4` | `c39e440d5a35bfb11d09d06d3b18ffae946840b3` | `Docs/orchestration/2026-12-14-staging-deploy-guide-scorer-v2-v2.md` | `explore-rc4` `2d8fcb6c…`, Alembic `0083` | `0084` |
| 3 | Gold and Real Estate | `TAG=gre-rc4` | `9a80f9b4ad3961c649ca22f02ead585e400be31b` | `Docs/orchestration/2026-12-14-staging-deploy-guide-gre-v2.md` | `sv2-rc4` `c39e440d…`, Alembic `0084` | `0096` |
| 3b | GRE update to rc5 (code only, postgres recreate for `shm_size`) | `TAG=gre-rc5` | `3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9` | `Docs/orchestration/2026-12-14-staging-deploy-guide-gre-v2.md`, section "UPDATE TO rc5" | `gre-rc4` `9a80f9b4…`, Alembic `0096` | `0096` (unchanged) |
| 4 | V1 retirement (last) | `TAG=sv2-retire-rc4` | `5c0510f52639ec45959b4d959ed73ee5bf97b764` | `Docs/orchestration/2026-12-14-staging-deploy-guide-retire-v1.md` | `gre-rc5` `3eb5297f…`, Alembic `0096` | `0097` |

**Tag status (15 Dec 2026):** the rc4 chain (`explore-rc4`, `sv2-rc4`, `gre-rc4`, `sv2-retire-rc3`) was built on 15 Dec: each is the previous rc3/rc2 tag with the tag above it merged in, and each was created and pushed after its tests (evidence in each guide). `explore-rc4` = `explore-rc3` + `admin-rc7` (admin `ad-` to `ufa-` class rename so ad blockers no longer hide the admin; admin search, settings, users, content fixes) + `explore-data-rc4` (NSE index P/E names for LargeMidcap 250 and Smallcap 250; holdings-history backfill reader `--source bucket|public|both`) + `explore-history-rc4` (short-history notice). STOP at step 2 of any guide if a tag differs from the hash above.

**rc5 chain (15 Dec, later):** `explore-perf-rc4` (`c05f6ff6…`: J2 speed fix, `--pool`, Postgres `shm_size: 1gb`) was merged into the chain: `explore-rc5` (`e95a1dd6670d38cd0daa126263d93d1c61f0fb5e`, 0083), `sv2-rc5` (`b4ce0be577b3b505a81fcfa9483d623385a3e714`, 0084), `gre-rc5` (`3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9`, 0096, also contains `gre-notices-rc4` `2fea02ef…`: RBI SGB notice parser fix and `SGB_NOTICE_ALERT`), `sv2-retire-rc4` (`5c0510f52639ec45959b4d959ed73ee5bf97b764`, 0097); all code-only on top of their rc4 parents, no conflict. Staging ran `sv2-rc4` and was getting `gre-rc4` on 15 Dec, so the next step is prompt 3b, then prompt 4. Prompts 1b and 2 are kept for the record (done or superseded). `sv2-retire-rc3` is superseded by `sv2-retire-rc4`.

**If Scorer V2 is deployed before the Explore re-deploy:** allowed only on the owner's word: `sv2-rc4` contains `explore-rc4`, so the three fixes arrive with it; then also run the Explore guide's "NEXT" items 10, 11 and 13 afterwards (front-end proofs, index P/E re-run, holdings-history backfill, ad-blocker check).

**Never deploy** the superseded tags: `explore-rc`, `explore-rc2`, `sv2-rc`, `sv2-rc2`, `sv2-rc3`, `sv2-retire-rc`, `sv2-retire-rc2`, `gre-rc`, `gre-rc2`, `gre-rc3` (and `explore-rc3` again, now that `explore-rc4` exists). Each lacks fixes that are live or about to be (or, for `sv2-retire-rc`, its migration 0085 collides with `0085_gre_spine`). The previous chain (`sv2-rc3` `db8bc1ac…`, `gre-rc3` `68530f84…`, `sv2-retire-rc2` `4a02b5ac…`) is kept on origin for the record only.

**Common rule in every guide (step 5):** before `git checkout -B "<VM_BRANCH>" "$TAG"`, the manager proves `git merge-base --is-ancestor HEAD "$TAG^{commit}"` prints `contained` and keeps the old HEAD as a local bookmark branch (`before-explore`, `before-explore-rc4`, `before-sv2`, `before-gre`, `before-retire`). `checkout -B` moves the branch whatever it held, so without that check a live commit could vanish silently.

## 1. Explore

**DONE (14 Dec 2026): deployed from `explore-rc3` (`efe54cad`); the VM is on branch `leapswitch-redesign` at `efe54cad`, Alembic `0083`. Kept for the record only; do not run it again. Start with prompt 1b.**

```text
You are the manager's Claude. Deploy the Unifolio Explore release to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=explore-rc3. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse explore-rc3^{commit}`. The commit must equal efe54cad9214d570137b3344749d1b5b036cf7c4. If it differs, STOP and tell me. Do NOT use the old tags explore-rc (9878e4b5) or explore-rc2 (95703755): they lack the mf-rc5/mf-rc6 fixes that are live.
VM baseline: code at mf-rc6 = 5ccea0535e995bf231bbac4fc1cb855a91a676bc (contains mf-rc5, mf-rc4 and debt-rc3), Alembic 0071. This deploy runs migrations 0072 to 0083; the new head is 0083. If step 3 shows anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-explore (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-explore-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md (lessons 1 to 19). Do not use the older 2026-12-08 Explore guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every step marked GATE, ask me and wait for my clear yes before running it. Every public download (AMFI, NSE, fund-house files) needs my yes first. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests (step 7a) yourself, on the VM, as the guide says (migrate the test database to head first); all are expected to pass, so STOP on any failure. Put </dev/null on every docker compose run or exec. Use `docker compose run --rm -T`, never `exec`, for app code. Disk: prune the Docker build cache first (`sudo docker builder prune -a -f`); the rebuild needs about 10 GB free; never use --force; anything else freed only with my yes per item. Run each new job once by hand the way cron runs it and show its Admin record. Install the crontab only after showing the diff and getting my yes.
Time window: run the migration step outside 02:00 to 03:30 IST and 05:40 to 07:00 IST. The 2027 partitions (migration 0072) must exist before 06:00 IST on 2 Jan 2027.
Where the guide says CHECK, do not guess: read the code or the VM, tell me what you found, and wait if it changes the plan. Where it says TO BE FILLED, tell me; do not invent.
Keep explore.score_visible and every explore.rank_visible.* OFF. Set explore.gap_repair_done to true only after the price gap repair finished with exit 0 and I said so.
When done, write the deploy record as Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-explore.md in the format of 2026-12-04-staging-deploy-record-mf-release.md: what ran, every result, what differed from the guide, what was not checked. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 1b. Explore re-deploy from explore-rc4 (three fixes; no migration)

```text
You are the manager's Claude. Re-deploy the Unifolio Explore release with three fixes (tag explore-rc4) to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Code and front end only; no migration. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=explore-rc4. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse explore-rc4^{commit}`. The commit must equal 2d8fcb6c84dbff42b0156fae53368061c6b53c1d. If it differs, STOP and tell me.
VM baseline: code at explore-rc3 = efe54cad9214d570137b3344749d1b5b036cf7c4 on branch leapswitch-redesign, Alembic 0083. Alembic stays 0083 (no migration). If step 3 shows anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-explore-rc4.
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-explore-v2.md, section "NEXT: Explore re-deploy from explore-rc4" (it says which main steps to run and which to skip). Read that section and the steps it names, then Docs/orchestration/deploy-guide-standing-lessons.md.

Follow the section step by step, one command at a time, showing each output. Stop at every STOP. At every GATE ask me and wait for my clear yes. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests on the VM as step 7a says (migrate the test database to head first); STOP on any failure. Put </dev/null on every docker compose run or exec; use `docker compose run --rm -T` for app code. Disk: prune the Docker build cache first; never use --force. No .env change and no crontab change.
Holdings-history backfill (step 10 item 10): I approved downloading up to 36 months from fund-house sites, subject to rate limits. One fund house at a time, a dry run for each house first (show me), pace 2 seconds (--pace-seconds 2), never inside 02:00 to 03:30 IST or 05:40 to 07:00 IST; commit a house only after my yes for it, and keep every run_id in the record. A house that refuses (403, 429): stop that house and tell me.
Where the guide says CHECK, do not guess: read the code or the VM and tell me. With me in Chrome, check the admin site with an ad blocker on (side menu, Today, Rules & settings, Content & consents visible; the top search works) and a fund with little price history (the short-history notice).
When done, write Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-explore-rc4.md in the format of the 15 Dec Explore record. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 2. Scorer V2 (after the Explore re-deploy)

```text
You are the manager's Claude. Deploy the Unifolio Scorer V2 release (the monthly fund score) to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=sv2-rc4. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse sv2-rc4^{commit}`. The commit must equal c39e440d5a35bfb11d09d06d3b18ffae946840b3. If it differs, STOP and tell me. Do NOT use the old tags sv2-rc (56265869), sv2-rc2 (013c25e0), sv2-rc3 (db8bc1ac) or sv2-retire-rc (76a0db91): they lack fixes that are live.
VM baseline: the Explore re-deploy is done, so the VM's branch leapswitch-redesign is at explore-rc4 = 2d8fcb6c84dbff42b0156fae53368061c6b53c1d and Alembic is 0083. This deploy runs one migration, 0084; the new head is 0084. If step 3 shows anything else (for example HEAD efe54cad = explore-rc3: the Explore re-deploy not done yet), or the ancestor check does not print "contained", STOP and ask me before anything else. Before `git checkout -B`, keep the old HEAD as the local branch before-sv2 (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-scorer-v2-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Do not use the older 2026-12-09 Scorer guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every step marked GATE, ask me and wait for my clear yes before running it. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests (step 7a) yourself on this laptop against a throw-away Postgres, as the guide says; STOP on any failure. Put </dev/null on every docker compose run or exec. Use `docker compose run --rm -T`, never `exec`, for app code. Disk: prune the Docker build cache first (`sudo docker builder prune -a -f`); the rebuild needs about 10 GB free; never use --force; anything else freed only with my yes per item.
Time window: run the migration step outside 02:00 to 03:30 IST and 05:40 to 07:00 IST. The 2027 partitions from the Explore release must already exist (they must be there before 06:00 IST on 2 Jan 2027).
Where the guide says CHECK, do not guess: read the code or the VM, tell me what you found, and wait if it changes the plan. Where it says <FILL>, tell me; do not invent.
Keep explore.score_visible OFF until step 13 and set it only after my yes. In step 12 and 13 I (the owner) am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each check before moving on.
The V1 retirement is NOT part of this deploy: it comes last, after Gold and Real Estate, with sv2-retire-rc3 and its own guide. Never deploy sv2-retire-rc or sv2-retire-rc2.
When done, write the deploy record as Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-scorer-v2.md in the format of 2026-12-04-staging-deploy-record-mf-release.md: what ran, every result, what differed from the guide, what was not checked. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 3. Gold and Real Estate (after Scorer V2)

```text
You are the manager's Claude. Deploy the Unifolio Gold and Real Estate (GRE) release to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=gre-rc4. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse gre-rc4^{commit}`. The commit must equal 9a80f9b4ad3961c649ca22f02ead585e400be31b. If the tag is missing or differs, STOP and tell me. Do NOT use the old tags gre-rc (30f00c1e), gre-rc2 (c1ccd87d) or gre-rc3 (68530f84): they lack fixes that are live.
VM baseline: the Scorer V2 deploy done, so code at sv2-rc4 = c39e440d5a35bfb11d09d06d3b18ffae946840b3 and Alembic 0084. This deploy runs migrations 0085 to 0096; the new head is 0096. If step 3 shows Alembic 0083 (Scorer V2 not deployed yet), 0085 or anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-gre (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-gre-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Do not use the older 2026-12-11 GRE guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every GATE ask me and wait for my clear yes. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Put </dev/null on every docker compose run or exec; use `docker compose run --rm -T`, never `exec`, for app code that needs the database. Disk: prune the Docker build cache first; never use --force.
THE IMAGE MUST BE REBUILT (step 7) and /app/data must hold four files before any alembic upgrade (migration 0090 reads data/stamp_duty_rules.json).
Run the Postgres-only tests yourself on this laptop against a throw-away Postgres (step 7b). Run the one-off loaders in step 10 only after my yes for each. The V1 retirement is not part of this deploy (it has its own guide and comes last); never deploy the old sv2-retire-rc or sv2-retire-rc2 tags.
The features stay OFF for everyone except the account I name in step 12; I publish the consent text myself. Where the guide says TO CONFIRM, read the code or the VM, tell me, and wait if it changes the plan. In steps 12 and 13 I am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each row before moving on.
When finished, write Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-gre.md as the guide says (the real date, not 2026-12-11) and report what differed. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 3b. GRE update to rc5 (after the gre-rc4 deploy record exists)

```text
You are the manager's Claude. Update the LeapSwitch staging VM behind ls-redesign.unifolio.in from gre-rc4 to gre-rc5: code only (no migration), plus recreating the postgres container so its shm_size of 1 GB takes effect. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=gre-rc5. Confirm it with `git fetch origin --tags --force && git rev-parse gre-rc5^{commit}`. The commit must equal 3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9. If it differs, STOP and tell me.
VM baseline: gre-rc4 = 9a80f9b4ad3961c649ca22f02ead585e400be31b, Alembic 0096; Alembic stays 0096. If step 3 shows anything else, or the ancestor check does not print "contained", STOP and ask me. Keep the old HEAD as the local branch before-gre-rc5.
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-gre-v2.md, section "UPDATE TO rc5" (it says which main steps to run or skip). Read it and the steps it names, then Docs/orchestration/deploy-guide-standing-lessons.md.

One command at a time, showing each output. Stop at every STOP; at every GATE ask me and wait for my clear yes (backup, build, postgres recreate, deploy, the J2 run, the one sgb-notices-weekly run by hand). Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh, rollback.sh, `docker compose down -v` or the synthetic seeder (scripts/perf/seed_explore_synthetic.py) on the VM. Never point a test at the staging database; run the Postgres-only tests on this laptop against a throw-away Postgres. Put </dev/null on every docker compose run or exec. Recreate postgres outside 02:00 to 03:30 IST and 05:40 to 07:00 IST with no job running, and show /dev/shm before (64M) and after (1.0G).
When done, write Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-gre-rc5.md. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 4. V1 retirement (last, after Gold and Real Estate and its rc5 update passed)

```text
You are the manager's Claude. Deploy the Unifolio V1 scorer retirement to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS. This drops the old fund_scores table for good: the only way back is restoring the backup taken in step 4.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=sv2-retire-rc4. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse sv2-retire-rc4^{commit}`. The commit must equal 5c0510f52639ec45959b4d959ed73ee5bf97b764. If it differs, STOP and tell me. NEVER use the old tag sv2-retire-rc (76a0db91): it lacks live code and its migration 0085 collides with 0085_gre_spine; nor sv2-retire-rc2 (4a02b5ac) or sv2-retire-rc3 (113803cc): they lack later fixes.
VM baseline: the GRE deploy and its rc5 update done and checked, so code at gre-rc5 = 3eb5297fbddaa306884ba6ebc4b7ea7bbb2176e9 and Alembic 0096. This deploy runs one migration, 0097 (drops fund_scores); the new head is 0097. If step 3 shows anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-retire (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-retire-v1.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md.

Step 1: ask me, in the guide's words, for an explicit yes before anything else; without it, stop. Step 4: take a fresh backup and show it listed in the bucket with a non-zero size before any change; without it, STOP. Follow the guide step by step, one command at a time, showing each output. Stop at every STOP. At every GATE ask me and wait for my clear yes. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh unless I say so. Never point a test at the staging database. Put </dev/null on every docker compose run or exec; use `docker compose run --rm -T` for app code. Disk: prune the Docker build cache first; never use --force. Run the migration outside 02:00 to 03:30 IST and 05:40 to 07:00 IST.
Rollback is a restore of the step-4 dump (database first, then the code at before-retire), never an alembic downgrade. Where the guide says CHECK, do not guess: read the code or the VM and tell me.
When done, write Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-retire-v1.md as the guide says. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```
