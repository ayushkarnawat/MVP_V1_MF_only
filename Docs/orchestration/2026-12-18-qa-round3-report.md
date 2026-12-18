# QA round 3: staging `qa-fixes-rc2` (18 Dec 2026)

Staging runs tag `qa-fixes-rc2` = `36a7d8f1dae94b14ff848be238dd5c7fedda85e8`, Alembic `0099`, deployed by the manager on 18 Dec. This report has two parts: **A** what the automated checks found (done), **B** the manual list for the owner (about 45 minutes).

## Part A: automated QA (done)

### A1. What passed
| Check | Result |
|---|---|
| API health, app, admin site | 200, 200, 200 (0.1 s each). Old link `ls-staging` still 404, as the owner decided. |
| Tag and deploy (manager's report) | Tag hash matches, backup 214 MB taken, deploy exit 0, no "Refusing to start", backend log has 0 tracebacks, Alembic stays 0099. |
| New words are really live | I crawled the public site (202 files, 4.4 MB) and found every new string: "Run in background", "Preparing your report", "Your report is ready", "Data sources", "Open Portfolio tab", "Estimates only, not tax advice", "Expense ratio missing for now", "P/E missing for now", "Not ranked yet", "Needs more history", "Too few funds in its group", "No past holdings yet.", "Your distributors", "Regulators and complaints", "Mutual fund (CAS upload)", "Whose data are you adding". |
| "New" badges | No permanent badge left in the shipped site. The manager found the text `newTag` in 2 files: it is an unused style name in the Holdings page, so no badge shows. Harmless leftover. |
| PIN directory | Loaded 164,890 offices, 19,486 PINs, 400001 gives Mumbai / MH. Matches the file I packaged. |
| Postgres-only tests | 117 of 117 pass (the 2 first failures were an unmigrated test database). None of the six known failures. |
| Front end | Types clean, lint 0 errors, 10,378 tests pass. |
| Back end (my run before tagging) | 7,161 passed in the big run, plus 2,055 on the final fixes. Known old failures only. |

### A2. Findings (nothing here blocks the owner's manual test)
| # | Finding | Who it affects | What I recommend |
|---|---|---|---|
| F1 | **The expense-ratio pull is blocked.** AMFI answered 429 for 628 of 632 pages, twice (11 minutes apart). I made one request from this laptop and it worked (200, Nov 2026 rows present, and AMFI already publishes December 2026 too), so the block is about the VM's network or the 632-page burst, not missing data. AMFI ignores the 500-row page size and gives 100 rows a page, so one pull is 632 requests, five at a time. | Every fund page's cost row, and the Scorer's cost part (Parag Parikh and others carry `DATA_INCOMPLETE:ter`). The rankings rebuild (D3) was therefore not run. | Small fix in the next release: fetch one page at a time with a short pause and retry on 429 (about 10 minutes for a night job). Until then the ratios stay at the 1 Oct figures. |
| F2 | **Five front-end "matches the backend" tests fail on a clean checkout** (3 files, home fixtures). The front-end copies of the Home and Portfolio fixtures lack the new `wealth` block and the score-card fields the backend added. In my lane setup these tests are skipped, so I never saw them red. | Nobody: test-only, not shipped. | Fix with the next release: update the contract key list and the copies together (a plain copy breaks 55 other tests, I tried and reverted it). |
| F3 | **Chain gold's stored cost does not match today's rule.** Stored ₹185,780.16 (made by the old "annual average" code); today's year-precision rule (1 July rate, 12 % making) gives ₹173,240.53; a 1 Jan day price would give ₹164,339.85. New entries use the new rule, old estimates stay as they were. | Estimated-cost gold entered before this release. | Owner decision: leave old estimates, or recompute them once. Needs your word (see M-20). |
| F4 | **The family gold "this month" line cannot be reproduced.** The manager's run of the app's own code for 1 to 17 Dec gives opening ₹547,064.25, closing ₹550,263.72, gain +₹3,199.47 (rate up), not "down ₹213". The line uses the 30 Nov value but the 1 Dec rate, so a weekend or a scope change can move it. | Gold page "this month". | M-20 asks you for a screenshot with the member scope shown, so we can tell scope from a real fault. |
| F5 | **The export-failure helper script is not on the VM.** `qa-fixes-print-diagnosis3.sh` lives on `leapswitch-redesign` only. | Only if an export fails. | If any export fails in M-03 to M-05, send me the exact message; I will give the manager the one command. |
| F6 | Parag Parikh already has a rank (Direct 3, Regular 2 in a 23-fund pool), so "Not ranked yet" should not show for it. | Fund scores table. | Checked by hand in M-14. |

### A3. Not done automatically (needs your login or the browser)
Exports, the screens, the owner-account numbers and the Add Data flow need a signed-in account, so they are in Part B. The manager's E2, E3 and Part F are the same checks as M-01 to M-12.

## Part B: manual checklist for the owner (about 45 minutes)

Use your own signed-in test account (the family with 7 members). After each row write **pass** or **fail**, and attach a screenshot where the last column says so. If something fails, send the screenshot and the row number and stop that row.

| # | Where and what to do | Pass when | Send |
|---|---|---|---|
| **Exports (the main blocker)** | | | |
| M-01 | Mutual Funds, then Tax & Gains. Pick **one member**. Click **Create report**. | A PDF downloads in under a minute, with the member name and tables with numbers. | Screenshot of the Tax & Gains screen, and the PDF |
| M-02 | Same page, scope **whole family**, **Create report**. | A PDF downloads (28 sections is slower, up to 2 minutes). | The PDF |
| M-03 | Analytics, click **Export PDF** (whole family). This was the one that failed on 17 Dec. | A PDF downloads and is not empty. If it fails: copy the exact message and the time. | PDF or the message |
| M-04 | Start the Tax report again. While it builds click **Run in background**. Open another page. | The dialog closes. A chip in the top bar says "Preparing your report... NN%", then "Your report is ready. Open". Clicking Open gives the file. | Screenshot of the chip |
| M-05 | Numbers check on the M-01 PDF: the "Unrealised total" table (long-term, short-term, total) against the Tax & Gains screen for that member. | They are equal to the paisa. | Both screenshots side by side |
| **Add data** | | | |
| M-06 | Click **Add data**, then **Mutual fund**. | A small pop-up asks which family member; the page behind does **not** change. | Screenshot |
| M-07 | In that pop-up choose a member. | The **whole page** opens with the two upload options and all later steps (not a small pop-up). Back returns to where you were. | Screenshot |
| M-08 | Click **Add Investment**, choose a member. | Same: whole page, as before (only the full-page look changes; the two steps are unchanged). | Screenshot |
| **Home and numbers** | | | |
| M-09 | Home: the wealth bar and the family cards. Investments: the donut. | Both add to 100.0 %. The property total is the same on Home, Investments and the property page. A gold **fund** may show under Mutual Funds on Home and under Gold in the donut (by design). | Screenshots of Home bar and donut |
| M-10 | Investments donut: hover Real Estate. | If the property has a loan: Value shows, Invested and Gain show a dash. No loan: all three show and add up. | Screenshot |
| M-11 | Gold page: the dates. Add a gold purchase and a property. Click every date field. | Each date opens a calendar and cannot be typed by hand. | One screenshot per flow |
| **Explore and scores** | | | |
| M-12 | Explore, news tab on a fund page: click a news row. | A row with a source opens the **source site** in a new tab. A row without a source reads "Open Portfolio tab ›" and opens the fund's Portfolio tab. No dead arrows. | Screenshot, and tell me which rows failed |
| M-13 | Watchlist: tick **Compare** on two funds, then open compare. | A compare tray appears and compare opens. (Max 3.) | Screenshot |
| M-14 | Fund scores table: Parag Parikh Flexi Cap Direct Growth, and any fund that says "Not ranked yet". | Parag Parikh shows rank 3. A not-ranked fund shows a tooltip: "Needs more history", "Too few funds in its group" or "Data missing". | Screenshot |
| M-15 | A held fund's page: the score card. | The card sits below a full-width band; no big empty white space on the left. | Screenshot |
| M-16 | A fund page's "Key numbers" and "Fund at a glance". | They show the **same** expense ratio, with its month. A fund with no value reads "Expense ratio missing for now" (or "P/E missing for now"). | Screenshot |
| **Profile and small items** | | | |
| M-17 | Profile menu. | "Documents" and then "**Data sources**" are there. Data sources opens a page. | Screenshot of the menu |
| M-18 | Add property, step with the pin code: type **400001**. | The locality fills in (Mumbai; you can still edit it). | Screenshot |
| M-19 | Contacts: the suggestions. | Titles read "Your distributors" and "Regulators and complaints". | Screenshot |
| M-20 | Gold page: the month line ("down ₹…") with your member scope visible, and the Chain gold holding's cost. | **Tell me**: do you want old estimated gold costs left as they are, or recomputed once? And send the screenshot so I can compare with F4. | Screenshot and your decision |
| M-21 | Look through the app for a permanent "New" badge (Profile, Holdings, Investments, Gold). | None on the menu items. | Say "none" or a screenshot |
| **Admin and safety** | | | |
| M-22 | Admin site: Jobs and Scorer review. | Both open. `ter-daily` may show a failure today (see F1). | Screenshot of Jobs |
| M-23 | Console: press F12 on Home and on a fund page. | No red errors. | Screenshot if any |

When you finish, paste your pass/fail list and the screenshots here. I will then write the final round-3 result and the short list of fixes for the next release (F1 to F3 plus whatever fails).
