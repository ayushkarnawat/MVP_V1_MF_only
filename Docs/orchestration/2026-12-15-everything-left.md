# Everything that is left (updated 16 Dec 2026, evening)

## UPDATE 16 Dec, 19:30 IST: what changed since the 15 Dec text below
**Live on staging now: tag `staging-rc8` (commit f2dde553, no migration, Alembic head 0097).** It holds everything below plus: Scorer V1 retired (migration 0097, `fund_scores` dropped), the gold spread fix and the gold dispersion fix, Vault consent withdrawal (option A), Tax D3 (real Tax rules admin page, Owner-only edits) and D4 (partial totals), and the inherited test clean-up with two real product fixes (a month written against its year in fund names; two debt settings missing from the admin Settings page). Deploy: backup exit 0, deploy exit 0, admin rebuilt, containers recreated, API/testers/admin all 200, no tracebacks. Records: `2026-12-16-staging-deploy-record-rc7-rc8.md`.

| Item from the list below | State now |
|---|---|
| 4.1 parser deploy, RBI anchors, gold rates | Done. 101 of 103 notices stored (2 skipped for invalid dates, alert raised). Gold rates 24k about 12,629 per g on 15 Dec, 25 inputs, spread 0.05% (limit 0.30%). Root cause of the earlier 0.44%: staging had no gold ETF prices from early Oct to 11 Dec, so anchors were fitted to a frozen October price. Fixed in `gold-dispersion-rc7`, prices filled, calibration refitted with `recalibrate_gold.py`. **Still to confirm: tomorrow's 07:00 IST gold run stays clean.** |
| 4.2 rc5 chain deployed, Postgres memory setting | Done (15 Dec). |
| 4.3 Explore metrics timed | Done: 153 s, 172 of 172 pools. **Still to confirm: the 06:45 IST nightly run on rc8.** |
| 4.4 valuation re-run and November Scorer | Done: 459 scored, P/E-incomplete 286 down to 220. |
| 4.5 Holdings-history backfill | Dry runs for all 51 houses are running on the VM (log `/tmp/bf-dry2.log`; Nippon India done: 1,077,239 rows available). **No real (`--commit`) run yet.** Next: read the results, then one house at a time with `--pace-seconds 2`, outside 02:00 to 03:30 and 05:40 to 07:00 IST. |
| 4.6 Disk | Old `/opt/unifolio` deleted. **Mistake of mine:** it was the main clone behind the live checkout and the target of the `.env` link; this broke git and the deploy scripts for about 30 minutes and failed some cron runs (all self-healed, no user impact). Repaired in place; lesson 20 added to `deploy-guide-standing-lessons.md`. Disk is 29 GB with about 8 GB free after rc8: **ask LeapSwitch for 60 GB**. |
| 4.8 Records | This update, the rc7-rc8 record, session/log/decisions. |
| 4.9 Test failures | Cleared: backend 13,3xx passed 0 failed in both orders; front end 1,084 files passed; typecheck and admin build clean. |
| 4.11 Retire Scorer V1 | Done 15 Dec on your yes. |
| 4.12 Tax D3/D4, Vault withdrawal | Built, tested, live on staging in rc8. Needs QA (rows TXQ-01..14, VQ rows). |
| Branches | Remote branches 117 down to 11 (main, production, leapswitch-redesign, feat/enhanced-ui, feat/leapswitch-staging plus 6 kept for your call: batch/fe-fid, batch/mf-m0, docs/g2-timing-run, docs/rc4-guides, docs/rc5-guides, ui-round-2). Local clean-up done; local-only wip/IF-C, IF-D, IF-E and feat/mf-backend kept for your call. |
| Secrets | Step-by-step guide written: `2026-12-16-secrets-protection-step-by-step.md`. **You must run it** (BitLocker, protect-secrets.ps1, passphrase, USB, delete the plain file after the encrypted copy opens). |
| Questions | 12 CA and 10 owner questions: `2026-12-16-questions-for-owner-and-ca.md`. Waiting for your answers. |

Open points from the agents (not decided by me): Tax agent assumptions (an Owner change replaces CA approval for that change; all admin roles can read tax rules; partial wording is draft); What-If still blanks totals when a fund cannot be taxed; Vault: "agree again" page state during a hold, head-change confirmation copy and "no reading before consent" on CAS import are not built; Profile card strings are draft wording; counsel to confirm 30-day retention. The admin smoke script (`frontend/e2e/admin-smoke.mjs --blocklist`) was not run by anyone: needs a machine with Chromium.

---
(15 Dec text, kept for history)


QA is left out on purpose: the intern runs the QA checklist (`2026-11-19-combined-qa-checklist.md`, being extended for Explore, Scorer V2, Gold and Real Estate and the admin fixes).

## 1. What is live on staging right now
| Item | State |
|---|---|
| Explore (explore-rc3 first, now inside every later tag) | Live. Alembic head 0096. Gap repair done and flagged done. Metrics job ran once (79 min, see 4.3). |
| Admin fixes (admin-rc7: the `ad-` class rename that Brave and other ad blockers were hiding, working search, Settings Change buttons, Users search box, Content how-to) | Live (inside sv2-rc4 and gre-rc4). Verified: no `ad-` class left in the built admin. |
| Short-history notice, NSE index-name fix, holdings-history reader (explore-rc4 content) | Live. The list-row notices appear only after one Explore metrics run. |
| Scorer V2 (sv2-rc4) | Live. 458 November scores written, all published, 22nd-of-month cron installed. `explore.score_visible` and all five `explore.rank_visible.*` are now TRUE (your instruction). |
| Gold and Real Estate (gre-rc4, migrations 0085 to 0096) | Live. Flags `gold` and `real_estate` are ON for staging for everyone. Asset tracking consent v1 is PUBLISHED. Delhi circle rates (16 rows) and SGB series (67 tranches) loaded. Four new cron lines installed. |
| Vault consent (vault_storing v1) | Published. |
| RBI notice parser fix (gre-notices-rc4) | Deploying now (code only). Then I run the RBI anchors and the gold rates. |

## 2. Why the rc5 chain exists (the question about rc4, rc5 and the quick RBI deploy)
- The rc4 chain was cut before the speed fix and the RBI fix existed. Staging runs rc4.
- The RBI fix is small and blocks Gold rates, so it goes live right now as a quick code-only deploy of `gre-notices-rc4` (= gre-rc4 plus the fix). Nothing is lost by that.
- The rc5 chain (explore-rc5, sv2-rc5, gre-rc5 or newer, sv2-retire-rc4 or newer) is the SAME code plus the speed fix and the RBI fix, so that the V1-retirement tag, which comes last, contains everything. It is not a rival to what is live. After it lands, staging gets one more code-only update (plus a short Postgres restart for the memory setting).
- Rule from now on: nothing else is deployed from a tag that is not on the rc5 chain.

## 3. Every agent and background task, one by one
| What | Finished? | State |
|---|---|---|
| Opus: admin audit and fix (admin-rc7) | Yes | Tag admin-rc7 pushed. In the live code. |
| Opus: NSE index archives and holdings-history reader (explore-data-rc4) | Yes | Tag pushed. In the live code. Backfill itself not yet run (needs per-house dry runs). |
| Opus: short-history notice (explore-history-rc4) | Yes | Tag pushed. In the live code. |
| Opus: Explore metrics speed fix (explore-perf-rc4) | Yes | 43 min down to 1 min 15 s on staging-size test data, identical output, plus Postgres `shm_size` 1 GB. Tag pushed. NOT live yet (rides in rc5). |
| Opus: RBI notice parser (gre-notices-rc4) | Yes | Tag pushed. Deploying now. |
| Opus: merge tag chain (rc4) | Yes | explore-rc4, sv2-rc4, gre-rc4, sv2-retire-rc3 all pushed. Guides committed on `docs/rc4-guides`. |
| Opus: merge tag chain (rc5, the same agent resumed) | NO, still working | explore-rc5 and sv2-rc5 pushed. gre-rc5 and sv2-retire-rc4 are still being tested. It also has to fold in the RBI fix, which may make them gre-rc6 and sv2-retire-rc5. |
| About 15 small "wait" and "pgrep" tasks in the panel | Mostly stale | They are test watchers left behind by finished agents (4h, 1h old). They do nothing and cost nothing, but they clutter the panel. They stop when their agent session closes; I cannot stop other agents' tasks from here, and I started none of them. |
| My own watchers (deploy, loaders) | Each ends when its job ends | One is running: the parser-fix deploy. |

## 4. Engineering still to do (mine)
1. Finish the parser-fix deploy. Then: run RBI anchors (`--from 2025-06-01`), check the database has older gold ETF prices (query below), run the gold rates with backfill, confirm four purities have rows. If prices are missing, backfill them from the public price history. No paid vendor is used: the rate is derived from gold ETF prices in the public AMFI file, calibrated against RBI's own SGB redemption notices.
2. Finish the rc5 chain: Postgres tests, Chrome-free smoke tests. Then deploy it (code only) and recreate the Postgres container once so the 1 GB shared-memory setting takes effect (short outage, about 10 seconds).
3. After rc5 is live: run Explore metrics once, timed (expected under 10 minutes), then re-run only the failed "Income" pool if it still fails (`--pool 'Income:none'`).
4. Re-run `valuation-monthly` for Aug to Nov so the NSE LargeMidcap 250 and Smallcap 250 index P/E rows fill in, then re-run the November Scorer job so fewer funds are marked "P/E incomplete" (286 now).
5. Holdings-history backfill: per fund house, dry run with `--source public --months 3` first, then up to 36 months, one house at a time, 2 s pause per request, outside 02:00 to 03:30 and 05:40 to 07:00 IST. After that, score October too.
6. Disk: 29 GB disk is tight (every deploy needed cleaning). Recommendation: ask LeapSwitch for 60 GB. The old `/opt/unifolio` checkout (736 MB) could be removed with your yes.
7. Gold: public weekday-holiday quirk inside a notice window (small, does not stop a rate); property price index (NHB) loader not run; PIN directory CSV not available.
8. Records: deploy records for Scorer V2, Gold and Real Estate, the admin fix and the rc5 update; commit guides to `leapswitch-redesign`; update `session.md`, `log.md`, `decisions.md`, `CLAUDE.md` pointer.
9. Known test failures to clean: 3 in `test_admin_privacy.py`; watchlist golden mismatch; `test_export_ca_fund_metrics` date-dependent; factsheet-retention order leak; VaultPage date scan; StatBand timing.
10. Data oddities: NSE close file unreadable on 11 Dec (fell back to BSE); 19 ISINs without P/B.
11. Last, only with your explicit yes after a fresh backup: retire Scorer V1 (sv2-retire tag, migration 0097).
12. Separate small release: Tax D3 (real Tax-rules admin page) and D4 (partial totals); Vault consent withdrawal (DPDP-safe option A) to build.
13. Before production only: admin IP allowlist, real SMS provider (phone login is stubbed on staging), SES bounce topic, token to cookie plus CSRF, CSP report-only, encrypted backups, pentest.

Query for item 1:
`SELECT s.name, min(n.date), max(n.date), count(*) FROM schemes s JOIN nav_history n ON n.scheme_id = s.id WHERE s.sebi_category ILIKE '%Gold ETF%' AND s.sebi_category NOT ILIKE '%fund of fund%' GROUP BY 1;`

## 5. Questions and decisions for you
### 5.1 Chartered accountant (Pratik): 12 questions (`2026-12-14-ca-questions-consolidated.md`)
1. Which debt test for 2023-24 and 2024-25 sales (older "35% in Indian shares" or newer "65% debt")?
2. Boundary cases of the 65% test.
3. Conservative Hybrid taxed on category alone before a holdings file exists.
4. Older debt units (bought before 1 Apr 2023): 24 months, 12.5%, no indexation, as in the seed rules.
5. Fund of funds holding active equity funds: tax as "fund of funds"?
6. Rates and exemption before 1 Apr 2026 (23 Jul 2024 to 31 Mar 2026, and earlier).
7. Loss set-off order (the app sets short-term losses against long-term gains first).
8. Holding periods for international ETFs and gold funds of funds (24 and 12 months today).
9. Equity-oriented status for Balanced Advantage, Dynamic Asset Allocation, unknown categories.
10. Section 87A rebate and basic exemption: model or only note?
11. Sign-off on seed values (STT, stamp duty, surcharge bands, slabs, ELSS lock-in, section numbers 196/198).
12. Smaller items: carried-forward losses, reinvested dividends/IDCW and TDS above 10,000, gifts and cost/holding.

### 5.2 Legal counsel: 77 questions in 15 groups (`2026-12-14-legal-counsel-questions-consolidated.md`)
Most urgent: placeholder legal texts live with real PAN and CAS data; breach readiness and CERT-In; Vault consent, withdrawal and head-of-family handover; the SEBI "information, not advice" line for the Scorer, fit card and rankings; MF Central "shall not store", ARN and terms. Plus the new group L (Gold and Real Estate): the asset tracking consent text I drafted, deletion on withdrawal, indicative valuations.
Counsel must see before production: Vault consent (live on staging), asset tracking consent (live on staging), Explore fit-card consent (draft, not published), the Scorer's public display.

### 5.3 Decisions only you can make
1. Fund-manager factsheet access gaps (Priority 1): 10 houses (689 funds) need a monthly hand import, 5 houses (33 funds) have no factsheet, HDFC and JM still blocked. Outcome of the 10 Nov run is not recorded. Long-term answer (ask AMCs or license vendor data)?
2. Publish the Explore fit-card consent text (`explore_portfolio_fit`) and decide when the vault-email-forwarding consent text goes live.
3. Review the sector-map CSV (400 rows, `2026-12-15-sector-map-proposal.csv`) and say "apply".
4. Read the Explore methodology text; supply 30 real fund names for QA; wording sign-off on the NEW_ admin texts (search, settings notes, users, Content how-to).
5. Admin to-do list items 4 to 7 (source changes, privacy requests, reference data, debt houses): your judgment calls.
6. Gold production flags need a second owner to approve (production is a different row); minors' gold stays out of the first release.
7. Opening-cost convention for a partly sold opening lot (parked since 4 Nov; 3 of 88 test runs fail).
8. Tax: after the CA answers, which of D2, D5, D8, D9, D10, D12 to fix and in which order.
9. Retire Scorer V1: your yes after the fresh backup.
10. Disk: more space on the VM (recommend 60 GB), and delete the old `/opt/unifolio` checkout?
11. Production readiness: IP allowlist, SMS provider vendor, pentest, backup encryption, go-live date.
12. Stakeholder messages: the combined M2 message and the M3-plus-M4 message (drafts in `Docs/orchestration`); send when you choose.
13. Fund houses' terms of use for bulk history download: you said yes if rate limits are respected; I check and pause per request.
