# Deploy record: debt funds release (`debt-rc`), 7 Dec 2026

**System:** the LeapSwitch VM behind `ls-redesign` (host `unifolio-staging-1`, `ls-redesign.unifolio.in`, admin at `admin.unifolio.in`). The word "staging" in the VM's hostname and API domain does not mean AWS.
**Done outside the VM:** nothing on AWS. On the laptop only: `git fetch` and `git ls-remote` (step 2), SSH from WSL, and this record. No DNS change.
**Guide:** `Docs/orchestration/2026-12-05-staging-deploy-guide-debt.md` (origin commit `c81c14bb`). Run by the manager's Claude on 7 Dec 2026 (VM clock IST; the crontab went in at 16:32), at the owner's go for every GATE and for the public downloads (steps 10 and 12).

## Result in one line
`debt-rc` (`d2be5d75a21ec16504084c6ad1ae38f11d996e3b`) is live on the VM at Alembic `0071 (head)`; the site, API, admin site and old link all answer 200. **Two things are not as the guide expected:** the RBI T-bill series stops at 10 June 2026 (the job records `attention`, `TBILL_SERIES_STALE days=180`), and the first portfolio run reached only 12 of 45 fund houses and wrote 4 schemes, so real debt data is mostly absent.

## Versions
| | |
|---|---|
| Baseline (rollback point) | `0408153f06a79c8d875e9166c51bf90b992bb6d6` (`mf-rc2`), Alembic `0069` |
| New HEAD | `d2be5d75a21ec16504084c6ad1ae38f11d996e3b`, tag `debt-rc` equals origin's tag (checked step 2 and step 5) |
| Alembic | `0071 (head)` after step 7b; `alembic heads` showed the single head `0071` |
| Rollback tools made | image tag `leapswitch-backend:before-debt`; root-only `/root/env.before-debt.2026-12-07`; `~/crontab.before-debt.2026-12-07` (33 `$RUN` lines); database dump below |
| Database rollback point | bucket `postgres/unifolio-20261207T101653Z.sql.gz`, 189,567,288 bytes, listed in the bucket after the backup (lesson 1) |

## Steps as run
| Step | Result |
|---|---|
| 2 tag | origin `refs/tags/debt-rc` = `d2be5d75…`: match |
| 3 pre-flight | branch `leapswitch-redesign`, clean tree, HEAD `0408153f…`, Alembic `0069 (head)`, 4 containers up. Disk 9.2 GB free (under the guide's 12 GB), see "Differed" |
| 4 backup | `backup_exit=0`; bucket listing shows today's dump (above) |
| 5 switch code | HEAD printed `d2be5d75…`, tree clean |
| 6 settings | `ENVIRONMENT=staging` count 1; root-only `.env` copy taken; no `.env` change |
| 7 build | `build_exit=0`; one head `0071` |
| 7a rehearsal (`mf_rehearsal`, a copy of the 3,115 MB staging database) | `copy_exit=0`; up 0069 to 0071 exit 0; down to 0069 exit 0; up again exit 0; ended at `0071 (head)` |
| 7b migrate staging | `migrate_exit=0`, `0071 (head)` |
| 8 deploy | `/tmp/debt-deploy.exit` = 0, "recorded backend commit d2be5d75…"; admin build ok (`dist-admin/admin.html` present); containers recreated; backend log: no "Refusing to start", no traceback |
| 9 front-end text | `Your debt` 1, `Includes an opening balance` 1, `Debt profile` 1, `Segregated` 1 (all built files searched) |
| 10.1 rebuild | `run_analytics_recompute.py --all`: done 2, failed 0, skipped 0 (run twice, before and after step 12) |
| 10.2 T-bill backfill (RBI) | exit 0; `TBILL_BACKFILL rows=302`; 499 requests (RBI answered 200, not blocked); 64 releases skipped by the parser (`Missing weighted average row` and `Missing 91-day WAY`, `Price-only result must identify a single 91-day tenor`). Series stored: 2016-05-11 to **2026-06-10**, newest value 5.2945 |
| 10.3 jobs | see below |
| 11 crontab | diff added exactly three lines (06:10, 06:20, 06:25), removed none; installed; `$RUN` count 36 (33 + 3); cron time zone Asia/Kolkata |
| 12 portfolio run | exit 0; `amcs_processed=12 amcs_failed=33 amcs_not_onboarded=0 schemes_written=4`, 316 s; Admin status `attention`; rebuild after it: done 2, failed 0 |
| 13 checks | site 200, api 200, admin 200, old link 200, direct port `000`; traceback count 0; HEAD `d2be5d75…`, clean tree |

## Postgres tests (step 7a; throw-away databases `mf_rehearsal`, `mf_pgtests`, both dropped; staging database never touched)
- `tests/functional_postgres`: **73 passed**, 0 failed, 0 skipped (4 min 55 s). The six known failures from 4 Dec (`security_account` seed, lock tests) did not occur.
- The tax, dashboard, scenario, TDS and segregation set: first run **930 passed, 3 failed, 2 errors**. All five were `FileNotFoundError` for fixtures under `/Docs/CAS Files/synthetic/…` (`truth.json`, `d2_fmp_matured_1yr.mfcentral.json`): the guide's mount does not include `Docs`. Re-run of those three files with `Docs` mounted read-only: **32 passed**. The failing names were `test_matured_fmp_moves_to_sold_with_payout_gain_xirr`, `test_matured_fmp_has_no_active_holding`, `test_d3_fixture_net_payouts_plus_tds_match_truth`, and two errors `test_unknown_segregation_split_serializes[False]` and `[True]`.
- Total: 1,008 passed, no failure that is not a missing fixture. **The guide's mount line should add `-v /opt/unifolio-redesign/Docs:/Docs:ro`.**

## The three new jobs (run by hand the way cron runs them, `run-job.sh`)
| Job | Exit | Admin record |
|---|---|---|
| `tbill-series-daily` | 0 | **`attention`**: `BENCHMARK_ALERT TBILL_SERIES_STALE days=180 series=tbill_91d` |
| `classify-funds-daily` | 0 | `ok`; `CLASSIFY_FUNDS changed=14531` (first run); `fund_class_log` has 14,531 rows; flagged unknown headings `N/A` and `Money Market` |
| `peer-median-daily` | 0 | `ok`; `PEER_MEDIAN groups=55`; `debt_peer_stats` has 32 rows |

Classification before and after: the offline report is `Docs/orchestration/2026-12-05-debt-classification-report.md` (owner reads it; no VM step). On the VM the "Classes changed" list holds 14,531 rows after the first run.

## Findings that need a decision (no code was changed)
1. **RBI T-bill series is stale (the job's `attention`).** The two newest skipped releases I looked at (prid 64103, dated 2 Dec 2026; prid 63918, dated 4 Nov 2026) are titled "Treasury Bills: Full Auction Result" and carry a PDF link, not the table the parser reads. Every auction after 10 June 2026 is therefore missing; the series is 180 days old against `risk_free.max_age_days` = 10. Effect: the Sharpe and risk cards use a stale rate or fall back, and the daily job will email `TBILL_SERIES_STALE` every morning until fixed. It needs a code change (read the PDF, or find another RBI source), or the owner may widen `risk_free.max_age_days` in Admin as a stop-gap (a settings change, not made).
2. **First portfolio run barely worked.** 12 of 45 fund houses processed, 33 failed, 4 schemes written. Failures seen: HDFC (111 errors), Samco (12), 403 from WhiteOak, Groww, Bajaj Finserv, Angel One; 406 from Trust; error from Kotak; Zerodha matched no schemes; HDFC `HSILVERETF`/`HDGETF` unmatched. This is Priority 1 in `DEFERRED_FEATURES.md`. No `DEBT_FILE_NO_RATING_COLUMN` or `DEBT_FOOTER_MISSING_MANY` alert appeared in the log, so QA row DB-12 has no data to check yet.
3. **Unknown headings** `N/A` and `Money Market` came from the classifier. `Money Market` should probably be a debt type.

## What differed from the guide
- **Disk:** 9.2 GB free at step 3 (guide expects at least 12). Freed with the owner's go: `docker builder prune -a -f` (2.19 GB, run three times in all), the old image tags `leapswitch-backend:before-mf` and `:previous` (one 2.18 GB image from 11 days earlier), `apt-get clean`, and `journalctl --vacuum-size=100M` (157 MB). The owner's files in `~/` (`pre-wipe-202610221201.sql.gz` 162 MB, `qa-gate`, `out`) were left. Free space after the deploy: 9.2 GB.
- **`alpine` image** was not on the VM; step 9 pulled `alpine:latest` from Docker Hub.
- **Test mount:** `Docs` added for the second Postgres set (above).
- **`tbill-series-daily` recorded `attention`, not `ok`** (finding 1). Everything else in the guide's "expected" lines held.
- Commands were sent as scripts piped over SSH from WSL with `</dev/null` on every docker line (lesson 10).

## Full back-end test suite on the final commit
**Still running when this record was written (about 12 percent after 12 minutes, roughly 90 minutes in all; first failures already visible).** Run detached on the VM at low priority, in the production image with `tests` and `Docs` mounted, on the throw-away database `mf_fullsuite` (staging database untouched), log `/tmp/full.log`, exit code in `/tmp/full.exit`. Two test files cannot be collected in the production image because it lacks test-only packages: `tests/scripts/test_export_look_gate.py` (needs `PIL`) and `tests/services/analytics/test_portfolio_disclosure_parsing.py` (needs `xlwt`); they were skipped with `--ignore` and are **not run**. The result and failing names are to be appended here; `mf_fullsuite` is dropped afterwards (`dropdb mf_fullsuite`, exact name only).

## ATTENTION emails
I cannot read the owner's mailbox. The Admin records show two `attention` jobs that send mail: `tbill-series-daily` (`TBILL_SERIES_STALE`) and `portfolio-disclosures-daily` (`PORTFOLIO_DISCLOSURE_ALERT` for the fund houses above). The owner should confirm both arrived.

## Left for the owner
- QA rows: see the message to the owner for which are ready. `ls-staging.unifolio.in` shares this back end: sign-in and holdings there were not checked in a browser.
- The next morning: check the 01:00 backup record and that the three new jobs have records from the 06:10, 06:20, 06:25 slots (cron was installed at 16:32 IST on 7 Dec).
- The scenario flag `scenario_hypotheticals` was **not** turned on.

---

# Fix round, 9 Dec 2026: `debt-rc2` (`eeede2237d33d8e37b9fccffeef25e3824501cde`)

Deployed to the LeapSwitch VM behind ls-redesign the same day. Nothing on AWS. No migration (Alembic stays 0071), no new dependency, no `.env` change. Rollback image `leapswitch-backend:before-debt2`; database backup `postgres/unifolio-20261209T085841Z.sql.gz` (201,577,140 bytes). Branch `batch/debt-fixes` (pushed), tag `debt-rc2` (pushed). Deploy exit 0, backend commit recorded `eeede223…`; site, API, admin and old link all 200; no tracebacks.

## What was wrong and what changed
| Problem found on 7 Dec | Cause | Result on the VM |
|---|---|---|
| T-bill series stopped at 10 Jun 2026 (`TBILL_SERIES_STALE`) | RBI renamed one label ("Weighted Average Price (Rs)/Yield") in June; the reader matched the old wording. NOT a PDF problem (my earlier guess was wrong). 36 older real results also had layouts the reader missed. | Backfill exit 0, 0 parse skips, 0 fetch skips; series now **362 rows, 2016-05-11 to 2026-12-02** (6.0957). `tbill-series-daily` recorded `ok`. 4 weeks with no 91-day bids are noted quietly. |
| Daily T-bill job `failed` on 8 Dec | One slow or bad RBI page stopped the whole run | One retry, then skip; a failed listing emails `TBILL_DISCOVERY_FAILED` and carries on |
| Portfolio run: 12 processed, 33 failed, 4 schemes | About 20 were "not posted yet" counted as failures; real bugs at HDFC (invented links), Samco (500 then no fallback), Kotak (S3 access-denied for a missing file), Zerodha (renamed to Zerodha CASE), Franklin (file dated 30th), Baroda (renamed file) | **28 processed, 6 failed, 11 waiting, 543 schemes written** (11 written, 17 up to date); one `PORTFOLIO_DISCLOSURE_OUTCOME` line per house |
| Unknown headings `N/A`, `Money Market` | Not in the classifier | Money Market and the other debt headings classify as debt; N/A goes by name then holdings; `classify-funds-daily` `ok`, `changed=236`, no unknown-heading warnings |
| 84 index-fund lines in "other" | Glued names (NIFTY50, Nifty200) and disclosure beating the name | All 84 now equity; nothing index-like left in "other" |
| Conservative Hybrid taxed as hybrid | Category default | Now `specified` (147 lines, 19 funds); units bought before 1 Apr 2023 vs on/after land in different tax classes. Explainer: `Docs/orchestration/2026-12-09-debt-tax-class-explained.md` (on branch `batch/debt-fixes`) |

## Independent review (Opus) before deploy
No blockers. Findings fixed before the tag: (1) a half-read holdings file could flip a Conservative Hybrid back to "hybrid" tax: now a file counts only when at least 90% of the fund is recognised; (2) equity "Fund of Funds" under the old heading taxed as equity-oriented: restored to "fund of funds" unless the name says ETF or index; plus capped error-page reads, the "(Rs)" label, month-end slack limited to weekends, vague bare headings no longer assumed debt, comma numbers in footers, the fund-manager job's Zerodha name.

## Still failing on the VM, not fixable in code
- Groww, Angel One, Bajaj Finserv, WhiteOak: HTTP 403; Trust: HTTP 406. The laptop gets the same files with the same request, so their firewalls refuse the VM's address. Needs the AMC to allow the address, a monthly hand import, or another network.
- Taurus: half-yearly, September file not on its site. AlphaGrep: file list stops at September (currently shown as waiting).
- Kotak (and Nippon, DSP, ICICI, SBI, LIC, HDFC, PGIM) files carry no per-holding maturity dates or modified duration; code cannot add them.
- 11 houses are "waiting" for November (360 ONE, AlphaGrep, Axis, Bank of India, Franklin, Mirae, Motilal, Navi, SBI, Sundaram, Zerodha CASE); the daily job picks them up; failure alerts start on day 10.
- `DEBT_FOOTER_MISSING_MANY` fired for HDFC and The Wealth Company (QA row DB-12).
- Unmatched schemes: Kotak 5, Baroda 2.

## Full back-end test suite
The first run (VM, 7 Dec): 62 failed, 8,341 passed, 368 errors. Triage found **no application defect**: the run used the production environment's settings (S3 file storage, admin origin, staging URLs) and a tests-only mount, so tests that read the repo (crontab, deploy scripts, fixtures) could not find their files. Corrected run (full repo mounted read-only, local storage, live settings blanked) started on the VM after the deploy: log `/tmp/full3.log`, exit `/tmp/full3.exit`, throw-away database `mf_fullsuite` (to be dropped afterwards). Result to be added.
