# Staging deploy record: QA-round fixes 3 (qa5-rc), front end only

Date and time: 26 Nov 2026, about 18:39 IST. Guide: `2026-11-26-staging-deploy-guide-qa5.md`.

- Baseline: `qa4-rc` = `779f5d000562211d545fa26c2219611bfaf36259`.
- New HEAD on the VM: `qa5-rc` = `48f8b6a482931f365c1842a055ec35971cc2dcf7`.
- Step 0: the published tag resolves to the expected commit. Step 1: only the five expected front-end files changed (RequestCamsPath.tsx, TwoPathImportContainer.tsx, testFixtures.ts, checklistStore.ts, useCamsChecklist.ts).
- Step 3 pre-flight: clean tree, 11 GB free, four containers up (postgres healthy), `dist` dated 16:36.
- Step 5 deploy (no `--full`, no `--force`): `deploy_exit=0`; build 5.5 s; `dist` now 18:39; backend, worker, caddy and postgres not recreated.
- Step 6: site=200, api=200, old=200; upload card 1; waiting card gone 0; request link 1 (all built files searched).
- What differed from the guide: the guide's `docker compose ps` printed nothing when run from `/opt/unifolio-redesign`; it must be run from `/opt/unifolio-redesign/deploy/leapswitch`. The VM's local branch was one commit behind origin (docs only); not pulled.
- Owner's QA (step 7, Q5-01 to Q5-09): not yet run.
