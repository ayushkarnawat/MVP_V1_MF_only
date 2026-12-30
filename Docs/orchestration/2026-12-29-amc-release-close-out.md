# AMC pipelines release: what is left (29 December 2026)

The chat that deployed `amc-all-rc1` to `factsheet-nov-rc2` is being retired. This is its hand-over.

## Factsheet download fix: on staging since 30 December

- Sundaram and Jio BlackRock factsheet downloads follow their redesigned sites. Staging runs tag
  `factsheet-nov-rc4` (`d0e9b574`: that one commit on top of `friday-ter-rc1`).
- After the deploy both downloads worked from the server (Sundaram 98 pages, Jio BlackRock 47).
- To make room, the oldest backend image (`before-lt-sips-rr`) and the unused `node:20-alpine` image and
  `frontend/node_modules` were removed. About 9.7 GiB was free afterwards.

## Open

1. Expense ratios: the 30 December 09:00 run failed (AMFI did not answer in time, `ReadTimeout`). The last good run
   was 29 December, 19:12. Check the next run.
2. Holdings by hand before 14 January: Bajaj Finserv, Angel One, Trust, WhiteOak, Groww, AlphaGrep. Taurus: no file found.
3. Collector: set up in Google Chrome on both laptops.
4. Fund page screens (real price date, fund size "as on") have not been looked at; needs an app sign-in.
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
