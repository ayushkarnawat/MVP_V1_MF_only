# AMC pipelines release: what is left (29 December 2026)

The chat that deployed `amc-all-rc1` to `factsheet-nov-rc2` is being retired. This is its hand-over.

## Factsheet download fix: on staging since 30 December

- Sundaram and Jio BlackRock factsheet downloads follow their redesigned sites. Staging runs tag
  `factsheet-nov-rc4` (`d0e9b574`: that one commit on top of `friday-ter-rc1`).
- After the deploy both downloads worked from the server (Sundaram 98 pages, Jio BlackRock 47).
- To make room, the oldest backend image (`before-lt-sips-rr`) and the unused `node:20-alpine` image and
  `frontend/node_modules` were removed. About 9.7 GiB was free afterwards.

## Open

1. Expense ratios. The 27 and 29 December runs failed because AMFI refused further requests (`429 Too Many
   Requests`) after a few hundred pages. The 30 December 09:00 run failed differently: AMFI did not answer in time
   (`ReadTimeout`), no refusal. Both are AMFI's site, not a fund house's. Rerun at 09:23 on 30 December succeeded in under a minute (8,559 of 8,912
   schemes matched). The current version fetches one file instead of hundreds of pages. Nothing to do.
2. Holdings by hand (due 14 January): the owner reported on 30 December that these are mostly done. Not rechecked here.
3. Collector: set up in Chrome on the owner's laptop (owner, 30 December); the intern is being told.
4. Fund page: the database has price dates of 29 December for 4,019 of 4,326 live funds, and fund sizes as on
   30 September for 4,135. The screen itself has not been looked at (needs an app sign-in).
5. DSP (newest September) and Canara Robeco (newest October) have not published November factsheets. Their November holdings are loaded.
6. Angel One and Groww refuse the staging server (403).
7. Unifi Liquid holdings stay held: their file mixes percentages and fractions.
8. Rule Radar jobs belong to the chat "LeapSwitch regulator pages check"; not checked here.
9. Name lookups failed on the server from about 24 to 26 December. Cause not found; not seen since.

## Nothing to load

Six Bandhan funds and Sundaram Micro Cap Series III have no November holdings: each either started after
30 November or had stopped publishing a price (or matured) before it.

## Rollback

No special copy is needed while staging is healthy. To go back a release, rebuild from the earlier tag.
