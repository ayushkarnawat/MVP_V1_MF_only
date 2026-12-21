# Combined QA checklist (the one QA round; M1 to M4, the MF release, Explore, Scorer V2, Gold and Real Estate, Admin and the Vault upload written; Debt Explorer to follow)

**Living document.** Started 19 Nov 2026 when M1 went to staging. Each milestone adds its section when it is frozen (the deploy guide's "facts for the checklist"), so by the end of M4 this is the one list for the single QA round the program plan calls for (`2026-11-17-program-execution-and-deployment-plan.html`, section 10). Milestones get only a quick verify when they deploy; everything below is checked **once, together, after M4**, then each defect becomes a failing test first, then a fix, then a patch deploy.

**Where:** `https://ls-redesign.unifolio.in/` (and `https://ls-staging.unifolio.in/` for the old-link items), in a private window. **Data:** invented households only (the synthetic statements in `Docs/CAS Files/synthetic/pdfs/`, password `MF@123`); no real folio, PAN, name, email or phone is ever typed in. **Sizes:** 1280x600, 1366x650, 1440x810, 1536x730, 1920x1080, Chrome and Edge, light and dark (Firefox and Safari for the tutorial fallback in M4). **Phone** screens are out of scope for the redesign. **Record:** Pass / Fail / Note per row; a failing row goes to the defect list with the size, browser and a screenshot.

## How to report a defect (read this first)
For every row that fails, or looks odd, write one line in the defect list and attach **all four** of these:
1. **Screenshot** of the whole browser window (not just the page), showing the problem. If it moves or flickers, a short screen recording is fine.
2. **Page address**: copy the full text from the address bar (for example `https://ls-redesign.unifolio.in/explore/...`). For the admin site, the address starts with `https://admin.unifolio.in`.
3. **Time**: the date and the time to the minute, with the time zone (IST), when you saw it.
4. **Account**: the test account you were signed in as (the email you used, never a real person's), and whether it was the testers' site or the admin site. Also say the browser (Chrome or Edge), light or dark, and the window width (1280 px or 375 px).
Then add the row id (for example EX-05) and what you expected versus what you saw, in one or two plain sentences. Never type a real folio, PAN, name, email or phone number anywhere; use only the invented test accounts you were given. If a row says "check the wording against the guide", read the named guide and say in your note whether the screen matches it.

Note on the guard (M1): the per-network limit counts the network you test from. After a limit test wait 10 minutes (or use another network) before the next real sign-in.

---
## M1 (deployed 19 Nov 2026, tag `m1-rc`, Alembic 0054): sign-up and sign-in (Batch B), holdings hygiene (Batch C)

### Step 9 of the M1 guide (the owner's private-window checks, still open)
| # | Check | Expected | Result |
|---|---|---|---|
| M1-01 | Open the sign-up screen and the log-in screen at the five sizes | Both open; **no scrolling** at any size; the login screen has **no "OR" separator** (Google is off) | |
| M1-02 | Onboarding "How do you usually invest?" at the five sizes: first with nothing chosen, then press Continue with both questions empty | Fits with **no scrolling** in both states (the messages tighten the spacing); the two notices and Continue are all visible; labels read `I’m just getting started` and `Fund my children’s education` (curly apostrophes) | |
| M1-03 | Mutual Funds holdings: expand a fund held by two members in Family Combined | The **full folio number** shows; the eye icon hides **all** folio numbers (holdings, fund page rows, ledger row detail, opening-balance dialog, the import "unidentified funds" dialog); hidden form is `XXXX` + last four + sub-folio; Copy is dimmed with the tip "Show the number to copy it" while hidden; the choice survives a reload; default is shown | |
| M1-04 | Analytics: the category donut for a household with funds from houses that spell a category differently | One slice per category (no two labels differing only by "Scheme"/"Schemes"; Sectoral and Thematic are one slice); the slices add to 100% and match the header | |
| M1-05 | **Old link**: `https://ls-staging.unifolio.in/`, sign in with a test account and a real code | Works; nothing on the old page looks different; a rate-limit message (if triggered) still reads as a sentence | |

### Sign-up, sign-in and codes (Batch B)
| # | Check | Expected | Result |
|---|---|---|---|
| M1-06 | Log in with an email, then press Get OTP again at once for the same address | The button turns into a disabled countdown ("Get OTP again in 00:NN"), counting down each second, with one red line under it ("For your security, a new code can be requested once a minute."); at 00:00 it is live again; typing a different address makes it live at once | |
| M1-07 | Same on the Mobile number tab | Same behaviour; `98765 43210` and `+91 98765 43210` count as the same number | |
| M1-08 | On a code screen, press Resend while the server holds the code | The wait shown is the server's, not a fresh minute; with the network switched off a failed send adds **no** cooldown; the latest message is the one visible | |
| M1-09 | Leave the tab in the background for a minute during a countdown, then return | The countdown shows the real time left (catches up at once) | |
| M1-10 | Screen reader (NVDA or VoiceOver) on the login hold | One polite announcement ("Get OTP is unavailable for N seconds. For your security, …") when the hold starts and "You can request a new code now." when it ends; not read every second | |
| M1-11 | Per-network limit: from one network ask for sign-up or login codes for 11 different test mailboxes you control inside 10 minutes | The 11th shows "Too many attempts from this network. Try again in N minutes." (singular "minute" when 1); the same address is never limited by it; wait 10 minutes after | |
| M1-12 | Keyboard: Tab through log-in, sign-up, onboarding, All set | A deep-green focus ring is visible on every control; the pressed button label is white on the deep green; the chip check marks are dark on the green | |
| M1-13 | Sign-up details screen with empty fields and a server error; the All set retry message (stop the network, press Go to my dashboard) | Both fit **without scrolling** at the five sizes | |
| M1-14 | Import a statement for a member whose PAN is not in the file | An amber warning block with two lines names who the funds are imported for; "Import for these people" imports for them; readable in **dark mode** (both lines, border) | |
| M1-15 | After a real import, watch the All set screen | The third row ticks at about 2.5 s (with a small pop); the left paragraph and the right heading change about half a second later; "Go to my dashboard" works at any moment; with reduced motion there is no pop | |
| M1-16 | Same email in two spellings (`A@Example.com`, a trailing space) and a phone in two spellings | They are the same account; two addresses in one email field are refused | |

### The four Head of Family emails (real inboxes, Batch B)
| # | Check | Expected | Result |
|---|---|---|---|
| M1-17 | Run a Head of Family change between two test members whose inboxes you control; open the emails in **Gmail web, Gmail app, Apple Mail and Outlook if available** | Branded layout with logo, tag, two-colour headline, round picture, blocks and footer; light and dark; phone width; pictures load; names correct and never markup; "their", never a guessed pronoun; **DM Sans / Manrope load in Apple Mail and iOS Mail**, other programs use their normal fonts | |
| M1-18 | Email 2 (undo): the date line and the link | Reads like "10 November 2026, 5:07 PM IST"; the button and the copy-and-paste box carry the **same full link**; the link works once and only for the previous head | |
| M1-19 | Email 4 (changed back) | The wording the owner approved on 19 Nov "for now" reads right; **a designer's pass on the pictures and this email is still open** | |

### Holdings hygiene (Batch C)
| # | Check | Expected | Result |
|---|---|---|---|
| M1-20 | Fund Manager Allocation, Cards and Table | The "Assumed main manager" sentence appears nowhere; values and order unchanged | |
| M1-21 | Import that adds a member while viewing one person | The drop-down lists the new member without a reload and the page lands on **Family Combined**; an import that adds nobody stays on the person; a wrong-person import (new or existing person) lands on **that person**, also when started from Family Combined | |
| M1-22 | Ledger row detail | The Folio line shows (stored results were rebuilt at deploy) | |

### Looked at and decided later (from the reviews; not defects until the owner says)
- The eye button is 22 px (the workbook's size; the web guideline minimum is 24 px) and has no tooltip; the hidden Copy tip is a `title` only (a keyboard user does not see it); in dark mode the eye's hover background equals the surface.
- The phone dashboard always opens on the first member (it has no Family Combined landing after an import): a phone design difference, not a break.
- The developer-only `ImportHealth` page prints folios without the eye (not a user screen).
- A folio with a slash early in the text hides less than a folio with a trailing sub-folio; a folio of four characters or fewer shows in full (both as the workbook specifies).
- The undo email's picture and the round shapes are placeholders until the owner's own pictures replace them (same file names).

---
## M2 part 1 (deployed 20 Nov 2026 from `2026-11-20-staging-deploy-guide-m2.md`, tag `m2-rc`, Alembic 0054): the numbers (Batch A), shared Home graph, movers backend, tutorial pop-up
Part 2 of Batch D (benchmark checklist and legend, the day's-change pop-up, the Overview graph) is in the next table (M2-15 to M2-28). The chart end-date rule needed no change (guard tests only).

| # | Step | Expected | Result |
|---|---|---|---|
| M2-01 | Analytics, Category Ranking and Performance Ranking for a household with Growth funds | Every held Direct Growth fund shows "rank of N"; the N is the same in the ranking and in the category average card for the same category and plan | |
| M2-02 | Large & Mid Cap (Direct) and Corporate Bond (Direct) | "out of" 33 and 21 (they were 32 and 20) | |
| M2-03 | A held IDCW or Bonus plan whose fund has a Growth plan | The row says it is ranked as the Growth plan (RK-8 label); a held fund with **no** Growth series reads that it has no Growth option and is not ranked (not "Not enough history") | |
| M2-04 | Category average: Sectoral/Thematic (Direct), Liquid (Direct) | About 0.27 (1Y) and 13.80 (3Y) for Sectoral/Thematic; about 2.13 (1Y) and 4.28 (3Y) for Liquid (the before and after table in the M2 guide); fund counts equal the rank's counts | |
| M2-05 | Home tile and Mutual Funds holdings column for the same household | The two XIRR figures agree and both show the as-on date; the same household's figure does not jump between a weekday and the weekend | |
| M2-06 | A fund held under a year | Shows the return since purchase labelled "not annualised", not a three-digit percentage; the holdings table's column says the same | |
| M2-07 | A fund whose flows net to zero on one day (invented test data) | A dash, not 0% | |
| M2-08 | The fund score and the fund page peer list and charts for a Growth fund | A score is shown; peers are Growth funds of the same plan only (no IDCW or index series in the lists) | |
| M2-09 | Home: the wealth graph at all period buttons, custom dates, the benchmark drop-down, hide values, light and dark | **Looks and behaves exactly as before the release** (D-3 moved the graph without changing it); each benchmark line and its text is visible in its own colour: Nifty 50 blue, Nifty 500 violet, LargeMidcap 250 amber, Midcap 150 indigo, Smallcap 250 teal | |
| M2-10 | Both import screens (Request from CAMS, and the waiting screen): the "Watch how it works, 53 seconds" link | The pop-up opens, the video plays muted, the four chapter chips jump to 4, 13, 37 and 41 s, "Watch again" and "Request Statement on CAMS" appear at the end (dark label on the bright green); Escape, the cross and an outside click close it; focus is trapped and returns to the link; phone width and dark mode readable; with the system's reduced-motion setting the video does not start by itself | |
| M2-11 | Tutorial wording against the CAMS screen | The tutorial says "from ten years ago to today" and "With zero balance folios"; the live CAMS form's wording may differ: **owner to check and tell the designer** | |
| M2-12 | The CAMS name and page and a promotional banner photo appear in the video | **Manager's sign-off needed** (not legal advice): keep, blur or reshoot | |
| M2-13 | The next morning's 14:10 digest mail | Lists a `PEER_HISTORY failed=<n> of <m>` line from the 06:00 run, with a small n | |
| M2-14 | Old link `https://ls-staging.unifolio.in/` | Works; shows the same new numbers; nothing else different | |

### M2 part 2: charts and the day's-change pop-up (Batch D, second part)
| # | Step | Expected | Result |
|---|---|---|---|
| M2-15 | Home graph: open the benchmark control | A checklist (not a drop-down); at most **3** boxes can be ticked, a fourth shows "Choose up to 3"; the last ticked box cannot be unticked; the recommended one says "(recommended)"; the choice survives a reload and is the same on the Mutual Funds Overview | |
| M2-16 | Home graph with 1 benchmark chosen | Reads exactly as before the release (the line, "Nifty 500 +12.3%" under the value, the notes), plus one legend chip | |
| M2-17 | Home graph with 2 and 3 benchmarks | One line per benchmark in its own colour (Nifty 50 blue, Nifty 500 violet, LargeMidcap 250 amber, Midcap 150 indigo, Smallcap 250 teal); an end label names each line and the labels do not overlap; hovering names the benchmarks; teal against green and indigo against violet are told apart by their labels | |
| M2-18 | Legend chips | Clicking a chip hides or shows that line and its end label; nothing is remembered after a reload | |
| M2-19 | A period that starts before a benchmark's history | That line starts where its data begins, with the note "<name> history starts on <date>."; it is never dropped | |
| M2-20 | Mutual Funds Overview | The same graph sits directly under the summary strip and above the SIP timeline; the strip and table appear first, the graph loads after; switching Family and a member changes the graph; a graph error leaves the page working; amounts show like the rest of the Overview | |
| M2-21 | Home, "What moved today" card | Unchanged; "View all by day's change" is now a live link (green, with the arrow) | |
| M2-22 | The pop-up: Fund view | Opens at once with the card's net change and totals and a "Loading every fund" placeholder; then gainers (largest first), losers, a collapsed "No change" group; the footer says the rows add up | |
| M2-23 | The pop-up: Category and Sector views | Category rows open to their funds; the sector view shows "Estimated" and the estimate footer; a view you already opened does not fetch again | |
| M2-24 | A fund whose price is late, and a fund priced only from a statement | The late fund is under "Waiting for today's price" with the clock mark and the Partial badge, never as zero; a statement-only fund is in its own block "Priced from your statement only" and is not named in Partial | |
| M2-25 | Open the pop-up on a weekend, a holiday or a morning before prices publish | It lists the last trading day's rows and the net change equals the card's, with the line "Latest prices are from <weekday date>" | |
| M2-26 | The pop-up with the network off, then on | Keeps the summary, says it could not load, "Try again" repeats the fetch | |
| M2-27 | The pop-up with values hidden | Rupee amounts become dots; percentages stay | |
| M2-28 | Pop-up keyboard and focus | Escape, the cross, "Close" and a click outside close it; focus stays inside while open and returns to the link; light and dark; at 1280x600, 1440x810 and 1536x730 | |

Known open owner decisions from this release: whether Sectoral and Thematic funds should rank in one pool (AMFI's October report counts them as two categories; `2026-11-20-rk5-cross-checks-part-2.md`); keep or remove `home-tokens.css` and the four undefined Home variables (`decisions.md`, 20 Nov).

## M3 (deployed 23 Nov 2026 from `2026-11-23-staging-deploy-guide-m3.md`, tag `m3-rc` = `9f776a34`, Alembic 0054): search (Batch K), dates (Batch E), the section index (Batch F)
| # | Step | Expected | Result |
|---|---|---|---|
| M3-1 | Top bar on every page | Ask Mira is a wide soft-green pill at the left; the family selector, + Add data, a divider and the theme toggle are at the right; the old "Search investments" input is gone | |
| M3-2 | Search box on Mutual Funds Overview: press Ctrl+S (Cmd+S on Mac) | The box opens; typing a fund house, a category, a manager, a member, a SIP or a page word shows a dropdown with chips and groups; recent funds and recent searches appear when the box is empty | |
| M3-3 | Pick a result that lives on another tab or section | You land on it with the place highlighted; if the jump needs another family member, the selector switches and an **Undo** notice appears; Undo restores the previous selection | |
| M3-4 | Press Enter with a word in the box, on each tab: Overview, Transactions, Holdings, Performance, Overlap, Other Analytics | The list you are looking at filters (Overview funds and SIPs; Transactions ledger, a type word such as "SIP" drives the type toggle; Holdings all-stocks table; Performance fund versus benchmark; Overlap pairs and common stocks; Other Analytics per-fund lists); clearing the box restores the list | |
| M3-5 | A fund name with a number ("Nifty 500", "Nifty 50") | Should find the fund (the number must not be read as an amount or a year). `decisions.md` 23 Nov records this as a finding: note whether it was fixed or still loses the word | |
| M3-6 | Home, History, Portfolio, Planning and a fund page | Jump-only search (no list filtering); Planning's three views have the box | |
| M3-7 | The all-holdings pop-up, the compare list on a fund page, Import history | Each has its own search field ("Search imports" on Import history) | |
| M3-8 | Sign out and sign in as another user | The search box shows no recents from the previous user | |
| M3-9 | "On this page" rail on Overview, Performance, Allocation, Overlap, Other Analytics | A frosted rail at the right edge lists the sections; clicking jumps; the highlight follows the scroll; Pin keeps it open; below 1100 px it is a corner pill | |
| M3-10 | Dates | Prices read "Prices as on 12 Nov 2026"; monthly data reads as a month ("Holdings as on September 2026", "Fees as on March 2026"); the market-cap list reads "Market-cap list effective 1 Jul 2026" | |
| M3-11 | Allocation and Other Analytics | A date strip sits under the tabs; an amber "N funds have older holdings" marker appears when some funds are behind; no strip appears on other tabs | |
| M3-12 | Every small "i" (hover, focus, click) | The same pop-up opens; click pins it; Escape closes it; light and dark | |
| M3-13 | Other Analytics, Valuation by Fund | No source pills, no footnote, no "As on" column; one "i" per fund | |
| M3-14 | The day's-change pop-up note | Reads "Prices as on <weekday date>" | |
| M3-15 | The old link `ls-staging.unifolio.in` | Still works; two sentences read with a month ("holdings as on September 2026", the printed-benchmark note shows "September 2026", not an ISO date) | |
| M3-16 | `GET /household/search-index` without a token | `401` (new route live and protected) | |

Known open items from this release (`decisions.md`): the Overview sold list, the Transactions period panel, the Holdings fund chip, the Performance month table, Allocation's "open this slice", picking a Planning scenario from search; the search endpoint was tested on SQLite, not yet against real Postgres data.

## M4 (frozen 24 Nov 2026, tag `m4-rc` = `355cc8a1f117210f3ec2a73a06e0ee33dac54951`, Alembic 0054; guide `2026-11-24-staging-deploy-guide-m4.md`): the PDF report (Batch I) and the floating CAMS checklist (Batch H part 2)
**The pipeline had never run end to end outside tests before the deploy: every row below is a first real check.** The manager's Claude runs step 9 of the guide (including the owner's first real export); this section is the full pass.
| # | Step | Expected | Result |
|---|---|---|---|
| M4-1 | Mutual Funds pages: the **Export PDF** button in the top bar | Visible (disabled with "Add data first" tooltip when there are no funds); opens the dialog | |
| M4-2 | Dialog choices | "Who it is for": the family or one member; "What to include": Full report, This tab, Custom (a section tree you can expand); Cover page, "Data dates on every page", "Show folio numbers" switches; "Choose at least one section" when none is ticked | |
| M4-3 | Export a Full report for the family (invented household) | A progress state, then "Your report is ready" and the file saves by itself; "Download again" saves a second copy from the browser | |
| M4-4 | Open the PDF | Cover (Prepared for, scope line, data dates), a contents page **with page numbers that match the real pages**, a heading page per tab, every section drawn for paper, a running header and footer ("Generated ... Prices as on ...", page X of Y), a notes page last | |
| M4-5 | Look for a PAN-like string and the folio numbers | No PAN anywhere; folios print in full, masked or not at all as the dialog option says | |
| M4-6 | Export one member, then "This tab" from the Allocation tab, then a Custom pick of two sections with the cover off | Each PDF matches its choice; with the cover off there is no cover and no contents | |
| M4-7 | Click Export twice in a row | The second is refused with a calm "wait" message (one report at a time, 15-second cool-down), not an error page | |
| M4-8 | A large household (the biggest synthetic statements) | Finishes; time and page count are noted; if it fails, the dialog offers "Try again", "Export fewer sections" and "Print it from your browser instead" | |
| M4-9 | A page that cannot be drawn | The report still prints; that section shows "failed to load" in place | |
| M4-10 | Open the Overlap and Other Analytics sections in a real PDF | Drawn with real data (these were not drawn with real data before the deploy: the heatmap prints as the screen's bands) | |
| M4-11 | Memory and temporary files, as read by the manager's Claude after the exports | No `500` in the log; `/tmp/unifolio-export/jobs` is empty after downloads; backend memory stays within limits | |
| M4-12 | Import, upload from CAMS | The green button opens the **floating checklist**; its first step's "Open the CAMS form" button opens CAMS; it stays on top; ticks survive a reload; light and dark | |
| M4-13 | The checklist in Chrome and in Edge; then in a browser without the floating window (Firefox, Safari) | Chrome and Edge: the floating window; Firefox and Safari: the same checklist as an in-page panel | |
| M4-14 | The checklist's closed card and banners | Closing the window leaves the closed card; no extra card around the banner | |
| M4-15 | `POST /export/report` without a token | `401` (live and protected) | |
| M4-16 | The old analytics "Download PDF" | Still works as before (left in place on purpose) | |

Known open items from this release (`decisions.md`, 24 Nov): the new wording list in each Codex report, for the owner's review (for example "Showing 15 of N fund pairs.", "<scope name>, <n> sections", "Member report · N funds · N folios"); the real recording of the CAMS walk-through video (H-5); the accepted security follow-ups (an old-file sweep at start-up, WebSocket filter, a pass tied to its job, one status code for every refusal, the Chromium sandbox); the heatmap stays as screen bands.

## XR (XIRR leads, Returns on the flip side; guide `2026-11-24-staging-deploy-guide-xirr-returns.md`, tag `xr-rc`, Alembic 0054): the two tiles, the Mutual Funds list, the Unrealised label

Run after step 8 of the guide (the stored results must be rebuilt first). Use invented households only. A young portfolio is one whose first purchase is under a year old; a mature one has several purchases and a first purchase over a year old.

| # | Check | Expected | Result |
|---|---|---|---|
| XR-01 | All Investments (Portfolio) page, young household: look at the XIRR tile | Title **XIRR**; the figure is the yearly rate (large for a young portfolio); caption `Annualised since your first investment`; amber chip `held under 1 yr`; the Lifetime / Current switch is on its own line, no overlap with the caption | |
| XR-02 | Press **Show Returns** on that tile, then **Show XIRR**, then reload the page | Title **Returns**; the plain gain (for example 6.5%); caption `Since purchase, not annualised`; **no chip**; the tile does **not** change height on either flip; after the reload it opens on XIRR again | |
| XR-03 | Mature household (several purchases, over a year) | XIRR tile with **no chip**; Returns still one press away | |
| XR-04 | A fund bought once, over a year ago, inside a mature household (Mutual Funds list) | That fund's XIRR cell shows a neutral chip `one transaction`; its neighbours show none; the household tile shows none | |
| XR-05 | Mutual Funds Overview: the same tile; switch Lifetime / Current; flip, then switch | Same behaviour as the Portfolio tile; the flipped face stays when you switch the view; each view shows its own figures and chip | |
| XR-06 | Mutual Funds list (single member, then family with a member expanded) | Columns after Gain/Loss: **Returns**, then **XIRR**; hover each header for its tooltip; the old `since purchase` line under XIRR is gone; sort by Returns and by XIRR both ways; family parents and members each show their own figures and chip | |
| XR-07 | Unrealised Gain card on both pages | The small percentage reads `+x% return on invested` with an "i"; the tooltip reads `Unrealised gain as a share of what you currently have invested. Not annualised.` | |
| XR-08 | Dark mode, then a 1280x600 window | Tiles, chips and the list read well; no horizontal scroll that was not there before | |
| XR-09 | Export the PDF report (Overview page) | The holdings table has Returns and XIRR columns and the chips; no numbers touch each other; fund names take at most three lines | |
| XR-10 | A household whose flows cannot give a yearly rate (synthetic) | Dash in both faces and both columns; **no** Show Returns button; no chip | |
| XR-11 | Performance page, fund page, Allocation fund-manager card, the phone layout | Unchanged; their XIRR agrees with the tile and the list | |
| XR-12 | Immediately after the deploy, a mature fund in the list | Returns shows a number, not a dash (the stored results were rebuilt) | |

## QA-round patches (built 25 Nov 2026; ONE combined deploy of patches 1 to 3 after everything is built; rows are added as each part lands)
All visual checks are the owner's, in this round (decision 25 Nov 2026): look at light and dark mode and at widths 1,440, 1,280, 1,100 and 1,024. Copy never changed except the named new strings.

### Visual pass (Plan 3: greens, the "i", search and benchmark hints, icon tiles)
| ID | Where and how | What you should see | Result |
|---|---|---|---|
| VP-01 | Every green button on the sign-up and log-in screens, export dialog, the CAMS checklist, the XIRR disclaimer dialog, onboarding Continue and Got it | Text is **white** on the green in every state except disabled (hover, pressed, focus ring still work); no dark text left on any green button | |
| VP-02 | The "i" next to labels (Overview cards, ValuationByFund, date strip, SIP timeline, Performance page, benchmark note, summary strips) | The "i" is clearly bigger and easier to see; hover inverts it; a keyboard focus ring shows; **no row grows taller and no label wraps** because of it | |
| VP-03 | Search box, empty, with no recent searches | One quiet hint line (the built wording) shows under the box; it disappears when you type; it is not selectable as a result | |
| VP-04 | Search results: hover or arrow onto a member row and a fund row that already says "Switches to ..." | The hover hint is **not** repeated (the tag is enough); other rows still show their hint | |
| VP-05 | Wealth graph benchmark checklist: open it, then tick a 4th benchmark | "Choose up to 3" shows as soon as the panel opens; a 4th tick turns it into the warning; the panel does not jump in height | |
| VP-06 | Home, Movers header | Underlined link look with the correct offset and a visible focus ring | |
| VP-07 | Onboarding questions 2 and 3 (investor type, goals) and the "All of it" row | Each option has a soft grey tile with a green line icon (same look in both questions); chips and rows are not taller than before at the five onboarding viewport sizes; selected rows still show the green wash | |
| VP-08 | Dark mode for VP-01 to VP-07 | Everything above reads well; no light patches | |

### D-12: the category average uses the rank's funds
| ID | Where and how | What you should see | Result |
|---|---|---|---|
| D12-01 | Performance page at 1 year, a fund with a rank | "Rank N of M" and "Category average covers M funds" show the **same M** | |
| D12-02 | The same at 3 years and 5 years | Same M for rank and average in every period; 3Y and 5Y numbers did not change from before the deploy | |
| D12-03 | The 1-year category average value, before and after (the number gate sheet) | The 1-year average moved only as the approved before and after sheet says; a fund under 3 years still reads "Not enough history" for its own rank | |
| D12-04 | A small category (few funds at 3 years) | The "thin category" note still follows the 3-year count | |

### Head of Family, part A: a statement no longer blocks the change
| ID | Where and how | What you should see | Result |
|---|---|---|---|
| HA-01 | Start a Head of Family change while a family member has a statement open (uploaded, not confirmed) | The change is **not** blocked; the old line "Finish or cancel the statement you are importing first." is gone | |
| HA-02 | Complete the change (all four codes) in that situation | You are signed out; on the sign-in screen the "Head of Family changed" notice has **one extra quiet line** (file icon) saying the unconfirmed statement was removed; with no open statement there is no extra line | |
| HA-03 | Confirm a statement and, at the same moment, press Confirm the change (two windows) | If the statement is being saved, a calm indigo notice (clock icon) says "A statement is being saved. Try again in a minute." with a **disabled grey button counting down from 1:00**, then a green **Try again**; no red error; nothing lost and the codes still valid | |
| HA-04 | Press Try again after the countdown | The change completes (or shows the notice again with a fresh 1:00 if a save is still running) | |
| HA-05 | Dark mode for HA-03 and HA-02 | Notice colours flip; text keeps contrast; the tile stays a soft grey | |
| HA-06 | Staging check by Claude (not the owner): the Postgres race tests (`test_head_change_races.py`) run on the staging database | All pass; the swap never waits and the confirm is never the one aborted | |
| HA-07 | The wording (**confirmed by the owner, 26 Nov 2026**, so this row only checks it reads as written) | "Nothing is lost, and your codes are still valid." and "A statement you had uploaded but not yet confirmed was removed. Upload the file again when you are ready." | |

### PDF export timing log (patch 1) and speed (patch 3)
| ID | Where and how | What you should see | Result |
|---|---|---|---|
| ES-01 | Run one full export on staging, then read the backend log | One extra `export timing:` line beside `export finished:` with stage durations and the contents outcome; no names, ids or amounts; the PDF is as before | |

### Patch 2: Head of Family B, C, D and D-2 (a waiting CAMS request, the checklist, the real link)
| ID | Where and how | What you should see | Result |
|---|---|---|---|
| HB-01 | Request from CAMS (desktop), then close the checklist or reload the page, then open Add data again | A card "CAMS request waiting" with the time left, **Upload the file** and **Cancel request**, above the "Waiting for CAMS email" block; it shows after the reload with no checklist notes | |
| HB-02 | Press **Cancel request** on the card (also right after a reload) | The request is cancelled, the choice screen comes back, the card is gone; no error text | |
| HB-03 | Open Add data for the same member in a second browser or a private window | The same waiting card shows there | |
| HB-04 | Import a statement for that member (upload a file in the waiting view) | The waiting card is gone afterwards; **another member's** waiting request is untouched | |
| HB-05 | With a waiting request: tick checklist items, press I have the file, Close this checklist, close the floating window, switch tabs and come back, open Import History and press Back | **The screen never changes** because of any of these; Back from Import History shows the waiting card again | |
| HB-06 | Request page (desktop): the "A small checklist will float over the CAMS page to guide you." row | A row with an icon, that sentence, a **Continue without it** button, and "You can close it any time." under it; pressing the button shows "Checklist off for this request. CAMS will open on its own." with **Turn it back on**, which restores the row; neither button starts a request; **on a phone the row is not shown** | |
| HB-07 | The checklist strip: floating window open; window closed; page reloaded; a browser that cannot float (in-page panel) | A progress bar with "N of 5 done" and the step name; when closed: **Reopen checklist** and **Reset checklist**; Reset only resets the checklist and does **not** cancel the request; panel mode shows the strip with Reset | |
| HB-08 | **D-2, in Chrome and in Edge:** press **Request Statement on CAMS** once | CAMS opens in a new tab **by itself** and the floating checklist opens from the same click; there is **no** "Open the CAMS form" button anywhere; if you block the floating window in site settings, CAMS still opens and the checklist shows in the page | |
| HB-09 | Head of Family change dialog while a member has a waiting request | One quiet line "A CAMS request for <name> is still waiting. It does not stop this change." with an info icon and **no button**; the member is still selectable and the change works | |
| HB-10 | (Claude, deploy guide step 9b) the one-off clean-up of stuck requests | The dry run prints four counts and writes nothing; after the owner's yes, `--apply` closes only requests past 48 hours or superseded by a later import | |
| HB-11 | The wording (**confirmed by the owner, 26 Nov 2026**, so this row only checks it reads as written) | "for <name>", "We will use the file as soon as you upload it.", "Expires in N h", "Show checklist", "Upload the file", "Checklist off for this request.", "CAMS will open on its own.", "Turn it back on" | |

### QA-round fixes 2 (26 Nov 2026, guide 2026-11-26-staging-deploy-guide-qa4.md): these REPLACE HB-01 to HB-05 and the waiting-card wording of HB-09
The owner's QA of qa-rc failed the waiting page (D-2) and the email pictures (D-1). Rows Q4-01 to Q4-09 are in the guide's step 8: the upload card after Request, reload and a second window, the checklist never moving the screen, Back, Import History Back to the choice screen, uploading closes the request, the three Head of Family emails in Gmail light and dark, the phone unchanged. Cancel request no longer exists on desktop (owner decision, 26 Nov 2026).

### Patch 3, the safe part (PDF export)
| ID | Where and how | What you should see | Result |
|---|---|---|---|
| ES-02 | Export a full report (all 24 sections) and watch the dialog; close it and reopen it while it runs | The elapsed time counts up ("N min N s so far"), "Finishing the PDF" shows at the last stage, the "can take a few minutes" note shows for a large report, and the time keeps counting after you reopen the dialog | |
| ES-03 | Open a **new** export next to an **old** one (the staging look-gate baseline, if kept) | **The pages look exactly the same** (this release does not change the PDF: the contents-only print was held for patch 3b); the look gate in the deploy guide (step 9d) is a plain PASS | |
| ES-04 | (Claude, after the first export) the backend log and the container memory | The `export timing:` line shows the stages; memory at idle is about 800 MB lower (the old Download PDF route no longer launches a browser at start-up) | |
| ES-05 | The old analytics page's Download PDF button | It still returns a PDF (it launches its browser on first use) | |

## Cross-batch regression list (kept from the program plan, section 10)
Sign-up, sign-in and OTP with a real inbox and a real phone; import and the new member (the drop-down, the landing, the wrong-person case, the tutorial link); the numbers (XIRR tile and column, a rank and its total, the category average, the same household before and after); folios (eye and Copy); charts; search; navigation and dates; PDF; browser and size (Chrome and Edge at three laptop sizes, light and dark).

---
## MF new features release (deployed to staging 4 Dec 2026, tag `mf-rc` = `35da28c884027f082fe28af05de0ff69f9d2e971`, Alembic 0069)

**For the intern.** QA runs once, after the Debt Explorer and Scorer work is also on staging; do the rows in order. Record: `2026-12-04-staging-deploy-record-mf-release.md`. Where: `https://ls-redesign.unifolio.in/` and the admin site `https://admin.unifolio.in/`, in Chrome, light and dark, plus one pass in a private window. Data: the synthetic statements only (`Docs/CAS Files/synthetic/pdfs/realistic/`, password `MF@123`); never a real folio, PAN, name, email or phone. Mark each row Pass / Fail / Blocked and write what you saw, with a screenshot for every Fail. Give a failure its row ID in the bug report.

### Before any row: the owner publishes the Vault consent text (done once, by the owner, in Admin)
Migration 0069 loaded the new Vault consent wording as **drafts**. Until the owner publishes it, users are not asked to accept it and the Vault is not properly gated.
1. Open `https://admin.unifolio.in/` and enter the owner's email. The code arrives by email; type it in.
2. Admin, **Content**, **Consent texts**.
3. Open the Vault consent text. It should show a **draft** version and the older published one. Read the draft through (it must match the wording the owner approved).
4. Press the publish action on the draft (the exact button label is not recorded here; note it when you see it and fix this line).
5. The page should now show the new version as the **published** one and the old one as superseded.
6. Check: sign in as a normal test account; opening Vault must ask to accept the new text. Then check Admin's journal of actions: it must list your publish.
Do not publish any other text in the same sitting.

### Switches
Features behind switches stay off until turned on in Admin, Settings. Turn on the ones under test (not email forwarding to the Vault, which is a later step). Record each switch you turned on.

### Rows
| # | Where | Steps | Expected | Result |
|---|---|---|---|---|
| MF-01 | Sign in, Home | Sign in with an existing test account (email code). Look at Home and Mutual Funds holdings | Holdings and totals are as before the release; the family data chip shows | |
| MF-02 | Upload | Upload one synthetic statement, wait for it to finish, then upload the same file again | Imports once; the second upload adds nothing twice and says so | |
| MF-03 | Mutual Funds tabs | Open Tax & Gains, What-If, Journal, Vault | All four open with no error banner and no blank screen | |
| MF-04 | Tax & Gains | Read the figures; create the report; download it | Figures, or a plain reason why not; the report downloads and opens. Index funds, ETFs, aggressive hybrid and arbitrage funds show "We can't work out tax for this fund yet." (known limit, waiting for the CA) | |
| MF-05 | What-If | Go through all five steps | Every step opens; **no buy or sell advice** anywhere in the wording | |
| MF-06 | Journal | Add a note; make a draft from a suggestion and save it twice; export the PDF | Note saved; the draft is saved once, not twice; the PDF opens | |
| MF-07 | Vault | Upload a small test document; view it; download it; move it to another folder; delete it | Each action works; the downloaded file equals the uploaded one; after delete it is gone | |
| MF-08 | Profile | Add and remove a family member; open Folio health, Documents, Tax Information, notification settings | All five parts open; add and remove work | |
| MF-09 | Contacts | Add, edit and delete a contact | Each works and the list updates | |
| MF-10 | A second, separate account | Sign in as another test account in another browser | Sees nothing of the first account's family, documents, notes or contacts | |
| MF-11 | Admin | Sign in by email code; make one harmless change; open the journal of actions; then try to sign in to Admin with a normal (non-admin) account | The change appears in the journal with your name; the normal account cannot get in | |
| MF-12 | Emails | Trigger a notification email (a statement reminder or a Vault notice); open it; press its unsubscribe link | The email arrives; the link opens a confirmation and stops that kind of email | |
| MF-13 | Delete a test account | Delete a test account that holds a Vault document | Its data and its Vault documents are gone (the document link no longer opens) | |
| MF-14 | Old link | `https://ls-staging.unifolio.in/`: sign in, open holdings | Works as before (it shares this back end) | |
| MF-15 | Closed port | Open `http://ls-redesign.unifolio.in:8000/health` | Does **not** load (the back end is reachable only through the proxy) | |

### Vault: consent withdrawal (branch `feat/vault-consent-withdrawal`, tag `vault-withdraw-rc7`; no migration, Alembic stays 0097)
Owner decision 3 of 14 Dec 2026 ("option A", `2026-12-14-owner-decisions-with-options.md`): a Withdraw button; forwarding stops at once; stored documents kept 30 days with an offer to delete now, then removed; no reading of a statement before consent. Head of family: hold, then the new head agrees again. Rows VQ-01 to VQ-06 are not in this checkout; numbering starts at VQ-07 as asked. Use a test account that has agreed to the Vault and holds two or three small test documents. The new wording on the Profile card and in its dialogs is a **draft for the owner** (not yet approved): note any line that reads badly.

| # | Where | Steps | Expected | Result |
|---|---|---|---|---|
| VQ-07 | Profile, Data & Privacy | Open it with an account that never agreed to the Vault, then with one that did | First account: no "Vault consents" card. Second: the card shows "Keep documents in your Vault" and "Receive documents by email" (if forwarding was agreed), each "Agreed" with a Withdraw button | |
| VQ-08 | Withdraw, the warning | Press Withdraw on "Keep documents in your Vault" | A dialog says forwarding stops at once and the address stops working, and in plain words that withdrawing deletes the stored Vault documents permanently and cannot be undone. "Keep them for 30 days..." is picked; "Withdraw consent" stays disabled until "I understand..." is ticked. Cancel changes nothing | |
| VQ-09 | Withdraw, keep 30 days | Tick, keep the 30-day choice, press Withdraw consent | Both rows say Withdrawn; a red line says the N documents will be deleted for good on (today + 30 days) and can still be downloaded until then. In the Vault the documents are still listed and download; Upload asks for the consent again; forwarded mail to the old address is refused | |
| VQ-10 | Delete now, later | On the same account press "Delete them now", tick, confirm | The red line goes; the Vault is empty; an old document link (copied before) no longer opens. Admin's journal of actions shows one `vault.erase` row with only a count, no document name | |
| VQ-11 | Withdraw and delete at once | Fresh account with documents: Withdraw, pick "Delete them now", tick, confirm | The Vault is empty at once; no deletion date is shown | |
| VQ-12 | Agree again | After VQ-09 (inside the 30 days), open the Vault, press Upload and agree to the notice | Rows say Agreed again; the deletion date disappears; the kept documents stay; email forwarding must be set up again with a **new** address | |
| VQ-13 | Forwarding only | Withdraw "Receive documents by email" only | The dialog says documents already in the Vault stay (no tick box). Forwarding row says Withdrawn, the storing row still Agreed; documents untouched | |
| VQ-14 | No reading before consent | Account that has not agreed to the Vault: open Upload in the Vault | The notice shows first; no file can be dropped until it is agreed (nothing is read before) | |
| VQ-15 | 30 days later (staging only, Claude on the VM) | After VQ-09 the hourly `vault-hourly` job erases the documents once the 30 days pass (to test sooner, Claude back-dates the test account's withdrawal row on a **rehearsal copy**, never on staging data) | The job summary shows `withdrawn_erased` 1; the account's Vault is empty; its consent records are all still there | |
| VQ-16 | Head of family change | Change the head of family on a test family whose head had agreed to the Vault | The new head sees the Vault on hold (Profile card says so; the Vault does not open) until the undo window has closed and they agree again in the Vault; nothing is deleted; the old forwarding address is refused | |

### Known limits to tell testers
Index funds, ETFs, aggressive hybrid and arbitrage funds show "We can't work out tax for this fund yet." Email forwarding into the Vault is not on.

---
## Debt Explorer (section to be written when the debt release is frozen)
Placeholder for the intern's checklist. Source: `2026-11-28-debt-funds-plan.html` (spec, 44 decisions) and the debt phase plans P0 to P5 under `Docs/superpowers/plans/` (2026-12-02). Nothing is built yet (3 Dec 2026). Rows are added from each phase's "facts for the checklist" when the deploy guide is frozen.

---
# Staging releases of 14 to 15 Dec 2026 (Explore, Scorer V2, Gold and Real Estate, Admin, Vault)

**Sites:** testers' site `https://ls-redesign.unifolio.in/`; admin site `https://admin.unifolio.in`. **Browsers:** Chrome (and Edge if you have it). **Look:** every table below says when to test **light** and **dark** (switch the theme from the profile or settings menu, or your computer's own theme) and at two widths: **1280 px** (a normal laptop window) and **375 px** (a phone: in Chrome press F12, then the phone icon, then choose a 375 wide size; close the tools afterwards). **Accounts:** use the invented test families only. Ask the owner which test account has the switches on for Gold and Real Estate and the Scorer; a plain account without them is called "the plain account" below.

**Sources (for the exact wording):** `2026-12-14-staging-deploy-guide-explore-v2.md` (Explore, step 14), `2026-12-14-staging-deploy-guide-scorer-v2-v2.md` (step 13), `2026-12-14-staging-deploy-guide-gre-v2.md` (steps 12 and 13), `2026-12-14-admin-owner-guide.md`. Where a row says "check the wording against the guide", the exact words are not written here: open the guide named and compare. Do not report a wording difference as a defect until you have read the guide.

---
## Explore (deployed from `explore-rc3`, re-deploy `explore-rc4`; Alembic 0083)
Explore is in the left menu once you are signed in. Use a new account with no upload and an account with one imported statement.

### Search
| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| EXQ-01 | Click the search box in Explore and type one letter | Nothing is searched yet; a hint says to type at least 2 letters (check the wording against the guide: it begins "Type at least 2 letters to search") | |
| EXQ-02 | Type the first letters of a well-known fund house and fund (for example the first six letters of its name) | A list of funds appears while you type; the fund you meant is among the first five | |
| EXQ-03 | Type a name with a typo: for example **Dune** or **Danw** when the fund is **Dawn** (use the invented fund names the owner gave you) | The fund you meant (Dawn) is still found, near the top | |
| EXQ-04 | Type spellings people use: `dir` for Direct, `reg` for Regular, `cumulative` | The fund is still found; a fund with a Direct and a Regular plan shows as **one row**, not two | |
| EXQ-05 | Use the keyboard in the search list: Down arrow, Up arrow, Enter, Escape | The highlight moves; Enter opens that fund; Escape closes the list | |
| EXQ-06 | Type letters that match nothing (for example `zzzzqq`) | A plain "nothing found" message, no error and no blank box (check the wording against the guide) | |
| EXQ-07 | Sign out, then open `https://ls-redesign.unifolio.in/explore` | You are sent to sign in; Explore does not show without a login | |

### Fund page
| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| EXQ-08 | Open a fund you **do not hold** | The nine tabs are there: Overview, Portfolio, Performance, Risk, AUM and Flows, Expenses, Fund Manager, News, Scheme Details. The words "You already hold this fund" do **not** show | |
| EXQ-09 | Open a fund you **do** hold | "You already hold this fund" shows | |
| EXQ-10 | Open each of the nine tabs of one fund in turn | Each tab shows data or a plain reason why not; **no blank panel**, no error banner | |
| EXQ-11 | Look for any "rank", "score" or "report card" on the fund page (when the Scorer is **not** switched on) | None is shown (score and rank are hidden while the switch is off; see the Scorer section below for when they should appear) | |
| EXQ-12 | Performance tab: look at Growth of Rs 10,000, the Returns table, rolling statistics, the scenarios card; move the SIP and lump sum calculator | All show; the calculator answer changes at once as you move it, with no wait | |
| EXQ-13 | Portfolio tab: open the month picker | Months where we hold no data are greyed out with a reason; holdings changes, sectors and rotation show; clicking a stock name opens the stock page | |
| EXQ-14 | Risk, Expenses, Fund Manager and News tabs | Risk terms have a short tip when you hover or tap them; the Expenses tab has a history table; the manager card has no photo and no LinkedIn link; news is about that fund | |
| EXQ-15 | Open a stock page from a holdings row | A list of funds holding that stock, with eight columns; the columns do not sort | |
| EXQ-16 | Compare a fund's 3-year return on its page with the same fund in a category list | Both show the **same** number | |

### Short history and funds with no prices
| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| EXQ-17 | Open a fund that started recently (under about 60 days of prices; ask the owner for one) | Instead of empty charts, a notice reads exactly: "This fund has only N days of price history, so long-period returns and risk numbers are not shown yet." where N is the real number of days. No chart is blank; no made-up number appears | |
| EXQ-18 | Open a fund with under 3 years of prices | Long-period figures say "Too new" or give a stated reason; they never show a number built from too few points | |
| EXQ-19 | Open a fund that has **no prices at all** (ask the owner for one) | A plain message, not a crash and not a blank white page; the other tabs still open | |

### Categories, fund houses, screener, compare, similar funds, watchlist
| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| EXQ-20 | Explore home | Seven groups of categories are listed | |
| EXQ-21 | Open a category, then a fund house | A list of funds opens within a second or so; returns, risk, cost and size show for each | |
| EXQ-22 | Screener: set a filter (for example a size or a cost limit) and apply it | The list shrinks to funds that fit; clearing the filter brings them back | |
| EXQ-23 | Compare: tick up to three funds, then try a fourth | The compare tray holds **three**; the fourth is refused with a message; the compare page has the rows "Top 10 weight" and "Manager" | |
| EXQ-24 | On a fund page, find the "similar funds" section | Similar funds are listed; clicking one opens it; the section never lists the fund itself | |
| EXQ-25 | Add a fund to the watchlist (star), open the watchlist page `/explore/watchlist`, remove it | The fund appears and disappears; "Compare selected (n of 3)" works on the watchlist | |
| EXQ-26 | Sign in as a **second** account and open its watchlist | It does not show the first account's funds | |
| EXQ-27 | Open `/explore/methodology` while the score is off | Nothing is shown or a "not found" page; no error | |

### Light and dark, and sizes (Explore)
| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| EXQ-28 | Repeat search, a fund page, the screener and compare in **light** then **dark** | Text readable everywhere; no white boxes in dark mode; charts keep readable colours | |
| EXQ-29 | Repeat them at **1280 px** | Nothing cut off; no sideways scrolling | |
| EXQ-30 | Repeat them at **375 px** | Menus and tabs reachable; tables scroll inside their own box or become a list; no sideways scrolling of the whole page | |

---
## Scorer V2 (deployed from `sv2-rc4`; Alembic 0084; the score is shown only when the owner switches `explore.score_visible` on in Admin, Settings)
**Before you start:** ask the owner whether the score switch is **on**. Only **November 2026** scores exist so far, so there is no month-to-month history yet: a "moved from ... to ..." line and a band-drop card can appear only if the owner has loaded two months. Use a test family with real (invented) equity holdings.

| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| SCQ-01 | Switch **on**: open the page of a held diversified equity fund (Mutual Funds, then the fund) | A "Unifolio Fund Score" card by the top numbers: the score with **one decimal** (0 to 100) and a coloured **band chip** with one of five words: Excellent, Good, Average, Below Average, Weak | |
| SCQ-02 | Read the rank line on the card | It reads like "Rank 12 of 80 · Large Cap, Direct plans · as of ..." with real numbers and a date (check the wording against the guide) | |
| SCQ-03 | Look at the rest of the card | Seven bars, a line about the weights, and a "How is this calculated" link that opens the methodology | |
| SCQ-04 | Press **Risk diagnostics** (it starts closed) | It opens to **eight** rows of numbers; pressing again closes it | |
| SCQ-05 | Open a **debt** fund | The card shows its own message (a debt fund is not scored this way), never a blank card (check the wording against the guide) | |
| SCQ-06 | Open an **IDCW** fund | The card says it is "Scored on the Growth plan of this fund" (check the wording against the guide) | |
| SCQ-07 | Open a fund with a **short history** | A message that the score is provisional (check the wording against the guide), never a blank card | |
| SCQ-08 | Home | A score chip sits beside held funds. For a fund that is Weak or has dropped a band, a **"Worth a look"** card appears with a sentence about that fund; its link opens the fund. If no fund qualifies, no empty box shows | |
| SCQ-09 | Analytics, then Other Analytics: find **Fund scores** | A table with a count line, score, band, rank, change, and a reason for funds not scored; clicking a row opens the fund; there is **no total or portfolio-wide row** | |
| SCQ-10 | At **375 px**: Analytics | The fund scores appear as a **list**; a long fund name does not make the page scroll sideways | |
| SCQ-11 | Insights on a fund page for a fund whose band changed | A line "Moved from {old band} to {new band} this month" (only when two months exist; otherwise write "not testable yet") | |
| SCQ-12 | Export a PDF with Other Analytics ticked; open it | The **last page** is **Fund scores** and the Contents page lists it. Export again with that section unticked: the page is gone | |
| SCQ-13 | Explore: a category page, and a fund's Explore page | The category page has score columns; the Explore fund page shows the **same score and band** as the portfolio page for that fund | |
| SCQ-14 | A fund whose new score the owner chose to hold back (ask the owner) | It shows the **old** score with a line that the score is held while new data is checked, never a blank | |
| SCQ-15 | Owner switches `explore.score_visible` **off** (owner does this in Admin), then you reload | The card, Home chip and cards, Fund scores table, mobile list, Insights line and PDF page all **disappear with no empty box**; owner switches it on again | |
| SCQ-16 | Light and dark, 1280 px and 375 px: repeat SCQ-01, SCQ-08 and SCQ-09 | Band chip colours readable in both looks; nothing cut off | |
| SCQ-17 | Open the browser console (F12, Console) while visiting these pages | No red errors (note any in the defect list) | |

---
## Gold and Real Estate (deployed from `gre-rc4`; Alembic 0096; features are off except for accounts the owner switched on)
**Tell every tester before they start:** withdrawing the asset consent deletes that account's gold and real estate data at once and for good. The account, other consents and mutual fund data stay. Use the invented test account the owner switched on, and the plain account for the last rows.

| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| GRQ-01 | Click **+ Add data** (top of the app or Investments) | The menu lists the Gold and Real estate entries on the switched-on account. On the plain account they are **not** listed | |
| GRQ-02 | Click the Gold or Real estate entry for the first time | A **consent screen comes first**, showing the published asset tracking text (check the wording against the guide: the text is whatever the owner published under Content and consents). You cannot reach the screens without accepting | |
| GRQ-03 | Accept the consent | Gold and Real estate screens open; the entries also appear in Investments | |
| GRQ-04 | Add **gold: a gold ETF** (units and price) | It is saved once; its value follows the stored rate | |
| GRQ-05 | Add **gold: an SGB** (Sovereign Gold Bond): pick a series from the list | Maturity and interest dates appear; a purchase date outside the series window is refused with a message | |
| GRQ-06 | Add **gold: physical gold** with a rough entry (grams, purity, a sale) | The line reads like "about N g left" with the right remainder; the value uses the day's rate and purity. "Estimated cost" shows the amount you invested (known limit) | |
| GRQ-07 | Try to add a gold **fund** you already hold as a mutual fund folio | The message "This fund is already in your mutual fund holdings." | |
| GRQ-08 | Add a **property** with a loan and rent | It saves; net value, rent yield and loan outstanding show; an "Under construction" property has an indigo badge | |
| GRQ-09 | Add a property in **Delhi** and open its Ready Reckoner (circle rate) | The **real circle-rate table value** shows; the word **"illustrative" does not appear** anywhere on the screen | |
| GRQ-10 | Add a property in **Maharashtra**, open stamp duty | A figure shows (these rates are provisional; known limit) | |
| GRQ-11 | Property PIN lookup and index estimate | Empty for now (known limit, waiting for a data file) | |
| GRQ-12 | Home on the switched-on account | Asset allocation and net worth include gold and property; the plain account's Home looks as it did before | |
| GRQ-13 | Investments list | Gold and property rows show with the right class names | |
| GRQ-14 | Open `/profile/data-sources` and the Reminders settings | The data sources page lists sources; the new reminder kinds appear with the words "In-app" and "Email"; a change saves | |
| GRQ-15 | **Withdraw the asset consent** (Profile, consents) on the test account | A warning says data will be deleted; after confirming, gold and property data are gone at once, Home returns to mutual funds only, and mutual fund data is untouched | |
| GRQ-16 | Plain account holding a **gold fund** | The family total is **lower than before the release** because that fund is now counted as gold (the owner accepted this change; the guide lists examples). The Mutual Funds XIRR shows no value. Do not report these as defects | |
| GRQ-17 | Plain account: look for the real estate class name anywhere it appears | It reads **"Real Estate (property and REITs)"** | |
| GRQ-18 | Plain account: look for any Gold or Real estate screen or menu | None (menus and screens are as before) | |
| GRQ-19 | Light and dark, 1280 px and 375 px: repeat GRQ-02, GRQ-08 and GRQ-12 | Readable, nothing cut off, no sideways scrolling | |

---
## Admin site (`https://admin.unifolio.in`; tag `mf-rc6`, then `admin-rc7` with the Explore re-deploy)
**Account:** a staff email the owner has given you. Investor accounts cannot sign in here. Sessions end after 30 minutes without activity. Every change asks for a **Reason**: write "QA test" and use only harmless changes. For exact button names, see `2026-12-14-admin-owner-guide.md`.

| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| ADQ-01 | Open the admin address | You land on a page titled **Sign in to the admin panel** | |
| ADQ-02 | Type the staff email in **Staff email address**, click **Send email code**, read the 6-digit code from the mailbox, type it in the six boxes, click **Sign in** | You land on **Today**; the header shows **today's** date and time (not 30 Nov 2026) | |
| ADQ-03 | Try an investor (tester) account on the admin sign-in | It cannot get in | |
| ADQ-04 | Turn your **ad blocker ON** (uBlock Origin, AdBlock Plus or Brave Shields), reload | The **whole left menu is visible**, and the Today, Rules & settings and Content & consents pages are visible with their cards and buttons. A missing menu or missing buttons is a Fail: write down the blocker's name | |
| ADQ-05 | Click **every item** of the left menu one by one | Each opens a page; none is blank. The one page that says "This module is not built in this branch" is **Data pipelines** (known; not a defect) | |
| ADQ-06 | Use the **top search**: type `vault`, then `score`, then the name of a test user, then the name of a fund house | `vault` finds a page; `score` finds a setting; the test user and the fund house are found; clicking a result opens it | |
| ADQ-07 | Today page | Tiles across the top (Jobs today, Outside sources, Data quality, MF Central hits, Emails sent, 30 days); a "Needs a person" list; "Job runs, last 24 hours". **Refresh** rebuilds it. No red line "Today could not be loaded" | |
| ADQ-08 | Today: the System line about required settings | It names only `ADMIN_IP_ALLOWLIST` and `SES_FEEDBACK_TOPIC_ARN` (information only on staging). Any other name: write it down | |
| ADQ-09 | **Rules & settings** | Rows have **Change** buttons; pressing Change asks for a **Reason** (cancel it without saving, or make one harmless change and see it in the audit log) | |
| ADQ-10 | **Users**: use the search box with a test user's email | The user is found; the support view opens | |
| ADQ-11 | **Content & consents** | The Vault text (**Vault: storing documents**) and the asset tracking text show as **Published** with an effective date of today or earlier. **Vault: receive documents by email** is **not** published | |
| ADQ-12 | **Jobs & schedules** | Every job is listed with last run, outcome and next run; each has **Log** (or **See warnings**) and **Run now**. Do **not** press Run now unless the owner says so; if told to, a Reason is asked | |
| ADQ-13 | **System** page | It shows status only. It has **no buttons that change anything** (read-only) | |
| ADQ-14 | **Source checks** | Tabs Changed, All, User-facing, Marked as known each show a count; the table has Source, Expected, Seen today, Used by, First seen, Emailed | |
| ADQ-15 | **Scorer review** (new page) | It opens (it lists scores that moved more than 15 points, or says there are none); no error | |
| ADQ-16 | Make one harmless change, then open the audit log | Your change is there with your name, time, the reason, and values before and after | |
| ADQ-17 | Sign out and wait for the session to end (optional) | After 30 minutes idle you are asked to sign in again | |

---
## Vault upload with consent (testers' site)
Source: admin owner guide section 5 ("What a user sees afterwards"). The Vault consent text must already be **Published** (ADQ-11) or uploads are refused with "consent required".

| # | What to do | What you should see | Pass / Fail |
|---|---|---|---|
| VQ-01 | Sign in with a test account that has **not** used the Vault. Open **Vault** and start an upload | The upload drawer shows the consent text, which begins **Keep documents in your Vault** and has seven points, with a tick box **I agree to Unifolio storing these documents** and a button **Agree and continue** (check the wording against the guide) | |
| VQ-02 | Try to continue without ticking the box | You cannot continue | |
| VQ-03 | Tick the box, click **Agree and continue**, choose a small invented test file and save | The file uploads and appears in the Vault | |
| VQ-04 | View, download and delete that file | Each works; the downloaded file equals the uploaded one; after deleting it is gone | |
| VQ-05 | Upload a second file | You are **not** asked for consent again | |
| VQ-06 | In Admin, Content & consents, look at the Vault row | The **Accepted by** count has gone up by one | |

---
## Debt Explorer (section to be written when the debt release is frozen)
Placeholder for the intern's checklist. Source: `2026-11-28-debt-funds-plan.html` (spec, 44 decisions) and the debt phase plans P0 to P5 under `Docs/superpowers/plans/` (2026-12-02). Rows are added when the deploy guide is frozen. (The Scorer section above replaces the earlier Scorer placeholder.)

---
## TAX (Tax D3 rules page and D4 partial totals, branch `feat/tax-d3-d4`, tag `tax-d3d4-rc7`)
Test on staging only, with test accounts. TXQ-07 to TXQ-09 change the live tax rules for every account on that server: do them last, write down the values before, and put the CA's values back afterwards with a new change (each change starts on a later date than the one before it, so pick dates in the future and leave room).

### Rows
| # | Where | Steps | Expected | Result |
|---|---|---|---|---|
| TXQ-01 | Admin, side menu | Sign in to Admin as an Owner, then as Ops, Support and Reviewer | Every role sees "Tax rules" in the side menu and the page opens | |
| TXQ-02 | Admin, Tax rules | Open Tax rules | One card "v2026.1 · From 1 Apr 2026", "In use"; the CA note is shown; the rows match the CA's table (Equity-oriented 12 months, 20%, 12.5%, ₹1,25,000; specified fund rows split by 1 Apr 2023; slab-taxed rates say "Slab rate"); no made-up names or case counts | |
| TXQ-03 | Admin, Tax rules (Ops, Support, Reviewer) | Press View on a row | All values show in a side panel and cannot be edited; there is no Save button; the page says "Read-only for your role" | |
| TXQ-04 | Admin, Rules & settings | Press the "Tax rules" tab; also open `/admin/settings/tax-rules` | Both open the Tax rules page | |
| TXQ-05 | Admin, Tax rules (Owner) | Press Change on Equity-oriented, change nothing, add a date and a reason, Save | "Nothing changed. Change at least one value." Nothing is saved | |
| TXQ-06 | Admin, Tax rules (Owner) | Change a value, leave the reason empty (or only spaces), Save | Asks for a reason; nothing is saved | |
| TXQ-07 | Admin, Tax rules (Owner) | Change Equity-oriented long-term rate to 15, date a day in the future, reason "QA test", Save | "Change saved: version v2026.2 applies to sales from ...". The new version is "In use" and marked "Changed by an Owner after the CA's review"; the old one shows "Earlier version" with an end date the day before | |
| TXQ-08 | Admin, Admins & audit | Open the audit log | One "tax_rules.change" entry with your name, the reason, and the value before and after; the audit check still passes | |
| TXQ-09 | Admin, Tax rules (Owner) | Change Equity-oriented "Long-term after (months)" to 24 | Refused: "Not saved: with these values the CA's check cases no longer give the expected answers." Nothing is saved | |
| TXQ-10 | App, Tax & Gains | After TXQ-07, open Tax & Gains | The rule line reads "Rules ... · changed after the CA's review", not "CA reviewed" | |
| TXQ-11 | App, Tax & Gains | Use a test account with one fund that has no tax rule yet (for example an index fund or ETF) and one ordinary equity fund, both with sales this year | Totals show for the equity fund; tiles say "Partial: some sales are not included."; a "Not included in these totals" card lists the other fund as Sold with its reason | |
| TXQ-12 | App, Tax & Gains | Account with a holding whose purchase date or cost is unknown | Unrealised total covers the other holdings; the holding is listed under "Not included" as Held | |
| TXQ-13 | App, Tax report PDF | Create the tax report for the TXQ-11 account | Each member's section shows the partial note and a "Not included" table; the chip "Partial totals" is shown; nothing reads blank where a figure can be worked out | |
| TXQ-14 | App, Tax & Gains | Account where every fund can be taxed | No "Partial" notes and no "Not included" card | |

### Known limits to tell testers
The What-If screen still blanks its totals when one fund cannot be taxed (only Tax & Gains and the tax report show partial totals). The income slab and surcharge tables and the purchase-date windows of the rules can't be changed on the admin page. A change can only start after the start date of the rules in use.
