# Staging deploy record: Explore (explore-rc3), 14 to 15 Dec 2026

System: the LeapSwitch VM behind ls-redesign.unifolio.in. Done on AWS: nothing (only Route 53 and SES stay there). Executed by the orchestrator's Claude on the owner's blanket go-ahead.

## What went on
- Tag `explore-rc3` = `efe54cad9214d570137b3344749d1b5b036cf7c4` (branch `integration/explore-rc3`): `explore-rc2` plus the Postgres test-rig fixes, the 0072 downgrade fix, the short-name typo rescue, and `mf-rc6`. It contains `mf-rc6` (5ccea053), `mf-rc4` and `debt-rc3`, so nothing live was rolled back.
- VM before: `mf-rc6`, Alembic 0071. VM after: `explore-rc3`, Alembic 0083.

## Order and results
| Step | Result |
|---|---|
| 2 tag and ancestry | hashes match; contains mf-rc6, mf-rc4, debt-rc3 |
| 3 pre-flight | branch `leapswitch-redesign` at mf-rc6; 0071; default partitions 3,491,082 and 122 rows; 0 rows dated 2027; 0 idle-in-transaction; `pg_trgm` available; DB 3.3 GB. The guide's date column names (`nav_date`, `txn_date`) were wrong: the real column is `date` in both tables |
| 4 backup | `unifolio-20261214T151434Z.sql.gz`, 209 MB, in the backup bucket |
| 5 code switch | `git checkout -B leapswitch-redesign explore-rc3`, HEAD efe54cad |
| 6 settings | `.env` copied to `/root/env.before-explore.2026-12-14`; added `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET=unifolio-staging-disclosures`; private bucket created from the VM with the `cloudpe` profile (no public grants) |
| 7 build | exit 0; old image tagged `before-explore` |
| 7a rehearsal on a copy of the real DB | upgrade 0083 exit 0, **downgrade to 0071 exit 0** (this failed before the 0072 fix), upgrade again exit 0 |
| 7a Postgres-only tests on the VM (Python 3.12 image) | **167 passed**, exit 0 (`functional_postgres` plus the two Explore search files) |
| 7b migrate staging | 0071 to 0083, exit 0; partitions `nav_history_2027/2028`, `transactions_2027/2028` exist |
| 8 deploy | `deploy-redesign.sh --full` exit 0; backend, worker, caddy, postgres up; API health 200 |
| 9 front-end text | all four phrases found |
| 10.1 search columns | 14,537 schemes updated, 0 rows with a null key |
| 10.2 J1 | exit 0; inserted 7,195 rows; most history fetches got HTTP 429 from mfapi.in |
| 10.3 gap repair | the shipped script aborted twice (55% refusals at 20 requests in parallel). Ran a one-off slower runner (3 in parallel, batches of 30, pauses): 1,311 funds, 0 failures, 10 minutes. 1,157 funds still have under 60 history rows; they are legacy "Income" series, fixed-term plans, matured and brand-new index funds (no equity diversified funds among the top groups) |
| 10.4 stored results | exit 0, failed 0 |
| 10.6 J4 | exit 0 |
| 10.7 stock P/E | 36 months committed: 54,644 rows written; 2 NSE index archives (Nifty LargeMidcap 250, Smallcap 250) unreadable every month (76 `VALUATION_ALERT`); `valuation-monthly` for 2026-11: fund P/E for 3,307 funds, 169 withheld, run status attention (same index alert) |
| 10.8 news | `news-refresh` ok; 0 fund-matched rows inserted in that window; watch over the next days |
| 10.9 archive + facts | portfolio-disclosures-daily ok: 37 houses processed, 8 failed (outside sites, e.g. WhiteOak 403), 508 schemes written; **25 raw files (3.5 MB) landed in the new bucket**; scheme-facts-extract ran (14,537 checked) |
| 10.10 holdings history | NOT RUN: `reader_configured: false` (as the guide predicted) |
| 10.11 sector map | 400 proposed mappings in `2026-12-15-sector-map-proposal.csv` for the owner to review; nothing applied |
| 11 crontab | diff added exactly the six lines, nothing removed; 36 to 42 `$RUN` lines; `partition-guard-yearly` run once, exit 0 |

## What differed from the guide
- Date columns are `date`. Disk was tight twice: cleared Docker build cache and two old rollback images (`before-debt`, `before-debt3`, then `previous`); never `--force`.
- The gap repair needed the slower runner (above). A one-off WSL timeout on the laptop and one quoting mistake in a script cost minutes, not data.
- The guide expected about 128 funds needing repair; the dry run listed 1,323.

## Not done / open
- `explore.gap_repair_done` is still false: set it in Admin, Settings (owner's word). Until then `explore-metrics` (J2) refuses by design. Then run J2 once, timed.
- Step 13 and 14 checks in Chrome (light and dark) with the owner.
- 36-month holdings history backfill (reader not wired); the two NSE index archives; the fund-house factsheet text extraction was only checked for count, not hand-compared to five factsheets.
- Observation days (J1, J2, J4 for five nights; first valuation-monthly on the 21st; first Sunday scheme-facts).
- The six known `test_admin_privacy`/factsheet-order failures in the laptop suites are inherited from mf-rc4.
