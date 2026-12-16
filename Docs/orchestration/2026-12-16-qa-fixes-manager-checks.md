# Checks for the manager (unblock pass 2 of the QA fixes) and one confirmation

Short message the owner can forward. Reply with the output or a screenshot for each. Nothing here changes data except where it says so.

0. **Confirm the build base.** The QA fix lanes branch from tag `gold-dispersion-rc7` (`1680b5cf`, 16 Dec; includes staging build 2fea02ef and migration 0097). Is that the line staging will be deployed from?
1. **Tax report failure.** For the failed "Create report" job (the Tax tab; the family that was stuck), send the job's `error_code` and the back-end log lines around it.
2. **Gold rates.** Send the stored 24k gold-rate rows for 1 Nov to 14 Dec 2026 and the first date in the table. We need to see why the page shows "-27.3% this month" and a 1-year figure from about 218 days of rates.
3. **P/E rows.** Send the stored P/E rows (value and month) for Nippon India Small Cap, Mirae Asset Large and Midcap, and the benchmark P/E for one Explore fund.
4. **SBI debt file.** Is the SBI Liquid holdings file loaded? If not, load it; the four debt tiles are empty for that fund.
5. **Real estate total.** Why Investments shows Real Estate ₹1.81 Cr while the Real Estate page and member totals show ₹1.80 Cr (any rounding or an unlisted extra row?).
6. **News job.** Run the Explore fund-updates (news) job once and say how many items have a source link.
7. **Explore consent text.** Publish the Explore "fit with your portfolio" consent text, or say when. The fit card stays "Not available yet" until it is published.
8. **Expense ratios and score republish.** Is the November expense-ratio feed loaded? If not, load it. Then tell us whether the November scores can be rebuilt (owner decision D13 is to rebuild; the code change is in lane C1).
9. **Reminder timing.** Which day does the monthly scorer job publish a month's scores? The "test the insight line" reminder email is set for 16 Jan 2027 if that month's scores exist by then, else 25 Jan.
10. **Stamp duty.** If you or the CA have the official Maharashtra (Pune) rate table with effective dates, send it. Delhi stays "not loaded".
