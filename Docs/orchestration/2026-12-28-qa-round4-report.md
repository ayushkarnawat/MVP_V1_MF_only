# QA round 4: load times, stopped SIPs, Rule Radar (28 Dec 2026)

Release `lt-sips-rr-rc1` (`27b3e3a5`, Alembic 0104), on staging. Status: **automated part done; manual list done except Rule radar (R-01 to R-12); server check open.** Issues are recorded and nothing is fixed (owner, 28 Dec).
Part B is `2026-12-28-qa-round4-manual-list.md`. The server check is `qa-round4/server_check.sql`, run by the manager.

## Part A: automated

Three places: the live site from outside (signed out), the deployed code on a laptop with invented families on a real Postgres and a real browser ("lab"), and the suites run on this code before the deploy (26 Dec). Nothing was signed in to or changed on staging.

### A1. Passed
| What | Result |
|---|---|
| Live app, Admin and API | All answer in 0.3 to 0.4 s; Admin data refuses a signed-out visitor (401); a missing script gives 404 |
| Live files | 210 app and 2 Admin files, all 200, compressed, kept for a year; first load 449 kB (Admin 193 kB). Same parts as a build of the tag; the new texts are live |
| SIP statements | 28 of 28 cases (33 files), each a real sign-up and upload: status, last payment, count, amount and December list as expected |
| Family statement (r2) | 8 of 8 holdings with the right owner and units; cost within Rs 0.44; family total equals the members; the same file again is refused |
| 7 broken files | Six refused with a clear message, the one without a password imported (by design); holdings unchanged |
| 46 app pages | Desktop light and dark: no script error and no server error (5xx). Gold, Real Estate and the document pages could not be judged (A3). Phone: its own dashboard opens in dark |
| Analytics after an import | 8 s (10 funds) and 15 s (45 funds); target 30 s |
| Full family PDF | 50 s for 476 pages, alone on the laptop; target 60 s. No broken text, no empty page. Before the release the PDF step alone took 196 s |
| Admin | 20 pages open without an error |
| Rule radar | 7 of 7 pages, tiles, tabs, Show more, item view, Copy for Claude, empty note cannot be saved, decision lowers the count; Ops can read and has no decision buttons. Five real documents (4 SEBI, 1 RBI) read from the laptop |
| Server log of the lab | No traceback |

### A2. Findings (none comes from this release's code, except that F3 shows more often)
| # | What | Who sees it | Weight | Recommendation |
|---|---|---|---|---|
| F1 | **Tax & Gains is slow.** Lab: 5 to 7 s with 10 funds, 26 s with 45 funds. It reads the same tax rule and fund class again for every lot (2,179 database questions, 952 of them the tax rule). Missed by the load times work, because that lab had no tax rules, so the page ended at once. | Everyone who opens Tax & Gains; worse with many funds. Staging not measured yet | Medium | Fix: read each rule once per request. Same numbers, tested before and after |
| F2 | Tax & Gains, "Unrealised gain" with a loss: the small line reads "₹-₹11,80,907 long-term" (`TaxTiles.tsx`, the text has a ₹ and so has the number). | Families with an unrealised loss | Low | Fix with F1 |
| F3 | "Monthly SIP total" counts a **quarterly** SIP in full every month (₹14,999 a quarter counts as ₹14,999 a month). Old rule, but quarterly SIPs now stay Active, so it shows more often. | Families with a quarterly SIP | Low to medium | Owner decision: count one third, or leave |
| F4 | "Today" differs between Portfolio (yesterday's units, decision BD4) and Mutual Funds Overview (today's units), only when a purchase falls on the latest price day (lab: ₹9,231 and ₹9,317). | Rare | Low | Overview should use the same rule |
| F5 | Home can show ₹1 less or more than Overview: one adds rounded rows, the other exact ones (…701.49 and …701.51). | Rare | Low | Fix with F4 |

### A3. Not covered
- Anything signed in on staging, and staging's own speed: manual list and Admin, Page speed.
- Gold, Real Estate, Vault, Documents: the lab has no published consent texts, so they only showed their error state. Explore lists, look-through and overlap: the lab has no market data. All are in the manual list or were tested in earlier rounds.
- Whether the seven regulator pages open **from the server**, the jobs since 26 Dec and the emails: server check, and R-02, A-02, E-01.
- The manager's deploy report has not been received here.

## Part B result: the owner's manual QA (28 Dec 2026)
**Owner, 28 Dec: record the two issues M1 and M2, do not fix anything yet.**

| Rows | Result |
|---|---|
| L-01 to L-09 | PASS. Tax & Gains 6 s the first time, then at once (F1). The other tabs about 2 s the first time, then at once |
| P-01, P-03 to P-06 | PASS |
| P-02 | FAIL, see M2 |
| S-01 to S-09 | PASS |
| R-01 to R-12 (Rule radar) | **Not in the owner's results. Open** |
| A-01 to A-03, E-01 to E-03 | PASS |
| W-01 to W-03 | Sent as pass, but these can only be seen in January (from 1 Jan, 5 Jan, and before a chosen deadline). Kept as **due** |

### Issues found by the owner: recorded, not to be fixed until the owner says so
| # | What | Where it comes from | Weight |
|---|---|---|---|
| M1 | **Sign-up, step 5 "What would you like to connect first?": Gold and Real estate say "Coming soon"** and cannot be chosen, although both are live in the app. | Fixed text: `frontend/src/features/auth/redesign/finishCopy.ts` lines 40 and 41 (`comingSoon: true`). Not changed by this release | Medium: a new user is told that two finished parts do not exist |
| M2a | **PDF, "At a glance" (synopsis), page 4 of the owner's 207-page family report:** "Top stocks" runs over into "What's small", so names, percentages and bars are printed on top of each other. The names in "Mix" are cut to one letter ("E…", "D…", "O…"). | The screen's `SynopsisBand` is printed on the narrower paper page (`print/groups/overview/OverviewSections.tsx`). Its files were not changed by this release | Medium: the first numbers page of the report looks broken |
| M2b | **PDF: no fund house logos.** | The report never had them (nothing in `frontend/src/print` draws one), so it is a missing feature and not a fault of this release. Row P-02 of the manual list was worded wrongly by Claude: the sharper logos of this release are Unifolio's own, and the file holds one on each of its 207 pages | Low |

Missed by the automated part: the PDF was checked for time, text and empty pages, not by looking at the pages; the sign-up was tested through the API, not on the screen.
