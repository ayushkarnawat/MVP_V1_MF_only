# Staging deploy record: load times, stopped SIPs, Rule Radar (26 and 29 Dec 2026)

Guide: 2026-12-26-staging-deploy-guide-lt-sips-rr.md. Tag lt-sips-rr-rc1 = 27b3e3a5. Alembic 0102 -> 0104.

```
1. PART A (26 Dec, laptop)
   Tag hash matches; amc-contained. Migration up, down to 0102, up: no errors, head 0104.
   Postgres-only tests: 118 passed, 2 failed. Same 2 fail on the AMC release (dbb3e70d, 117 passed), so not from this release:
     tests/functional_postgres/test_assets_cascade.py::test_postgres_account_deletion_removes_every_new_table
     tests/functional_postgres/test_assets_cascade.py::test_postgres_share_sum_rules_and_null_external_owners
     error: psycopg2.errors.UndefinedTable relation "users" does not exist
   Rule Radar tests: 106 passed, 0 skipped.
   Full suite, 14 batches: 16,241 passed, 0 failed, 44 skipped, 4 xfailed.

2. B1: leapswitch-redesign, dbb3e70d, clean, 0102, all containers up, 5.4 GB free (6.8 GB after cache prune), contained.
   B5: folios 109, without_date 0, differs 0, so D1 skipped.

3. VM: 27b3e3a5, Alembic 0104 (head). Health 200 x3, app 200, admin 200, page-speed 401, radar 401,
   radar text found in dist-admin/assets/admin-CPW_cnF8.js. Containers backend, worker, caddy, postgres up.
   Backup before the switch: unifolio-20261226T121941Z.sql.gz (224,203,399 bytes).
   C7: asset 200 public, max-age=31536000, immutable; not-there.js 404; /portfolio 200 no-cache + strict-transport-security.
   C8: cron same as before.
   B6 (26 Dec): pages 7/7 (sebi_circulars 25, sebi_master 25, sebi_press 25, sebi_regulations 44, rbi_notifications 34,
   incometax_news 10, amfi_updates 13), documents 2/2, package_list yes (newest 1.5.1), exit 0.

4. E3 (owner's account; milliseconds, first visit / again)
   Page           Target        Before          After
   overview       3000/2000     28551 / 2268    3441 / 1857   (first visit just over target)
   portfolio                    1312 / 873      1256 / 532
   holdings                     659 / 623       751 / 592
   transactions                 162 / 129       130 / 127
   analytics                    180 / 129       122 / 133
   history                      30 / 66         27 / 67
   explore-fund                 2625 / 2042     2743 / 2137   (slower)
   gold                         352 / 300       802 / 314     (first visit slower)
   real-estate                  169 / 165       288 / 172     (slower)
   tax                          1446 / 1453     1490 / 1572   (slower)
   home                         964 / 1042      761 / 736
   Full PDF: before 235.4 s (one run, 4,859,514 bytes). After 22.4 / 19.7 / 19.7 s (2,512,221 bytes).
   Small PDF: before 18.6 s. After 4.2 / 2.1 / 3.2 s. Contents of the smaller full PDF not inspected.
   Analytics ready after an import: D2 NOT RUN (owner's statement not re-imported).
   Admin Page speed, week of 28 Dec: Analytics rebuild after an import averaged 1 min 31 s, slowest 5 min 8 s,
   8 of 13 slow (week before 29.7 s). Target 30 s. NEEDS A LOOK.

   measure tables:
--- first.before.txt
| Page | A | B | Faster | Same data |
| --- | --- | --- | --- | --- |
| overview | 28551.48 ms | - | - | - |
| portfolio | 1311.59 ms | - | - | - |
| holdings | 659.42 ms | - | - | - |
| transactions | 161.66 ms | - | - | - |
| analytics | 179.87 ms | - | - | - |
| history | 30.02 ms | - | - | - |
| explore-fund | 2624.89 ms | - | - | - |
| gold | 351.81 ms | - | - | - |
| real-estate | 168.98 ms | - | - | - |
| tax | 1446.43 ms | - | - | - |
| home | 964.15 ms | - | - | - |
temporary session deleted
--- first.after.txt
| Page | A | B | Faster | Same data |
| --- | --- | --- | --- | --- |
| overview | 3441.46 ms | - | - | - |
| portfolio | 1255.67 ms | - | - | - |
| holdings | 751.40 ms | - | - | - |
| transactions | 130.18 ms | - | - | - |
| analytics | 122.15 ms | - | - | - |
| history | 26.79 ms | - | - | - |
| explore-fund | 2743.00 ms | - | - | - |
| gold | 801.85 ms | - | - | - |
| real-estate | 288.23 ms | - | - | - |
| tax | 1490.05 ms | - | - | - |
| home | 760.52 ms | - | - | - |
temporary session deleted
--- again.before.txt
| Page | A | B | Faster | Same data |
| --- | --- | --- | --- | --- |
| overview | 2267.63 ms | - | - | - |
| portfolio | 873.22 ms | - | - | - |
| holdings | 622.89 ms | - | - | - |
| transactions | 128.80 ms | - | - | - |
| analytics | 128.93 ms | - | - | - |
| history | 65.62 ms | - | - | - |
| explore-fund | 2041.80 ms | - | - | - |
| gold | 300.14 ms | - | - | - |
| real-estate | 165.47 ms | - | - | - |
| tax | 1452.92 ms | - | - | - |
| home | 1041.90 ms | - | - | - |
--- again.after.txt
| Page | A | B | Faster | Same data |
| --- | --- | --- | --- | --- |
| overview | 1857.31 ms | - | - | - |
| portfolio | 532.48 ms | - | - | - |
| holdings | 592.10 ms | - | - | - |
| transactions | 126.79 ms | - | - | - |
| analytics | 132.65 ms | - | - | - |
| history | 66.50 ms | - | - | - |
| explore-fund | 2136.71 ms | - | - | - |
| gold | 313.88 ms | - | - | - |
| real-estate | 171.94 ms | - | - | - |
| tax | 1571.57 ms | - | - | - |
| home | 735.53 ms | - | - | - |

5. SIP diff: active 16 -> active 14, stopped 2.
   Motilal Oswal ELSS Tax Saver Fund Direct Growth, 15999.20, last paid 2026-05-08: three or more payments missed.
   Parag Parikh Flexi Cap Fund Direct Growth, 2999.85, last paid 2026-08-06: three payments missed.

6. E4: the intern ran the QA checklist and reported it done (owner's statement; rows not reviewed here).
   E5: Page speed opens and lists parts.

7. RULE RADAR (29 Dec)
   F1: one item (package), eight dated reminders 2027-01-04 to 2027-12-06, none sent.
   F2 run 1: {"emailed":1,"new":130,"pages_ok":7,"pages_total":7} exit 0. Run 2: {"emailed":0,"new":0,...} exit 0.
   Mails: one (newer statement reader). Seven sources mailed 0. No page failed.
   F4 cron installed, four lines. CHANGED FROM THE GUIDE on the owner's word: reg-watch-poll is 5 17 * * 5 (Fridays),
   not 5 7-23/2 * * *. Others as written: reg-watch-weekly 30 17 * * 5, amc-arrivals-daily 20 9 1-25 * *,
   aaum-quarterly 30 9 * * 1. Old schedule saved on the VM: ~/crontab.before-lt. New: ~/crontab.lt-rr.
   F5: aaum-quarterly exit 0 {"quarter_end":"2026-09-30","saved":8569}; classify-funds-daily exit 0;
       ter-daily exit 1: "ALERT ter-daily: 278 of 580 pages failed" (not rerun).
   F6 (Admin, owner signed in): menu 31; four tiles; Last read 7 of 7 OK; Dates ahead lists eight; Everything
   published shows 50 then Show more; item view opens; Check now updated Last read to 16:11.
   "Copy for Claude" said "Could not copy. Allow the clipboard" in the app's embedded browser: recheck in Chrome.
   Explore "Life Cycle" group and the mail's arrival: not checked here.

8. E6: after the deploy 0 tracebacks to 28 Dec; 0 on 29 Dec from 14:00 to about 16:15. Home/Overview morning check: due 30 Dec.
   F7: after Monday 4 Jan 09:30 aaum-quarterly OK; from 1 Jan 09:20 arrivals mail: due.

9. DIFFERENCES FROM THE GUIDE
   - The owner's own account was used for timings, not a QA household (read-only).
   - D2 not run. F5 run before F4. reg-watch-poll weekly instead of every two hours.
   - A3 run with -rs, which hid the FAILED summary lines (names compared by hand).
   - A4 run in 14 batches (one process ran out of memory).
   - First C6 attempt stopped by the disk guard (7 GB free); old images and build cache removed with approval.

10. GATES (all approved by the owner in chat): C1, C2-C4 "Yes, go ahead", C5 "Yes, run C5" (26 Dec 18:46),
    C6 "Yes, deploy", disk "Yes, free it", F4 yes on 29 Dec with Rule radar weekly.
```

## Open after this deploy
- **Rule radar Fridays is only in the server's cron.** The code (backend/app/services/admin/job_catalog.py and
  deploy/leapswitch/crontab.leapswitch) still says every two hours, so the missed-run watcher records and mails
  "did not start" for reg-watch-poll, and reinstalling cron from the repo would undo Fridays. Fix: change both to
  5 17 * * 5 and redeploy the backend. 26 such missed runs were recorded 26-29 Dec (no cron line at all then).
- With weekly reading, the SEBI pages list only the newest 25 or so titles: a busy week could be missed.
- Analytics rebuild after import well over its 30 s target (see 4).
- ter-daily: 278 of 580 pages failed.
- System page "Cron vs registry" was checked before the install; reg-watch-poll will keep differing until the fix.
- November factsheets rejected but shown as waiting; VM DNS outage cause unknown; G1 restore test due before 1 Jan.
- VM disk: 9.3 GB free; the next backend rebuild needs about 10 GB.

## Second release the same day: tag `friday-ter-rc1` (10365b23), deployed 29 Dec about 19:05 IST
Alembic unchanged (0104). Rollback: image `leapswitch-backend:before-friday-ter`, git branch `before-friday-ter` (c8bd5c62,
which another session had deployed an hour earlier and which this release includes). This closes the first four "Open" items above.
- **Rule radar on Fridays** in the job list and the repo's cron file, not only in the server's cron. No missed run since.
- **SEBI "newest only":** no change. Items are newest first, so one can only be lost if no already-seen title is left
  on the page, and the app raises `no_known_rows` then. About 25 circulars cover two months.
- **Analytics rebuild:** cause was live mfapi.in history fetches for every peer priced over 3 days ago (30 s hangs).
  Now only peers with nothing to compare. On staging: all 4 accounts rebuilt in 69 s (06:30 run that day 3 m 39 s),
  slowest price wait 0.14 s. A rebuild straight after an import was not timed.
- **Expense ratios:** AMFI capped the JSON feed at 100 rows a page. Now the Excel download. On staging: 39 s, exit 0,
  month 12-2026, 8555 of 8900 plans matched (the failed run matched 4444).
- Tests: full suite run before the push; the one failing batch (stand-ins in offline export scripts, one sample file)
  was fixed and those files rerun green. Independent review: safe to deploy.
- Known, accepted: a failed Friday read or mail is retried a week later ("Check now" runs it at once); peers with no
  stored price are still fetched live; Source checks still probes the old JSON feed.
