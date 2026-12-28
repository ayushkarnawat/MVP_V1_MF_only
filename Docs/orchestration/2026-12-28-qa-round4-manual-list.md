# QA round 4, manual list: load times, stopped SIPs, Rule Radar (28 Dec 2026)

Release `lt-sips-rr-rc1`, on staging. About 60 minutes for all of it. The automated part is in the round 4 report.

**App:** https://ls-redesign.unifolio.in | **Admin:** https://admin.unifolio.in (you need an Owner login)

## How to do it
- Use Chrome on a laptop, signed in to the QA family (the one with several members). For S-01 to S-05 use a separate test account, not your own.
- After each row write the ID and **PASS**, **FAIL** or **NOTE**, for example `L-02 PASS 2 s`. Send them in batches of 5 to 10.
- On a FAIL: take a screenshot with the F12 Console open, write the time, and go on with the next row.
- Times: count from the click until the numbers are on screen. A phone stopwatch is good enough.
- Do the rows in order. If you have only 20 minutes, do the rows marked **★** first.

**Please do not:**
- press Action needed, Noted or Not relevant in Rule radar, except in R-08 and R-09;
- upgrade the statement reader (casparser), even though an email says a newer one is out;
- upload a real statement into a test account.

**Test PDFs:** you do not have to open them, just upload them. The password is `MF@123` with a capital M and F. If a double-click only downloads the file, open it with Microsoft Edge.

**Already known, no need to report:** Tax & Gains is slow with many funds; a doubled ₹ in the small line under "Unrealised gain" when it is a loss; a quarterly SIP counts in full in the monthly SIP total; Home and Overview can differ by ₹1.

## 1. Load times
| ID | Where and what to do | Pass when | Send |
|---|---|---|---|
| **L-01 ★** | Close all Unifolio tabs. Open the app and go to Home. | Numbers are there in about 3 s. | Seconds |
| **L-02 ★** | Portfolio, then Mutual Funds (Overview). Time it. Go to Home and back to Overview, and time it again. | About 3 s the first time, about 2 s the second time. | Both times |
| L-03 | Mutual Funds: click each tab once: Performance, Allocation, Holdings, Transactions, Overlap, Tax & Gains, What-If, Journal, Vault, Other Analytics. Then click through them all once more. | Each opens in about 3 s, the second time in about 2 s. No tab stays grey or empty. **Tax & Gains may be slower: known, please send its time.** | Any tab over 3 s, with its time |
| L-04 | Explore: open a category, then a fund, then its Portfolio and Performance tabs. | Each opens in about 3 s, charts are drawn. | Any slow one |
| L-05 | Gold and Real Estate pages. | They open in about 3 s with the same amounts as before. | Any slow one |
| **L-06 ★** | Change the member at the top from Family Combined to one member and back. | Every number changes to that member, then back to the same family total as before. | Screenshot of both |
| L-07 | Add up the members' values by hand (Portfolio, Family Members). | The sum equals the family total. ₹1 or ₹2 of rounding is fine. | The numbers, if not |
| L-08 | Overview and Portfolio in dark mode, then on your phone. | All text is readable, nothing is cut off or overlaps. | Screenshot of anything odd |
| L-09 | Press F12, Console, and open Home, Overview, Holdings, Overlap and one Explore fund. | No red errors. | Screenshot, if any |

## 2. The PDF report
| ID | Where and what to do | Pass when | Send |
|---|---|---|---|
| **P-01 ★** | Family Combined, **Export PDF**, choose everything, start. Time it. | The PDF is ready within 60 s. Over 120 s is a FAIL. | Seconds, and the PDF |
| P-02 | In that PDF, look at the Unifolio logo on the cover and at the top of the pages. Zoom to 200%. (Fund house logos were never part of the PDF.) | The logo is sharp and not stretched. | Screenshot, if not |
| P-03 | In that PDF, find Common Holdings, All Stocks, Top Holdings by Fund and Top Fund Pairs. | All four lists are there, readable, and no row is cut at a page end. | Page number, if not |
| P-04 | Compare total value, invested and XIRR in the PDF with the Overview screen. | The same numbers. | Both, if not |
| P-05 | Export again and choose to run it in the background. Open another page. | The top bar shows the progress, then that the report is ready. It opens from there. | Screenshot of the top bar |
| P-06 | Export a PDF for one member only. | Only that member's name and funds are in it. | The PDF, if not |

## 3. SIPs
**Test files** are in `Docs/CAS Files/synthetic/pdfs/sips/`. The password is `MF@123`. The people in them are invented. Use **one new test account per file**: the files share folios, so two in one account would mix. The results in S-02 to S-05 are right until 31 December. From January, choose December 2026 in "This Month".

| ID | Where and what to do | Pass when | Send |
|---|---|---|---|
| **S-01 ★** | New test account. Upload `08_twin_0.pdf` and confirm. Time it from Confirm until all Mutual Funds tabs show numbers. | The import works, and the analytics are ready within about 30 s. | Seconds |
| **S-02 ★** | Mutual Funds, Overview, SIPs card. | "Upcoming (2)", "Stopped (1)", Monthly SIP total **₹7,000**. | Screenshot |
| **S-03 ★** | Click **Stopped (1)**. | UTI Nifty 50 Index Fund, **"Last paid 20 Apr 2026"**, ₹5,000, tag Stopped. | Screenshot |
| S-04 | Click **This Month**, December 2026. | UTI on 05 Dec ₹5,000 and Parag Parikh on 10 Dec ₹2,000. Neither has the tag "Expected". | Screenshot |
| S-05 | Another new test account. Upload `07_old_stmt_0.pdf`. SIPs card, **This Month**, December 2026. | The same two funds, and **both have the tag "Expected"**, because the statement is older than the payments. "Stopped (0)". | Screenshot |
| **S-06 ★** | Back in the QA family. SIPs card: look at Upcoming and Stopped. | Every SIP under Stopped has really missed three payments. No running SIP is missing from Upcoming. | Screenshot of both tabs |
| S-07 | The same family: compare with the numbers you remember or an old screenshot. | The count and monthly total may differ from before. Each change has one of the reasons below the table. | Any change without a reason |
| S-08 | Compare the monthly SIP total on Overview, on Home and in the PDF. | The same amount wherever it is shown. | Both, if not |
| S-09 | The QA family: Mutual Funds, Journal, the "SIP stopped" cards, if there are any. | At most one card for each time a SIP stopped. A SIP that paused and started again may have one too. | Screenshot, or "none" |

**Allowed reasons for a changed SIP:** three payments missed, so now Stopped; a quarterly SIP between two payments, so now Active; the amount or day changed and it is now followed as one SIP; a bounced payment is no longer counted; two SIPs that were shown as one; one SIP that was counted twice.

## 4. Rule radar (Admin)
| ID | Where and what to do | Pass when | Send |
|---|---|---|---|
| **R-01 ★** | Sign in to Admin as Owner. Look at the menu. | "Rule radar" is there, with a number next to it. | Screenshot |
| **R-02 ★** | Open Rule radar. Read the line "Last read … pages OK". | The time is from today (it reads every 2 hours from 07:05 to 23:05), and it says **7 of 7 pages OK**. | Screenshot. If it is less than 7, this is the most useful thing to send |
| R-03 | The four tiles. | Needs a decision, Next date, Action, Published this month. "Needs a decision" is the same number as in the menu. | Screenshot |
| R-04 | Tab **Dates ahead**. | The first date is 4 January 2027. No date lies in the past. | Screenshot |
| R-05 | Tab **Everything published**, then **Show more**. | More titles are added below. Two notices may have the same title (RBI published two on 4 December), but they open different documents. | Only if it fails |
| **R-06 ★** | Tab **Needs a decision**, click a SEBI title. Then use the link in the item to open the document. | The item opens at the side with dates, matching words and what it touches in our app. The link opens the right document on the regulator's site. | Screenshot |
| **R-07 ★** | In that item press **Copy for Claude**. Paste it into an empty note. | The message says "Copied, with the full text of the circular…". The pasted text is that circular, readable and complete. | The first few lines |
| R-08 | Pick one item that you are sure does not matter to us. Press **Not relevant**, write a short note, Save. | It leaves Needs a decision, and both numbers go down by one. Everything published shows "Not relevant". You can change it later, but not back to undecided. | Screenshot |
| R-09 | Pick one item that really needs work, **only if there is one**. Press **Action needed**, choose a deadline, write a note, Save. | It moves to the tab Action with that deadline. Save cannot be pressed while the note is empty, and a past date cannot be chosen. | Screenshot, or "none" |
| R-10 | Press **Check now**. | It says "Checking…", then the time after "Last read" is new. An email comes only if something new was published. | Only if it fails |
| R-11 | Rule radar, an item and the decision box in dark mode. | All text is readable. It looks like the approved plan page. | Screenshot |
| R-12 | If you have an Ops login: open Rule radar with it. | The page can be read, but no decision can be saved. | Screenshot, or "no Ops login" |

## 5. Other Admin pages and Explore
| ID | Where and what to do | Pass when | Send |
|---|---|---|---|
| A-01 | Admin, **Page speed**. Try This week and Last 4 weeks. | It lists parts of the app, slowest first, with times. "Last week" may be nearly empty, because we went live on 26 December. | Screenshot |
| **A-02 ★** | Admin, **Jobs**. Look at the runs since 26 December. | The nightly jobs are OK. The new ones are there: `reg-watch-poll`, `reg-watch-weekly`, `amc-arrivals-daily`. `aaum-quarterly` ran today at 09:30. | Screenshot, and the name of any failed job |
| A-03 | Explore, the row of groups. | There is a new group **Life Cycle**, and it opens. The other groups still list their funds. | Screenshot |

## 6. Emails
| ID | What to look for | Pass when | Send |
|---|---|---|---|
| **E-01 ★** | The inbox that gets our alerts, since 26 December. | One Rule radar email about a newer statement reader. No flood of old circulars. | How many Rule radar emails there are |
| E-02 | Any "job failed" email since 26 December. | None. If there is one, it may be a new alarm doing its job. | The full text |
| E-03 | An email about a new circular, if one has come. | The title, regulator and link are right, and the link opens. | Screenshot, or "none yet" |

## Only possible later
| ID | When | What to look for |
|---|---|---|
| W-01 | From 1 January, after 09:20 | On a day when fund house files arrive, one "arrived" email comes. Its fund houses match Admin, Data pipelines. On a day without files there is no email. |
| W-02 | 5 January, during the morning | The reminder for the 4 January date has arrived. |
| W-03 | If you did R-09 | Emails come 30, 14 and 3 days before the deadline. |
