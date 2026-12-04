# Debt P3 Task 1: T-bill source research (4 Dec 2026, Claude)

**Result: the daily FBIL series cannot be used without a paid licence, so the weekly RBI auction path (decided 3 Dec as the fallback) is the plan. Needs the owner's yes (end of this note).**

## FBIL (daily 91-day T-bill rate): not usable as is
- FBIL publishes its T-Bill rates by 5:30 PM IST on Mumbai business days; a revised methodology (it now also uses the T-bill auction yield as an input) applies from 2 Nov 2026 (FBIL press release 3 / 2026-27, 14 Oct 2026).
- FBIL's "Terms of Use and Subscription Disclaimer for FBIL Benchmarks" (6 pages, read in full text on 4 Dec): the data is FBIL's property; copying, redistributing or publishing it needs FBIL's prior written consent; **every legal entity that uses it commercially, including for portfolio valuation or risk management, needs its own direct subscription, even if it reads the data from a web feed or API**; unlicensed use can be billed retroactively. So an app that shows or computes with FBIL's rate needs a paid licence.
- Source URLs: `https://www.fbil.org.in/uploads/FBIL_Terms_of_Use_and_Subscription_Disclaimer_for_FBIL_Benchmarks_97d336023d.pdf` and `https://www.fbil.org.in/uploads/Press_Release_T_Bill_FINAL_0b64956460.pdf`.

## RBI weekly auction result (91-day): usable
- RBI publishes "Treasury Bills: Full Auction Result" for each weekly auction, as plain HTML: `https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=<id>` (also a PDF copy). Sample read 4 Dec (press release of 18 Mar 2026, prid 62402): 91-day cut-off YTM 5.3278 % and **weighted average yield (WAY) 5.3171 %**, in a table with 91-, 182- and 364-day columns; price per 100, yields in percent per annum, amounts in Rs crore. The yield sits in the row "Weighted Average Price/Yield" with the price and "(WAY: x%)" in separate cells.
- Archive: `https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx` lists press releases by year (back to 1990) and month, but through ASP.NET form posts (view state), with no filter for "Treasury Bills"; an RSS feed exists at `https://www.rbi.org.in/Scripts/rss.aspx` (not opened). RBI's DBIE (`data.rbi.org.in`) is a JavaScript app and was not readable by script; the Handbook of Statistics table "Auctions of 91-Day Government of India Treasury Bills" exists but its history and download form were not checked. The old new-portal URL `website.rbi.org.in/web/rbi/-/press-releases/...` answered a redirect to the home page and must not be used.
- RBI's "Disclaimer and Website Policies" (`https://www.rbi.org.in/Scripts/Disclaimer.aspx`): material may be reproduced accurately and without modification with RBI acknowledged as the source; nothing about robots or scraping, but RBI reserves the right to deny or restrict access.

## What this means for Task 2 (Codex-5, later)
1. One series `tbill_91d` = the RBI 91-day auction WAY in percent, dated on the auction date; weekly loads plus a backfill from 1 Jan 2016. `risk_free.max_age_days` starts at 10 (decided 3 Dec for the weekly path). Labels say "91-day T-bill auction yield (RBI)", never "daily".
2. The loader reads press-release pages by `prid`. Finding the `prid`s for 2016 onward needs the archive list: Claude captures the form post for one year and one month first (small, separate spike) and saves three sample pages (an old 2016 one, a 2020 one, a 2026 one) as test fixtures, since the layout may differ across years. Task 2 does not start until those fixtures exist.
3. Politeness: one request per second, a descriptive user agent, cached results, and the source acknowledged ("Source: RBI") wherever the number is shown. The address goes into the source registry.

## Owner decisions needed
- **Yes to the RBI weekly path** (recommended), instead of paying for an FBIL subscription.
- Yes to reading RBI's website by script at that polite rate, with attribution.
