# Handoff: gre-h-g2 (H-G2: daily rate job, history backfill, rates API)
**Status:** OPEN (round 3). **Plan:** backend plan, "Task H-G2" (files, the eight tests and the API test are listed there); rules `2026-12-10-gre-common-rules.md` (including "Fewer blocked reports"); spec section 12 wins.
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-g1`, branch `batch/gre-h-g2` (cut from `batch/gre`). Worker: Codex. No shell, no git.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan section, the merged `backend/app/services/metals/` (H-G1 and H-G1b: provider, anchors, calibration, quality, rate_engine; do not change their behaviour), an existing daily job under `backend/scripts/jobs/` for the pattern (for example `explore_nav_topup`) and the crontab file `deploy/leapswitch/crontab.leapswitch`.
## Task queue
That one task. API tests: write them, do not run them (Claude runs TestClient). Write tests and implementation in the same pass.
## What the plan leaves to you
- Real RBI notices are now covered by the parser (six real 2026 notices are fixtures under `backend/tests/fixtures/gre/rbi_notices/`: price "per unit of SGB", window "the three business days i.e., ..."). `load_sgb_notices` must use `anchors.parse_notice` unchanged, store anchors only, and never close a holding (that is H-G6a).
- The backfill's pre-2015 years use the RBI annual statistics table named in the spec section on history; if the table is not in the repo, load it from a small CSV under `backend/app/data/` and say so in the report (do not fetch the network).
- Cron line: after `explore-nav-topup`, at or after 07:00 IST, same format as its neighbours.
- Decide and report anything the plan leaves open. Report line: CODEX REPORT: H-G2.
