# Manual QA round 2 (retest of the QA fixes): step-by-step guide for the owner, 17 Dec 2026

Staging now runs tag `qa-fixes-rc1` (commit `8492aff0`, Alembic 0099). This round checks that **each thing that was wrong in round 1 is now right**, and that nothing that was right broke. Each row says: what was wrong before, where to go, what to click, what a PASS looks like, what a FAIL looks like, and what to send me.

If a menu or button has a slightly different name from what I write, do not stop: pick the closest one and tell me the real name.

## How to report (same as before)
For every row send one line: `RT-07 - PASS`, `RT-07 - FAIL - what you saw`, or `RT-07 - NOTE - what you noticed`.
- A FAIL always needs a screenshot with the Console open (press F12, click the **Console** tab, make sure it is in the shot; red lines matter to me).
- Send in batches of 5 to 10 rows. Paste screenshots straight into the chat (Windows key + Shift + S, then Ctrl+V).
- "Blank screen", "spinner never ends", "error banner", "number looks odd" are all worth a NOTE.

## Part 0. Setup (5 minutes)
1. Chrome window 1 = normal (account A, the same test account you used in round 1, which already has the r2 and r3 statements and the gold and property entries). Window 2 = Incognito (account B, for RT-52).
2. Open https://ls-redesign.unifolio.in and press **Ctrl+F5** once. Do the same on https://admin.unifolio.in (sign in as the Owner in window 1, a second tab).
3. Open the Console (F12 > Console) and leave it open the whole round. Right-click inside it > **Clear console** before each part so red lines belong to that part.
4. Do not upload new statements this round unless a row says so. If staging has lost your data, upload `Docs\CAS Files\synthetic\pdfs\realistic\r2_couple_rohan_priya_10yr.pdf` (password `MF@123`) and then `r3_family_minor_suresh_13yr.pdf` into account A; totals must be Rs 84,10,414.74 and Rs 95,09,159.86 after each (truth sheet: `2026-12-15-qa-truth-sheet-synthetic.md`).
5. Known and **not** to be reported as failures this round: Scorer insight line (needs two months of scores, about 22 Jan 2027), Explore fit text (waits for legal sign-off), Pune stamp duty (switched off until confirmed), Delhi stamp duty (not loaded), the Returns column on Holdings, the tax rules (waiting for the CA), SBI Liquid November holdings, expense ratios for Nov and Dec (the source site refused twice).

---
## Part 1. The PDF reports (the blocker last time). Do this first, one after the other
Tell me before you start RT-01 so the manager can read the server log for each. After each one, wait until it finishes or fails and tell me the exact time (hh:mm).

**RT-01 Tax report, ONE member.** *Before:* "We couldn't make this report. Try again."
1. Left menu **Mutual Funds**, top tab **Tax & Gains**.
2. At the top, switch the member selector from the family to **one person** (for example Rohan).
3. Click **Create report** (or Download report). In the pop-up keep the defaults and click the confirm button.
4. Wait for the progress bar to finish (up to 1 minute). Download or open the PDF.
- PASS: a PDF opens. It has the member's name on the cover, a Tax & Gains page with tables that are not empty, and a footer with the date. File name looks like `Capital-Gains-Tax_<name>_FY2026-27.pdf`.
- FAIL: the same error pop-up, a PDF with blank pages, or a spinner that never ends. Send a screenshot of the pop-up and the time.

**RT-02 Tax report, WHOLE family.** Same screen, member selector on **Family** (all members). Create report again.
- PASS: PDF with one section per member (7 members in the old test account: the cover lists them; if you only have 2 to 3, that is fine) and "Partial totals" is explained, not hidden.
- FAIL: error pop-up or missing members. Send a screenshot.

**RT-03 Analytics "Export PDF".** *Before:* failed.
1. Left menu **Mutual Funds**, tab **Analytics**. Click **Export PDF** (top right of the page).
2. Choose all sections if asked. Confirm.
- PASS: a PDF opens with the charts and tables as on screen and the Fund scores page last.
- FAIL: error. Send a screenshot.

**RT-04 Two clicks in a row (error messages).** On Tax & Gains click **Create report**, confirm, and while it is still running click **Create report** again.
- PASS: the second try shows a short plain message ("already being made" or "please wait a few minutes"), not a red generic error.
- FAIL: a generic "couldn't make this report" or nothing happens. (A report already running is normal.)

**RT-05 The PDF numbers.** Open the PDF from RT-01 next to the Tax & Gains screen. Send me a screenshot of page 1 and of the screen. I compare the totals, the short-term and long-term gains and the tax estimate with the screen (they must match to the rupee).

---
## Part 2. Home and wealth numbers
**RT-06 Home headline.** *Before:* "₹2.90 Cr" shortened.
1. Click **Home**. Look at the big wealth number in the top card.
- PASS: the full number, for example "₹2,90,35,418" (digits with commas, no "Cr"). Hover shows the same full value. Small tiles may still use the short form (that is by design).
- FAIL: "Cr" or "L" in the headline. Send a screenshot of the whole Home.

**RT-07 Wealth bar with gold and property.** Same Home page, scroll to **Allocation / Wealth by class**.
- PASS: one bar with rows for Mutual funds, Gold, Real estate (each a link to its page). Percentages are 0 to 100, add up to about 100, none negative. Classes not tracked are in one grey line: "Direct stocks, FDs and bonds, US stocks: coming soon".
- FAIL: a separate empty "Gold coming soon" or "Real estate coming soon" card, or a negative or over-100 share.

**RT-08 Investments donut.** *Before:* Gold and Real estate said "coming soon". Click **Investments**.
- PASS: donut and list show Mutual funds, Gold and Real estate with amounts and shares; the untracked classes sit in the grey line.
- FAIL: "coming soon" on gold or real estate when you have entries for both.

**RT-09 Property total agrees everywhere.** *Before:* 1.81 Cr on one page and 1.80 Cr on another. Open **Real estate** (left menu or Add data > Real estate) and note the property value shown (net of loans, label "Real estate (net of loans)"). Then compare with the Investments donut value for Real estate and the Home bar.
- PASS: the same rupee amount (to the rupee) on all three. Send me the three numbers.
- FAIL: any difference. Send all three screenshots.

**RT-10 Family Members card.** *Before:* a person listed twice, one at Rs 0.
1. Home, scroll to **Family members**.
- PASS: each person once. A member with Rs 0 is shown only if no other member has the same PAN (so a real second person with no holdings still appears; a duplicate of the same person does not).
- NOTE if you still see Aditi twice; send a screenshot and say what each row shows.

---
## Part 3. Menus and navigation
**RT-11 Add Data pop-up keeps the page behind it.** *Before:* choosing Mutual Fund changed the page behind the pop-up.
1. Click **Journal** (or any page other than Mutual Funds). Look at the page, then click **Add data** at the top.
2. Click **Mutual fund**. A window slides over the page.
- PASS: the page behind it is still the Journal (same page, same scroll). The address bar does not change to /import.
- FAIL: the background switches to the Mutual Funds or upload page.
3. Press the browser **Back** button once: PASS = the window closes and you are still on the Journal. Open it again and press **F5**: PASS = after reload you are still on the Journal.

**RT-12 Add Investment menu.** *Before:* it went straight to the family pop-up and the CAS pages.
1. Go to **Mutual Funds**. Click **Add Investment**.
- PASS: a small menu: **Mutual fund (CAS upload)**, **Gold**, **Real estate**.
2. Choose **Mutual fund (CAS upload)**: the family-member pop-up then the upload window opens over the page. Close it. Choose **Gold**: the gold add flow opens. Choose **Real estate**: the add-property flow opens.
- FAIL: no menu, or the old behaviour.

**RT-13 The small arrow is gone.** Look at the **Add data** button.
- PASS: no arrow icon to the left of it.

**RT-14 No permanent "New" badges.** *Before:* "New" badges stayed forever. Check these places and send a screenshot if you see one: left menu, the four newest Mutual Funds tabs, Profile menu (Documents, Folio health), Overview synopsis band, the Export dialog.
- PASS: no "New" badge anywhere (a badge that says a date such as "New until 31 Dec" is allowed, tell me).
- FAIL: any plain "New".

---
## Part 4. Mutual funds screens
**RT-15 What-If typing.** *Before:* the result reloaded with every key press.
1. **Mutual Funds**, **What-If**, choose a fund to sell. In **Amount to sell** type `125000` slowly, digit by digit.
- PASS: while you type, the old result stays on screen (no flashing, no spinner on every key). About half a second after you stop, or when you press **Enter** or click the button, the result updates once.
- FAIL: the block reloads after each digit.

**RT-16 Journal first open.** *Before:* only an empty card showed until you opened and closed a note.
1. Open **Journal** fresh (after F5).
- PASS: at once you see your notes list, the **Worth noting** strip with fund changes, and the suggestions, as in the mockup. If you have no notes, the suggestions still show.
- FAIL: only "Write down why, not just what".

**RT-17 Two decimals only.** *Before:* "3.2363343525988230235861288 12%".
1. **Mutual Funds > Holdings**, look at the X-Ray banner and the by-fund strip. Then **Overlap** (or a fund's "how this fund fits your portfolio").
- PASS: every percentage has at most 2 decimals (for example 3.24% to 3.51%), and no overlap is above 100.00%.
- FAIL: a long decimal or a percentage above 100. Send a screenshot.

**RT-18 Profile Documents.** *Before:* it jumped to the Vault inside Mutual Funds.
1. Click your name (top right) > **Profile**. Click **Documents**.
- PASS: stays on a Profile page (address ends `/profile/documents`). A simple list with filter chips (All, Statements, SOAs, Tax, Other), the note "A simple view. To request statements or upload, use the Vault.", and an **Open Vault** button. No "request a statement" button on this page. If you never gave Vault consent it shows "Documents live in your Vault. Open Vault to get started."
2. Click **Open Vault**: PASS = it opens the full Vault.
- FAIL: it jumps to the Vault without an in-Profile page.

**RT-19 Contacts.** *Before:* no suggestions with names.
1. Profile > **Contacts**.
- PASS: your existing contacts and the **Add** button still work (add one test contact, then delete it). Above or beside them you see groups: **Your distributors** (from the ARN codes in your statements, with the distributor name filled in when the AMFI register has it, otherwise the ARN, the chip "not in the register" and a box "Type a name (optional)"), **Fund houses and registrars**, **Regulators and complaints** (SEBI SCORES, AMFI, KFintech, CAMS). Fund houses and regulators show an **Open** button (a link), not Add. Click **Add** on one distributor: exactly one contact is added with that name. A suggestion can be dismissed and stays dismissed after a refresh.
- FAIL: no groups, a name that is wrong, Add adding several, or Open saving a contact.

**RT-20 Debt tiles say why.** *Before:* blank tiles on HDFC Corporate Bond.
1. **Explore**, search "HDFC Corporate Bond", open the fund, **Overview**.
- PASS: where data is missing the tiles say why: "holdings not loaded yet" or "ratings not provided" instead of "Unrated 84%" next to rated bonds or empty boxes.
- FAIL: blank tiles or a made-up number with no reason.

---
## Part 5. Scorer (Explore fund page)
For these rows use Explore > any equity fund such as **Nippon India Small Cap Direct** (held) and **SBI Long Term Advantage Series V** (not held).

**RT-21 Score card.** *Before:* plan shown as "DIRECT" upper case, card looked crowded, cost shown as "counted as 50" when a recent expense ratio existed.
1. Open the fund page > the Scorer card.
- PASS: card title **Unifolio score**, "As of <date>", plan shown in lower case ("direct"), clean spacing (the look of mockup 1: restrained, no loud colours), the one-line disclaimer under it. The cost part shows a real score if the fund has an expense ratio in any recent month; the chip "not available, counted as 50" only shows if no expense ratio exists at all.
- FAIL: upper-case plan, missing disclaimer, loud colours, or "counted as 50" on a fund whose page shows an expense ratio.

**RT-22 Funds that are not scored.** *Before:* a DSP index fund showed an empty or odd card.
1. Open a debt fund, an index fund (for example a DSP Nifty index fund), a liquid fund, an arbitrage fund.
- PASS: no card at all and no empty space; instead one chip in the header: "Not scored: index funds" (or debt, liquid, arbitrage ...). The page starts straight with the next section.
- FAIL: a big empty box, or a card with "No data".

**RT-23 Funds that will be scored later.** Open a fund younger than 3 years (try a recently launched fund).
- PASS: a slim one-line card: "Not scored yet: less than 3 years of history" (or too few funds, plan type not known, some data missing).

**RT-24 Methodology line.** On the Scorer card click **Methodology**.
- PASS: it says that funds are ranked on full-precision scores, so two funds that both show 73.0 can still have different ranks.

**RT-25 Ranks.** Open **Mutual Funds > Analytics > Fund scores** (or the Scorer table in Explore). Find two funds with the same shown score.
- PASS: their ranks may differ; no two different scores share a rank. Disclaimer appears under the table.
- Send me a screenshot of the table with 5 rows around the tie.

**RT-26 Admin Scorer review.** In admin.unifolio.in > **Scorer review** (or Scorer V2).
- PASS: funds that did not get published show the reason in plain words (for example "expense ratio missing") not a bare dash.

**RT-27 Old score screens gone.** Try `https://ls-redesign.unifolio.in/explore/scores` and any old V1 "Strong / Poor" label anywhere.
- PASS: no "Strong" or "Poor" bands anywhere; only the new score.

---
## Part 6. Gold and Real estate
**RT-28 Consent screen.** *Before:* the first line was cut at a colon and ** showed. If you already consented, use account B's private window: sign in, **Add data > Gold**.
- PASS: heading **Before you add gold or property**, helper "Read this once. You can withdraw at any time from Profile.", no `**` characters, the agree button disabled until you tick the box.
- FAIL: stars, cut sentences. Also check **Profile > Consents** shows the withdrawal option.

**RT-29 Gold page.** Open **Gold** (left menu or Investments > Gold).
- PASS: the "same money in gold" sentence reads "up ₹X" when rising and "down ₹X" when falling (never "up -₹X"). A one-year figure appears only if there is a year of rates; otherwise "since <date>". Rates now exist from October to 16 Dec for all purities. XIRR shows "XIRR needs a year of history" instead of a bare dash when a holding is under a year old.
- Send me a screenshot of the whole Gold page.

**RT-30 Estimated cost on the purchase date.** *Before:* gold bought in the past was valued at today's rate.
1. Gold > **Add** > Physical gold, "rough entry" (jewellery). Give weight 10 g, purity 22k, purchase date **a day in November 2026** (pick it on the calendar), making charge 12%. Save.
2. Open the new holding.
- PASS: the cost estimate is based on that month's first rate, the line says **rate for the month** (a day-exact date says **daily rate**; year-only says **rate on 1 July**), the making charge percentage shows, and the amount differs from today's rate.
- Send a screenshot of the estimate and of the Gold page rate for 1 Nov. Delete the test entry afterwards.

**RT-31 Add property.** *Before:* locality not filled from the PIN, dates typed by hand.
1. **Add data > Real estate**. Type PIN `400001`.
- PASS: locality fills in by itself (if the PIN has several post offices you see chips to choose) and you can still edit it. Every date field opens a calendar and refuses typed text.
2. Choose state **Maharashtra**, city area Mumbai (metro), property type Residential, buyer **Male**, price Rs 80,00,000, purchase date 15 Jun 2026.
- PASS: stamp duty fills: duty 5% + 1% cess, registration 1% capped at Rs 30,000, total about Rs 5,10,000 (Rs 4,00,000 + Rs 80,000 + Rs 30,000 = Rs 5,10,000). Change the buyer to **Female**: duty drops one point (4%) so the total falls to about Rs 4,70,000. A note names the source and effective date.
3. Leave buyer unselected: PASS = hint "choose buyer kind to fill stamp duty". Choose **Delhi**: PASS = "Delhi circle rates are not loaded; enter yours" and a manual box. Choose **Pune**: PASS = not available (not guessed).
- FAIL: any other number, a blank hint, typed dates accepted. Cancel the flow at the end (do not save).

**RT-32 Property page and empty charts.** Open the property you created in round 1.
- PASS: tiles show values (not dashes): value, loan, net, share of your tracked wealth, oldest valuation date. Chart cards that have no data are hidden (no empty frames, no "coming soon").

**RT-33 Data sources page.** Profile or Gold page > **Data sources**.
- PASS: every row has a label in the first column, a source that is not loaded says "not yet loaded" and loaded sources show a recent date.

---
## Part 7. Explore
**RT-34 News tab.** *Before:* not clickable.
1. **Explore > a fund > News**.
- PASS: each row looks like the Home news (a clean list, the whole row is a link with an arrow, opens in a **new tab**). A row without a link is not clickable.
2. On a fund where a "holdings" update shows, click it: PASS = it opens the fund's portfolio section.

**RT-35 SIP calculator.** *Before:* the dot's purpose was not visible.
1. **Explore > Calculators > SIP**.
- PASS: the slider has a visible line (track) with the minimum and maximum labelled; dragging it changes the typed amount; typing an amount (for example 25000) moves the dot; a number outside the range is pulled back to the limit.

**RT-36 Compare side by side.** *Before:* the button did nothing. Add two funds to your watch list, then click **Compare side by side**.
- PASS: a comparison opens. FAIL (or NOTE): nothing happens. Tell me which.

**RT-37 Fit card.** On a fund page, the card "How this fund fits your portfolio".
- PASS: "Not available yet" (calm text, no red error box) because the consent text is not published yet. If it shows the consent screen instead, tell me and send a screenshot.

**RT-38 Counts and percentile.** Explore home and a category page.
- PASS: the stock count reads "current and exited" where it applies and the "percentile" sentence is hidden when ranks are switched off. AUM never reads "Rs 0.0 L Cr".

---
## Part 8. Admin site (admin.unifolio.in)
**RT-39 Email page.** Sidebar > **Email**. Switch the **Sent only** toggle.
- PASS: the number on the "Sent" tile equals the number of rows in the list; bounced mails still appear when "Sent only" is on.

**RT-40 Reference data.** Sidebar > **Reference data**.
- PASS: the "Escalation · N to verify" label equals the number of unverified rows listed (3 at last check).

**RT-41 Jobs.** Sidebar > **Jobs**. Look at `gold-rate-daily`, `ter-daily`, `portfolio-disclosures-daily`, `admin-audit-verify-daily`.
- Send a screenshot. NOTE only: `gold-rate-daily` ran a first failed run on 16 Dec and OK on 17 Dec; `ter-daily` and `portfolio-disclosures-daily` show "attention" (known: source site answered 429; November disclosure not yet out).

**RT-42 Ad blocker.** Open the admin site in Brave or with an ad blocker on: menu, search, Settings buttons and Content page all visible.

---
## Part 9. Regression (nothing that worked must have broken)
**RT-43 Numbers.** Account A after r2 + r3 uploads: Home total = Rs 95,09,159.86 (or the sum in the truth sheet). Send a Home screenshot.
**RT-44 Upload time.** Upload `err_not_a_pdf.pdf` (Mutual Funds > Import): PASS = a clear message, no crash.
**RT-45 Duplicate protection.** Re-upload r2: PASS = it says it is a duplicate / already imported.
**RT-46 Sign out and in.** Sign out, sign in again with an emailed code: PASS = you land on Home.
**RT-47 Delete account C.** (Only if you still have C.) Profile > Delete account > confirm: PASS = signed out; signing in again with the same email gives a fresh empty account.
**RT-48 Old link.** Open https://ls-staging.unifolio.in: PASS = it redirects to the new site or shows the sign-in as before.
**RT-49 Isolation.** In the private window (account B) the Home must not show any of A's funds, contacts or properties.
**RT-50 Console.** After all rows: Console has no red lines on Home, Mutual Funds, Explore fund page, Gold, Real estate, Profile. Send a screenshot if any.
**RT-51 Phone width.** Out of scope.
**RT-52 Withdraw consent (throw-away account B only).** Profile > Consents > withdraw Gold and Real estate consent: PASS = the gold and property screens ask for consent again.

---
## What to send me at the end
One list `RT-01` to `RT-52` with PASS / FAIL / NOTE, plus screenshots for: RT-01, RT-02, RT-03 (PDFs or errors), RT-05 (PDF page 1 and the Tax screen), RT-06, RT-07, RT-08, RT-09 (the three numbers), RT-21, RT-22, RT-25, RT-29, RT-30, RT-31 (stamp-duty box), RT-43, and every FAIL. Anything you notice that is not on the list: send it as a NOTE.
