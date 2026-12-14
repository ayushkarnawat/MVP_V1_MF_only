# Manager prompts: Explore, Scorer V2, Gold and Real Estate, V1 retirement on the new staging baseline (14 Dec 2026, evening)

Four prompts for the manager's Claude, run strictly in this order, one deploy at a time. Each tag contains the one before it and the code the VM runs at that moment, so no deploy can roll back a live fix. Start a prompt only after the previous deploy's record shows the VM at the "Alembic after" value of the row above.

| # | Release | Tag (variable) | Commit | Guide | VM baseline before | Alembic after |
|---|---|---|---|---|---|---|
| 1 | Explore (DONE, deployed) | `TAG=explore-rc3` | `efe54cad9214d570137b3344749d1b5b036cf7c4` | `Docs/orchestration/2026-12-14-staging-deploy-guide-explore-v2.md` | `mf-rc6` `5ccea053…` (contains `mf-rc5`, `mf-rc4`, `debt-rc3`), Alembic `0071` | `0083` |
| 2 | Scorer V2 | `TAG=sv2-rc3` | `db8bc1ac0613f7fa9624adc17a0f3962b09c26d3` | `Docs/orchestration/2026-12-14-staging-deploy-guide-scorer-v2-v2.md` | `explore-rc3` `efe54cad…`, Alembic `0083` | `0084` |
| 3 | Gold and Real Estate | `TAG=gre-rc3` | `68530f846c8307db5a6954e925f68ec73651650a` | `Docs/orchestration/2026-12-14-staging-deploy-guide-gre-v2.md` | `sv2-rc3` `db8bc1ac…`, Alembic `0084` | `0096` |
| 4 | V1 retirement (last) | `TAG=sv2-retire-rc2` | `4a02b5ac454e398d30ec03de3accc7be51189e42` | `Docs/orchestration/2026-12-14-staging-deploy-guide-retire-v1.md` | `gre-rc3` `68530f84…`, Alembic `0096` | `0097` |

**Tag status (14 Dec 2026, evening):** all four annotated tags were created and pushed after their tests (evidence in each guide). STOP at step 2 of any guide if a tag differs from the hash above.

**Never deploy** the superseded tags: `explore-rc`, `explore-rc2`, `sv2-rc`, `sv2-rc2`, `sv2-retire-rc`, `gre-rc`, `gre-rc2`. Each lacks fixes that are live (or, for `sv2-retire-rc`, its migration 0085 collides with `0085_gre_spine`).

**Common rule in every guide (step 5):** before `git checkout -B "<VM_BRANCH>" "$TAG"`, the manager proves `git merge-base --is-ancestor HEAD "$TAG^{commit}"` prints `contained` and keeps the old HEAD as a local bookmark branch (`before-explore`, `before-sv2`, `before-gre`, `before-retire`). `checkout -B` moves the branch whatever it held, so without that check a live commit could vanish silently.

## 1. Explore

**DONE (14 Dec 2026): deployed from `explore-rc3` (`efe54cad`); the VM is on branch `leapswitch-redesign` at `efe54cad`, Alembic `0083`. Kept for the record only; do not run it again. Start with prompt 2.**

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

## 2. Scorer V2 (after Explore)

```text
You are the manager's Claude. Deploy the Unifolio Scorer V2 release (the monthly fund score) to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=sv2-rc3. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse sv2-rc3^{commit}`. The commit must equal db8bc1ac0613f7fa9624adc17a0f3962b09c26d3. If it differs, STOP and tell me. Do NOT use the old tags sv2-rc (56265869), sv2-rc2 (013c25e0) or sv2-retire-rc (76a0db91): they lack fixes that are live.
VM baseline: the Explore deploy is done, so the VM's branch leapswitch-redesign is at explore-rc3 = efe54cad9214d570137b3344749d1b5b036cf7c4 and Alembic is 0083. This deploy runs one migration, 0084; the new head is 0084. If step 3 shows anything else (for example Alembic 0071: Explore not deployed yet), or the ancestor check does not print "contained", STOP and ask me before anything else. Before `git checkout -B`, keep the old HEAD as the local branch before-sv2 (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-scorer-v2-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Do not use the older 2026-12-09 Scorer guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every step marked GATE, ask me and wait for my clear yes before running it. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests (step 7a) yourself on this laptop against a throw-away Postgres, as the guide says; STOP on any failure. Put </dev/null on every docker compose run or exec. Use `docker compose run --rm -T`, never `exec`, for app code. Disk: prune the Docker build cache first (`sudo docker builder prune -a -f`); the rebuild needs about 10 GB free; never use --force; anything else freed only with my yes per item.
Time window: run the migration step outside 02:00 to 03:30 IST and 05:40 to 07:00 IST. The 2027 partitions from the Explore release must already exist (they must be there before 06:00 IST on 2 Jan 2027).
Where the guide says CHECK, do not guess: read the code or the VM, tell me what you found, and wait if it changes the plan. Where it says <FILL>, tell me; do not invent.
Keep explore.score_visible OFF until step 13 and set it only after my yes. In step 12 and 13 I (the owner) am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each check before moving on.
The V1 retirement is NOT part of this deploy: it comes last, after Gold and Real Estate, with sv2-retire-rc2 and its own guide. Never deploy sv2-retire-rc.
When done, write the deploy record as Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-scorer-v2.md in the format of 2026-12-04-staging-deploy-record-mf-release.md: what ran, every result, what differed from the guide, what was not checked. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 3. Gold and Real Estate (after Scorer V2)

```text
You are the manager's Claude. Deploy the Unifolio Gold and Real Estate (GRE) release to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=gre-rc3. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse gre-rc3^{commit}`. The commit must equal 68530f846c8307db5a6954e925f68ec73651650a. If the tag is missing or differs, STOP and tell me. Do NOT use the old tags gre-rc (30f00c1e) or gre-rc2 (c1ccd87d): they lack fixes that are live.
VM baseline: the Scorer V2 deploy done, so code at sv2-rc3 = db8bc1ac0613f7fa9624adc17a0f3962b09c26d3 and Alembic 0084. This deploy runs migrations 0085 to 0096; the new head is 0096. If step 3 shows Alembic 0083 (Scorer V2 not deployed yet), 0085 or anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-gre (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-gre-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Do not use the older 2026-12-11 GRE guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every GATE ask me and wait for my clear yes. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Put </dev/null on every docker compose run or exec; use `docker compose run --rm -T`, never `exec`, for app code that needs the database. Disk: prune the Docker build cache first; never use --force.
THE IMAGE MUST BE REBUILT (step 7) and /app/data must hold four files before any alembic upgrade (migration 0090 reads data/stamp_duty_rules.json).
Run the Postgres-only tests yourself on this laptop against a throw-away Postgres (step 7b). Run the one-off loaders in step 10 only after my yes for each. The V1 retirement is not part of this deploy (it has its own guide and comes last); never deploy the old sv2-retire-rc tag.
The features stay OFF for everyone except the account I name in step 12; I publish the consent text myself. Where the guide says TO CONFIRM, read the code or the VM, tell me, and wait if it changes the plan. In steps 12 and 13 I am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each row before moving on.
When finished, write Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-gre.md as the guide says (the real date, not 2026-12-11) and report what differed. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 4. V1 retirement (last, after Gold and Real Estate passed)

```text
You are the manager's Claude. Deploy the Unifolio V1 scorer retirement to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS. This drops the old fund_scores table for good: the only way back is restoring the backup taken in step 4.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=sv2-retire-rc2. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse sv2-retire-rc2^{commit}`. The commit must equal 4a02b5ac454e398d30ec03de3accc7be51189e42. If it differs, STOP and tell me. NEVER use the old tag sv2-retire-rc (76a0db91): it lacks live code and its migration 0085 collides with 0085_gre_spine.
VM baseline: the GRE deploy done and its checks passed, so code at gre-rc3 = 68530f846c8307db5a6954e925f68ec73651650a and Alembic 0096. This deploy runs one migration, 0097 (drops fund_scores); the new head is 0097. If step 3 shows anything else, or the ancestor check does not print "contained", STOP and ask me. Before `git checkout -B`, keep the old HEAD as the local branch before-retire (step 5).
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-retire-v1.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md.

Step 1: ask me, in the guide's words, for an explicit yes before anything else; without it, stop. Step 4: take a fresh backup and show it listed in the bucket with a non-zero size before any change; without it, STOP. Follow the guide step by step, one command at a time, showing each output. Stop at every STOP. At every GATE ask me and wait for my clear yes. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh unless I say so. Never point a test at the staging database. Put </dev/null on every docker compose run or exec; use `docker compose run --rm -T` for app code. Disk: prune the Docker build cache first; never use --force. Run the migration outside 02:00 to 03:30 IST and 05:40 to 07:00 IST.
Rollback is a restore of the step-4 dump (database first, then the code at before-retire), never an alembic downgrade. Where the guide says CHECK, do not guess: read the code or the VM and tell me.
When done, write Docs/orchestration/<deploy day as YYYY-MM-DD>-staging-deploy-record-retire-v1.md as the guide says. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```
