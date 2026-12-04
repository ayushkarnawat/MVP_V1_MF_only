# Staging deploy record: QA-round fixes 2 (front end only), 26 Nov 2026

Guide: `2026-11-26-staging-deploy-guide-qa4.md`. Run by the manager's Claude at the owner's go.

## Step 9 record

- **Date and time:** 26 Nov 2026, about 16:34 to 16:37 IST.
- **Baseline (rollback target):** `ba55826098b9f2841476c4bd230ce42aa4e415df` (`qa-rc`).
- **New HEAD:** `779f5d000562211d545fa26c2219611bfaf36259` (`qa4-rc`; tag object `c9042dc67e00fdc9b5038841e27ef117fd2be802`).
- **Step 0:** `git ls-remote origin 'qa4-rc^{}'` printed the frozen commit.
- **Step 1:** the diff against `qa-rc` was only `AGENTS.md`, the 20 `frontend/public/email/{ic,ill}-*` PNGs and the three import files (`TwoPathImportContainer.tsx`, `pendingCopy.ts`, deleted `CamsWaitingCard.tsx`). Nothing under `backend/`, `deploy/`, `print/`, `mobile/` or migrations.
- **Step 3 pre-flight:** branch `leapswitch-redesign`, HEAD `ba558260…`, clean status, 11 GB free on `/`, backend and worker up 3 hours, caddy 2 days, postgres healthy; `frontend/dist` previously stamped Nov 26 13:11.
- **Deploy:** `deploy-redesign.sh` with no `--full` and no `--force`, `deploy_exit=0`, started 16:35:24, finished 16:36:28 (vite "built in 5.88s"). `dist` restamped Nov 26 16:36; containers not recreated (same uptime).
- **Step 7 smoke check:**
  - site, API `/health` and old `ls-staging` link: all `200`.
  - "Upload your statement" in 1 built file; "CAMS request waiting" in 0 (all `dist/assets/*.js` searched).
  - Pictures: `ill-back-light` and `ill-back-dark` 200 / 36,299 bytes; `ill-forward-light` and `ill-forward-dark` 200 / 43,854; `ic-person-light` 5,711; `ic-people-dark` 5,307; `ic-shield-light` 5,503; `ic-crown-dark` 4,910 (old blank ones were about 9,500 to 10,200 and 2,700).
  - Backend log lines containing "error" in the last 15 minutes: 0.
- **Differences from the guide:**
  - `ssh` needs `deploy@` explicitly (the default user is refused).
  - `docker compose ps` only works from `deploy/leapswitch`; run from `/opt/unifolio-redesign` it printed nothing.
  - The light and dark versions of each `ill-*` picture are exactly the same size, so they may be identical files. Check the dark-mode email in Q4-07.
  - `npm audit` printed 7 vulnerabilities (3 moderate, 4 high) during the build; not part of this release.
- **Owner's QA result (Q4-01 to Q4-09):** pending.

## Rollback (only on the owner's yes)
See the guide: check out `ba55826098b9f2841476c4bd230ce42aa4e415df` and run the same front-end deploy script (no `--full`).
