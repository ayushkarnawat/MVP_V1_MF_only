# QA checklist for the intern: load times, stopped SIPs, Rule Radar and the AMC release (26 Dec 2026)

**Start only after you are told the new release is on staging.** Until then, parts 1 to 4 will fail for no reason.

## Rules
- App: `https://ls-redesign.unifolio.in`. Admin: `https://admin.unifolio.in`. Chrome only (not Brave), in light and dark.
- Your own test account, with the invented statements in `Docs/CAS Files/synthetic/pdfs/realistic/` (password `MF@123`). Never type a real folio, PAN, name or phone.
- Admin rows (parts 3 and 4) need an owner account: ask to be given one, or do them sitting with the owner.
- Keep F12 > Console open. For every row write `ID - PASS`, `ID - FAIL - what you saw` or `ID - NOTE - ...`. Every FAIL needs a screenshot with the Console visible, and the time.
- **Do not press:** Action needed, Noted, Not relevant (Rule radar); Save on Data pipelines, unless the owner gave you the file and said so.

## Setup
Press Ctrl+F5 once on both sites. Upload `r2_couple_rohan_priya_10yr.pdf`, then `r3_family_minor_suresh_13yr.pdf`. Note the time each upload takes until the analytics cards appear.

## 1. Speed (stopwatch; "first" = after Ctrl+F5, "again" = coming back to the page)
| ID | Do | Pass |
|---|---|---|
| S-01 | Open Overview, first and again | about 3 s, then about 2 s |
| S-02 | Same for Portfolio | about 3 s, then about 2 s |
| S-03 | Same for Holdings, Analytics, Tax & Gains, Home, Explore, a fund page, Gold, Real estate | about 3 s / 2 s; note each page's two times |
| S-04 | After an upload, wait for the analytics cards | within about 30 s |
| S-05 | Analytics > Export PDF, all sections | ready within 60 s, never over 120 s |
| S-06 | Open the PDF | logos sharp; Common Holdings, All Stocks, Top Holdings by Fund and Top Fund Pairs complete and readable |
| S-07 | F12 > Network, reload Overview, click a large reply from `ls-staging-api` | header `content-encoding` is `zstd` or `gzip` |
| S-08 | Click through 10 pages quickly, then Back and Forward | no blank page, no endless spinner, no red Console lines |

## 2. SIPs
| ID | Do | Pass |
|---|---|---|
| P-01 | Overview, SIPs: read the active count and the monthly total; compare with Portfolio and Home | the same numbers on all three |
| P-02 | Stopped tab | each row shows "Last paid" with a date; the last payment is at least three payments old, counted from the newest statement |
| P-03 | Active tab | no SIP there has missed three payments; a quarterly SIP between payments is Active |
| P-04 | "This Month" | a payment that is due but not yet in a statement is tagged "Expected" |
| P-05 | Look for the same fund listed twice | one SIP appears once, even if its amount or day changed |
| P-06 | Journal | a SIP shown as Stopped in Overview is not treated as running here |
| P-07 | Switch between one member and Family | counts and totals add up |

## 3. Rule radar (Admin)
| ID | Do | Pass |
|---|---|---|
| R-01 | Menu "Rule radar" | has a number; four tiles; "Last read" says 7 of 7 pages OK |
| R-02 | Tab "Dates ahead" | eight dated reminders, the first on 4 Jan 2027 |
| R-03 | Tab "Everything published" | about 135 titles; "Show more" works |
| R-04 | Open one title, press "Copy for Claude" | item view opens; button shows "Copied" |
| R-05 | "Check now" | button waits, then "Last read" time is new |
| R-06 | App, Explore | group "Life Cycle" is there; other groups unchanged |

## 4. Admin: Page speed, Jobs, Data pipelines
| ID | Do | Pass |
|---|---|---|
| A-01 | "Page speed" | opens; lists parts after a minute or two of using the app |
| A-02 | "Jobs" | note every job not OK, with its name and time. `ter-daily` can show OK with 0 schemes on the old release: note it |
| A-03 | "Data pipelines", November 2026 | the houses still due are listed; note them |
| A-04 | Open a house, tab "Drop files" (do not Save) | the page opens and accepts a file for checking |
| A-05 | "History" | earlier saves show who made them |
| A-06 | With the owner only: Collector side panel, "Choose folder", one real download | the file reaches Data pipelines. This has never worked end to end yet |

## 5. AMC data on screen
| ID | Do | Pass |
|---|---|---|
| M-01 | Open an SBI and an LIC equity fund page | holdings dated 30 Nov 2026 |
| M-02 | Any fund page | a real price date, not simply today; fund size says "as on" with a month |
| M-03 | Open 10 funds of different houses, note holdings date, manager date and expense ratio | note anything older than November or missing |

## 6. Numbers did not change
Before the release, or from the truth sheet `2026-12-15-qa-truth-sheet-synthetic.md`: family value after r2 is Rs 84,10,414.74 and after r3 is Rs 95,09,159.86 (prices may have moved since; invested amounts and units must match exactly). Overview, Portfolio, Holdings and Gold must agree with each other.

## Already known, do not report as new (note only if different)
- Fund managers show October for about 21 fund houses: the November factsheets are rejected (a bug, being fixed).
- No November holdings for Groww, Bajaj Finserv, WhiteOak, Trust, Taurus, Angel One, AlphaGrep.
- December expense ratios are incomplete.
- Prices of funds nobody holds may be a few days old after the 24-26 Dec server outage.
- Returns column on Holdings; tax rules waiting for the CA; Pune and Delhi stamp duty.
