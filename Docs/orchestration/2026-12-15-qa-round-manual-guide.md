# Manual QA round: detailed step-by-step guide for the owner (15 Dec 2026, version 2)

Scope: MF new features (MF), Debt Explorer (DB), Explore (EX), plus owner-only items. Staging runs tag `explore-rc3` (Alembic 0083). Scorer V2, Gold and Real Estate are NOT on staging: skip them. The manager's updated QA checklist was not available to me (not pushed); these rows come from the 4 Dec checklist and the deploy guides. If his rows differ, send them and I merge.

Companion file: `2026-12-15-qa-truth-sheet-synthetic.md` holds the expected units, value and cost for every fund in the test statements. Screenshots you send me are checked against it.

If a menu or button is called something slightly different from what I write, do not stop: pick the closest one and tell me the real name.

---
## How to report (same as earlier rounds)
For every row send one line: `ID - PASS`, `ID - FAIL - what you saw`, or `ID - NOTE - what you noticed`.
- A FAIL always needs a screenshot. Press F12 first, click the Console tab, and include the Console in the screenshot (red lines matter to me).
- Send in batches of 5 to 10 rows. Screenshots can be pasted straight into the chat.
- "Blank screen", "spinner never ends", "error banner", "number looks odd" are all worth a NOTE even if you are not sure.

## What to screenshot so I can verify numbers (the short list)
| After doing this | Screenshot | What I do with it |
|---|---|---|
| Each statement import finishes | The result screen plus Mutual Funds, Holdings tab, full table (scroll and send 2 shots if long) | Compare fund names, units, value, cost against the truth sheet; flag any mismatch over Rs 5 |
| Home page | The whole Home screen | Total value equals the truth-sheet total; XIRR and day change sane |
| Mutual Funds, Overview | Whole tab, light mode | Donut shares add to 100%, equal the Holdings split |
| Tax & Gains | Whole tab plus the downloaded PDF's first 2 pages | I recompute rates (20% short, 12.5% over Rs 1.25 lakh long, 4% cess) from the Transactions tab |
| A fund page in Explore | Overview, Performance and Risk tabs | Check list vs page consistency; sanity of returns |
| Admin Today, Jobs, Source checks | Each page | Find failed jobs and red sources |
| Any error | Screenshot with Console open | Diagnosis |
Tip: use Windows key + Shift + S to capture a region, then Ctrl+V in the chat.

---
## Part 0. One-time setup (15 minutes)

### 0.1 Browsers and accounts
1. Open Chrome. Window 1 = normal. Window 2 = Incognito (Ctrl+Shift+N). You will use Window 2 for account B.
2. You need three throwaway test emails you can open: A (main tester), B (second user, tests isolation) and C (will be deleted in MF-13). Gmail plus-addresses work: `you+qa-a@gmail.com`, `you+qa-b@gmail.com`, `you+qa-c@gmail.com`.
3. Never use a real PAN, real statement, real phone or a client's data.
4. Addresses:
   - App: https://ls-redesign.unifolio.in
   - Admin: https://admin.unifolio.in
   - Old link: https://ls-staging.unifolio.in
5. On each address press Ctrl+F5 once (hard refresh) before testing.
6. Phone sign-in is a "stub" on staging (the code is shown on screen). Known, not a bug. Use email sign-in.

### 0.2 The test statements (which file, which account)
Folder on your laptop: `Docs\CAS Files\synthetic\pdfs\` (in the repo). PDF password for every file: `MF@123`.
| Use | File | Why this one | Expected total value |
|---|---|---|---|
| Account A, first upload | `realistic\r2_couple_rohan_priya_10yr.pdf` | Family of two, 10 years, SIPs, redemptions in Mar 2023 (gives Tax & Gains sales), a corporate bond fund, ELSS, a Kotak and a Nippon fund | Rs 84,10,414.74 |
| Account A, second upload (adds a member) | `realistic\r3_family_minor_suresh_13yr.pdf` | Family with a minor (Aarav, guardian Suresh), Children's fund, bond fund, index fund (the case that blanked tax in the old build), ELSS | Rs 95,09,159.86 |
| Account B (private window) | `realistic\r1_first_jobber_riya_3yr.pdf` | One person, UTI Nifty 50 index fund, Parag Parikh Flexi Cap, ELSS, a liquid fund | Rs 7,57,394.20 |
| Debt specials, Account A (upload each in turn) | `debt\d1_side_pocket_1yr.pdf`, `d2_fmp_matured_1yr.pdf`, `d3_idcw_tds_1yr.pdf`, `d4_wound_up_1yr.pdf` | Side pocket, matured FMP, dividend with TDS, wound-up scheme (DB-17 to DB-19) | d1: Rs 2,52,551.46 |
| Heavy load test, a separate account D (optional) | `realistic\big_family_ayush_anand_7yr.pdf` | 46 holdings across many fund houses: use it to hunt for Equity Savings, arbitrage and other special funds (DB-02, 04, 05), and to time Explore | Rs 2.95 crore |
| Error handling (Account A) | `errors\err_not_a_pdf.pdf`, `err_unencrypted.pdf`, `err_scanned.pdf`, `err_summary.pdf`, `err_truncated.pdf`, `err_nsdl.pdf`, `err_oversize.pdf` | Each must give a clear message, never a crash | n/a |
Do NOT use the `regression\` folder: its sizes are extreme on purpose.
How to upload a file: Mutual Funds, then Import (or the "Add investment" button on Portfolio). Click "Choose file" (or drag the PDF in), pick the file, type `MF@123` when asked for the password, press Upload, wait for "Import complete" (the biggest files take a minute). If it shows a "review" step, accept all.

---
## Part 1. Owner-only items (I cannot do these)

### 1A. protect-secrets.ps1 (do on the laptop that holds `C:\Users\Ayush\unifolio-secrets\`)
I searched this laptop and every branch of the repo: the script and its folder are not here and were never committed. So it is on your other laptop.
1. Windows key, type `PowerShell`, press Enter (a blue window opens).
2. Confirm the folder exists: type `dir C:\Users\Ayush\unifolio-secrets` and press Enter. You should see `protect-secrets.ps1` and `ls-redesign-mf-release-secrets-2026-12-04.env`. If not, tell me and stop.
3. Run the script. Paste and press Enter:
   `powershell -ExecutionPolicy Bypass -File C:\Users\Ayush\unifolio-secrets\protect-secrets.ps1`
4. It asks for a passphrase twice (nothing shows as you type: that is normal). Use 4 or 5 random words. Immediately open your password manager and save an entry named "Unifolio secrets passphrase".
5. Test that the copy opens. Paste:
   `wsl -e bash -c "gpg --decrypt '/mnt/c/Users/Ayush/unifolio-secrets/ls-redesign-mf-release-secrets-2026-12-04.env.gpg' | cut -d= -f1"`
   Enter the passphrase. PASS = a list of setting NAMES such as `VAULT_MASTER_KEY=` ... no values. Screenshot the names only.
6. Run `dir C:\Users\Ayush\unifolio-secrets` again: a file ending `.env.gpg` must exist.
7. Copy the `.gpg` file to a USB stick and attach a copy in the password manager. Passphrase and file must live in different places.
8. Do not delete the plain `.env` until 1B says BitLocker is on, and a second named person can recover the passphrase.
Report: `S1` (steps 1 to 6), `S2` (the file is in 2 places), `S2b` (who is the second person who can recover it).

### 1B. BitLocker (needs administrator rights, so I could not read it; I tried and was denied)
1. Windows key, type `Manage BitLocker`, press Enter.
2. Look at "C:" and read the status line. Send me exactly what it says, with a screenshot (`S3`).
3. "BitLocker on": done. "BitLocker off": click "Turn on BitLocker", choose "Save to a file" (or Print), save the key into the password manager (not onto this laptop), press Next through the screens, keep "Encrypt used disk space only" (fast) or entire drive (safer, slower). Encryption continues in the background.
4. If the option is missing or greyed, the laptop is managed by someone else: tell me.
5. Only now delete the plain `.env` copy.

### 1C. Publish the Vault consent text (required before MF-07)
1. Go to https://admin.unifolio.in, Ctrl+F5. Type `ayush.karnawat@unifolio.in`, click the green "Send email code", type the 6 digits. If the page stays blank: F12, Console, screenshot (this is the bug the 14 Dec release hardened; a blank page must now show a visible error).
2. Left menu: Content. First tab: Consent texts.
3. Click the row "Vault: storing documents" (version 1, status Draft). Read the text on the right.
4. Click "Record approval". Reason: "Owner approval, staging". Confirm.
5. Click "Publish (needs legal OK)". Reason: same. Confirm. The row changes to Published.
6. Leave the forwarding-by-email consent as a draft.
7. Left menu: Admins & audit. Your approval and publish lines must appear with your reason.
Report `S4` plus a screenshot of the Published row and the audit lines.

---
## Part 2. MF new features (MF-01 to MF-15)
Account A in Window 1 unless stated.

**MF-01 Sign in and Home**
1. Go to the app, click Sign in, type A's email, click Send code, enter the code.
2. First sign-in? Follow any onboarding (name, goals). Choose any goal.
3. You land on Home. Click Mutual Funds in the left menu.
Pass: no red banner, no blank screen. Screenshot Home (before any upload it should say there is nothing yet, which is fine).

**MF-02 Upload (and duplicate protection) with r2**
1. Mutual Funds, Import. Choose `r2_couple_rohan_priya_10yr.pdf`, password `MF@123`, Upload.
2. When it finishes, open Mutual Funds, Holdings. Screenshot the whole table.
3. Total value should be Rs 84,10,414.74 (truth sheet). Two members: Rohan and Priya.
4. Import the same file again. It must say it added nothing new and must not double holdings. Screenshot the totals again; they must be identical.
5. Error handling: upload each file in `errors\` one by one. Note the message for each. Pass: clear plain-language message, never a crash or spinner stuck. Send me the 7 messages.

**MF-03 The four new tabs**
Mutual Funds frame: click Tax & Gains, What-If, Journal, Vault in turn. Pass: each opens, no red banner. Check also that Journal sits INSIDE the Mutual Funds frame (rc3 change) and that Vault shows only one "Data as on" strip (not two).

**MF-04 Tax & Gains (most important)**
Known limit: the tax engine is incomplete until the chartered accountant answers (see Part 6). Report what you see, do not judge the law.
1. Open Tax & Gains for the family, then each member (Rohan, Priya).
2. Screenshot the figures. Read: short-term gains, long-term gains, exemption used (Rs 1.25 lakh), estimated tax with 4% cess.
3. r2 sold about 40% of equity and the bond fund in March 2023: you should see a sale entry. Sales before 1 Apr 2026 may show "no rule" or be missing: that is known defect D2 (only FY 2026-27 rules exist). Tell me exactly what text appears.
4. Click create report, wait, download the PDF, open it. Screenshot pages 1 and 2.
5. Then upload r1 (index fund: UTI Nifty 50) as account B in Window 2 and open Tax & Gains. Pass: an estimate or a plain reason, not an empty page (the old build blanked everything on one index fund).
6. If one fund has a warning (history incomplete, missing 2018 price), report whether the whole page went blank (known defect D4) or only that fund.

**MF-05 What-If (five steps)**
Click through all 5 steps using Next. At each step screenshot or copy the wording. Pass: all open; NO wording tells you to buy, sell, switch or "invest more"; a banner says it is a calculator, not a recommendation. Change one input and check the result updates.

**MF-06 Journal**
1. Click Add note, type a title and text, Save. It appears in the list.
2. Look for the "Worth noting" strip at the top (new in rc3). It only has content if events happened in the last 31 days: empty is acceptable, a blank crash is not.
3. Open a suggestion, choose make a draft, press Save twice quickly. Pass: only one draft exists.
4. Export PDF; open it.

**MF-07 Vault (after 1C)**
1. Open Vault. The consent text appears: read it, accept.
2. Upload a harmless dummy file (a PDF or PNG you made; max size shown on screen). Never upload a real document.
3. Click the file to view. Click Download, open the downloaded file: it must be identical to your original (same pages, same size in Properties).
4. Move it to another folder. Check it shows there.
5. Delete it. Copy the file's web address before deleting; after deleting open that address: it must not open.
6. Also try: upload a .exe or a .txt renamed .pdf. Pass: refused with a clear message.

**MF-08 Profile and family**
Profile (top right, your initials): add a family member (any made-up name), remove it. Open Folio health, Documents, Tax Information and Notification settings. All must open.

**MF-09 Contacts**
Add a contact (made-up), edit its phone, delete it. List updates each time.

**MF-10 Isolation**
In Window 2 (Incognito) sign in as B. Open Home, Holdings, Vault, Journal, Contacts, Profile family. Pass: nothing from account A appears anywhere. Screenshot Holdings.

**MF-11 Admin**
1. Admin site, sign in. Open Today and screenshot it.
2. Make one harmless change (for example, Admins & audit lookup needs none; use a settings value you immediately set back). It asks for a reason.
3. Admins & audit: your change is listed with the reason.
4. In a fresh private window try to sign in to Admin with account A's normal email. Pass: refused, with no admin pages shown.
5. Walk every left-menu item once (the table in `2026-12-14-owner-action-guide-v2.md`, Step 3) and screenshot any page that is blank or shows an error. Known: Rules & settings, Tax rules, shows made-up text.

**MF-12 Emails**
Trigger an email (for example a Vault notice by uploading a document, or a statement reminder from notification settings). Open it in the mailbox. Click Unsubscribe. Pass: a confirmation page appears and that email type stops. Send me a screenshot of the email and of its header (sender name, "from" address).

**MF-13 Delete an account (use C)**
Sign up as C, upload one Vault dummy document, copy its address, then Profile, delete account. Pass: it is removed; the document address no longer opens; signing in again starts from nothing.

**MF-14 Old link**
https://ls-staging.unifolio.in: sign in as A, open Holdings. Same holdings as the new link.

**MF-15 Closed port**
Open `http://ls-redesign.unifolio.in:8000/health`. Pass: does not load (automated probe already confirmed; just confirm from your network).

---
## Part 3. Debt Explorer (DB-01 to DB-20)
Use account A (r2 and r3 contain debt funds: HDFC Corporate Bond; r1 contains SBI Liquid) and the debt files d1 to d4. Where a row needs a fund type none of my files has, open the big-family account and search its Holdings for the type. If it does not exist, mark `DB-xx - NOTE - no such fund in test data`.
| ID | Where and what to do | Pass if | Screenshot |
|---|---|---|---|
| DB-01 | Home and Mutual Funds Overview for r2 (it has one bond fund, so use the equity numbers) | Total equals truth sheet; numbers match the earlier QA round | Home, Overview |
| DB-02 | Search the big-family Holdings for any "Equity Savings" fund. Overview donut | Counted under Hybrid; chip reads Hybrid | Donut plus the row |
| DB-03 | Look in the big family for a debt index fund or gilt ETF | Chip Debt and type "Target maturity" or "Government", never Other | The row |
| DB-04 | Look for an arbitrage fund. Mutual Funds, Allocation | Labelled "Arbitrage (cash-like)"; the switch moves it into equity; no switch if none held | Both states |
| DB-05 | Any fund not in the master | Chip Debt or Other; hover says "Decided from the fund's name" | Hover text |
| DB-06 | Open the HDFC Corporate Bond fund page (from Holdings) and SBI Liquid (r1) | YTM and duration in the stat band; Debt profile, Credit quality, Maturity ladder, bond top holdings; liquid fund uses days. If a house gives no maturity dates (Kotak, Nippon, DSP, ICICI, SBI, LIC, HDFC, PGIM files: known) the page must say "Date not given", never blank or NaN | Whole page, scrolled |
| DB-07 | A fund whose latest file is late | Banner names the date; numbers say where they came from | Banner |
| DB-08 | A debt fund and an equity fund page in Explore | Debt: "Not scored yet"; equity page unchanged | Both |
| DB-09 | Mutual Funds, Allocation tab | "Your debt" card with a coverage line; member and family agree; credit drill lists AA or lower; a member with no debt sees no card | Card and drill |
| DB-10 | Debt fund chart | Peer line with fund count and "not an index"; 6 to 9 peers: "Small peer group"; under 6: no line | Chart |
| DB-11 | Liquid fund and a medium fund risk card | Liquid: no Sharpe, with the reason; medium: Sharpe and modified duration in years; names the T-bill series | Risk cards |
| DB-12 | Mailbox: search "Unifolio" | Attention email naming fund houses lacking a rating column or footer; at most one per house per month | Email list |
| DB-13 | Admin, Reference data | "Classes changed" lists renames | Page |
| DB-14 | Admin, Today | T-bill line visible. Do NOT stop the job | Page |
| DB-15 | Planning, scenarios (flag must be on; if you cannot find it say so) | Per-fund table with moves and a rupee total; +1% to +2% doubles the rate move; a fund with no duration shows the assumption label | Table, 2 rates |
| DB-16 | Planning, the IL&FS window | Older funds use their own NAV; later funds show a stand-in label; equity-only households unchanged | Table |
| DB-17 | Upload `d1_side_pocket_1yr.pdf` | Main fund and pocket costs add to Rs 2,50,000 (expected split Rs 2,12,486.06 and Rs 37,513.94); pocket gain is not 100%; drawer shows the split | Holdings rows and drawer |
| DB-18 | Upload `d2_fmp_matured_1yr.pdf` and `d4_wound_up_1yr.pdf` | FMP: closes at zero units, gain Rs 18,224.09, listed under Sold or Closed with XIRR; wound-up: chip plus three recoveries shown as redemptions; remaining units held at last NAV Rs 4.1250 | Both screens |
| DB-19 | Upload `d3_idcw_tds_1yr.pdf` | 26 Dec 2025 payout: net Rs 7,999.60, TDS Rs 799.96, gross Rs 8,799.56; returns use gross; TDS appears once; a later payout has no TDS | Transactions rows, fund page |
| DB-20 | A fund with no price | Banner; excluded from totals and the totals say so | Banner |

---
## Part 4. Explore (EX-01 to EX-15)
**Private-window pre-checks.** In a fresh Incognito window sign up a brand new account E (no upload). Pass: Explore is in the sidebar; Explore search works; opening a fund shows NO "You already hold this fund" and NO fit card (fit card needs consent); `/explore/watchlist` opens empty; `https://ls-redesign.unifolio.in/explore/methodology` shows not-found (the score is off).
Then repeat with account A (statement imported).

| ID | Where to go and click | Pass if | Screenshot |
|---|---|---|---|
| EX-01 | Explore, search box. Type 30 fund names you know (send me the list first). Include typos ("parag parik"), "dir", "reg", "cumulative" | Expected fund within the first 5; both plans of one fund show as ONE row | 5 search results of your choice |
| EX-02 | As A: search "HDFC Flexi Cap" (held by r2), open it; then a fund you do not hold (for example "Quant Small Cap") | Held: "You already hold this fund". Not held: fit card appears only after you accept the consent line; consent text is the approved one | Both pages |
| EX-03 | Open one fund. Click all 9 tabs in order: Overview, Portfolio, Performance, Risk, AUM and Flows, Expenses, Fund Manager, News, Scheme Details | Data or a stated reason on each; no blank panel; no score. NOTE what the Overview "report card" says: code shows "Better than X% of category funds"; EX-03 says no rank anywhere, so tell me if it appears (I need an owner ruling) | Each tab (9 shots; small is fine) |
| EX-04 | Performance tab | Growth of Rs 10,000, Returns table, rolling stats, scenarios card; the SIP/lumpsum calculator updates instantly with no loading spinner | Tab, calculator before and after |
| EX-05 | Portfolio tab | Month picker greys months not held and says why; holdings changes; sectors and rotation; stock names are links | Picker open |
| EX-06 | Explore home, then a category page, then a fund-house page. Pick ONE fund and compare its 3-year return in the list with its own page | Seven groups on home; lists open in under about a second; same 3Y return in both (a one-day difference after the nightly job is possible: note it) | List row and page, side by side |
| EX-07 | Screener: apply 2 filters. Compare: add 3 funds, try a 4th | Filters apply; tray holds at most 3; Top 10 weight and Manager rows exist | Screener, Compare |
| EX-08 | From a holdings row click a stock name | Stock page lists funds holding it, 8 columns, no sorting | Page |
| EX-09 | Watchlist: as A add a fund and remove it; check as B; remove twice | B never sees A's list; second remove does nothing visible and no error | A's and B's lists |
| EX-10 | Open a young fund (less than 3 years: use a new index or thematic fund) | "Too new" or a reason, never a number from too few points | Page |
| EX-11 | Risk, Expenses, Manager, News | Tips on R-squared and volatility; expense history table; manager card has no photo or LinkedIn; news relates to that fund | Each |
| EX-12 | Home (r2 account) | Home numbers equal the earlier ones (total Rs 84,10,414.74); Explore sections per design | Home |
| EX-13 | Admin, Jobs | Six new Explore jobs listed, each with an ok record; a failed night would show its own row | Jobs page |
| EX-14 | Admin, Settings | Flags named `explore.*` are off, except `gap_repair_done`. It is currently FALSE: only turn it on when you say so and I confirm (explore-metrics J2 refuses until then) | Settings list |
| EX-15 | Old site | Signs in; holdings unchanged | Holdings |
**Hand checks (owner-set pass or fail):**
1. Overlap: for 3 funds in r2, open "how this fund fits your portfolio". Method in `2026-12-07-explore-h1-5-fit-handoff.md`. Send me the percentage and the fund names; I recompute.
2. 20 funds across categories: list row values (return, risk, cost, size) equal the fund's page. Send a table of 20 pairs.
3. Category groups: Retirement and Children's funds are in Hybrid; debt index funds and debt ETFs in Index and ETFs; foreign ETFs in International.
4. Timing (DevTools): F12, Network tab, "Waiting for server response". Category list under 300 ms (median of 3 loads), Explore home under 100 ms, search with 2 letters: report the times.
5. P/E: on a fund page with a P/E, send me the value and its month. Two NSE index archives (Nifty LargeMidcap 250, Smallcap 250) are known unreadable: funds on those indices may show a withheld P/E.

---
## Part 5. Alerts, jobs and fund-house access
1. Mailbox: search `Unifolio` for the last 7 days and send me a list of subjects with dates. I check for: any 41-line daily source-check email (should be gone), `host-stats`, T-bill, benchmark, sebi-register (should be gone), `FOOTER_MISSING` (max once per month per house) (`A1`).
2. Admin, Source checks: screenshot the whole page; tell me every red line (`A2`).
3. Admin, Today and Jobs: screenshot; any job with status attention or failed (`A3`).
4. Fund houses that refuse our server (Groww, Angel One, Bajaj Finserv, WhiteOak = 403; Trust = 406): from this laptop, my test showed Groww, Angel One and Bajaj open normally, but WhiteOak still 403 and Trust 406 (so those two are not just a server-address problem). Allow-list email drafts do not exist in the repo yet: ask the manager's Claude to write them with the server address 45.64.107.180. Until then use `Docs/orchestration/portfolio-disclosure-manual-import-guide.md` monthly.
5. AlphaGrep and Taurus have not published: an email asking is the only step.
6. GDELT credit link: on any news item click the credit link ("About" or "Data from GDELT"). Pass: lands on gdeltproject.org (my test: the address works). Tell me if it errors.
7. Zerodha: in Admin, Source checks, find Zerodha; screenshot its status.

---
## Part 6. Tax and Returns: what to expect and what the report will say
The engine is knowingly INCOMPLETE until the chartered accountant (Pratik) answers `2026-12-14-ca-questions-consolidated.md`. My audit: 382 tax tests pass and the core arithmetic matches hand calculation, but: only FY 2026-27 rules exist (sales before 1 Apr 2026 show no rule: D2); one problem can blank a member's estimate (D4); the admin Tax rules page is a mock (D3); loss set-off order may overstate tax (D5); no carry-forward, no IDCW tax, no section 87A (D6, D7, D10); international ETF, gold fund-of-funds and Balanced Advantage classes await the CA (D8, D9); STT, stamp duty, surcharge, slabs and ELSS lock-in await sign-off (D12). Nothing will be fixed until the CA confirms. In QA, for tax just report what appears: full, partial, or blank, with a screenshot (`T1`, `T2`).

## Part 7. If something looks wrong
Send me: the row ID, a screenshot with F12 Console open, the account (A, B, C), the file you uploaded, and the time. If the page is blank, press Ctrl+F5 once and retry in Incognito before reporting.


---
# PART 8. Scorer V2 (the monthly Unifolio Fund Score). Added 15 Dec evening
**Why it changed:** at 16:53 IST on 15 Dec the manager's Claude turned on the score and rank switches on staging (`explore.score_visible` and five `explore.rank_visible.*`). Everything below is now visible. Use **account A** (the one with the Kulkarni, Shanbhag and Riya funds), in the normal Chrome window, at 100% zoom, then repeat SC-10 on a phone-size window.

**What a score is (so you can judge it):** a number from 0 to 100, to one decimal, for *diversified equity funds only*, with one of five words: Excellent, Good, Average, Below Average, Weak. It is made from seven parts with stated weights, ranked inside the fund's category and plan. It is a description of past data, never advice.

| Row | Where to go and what to click | What you should see | Report |
|---|---|---|---|
| **SC-01 Score card, held equity fund** | Left menu, **Portfolio**, **Mutual Fund**. Click the fund name **Axis Midcap Fund** (any held equity fund works; use Nippon India Small Cap as a second). Stay on the first tab | A **Unifolio Fund Score** card beside the numbers: the score with one decimal, a coloured chip with a band word, a line "Rank {r} of {n} · {category}, {plan} plans · as of {date}", **seven bars**, a "weights" line, a link **How is this calculated**, and a closed block **Risk diagnostics** | PASS or FAIL. Screenshot the whole card. Write the score, band, rank, n and date |
| **SC-02 Does the card add up** | On the same card, add up the weights shown | The weights add to 100. The band matches the score (the band cut-offs are on the methodology page; write them down) | Send the weights and the band cut-offs you read |
| **SC-03 Methodology** | Click **How is this calculated** | A page or panel explaining the seven parts, weights, which funds are scored and which are not, and a note that it is not advice. Plain words, no jargon you cannot follow | PASS or FAIL. Screenshot. Note any sentence that sounds like "buy", "sell", "best" or a promise |
| **SC-04 Risk diagnostics** | Click the closed **Risk diagnostics** block | Opens to **eight rows** of numbers, each with a label. No blank or "NaN" | Screenshot. Count rows |
| **SC-05 Debt fund, IDCW fund, short history** | Open **SBI Liquid Fund**; then any IDCW fund (Explore, search "IDCW", open a fund and choose the **IDCW payout** option, it says "Scored on the Growth plan of this fund"); then a very new fund | Each shows **its own message**, never an empty card: debt fund "not scored" with a reason; IDCW fund points to its Growth plan; short history shows a **provisional** line | Screenshot each. Write the exact message |
| **SC-06 Home chip** | Left menu **Home**. Look beside each held fund and for a card called **Worth a look** | A small score chip next to held equity funds. "Worth a look" appears only if a fund is Weak or fell a band, with one sentence and a link that opens that fund | Screenshot Home. If no "Worth a look" card shows, write "none shown" |
| **SC-07 Fund scores table** | **Portfolio**, **Mutual Fund**, then the **Analytics** area, **Other Analytics** (scroll to find **Fund scores**) | A table: a count line ("N funds scored"), band, score, rank, change since last month, and reasons for unscored funds. A row opens the fund. **No total or portfolio-average score anywhere** | Screenshot the table. Check: does any row or line give one score for the whole portfolio? (it must not) |
| **SC-08 Insights line** | On a fund page open the **Insights** section | If a fund's band changed, a line "Moved from {previous} to {band} this month". If none changed, nothing is shown, no empty box | PASS/FAIL, screenshot if shown |
| **SC-09 PDF export** | Top bar **Export PDF**, tick **Other Analytics**, create, open the file | The PDF ends with a **Fund scores** page and the Contents lists it. Export again with the box unticked: no such page | Tell me whether the export worked at all (the Tax report failed earlier) and send the Fund scores page as a screenshot |
| **SC-10 Phone width** | Press F12, click the phone icon (top left of the DevTools), choose iPhone 12/375 px, reload, open the Fund scores list | The list fits, **no sideways scrolling** even with a long fund name | PASS/FAIL, screenshot |
| **SC-11 Explore agreement** | **Explore**, search "Axis Midcap", open it. Compare with SC-01 | The **same score, band and rank** as the portfolio page. On a category page the list shows score columns | Write both scores side by side |
| **SC-12 Held score** | If a "Score held since {date} while new data is checked" line appears anywhere | It shows the **old** score, never blank | Screenshot or "not seen" |
| **SC-13 Admin Scorer review** | In the admin window: **Scorer review** | Either a list of held funds with Approve/Reject, or the empty state "Nothing is waiting for your review" (this was the empty state earlier) | Screenshot |
| **SC-14 Switch test (Owner only, do last)** | Admin, **Rules & settings**, find `explore.score_visible`, **Change** to false with a reason, then reload the app. Then set it back to true | With false the card, chip, table, Insights line and PDF page all **disappear with no empty box**. With true they return | Say "disappeared cleanly" or list what remained. **Remember to set it back to true** |
| **SC-15 Jobs** | Admin, **Jobs & schedules**, row **Scorer V2 monthly** | Schedule is the 22nd; last run OK; manual runs listed | Screenshot the row |
| **SC-16 Console** | F12, **Console**, reload a fund page | No red errors | Say "none" or paste the first red line |

**Numbers to send me so I can check the score:** for **two funds**, SC-01 card (all seven bars and weights), and the same fund's **Risk** tab on its Explore page (standard deviation, Sharpe, max drawdown, 3-year return). I will test whether the bars match those inputs and recompute the order inside the category.

---
# PART 9. Gold and Real Estate. Added 15 Dec evening
**Setup:** the Gold and Real estate switches are ON on staging for everyone since 16:53. Use **account A**. First time in, a **consent screen** appears; read it, accept (it is a draft text, say if the wording looks incomplete). Where to find them: left menu **Investments**, and the top-bar **+ Add data** menu now lists Gold and Real estate entries. (The left menu earlier said "Gold: Soon"; after the switch it should be a link.)

**Have these ready:** a gold price for today from any public site (for the maths), the RBI SGB list is inside the app, a made-up property: value ₹1,00,00,000, loan ₹40,00,000 at 8.5% for 20 years, rent ₹25,000 a month, in Delhi (and a second in Maharashtra, Pune).

| Row | Where and what to click | What you should see | Report |
|---|---|---|---|
| **GR-01 Consent first** | Left menu **Gold** (or Add data, Gold) | A consent screen before anything. Accept | Screenshot the consent text. Say if it feels finished or a draft |
| **GR-02 Gold ETF** | Gold, **Add**, type **Gold ETF**, choose any listed gold ETF (for example a Nippon or HDFC Gold ETF), units 100, buy date 6 months ago, price you invest | Saved once. Value = units x the fund's NAV (the code uses NAV for ETFs, not the gold rate). A second identical add should not double | Screenshot the dashboard. Write units, rate used, value; I check units x rate |
| **GR-03 SGB** | Gold, Add, **Sovereign Gold Bond**, pick a series, units 10, issue date inside that series' window | Maturity (8 years after issue) and the half-yearly interest dates shown. Try a purchase date **before the issue date or after maturity**: it must be refused with a clear message (the code does not check the original subscription window) | Screenshot both. Write series name, issue price, interest per year (should be 2.5% of the issue price) |
| **GR-04 Physical gold, rough entry** | Gold, Add, **Physical gold**, 24 g, 22K, bought 8 months ago for ₹1,50,000, then add a **sale of 4 g** | The line reads "about 20 g left". Value = 20 g x 0.916 (the code's 22K factor; 24K = 1, 18K = 0.750, 14K = 0.585) x today's 24K rate per gram. Check by hand with the public price (it will differ a little; the app uses its own stored rate, shown on screen) | Screenshot. Write grams left, rate shown, value |
| **GR-05 Estimated cost** | On that line | Cost falls back to the amount you invested (the estimate fields do not exist yet, a known gap) | Note what the page says |
| **GR-06 Duplicate with a MF folio** | Gold, Add, a **gold fund you already hold** (add a gold fund via Add data first only if you hold none; if you hold none, mark not testable) | Message "This fund is already in your mutual fund holdings." | Screenshot or "not testable" |
| **GR-07 Stale price** | Look for a "price is old" notice on the Gold dashboard | After 3 business days without a rate the stale state shows; today's rate should be fresh. The "Gold rate daily" job had no run before 16:53, so check the date of the rate shown | Write the rate date shown |
| **GR-08 Property with loan and rent** | Left menu **Real estate**, **Add property**: Delhi, value ₹1,00,00,000, loan 40,00,000 at 8.5%, 20 years, rent 25,000 a month | Saved. Shows **net value** (value minus loan outstanding), **rental yield** (25,000 x 12 / 1,00,00,000 = **3.0%**), **EMI** (about ₹34,700) and loan outstanding. An under-construction option shows an indigo badge | Screenshot. Write EMI, outstanding, net value, yield |
| **GR-09 Delhi Ready Reckoner** | Same Delhi property | A circle-rate value from the real table (land categories A to H, per square metre, Gazette of 22 Sep 2014, "revision pending") with **no "illustrative" label**. **Known from code: Delhi has NO stamp-duty or registration rules**, so the stamp-duty prefill should be empty for Delhi | Screenshot, write the circle rate, the category and whether a stamp-duty figure appeared (it should not) |
| **GR-10 Maharashtra stamp duty** | Add a Pune property, value ₹80,00,000 | A stamp-duty figure marked as from the **provisional** rule set (no source link, known) | Screenshot. Write the duty and registration shown; I compare with the rule files |
| **GR-11 PIN lookup** | In a property form enter a PIN code | PIN lookup and index estimate are **empty** (the directory is not loaded yet) | Say "empty as expected" or what appeared |
| **GR-12 Home** | Left menu **Home** | Net worth and allocation now **include** gold and property; numbers add up; rupees rounded to paise | Screenshot Home before (you have it: ₹1,04,80,872 for MF) and after. Write the new total and each class; I check the sum |
| **GR-13 Investments** | **Investments** page | Gold and property rows with the right class names; the real estate label reads **"Real Estate (property and REITs)"** | Screenshot |
| **GR-14 Add data menu** | **+ Add data** | Gold and Real estate entries present | Screenshot |
| **GR-15 Data sources page** | Type in the address bar **ls-redesign.unifolio.in/profile/data-sources** | Opens and lists the data sources (it has no link in the app, known) | Screenshot |
| **GR-16 Reminders** | **Profile**, **Reminders** settings | New kinds appear ("In-app", "Email"); a change saves and persists after reload | Screenshot |
| **GR-17 MF numbers changed on purpose** | **Portfolio, Mutual Fund** | The accepted changes only: a gold fund moves out of equity and debt totals; MF XIRR shows no value for anyone holding a gold fund. If you hold no gold fund nothing changes | Compare to your earlier ₹1,04,80,872 and say if MF totals moved |
| **GR-18 Withdraw consent (use a throw-away account B, not A)** | Account B: accept the consent, add one gold item, then **Profile**, **Consents**, withdraw the asset consent | The gold item is deleted at once, Home returns to MF only, MF data untouched | Screenshot before and after |
| **GR-19 Delete account (account C only)** | Add gold and property, then delete the account (Profile, Delete account) | Succeeds with no error. The admin Audit/Users search no longer finds it | Say pass/fail. Do not do this on A |
| **GR-20 Admin** | Admin, **Jobs & schedules**; **Feature flags**; **Audit** | Rows for the four new jobs (gold rate daily, SGB notices weekly and two more); flags show the change; audit has the flag entries (seen: 16:53) | Screenshot the job rows and their last result |
| **GR-21 Isolation** | Sign in as account B, open the Gold and property **web addresses** copied from A (ids in the URL) | B cannot see A's items: "not found" or empty | PASS/FAIL |
| **GR-22 Console** | F12, Console on Gold and Real estate pages | No red errors | "none" or the first red line |

**Screenshots that help me verify numbers:** the Gold dashboard (units, rate and date, value), the property detail (value, loan, EMI, outstanding, net value, yield, duty), Home before and after, Investments. For each, **tell me the inputs you typed**, because I recompute every figure by hand.
