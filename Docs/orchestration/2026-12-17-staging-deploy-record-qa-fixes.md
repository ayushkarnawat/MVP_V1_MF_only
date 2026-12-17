# Staging deploy record: QA fixes release, 17 Dec 2026

Tag `qa-fixes-rc1` = `8492aff02655918e6090a1d49ba0b4e4344c2e39` (branch `release/qa-fixes`). Deployed to `ls-redesign.unifolio.in` from `/opt/unifolio-redesign` (branch `leapswitch-redesign` on the VM, reset to the tag). Guide: `2026-12-17-staging-deploy-guide-qa-fixes.md`. Run by the manager's Claude.

## Result in one line
Deployed and healthy; Alembic `0097` -> `0099`. Gold backfill done. TER re-pull blocked by AMFI 429 (nothing changed). **Part F (the three exports) is NOT verified**: the owner handed it to the QA interns; no export had run when this record was written.

## Part A (laptop, WSL)
- A1: tag resolves to `8492aff0...`; `staging-rc8` and `1680b5cf` (rc7) are contained; tag is on origin.
- A2: throw-away Postgres 16: `upgrade 0097`, `upgrade head`, `downgrade 0097`, `upgrade head` all exit 0; `current` = `0099 (head)`. `admin_reminders`: 2 rows, empty `sent_at`. MH stamp duty: `metro_cess` 9 rows `needs_signoff=f`, `urban` 9 rows `t`. Postgres-only test files: **383 passed**. Admin audit + email-log routes: **6 passed**. `test-run-job.sh`: exit 0.
- A3: `npm ci`, `tsc -b`, `build`, `build:admin` all exit 0.
- A4: `test_print_url_job.py` + `tests/services/export`: **128 passed**.

## Part B (VM pre-flight)
- VM was on `leapswitch-redesign` at `f2dde553`, Alembic `0097`, 4 containers up, `contained` in the tag. Crontab saved to `~/crontab.before-qafix.2026-12-17`.
- Free disk was 9.7 GB (under the 10 GB the deploy needs). Freed space by removing only the image tag `leapswitch-backend:previous` (2.2 GB, an older rollback image). Free after: 12 GB.

## Part C (switch)
- C1: `backup.sh` exit 0; bucket `postgres/` has `unifolio-20261217T073238Z.sql.gz` (204.0 MiB). **This is the database rollback.** The backup's retention step deleted two 9 Dec dumps.
- C2: `before-qafix` branch = `f2dde553`; VM HEAD = `8492aff02655918e6090a1d49ba0b4e4344c2e39`. Three untracked diagnosis scripts remain on the VM (`qa-fixes-print-diagnosis.sh`, `...2.sh`, `qa-fixes-vm-checks.sh`).
- C3: old live image tagged `leapswitch-backend:before-qafix`; build exit 0; one Alembic head `0099`.
- C4: rehearsal on a copy of staging's database: up, down to 0097, up all exit 0; 2 reminder rows; copy dropped.
- C5: live `alembic upgrade head` exit 0; `current` = `0099 (head)`.
- C6: `deploy-redesign.sh --full` exit 0 (no "Refusing to start"); admin build exit 0; caddy, backend, worker recreated. `/health` 200 x3; app and `admin.unifolio.in` 200; 0 tracebacks in the backend log. The "tester link" was not checked (no URL given).

## Part D (data jobs)
- D1 gold backfill (`--backfill-from 2026-10-10`): exit 0, 47 dates written, coverage 2026-10-12 to 2026-12-16. Warnings logged (stored, not retried): `METAL_NAV_BREAK` and `METAL_CALIBRATION_SPLIT` for three schemes, `METAL_CALIBRATION_STALE_NAV` dated 2025-10-23, `METAL_ANCHOR_WINDOW_INVALID` date 2026-09-17. Per purity (14k, 18k, 22k, 24k): Oct 21, Nov 20, Dec 12 days. Still missing, identical for all four purities (25 days): 10-02 10-03 10-04 10-10 10-11 10-17 10-18 10-20 10-24 10-25 11-01 11-07 11-10 11-14 11-15 11-21 11-22 11-24 11-28 11-29 12-05 12-06 12-12 12-13 12-17 (weekends plus 10-02, 10-20, 11-10, 11-24 and the current day).
- D2 SBI Liquid: newest as-of date for all four plans is 2026-10-31 (129 / 387 / 258 / 516 rows); no November disclosure yet. Last three `portfolio-disclosures-daily` runs (cron, 05:45 IST, 15, 16, 17 Dec): status `attention`, exit code 0, empty counts. Nothing loaded.
- D3 TER (owner approved): `--month 11-2026` hit AMFI **429** on page 5, `success=False`. Rows for 2026-11 before and after: 1,652 with a value, 7,098 empty (of 8,750). 2026-09: 8,416 / 250 empty; 2026-10: 8,420 / 303 empty (unchanged). December **not run** (guide: stop on a repeat 429, do not loop). Still open.

## Part E (checks)
- E1: `admin-audit-verify-daily` run by hand: exit 0, `chain_ok=1`, 116 entries checked. `admin_reminders` still 2 rows, empty `sent_at`. Nothing emailed.
- E2: front-end strings ('Mutual fund (CAS upload)', 'Amount to sell', 'Real estate (net of loans)') each found in 1 file; gold labels ('rate for the month', 'rate on 1 July', 'daily rate') each in 1 file. No zeros.
- E3: 18 MH rows; `metro_cess` residential male 5, female 4; `urban` rows `needs_signoff=t`.

## Part F (exports): NOT RUN
Handed to the QA interns by the owner. To check each export, run on the VM from `/opt/unifolio-redesign/deploy/leapswitch`:
`sudo docker compose logs --since 3m backend </dev/null | grep -E "export (finished|timing|diag)" | tail -6`
Pass = `export finished: status=ready`, `pdf_bytes` above 0, no `export diag`. On a failure, run `bash scripts/qa-fixes-print-diagnosis3.sh 10 2>&1 | tee /tmp/qa-fixes-print-diagnosis3.txt` (fetch the script from `origin/leapswitch-redesign` if it is not in the checkout) and report the three log lines.

## What differed from the guide
- Docker Desktop was not running on the laptop and is not wired into WSL; the throw-away Postgres ran from Windows PowerShell and the WSL tests connected to it on localhost. Backend venv is Python 3.14 with `requirements.txt` resolved fresh, not the VM image's pins.
- Disk was under the 10 GB floor at pre-flight; freed 2.2 GB as above.
- Part F handed to the interns (see above); D3 stopped on AMFI 429.

## Rollback (only on the owner's word)
Code: `git checkout -B leapswitch-redesign before-qafix` in `/opt/unifolio-redesign`, retag `leapswitch-backend:before-qafix` as `latest`, recreate backend, worker, caddy. Database: `alembic downgrade 0097`; full restore is the 20261217T073238Z dump through `restore.sh`, only with the owner's yes.
