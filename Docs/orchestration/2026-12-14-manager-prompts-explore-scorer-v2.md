# Manager prompts: Explore v2 and Scorer V2 v2 on the new staging baseline (14 Dec 2026)

Two prompts for the manager's Claude, in order. Run the Scorer prompt only after the Explore deploy record shows the VM at Alembic `0083`.

| Release | Tag (variable) | Commit | Guide | VM baseline before | Alembic after |
|---|---|---|---|---|---|
| Explore v2 | `TAG=explore-rc2` | `9570375566f6f3de3b5e1c8bac66a002482577ab` | `Docs/orchestration/2026-12-14-staging-deploy-guide-explore-v2.md` | `mf-rc4` `54811409…` (contains `debt-rc3`), Alembic `0071` | `0083` |
| Scorer V2 v2 | `TAG=sv2-rc2` | `013c25e07fff30d6f896f130e7edc39b27d3c9f8` | `Docs/orchestration/2026-12-14-staging-deploy-guide-scorer-v2-v2.md` | `explore-rc2` `95703755…`, Alembic `0083` | `0084` |

**Tag status (14 Dec 2026, updated):** the annotated tags `explore-rc2` (9570375566f6f3de3b5e1c8bac66a002482577ab) and `sv2-rc2` (013c25e07fff30d6f896f130e7edc39b27d3c9f8) were created and pushed by the orchestrator after the integration run. The Postgres-only failures below are inherited from `explore-rc` (same names), not from the merge, and are accepted as known by this tagging; the 0072 downgrade failure means do not rely on a downgrade rehearsal past 0072. STOP at step 2 if a tag differs from these hashes.

The old tags `explore-rc`, `sv2-rc` and `sv2-retire-rc` must not be deployed: they lack the debt-rc2/debt-rc3 and mf-rc3/mf-rc4 fixes that are live on the VM.

## 1. Explore v2

```text
You are the manager's Claude. Deploy the Unifolio Explore release (v2, new baseline) to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=explore-rc2. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse explore-rc2^{commit}`. The commit must equal 9570375566f6f3de3b5e1c8bac66a002482577ab. If it differs, STOP and tell me. Do NOT use the old tag explore-rc (9878e4b5): it lacks the debt-rc2/debt-rc3 and mf-rc3/mf-rc4 fixes that are live.
VM baseline: code at mf-rc4 = 54811409cb96f41b7288886b953b28a2c44ee160 (contains debt-rc3 = f2f42fe383e59a85a5bc840c12051e4ed19a4a49), Alembic 0071. This deploy runs migrations 0072 to 0083; the new head is 0083. If step 3 shows anything else, or the ancestor check does not print "contained", STOP and ask me.
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-explore-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md (lessons 1 to 19). Do not use the older 2026-12-08 Explore guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every step marked GATE, ask me and wait for my clear yes before running it. Every public download (AMFI, NSE, fund-house files) needs my yes first. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests (step 7a) yourself, on the VM, as the guide says; STOP on any failure not named as known. Put </dev/null on every docker compose run or exec. Use `docker compose run --rm -T`, never `exec`, for app code. Disk: prune the Docker build cache first (`sudo docker builder prune -a -f`); the rebuild needs about 10 GB free; never use --force; anything else freed only with my yes per item. Run each new job once by hand the way cron runs it and show its Admin record. Install the crontab only after showing the diff and getting my yes.
Time window: run the migration step outside 02:00 to 03:30 IST and 05:40 to 07:00 IST. The 2027 partitions (migration 0072) must exist before 06:00 IST on 2 Jan 2027.
Where the guide says CHECK, do not guess: read the code or the VM, tell me what you found, and wait if it changes the plan. Where it says TO BE FILLED, tell me; do not invent.
Keep explore.score_visible and every explore.rank_visible.* OFF. Set explore.gap_repair_done to true only after the price gap repair finished with exit 0 and I said so.
When done, write the deploy record as Docs/orchestration/2026-12-xx-staging-deploy-record-explore.md in the format of 2026-12-04-staging-deploy-record-mf-release.md: what ran, every result, what differed from the guide, what was not checked. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```

## 2. Scorer V2 v2 (after Explore v2)

```text
You are the manager's Claude. Deploy the Unifolio Scorer V2 release (the monthly fund score, v2 on the new baseline) to the LeapSwitch staging VM behind ls-redesign.unifolio.in. Nothing is done on AWS.

Project folder to open: the unifolio repo on this laptop (WSL), then fetch tags.
Tag: TAG=sv2-rc2. The tag is a variable: confirm it with `git fetch origin --tags --force && git rev-parse sv2-rc2^{commit}`. The commit must equal 013c25e07fff30d6f896f130e7edc39b27d3c9f8. If it differs, STOP and tell me. Do NOT use the old tags sv2-rc (56265869) or sv2-retire-rc (76a0db91): they lack the debt-rc2/debt-rc3 and mf-rc3/mf-rc4 fixes that are live.
VM baseline: the Explore v2 deploy done, so code at explore-rc2 = 9570375566f6f3de3b5e1c8bac66a002482577ab and Alembic 0083. This deploy runs one migration, 0084; the new head is 0084. If step 3 shows anything else (for example Alembic 0071: Explore v2 not deployed yet), or the ancestor check does not print "contained", STOP and ask me before anything else.
Guide: Docs/orchestration/2026-12-14-staging-deploy-guide-scorer-v2-v2.md. Read it in full, then Docs/orchestration/deploy-guide-standing-lessons.md. Do not use the older 2026-12-09 Scorer guide.

Follow the guide step by step, in order, one command at a time, showing each output. Stop at every STOP. At every step marked GATE, ask me and wait for my clear yes before running it. Never print .env values or DATABASE_URL. Never run clean-db.sh, restore.sh or rollback.sh. Never point a test at the staging database. Run the Postgres-only tests (step 7a) yourself on this laptop against a throw-away Postgres, as the guide says; STOP on any failure. Put </dev/null on every docker compose run or exec. Use `docker compose run --rm -T`, never `exec`, for app code. Disk: prune the Docker build cache first (`sudo docker builder prune -a -f`); the rebuild needs about 10 GB free; never use --force; anything else freed only with my yes per item.
Time window: run the migration step outside 02:00 to 03:30 IST and 05:40 to 07:00 IST. The 2027 partitions from the Explore release must already exist (they must be there before 06:00 IST on 2 Jan 2027).
Where the guide says CHECK, do not guess: read the code or the VM, tell me what you found, and wait if it changes the plan. Where it says <FILL>, tell me; do not invent.
Keep explore.score_visible OFF until step 13 and set it only after my yes. In step 12 and 13 I (the owner) am in Chrome with you: tell me exactly what to click and what to look for, and ask me for the result of each check before moving on.
Step 14 (the V1 retirement) is BLOCKED in this guide: no retirement tag exists on the new baseline yet. Do not run it, and never deploy sv2-retire-rc.
When done, write the deploy record as Docs/orchestration/2026-12-xx-staging-deploy-record-scorer-v2.md in the format of 2026-12-04-staging-deploy-record-mf-release.md: what ran, every result, what differed from the guide, what was not checked. Name the system "LeapSwitch VM behind ls-redesign" and list exactly what, if anything, was done on AWS. Do not commit or push anything unless I ask.
```
