# AMC pipelines release: what is left (29 December 2026)

The chat that deployed `amc-all-rc1` to `factsheet-nov-rc2` is being retired. This is its hand-over.

## Fixed, on the shared branch, not yet on staging

- Sundaram and Jio BlackRock factsheet downloads follow their redesigned sites (`c4b2aa71`; tag
  `factsheet-nov-rc4` is that one commit on top of `friday-ter-rc1`). Both checked against the live sites from a laptop.
- It goes to staging with the next deploy. It must be there before the monthly factsheet job on 10 January.
- The staging server had 7.9 GiB free on 29 December and a backend rebuild needs 10 GiB. The large items are
  the old backend images (`before-lt-sips-rr`, about 2 GB, is the oldest).

## Open

1. Expense ratios: the 29 December run failed on AMFI's rate limit. Check the run of 30 December, 09:00.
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
