# Staging deploy record: Scorer V2, Gold and Real Estate, admin fix, speed fix (15 Dec 2026)

System: the LeapSwitch VM behind ls-redesign (no AWS action except the earlier SES suppression removal). Executed by the orchestrator's Claude on the owner's standing go-ahead.

## Sequence and results
| Step | Result |
|---|---|
| Scorer V2 from `sv2-rc4` (c39e440d) | Backup 212 MB, migrate 0083 to 0084 exit 0, build and deploy exit 0, text proofs found (one phrase, "Moved from", is written by the server, so it is not in front-end files). 459 November 2026 scores published (first run 458); cron `scorer-v2-monthly` (22nd 08:00) installed. |
| Gold and Real Estate from `gre-rc4` (9a80f9b4) | Backup, rehearsal on a copy of the real database (upgrade 0096, downgrade 0084, upgrade: all exit 0; enum values, delete rules, 18 stamp-duty rows as expected), migrate 0084 to 0096 exit 0, deploy exit 0; loaders: Delhi circle rates 16 rows, SGB series 67 tranches (second run 0 changed); four cron lines added (gold-rate-daily, asset-reminders-daily, sgb-notices-weekly, pin-directory-monthly). |
| RBI notice parser from `gre-notices-rc4` | First crawl failed on unrecognised wording. Parser fixed (19 real notices as fixtures), redeployed code-only. Crawl `--from 2025-06-01`: 101 of 103 notices stored (anchors 2025: 39, 2026: 62); two skipped for invalid dates in the source, nothing guessed (`SGB_NOTICE_ALERT unparsed=2 of 103`). |
| Gold rates | First run failed (no anchors yet). After anchors: 24k, 22k, 18k, 14k each 218 days to 14 Dec 2026. Flagged `METAL_RATE_LOW_CONFIDENCE`: 25 ETF inputs, spread 0.44% against the 0.30% limit, and one ETF blocked for tracking error (error 1.53%). Rates are stored; the flag asks a person to look. |
| `gre-rc5` (3eb5297f) code-only update | Backup, ancestor check passed, deploy exit 0. Postgres came back with `shm_size 1gb` (`/dev/shm` 1.0G). Health 200 on API, testers and admin. |
| Explore metrics job on rc5 | 153 seconds, exit 0, 172 of 172 pools, 5,643 rows (before the fix: 79 minutes, 171 of 172). |
| Valuation fill re-run Aug to Nov | All 6 indices written each month, no alerts (LargeMidcap 250 and Smallcap 250 now readable). November Scorer re-run: 459 scored, P/E-incomplete 286 down to 220. |

## Settings changed through the admin code, as the Owner, on the owner's instruction
- `explore.gap_repair_done` true; `explore.score_visible` true; `explore.rank_visible.home/category/screener/compare/fund_page` true.
- Vault `vault_storing` v1 consent published (counsel review pending). `asset_tracking` v1 consent published (wording approved by the owner in chat; counsel review pending).
- Feature flags `gold` and `real_estate` on for staging, for everyone.
- Production untouched.

## What differed from the guides
- Disk was under 10 GB after every build; cleared build cache and old rollback images, never `--force`.
- The Scorer guide named `scripts/scorer_v2_monthly.py`; the real path is `scripts/jobs/`.
- `deploy-redesign.sh` is not executable after checkout; run it through `sh`.
- Input check FAILs on `nav_85`, `fund_pe`, `ter` are data coverage, not errors.
- Only November was scored (August fund P/E too thin).

## Open
- Gold rate low-confidence flag: owner to judge. Second RBI wording check on the two skipped notices.
- Holdings-history backfill: per-house dry runs, then runs.
- Owner items: `2026-12-15-everything-left.md`.
- Rollback points: images `before-gre`, `before-rc5`; git bookmarks `before-sv2`, `before-gre`, `before-notices`, `before-gre-rc5`; database backups of 15 Dec.
