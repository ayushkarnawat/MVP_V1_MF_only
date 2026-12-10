# Why a debt fund bought before or after 1 April 2023 is taxed differently

*For the owner. Written 9 Dec 2026 with the fund-classification fix on branch `batch/debt-fix-class`. Every point marked **CA to confirm** is for Pratik to check. Nothing here is new law. It records how the app reads the rule he gave.*

## The short version

A debt fund's gain is taxed in one of two ways. Which one depends on **when you bought the units**, not when you sell them.

- **Bought before 1 April 2023:** the older long-term rules still apply. Units held more than 24 months are long-term and taxed at 12.5%.
- **Bought on or after 1 April 2023:** the gain is always taxed at your income-tax slab rate, however long you hold the units. There is no long-term rate and no indexation.

So one fund in one portfolio can hold two kinds of units, and the app taxes each kind differently. QA row DB-22 checks exactly that.

## What changed in the law

1. **Finance Act 2023 (section 50AA).** From 1 April 2023, gains on units of a "specified mutual fund" bought on or after that date count as short-term, whatever the holding period. Short-term gains are taxed at your slab rate. Units bought before that date were not affected.
2. **Finance (No. 2) Act 2024.** For sales from 23 July 2024:
   - indexation was removed for these older units;
   - the long-term holding period for them became 24 months;
   - the long-term rate became 12.5%.

   The same Act also changed what "specified mutual fund" means. It is now a fund that puts more than 65% of its money into debt and money-market instruments, or a fund of funds that puts 65% or more into such funds.
3. **What did not change:** equity-oriented funds, meaning funds with about 65% or more in shares of Indian companies, are still taxed as equity.

**CA to confirm (1):** the app applies the newer "more than 65% debt" test to every sale. For sales in 2023-24 and 2024-25 the older test applied instead: "not more than 35% in Indian shares". For a Conservative Hybrid fund both tests give the same answer, because its equity share is 10 to 25%. A Balanced Hybrid or Multi Asset fund could pass one test and fail the other. The app does not model the older test for those years.

## The rule the CA gave, and where it lives in the app

| A fund that is... | Tax class in the app | How the gain is taxed today |
|---|---|---|
| About 65% or more in Indian shares | Equity-oriented | Equity rules: long-term after 12 months, with the yearly exemption |
| More than 65% in debt and money-market instruments (a fund of funds: 65% or more) | Specified mutual fund | Bought on or after 1 Apr 2023: slab rate, always. Bought before: long-term after 24 months at 12.5%, otherwise slab |
| In between | Hybrid | Long-term after 24 months at 12.5%, otherwise slab |

Both thresholds sit in one place in the code: `tax_class_from_mix` in `backend/app/services/fund_classification.py`, with a comment citing this rule. The split by purchase date is made for each purchase separately in `lot_tax_class` (`backend/app/services/tax/classes.py`):

- a specified-fund purchase from before 1 April 2023 gets the internal class **"Other debt"**;
- a purchase on or after that date gets **"Specified mutual fund"**.

The rates come from the CA-approved rule table in Admin, not from the code.

**CA to confirm (2):** the boundary cases.

- A fund at exactly 65% debt is **not** specified. It must be *more than* 65%.
- A fund of funds at exactly 65% **is** specified.
- For the equity test, only shares of Indian companies count, and 65% exactly is enough.

## What this fix changes: Conservative Hybrid funds

**Before:** every Conservative Hybrid fund was taxed as "Hybrid", whatever the purchase date. That meant long-term at 12.5% after 24 months. But SEBI requires these funds to hold 75 to 90% debt, so by the CA's rule they are specified mutual funds.

**Now:** a Conservative Hybrid fund is taxed as a specified mutual fund. That covers 19 funds in AMFI's list, 147 plan and option lines. Units bought before 1 April 2023 keep the older long-term treatment ("Other debt"). Units bought on or after that date are taxed at slab.

The fund still appears as **Hybrid** in your allocation. Only its tax class moved.

When the fund house's monthly holdings file has been loaded, the app re-checks the fund against the same 65% tests. A Conservative Hybrid fund that actually held only 60% debt that month would be taxed as Hybrid. The same check now applies to Balanced Hybrid, Multi Asset Allocation, hybrid index funds and hybrid ETFs. Aggressive Hybrid, Balanced Advantage, Equity Savings and Arbitrage funds keep their equity-oriented class, as before.

**The app only trusts a holdings file it read well.** The re-check is used only when the app could sort at least 90% of the fund's money into shares, debt, cash, gold or silver, or REITs. Sometimes a file is only partly understood: for example the app reads 20% in shares and 4% in cash, but not the bond section. Then the fund would look like it held only 4% debt, and a Conservative Hybrid fund would wrongly drop from "specified" to "Hybrid", so purchases after 1 April 2023 would be under-taxed. When less than 90% is read, the app ignores the file and keeps the tax class of the fund's SEBI category. The 90% line is one setting in the code (`MIX_MIN_COVERAGE_PCT`, next to the 65% thresholds).

**CA to confirm (3):** is it right to tax a Conservative Hybrid fund as specified on its SEBI category alone, before any holdings file is in?

## Funds of funds that hold equity funds

Under section 112A, a fund of funds counts as equity-oriented only if at least 90% of its money is in listed ETFs that are themselves equity-oriented. A fund of funds that holds ordinary (actively managed) equity funds does not qualify.

- **Old AMFI heading "Fund of Funds" (no sub-type):** a fund whose name names an ETF or an index (Nifty, Sensex, BSE) is taxed as equity-oriented. Any other equity-sounding name, such as "Quantum Equity Fund of Funds", is shown as equity in your allocation but keeps the tax class **"Fund of funds"**. That is what the app did before this branch.
- **Modern headings ("FoF Domestic", "Fund of Funds Scheme (Domestic)"):** not changed by this fix. Today a fund under these headings whose name says "Equity" is taxed as **equity-oriented**, even when it holds active equity funds.

**CA to confirm (5):** should a fund of funds that holds active equity funds, under the modern headings, be taxed as "Fund of funds" (not equity-oriented), as the old heading now is?

## Worked example

Asha holds one Conservative Hybrid fund, bought in two purchases, and sells both on 1 December 2026:

| | Purchase A | Purchase B |
|---|---|---|
| Bought | 1 March 2023 | 1 May 2023 |
| Cost | ₹1,00,000 | ₹1,00,000 |
| Sale value (1 Dec 2026) | ₹1,30,000 | ₹1,30,000 |
| Gain | ₹30,000 | ₹30,000 |
| Held | 45 months | 43 months |
| Class in the app (internal) | Other debt | Specified mutual fund |
| Treated as | Long-term (over 24 months) | Short-term (always, bought after 1 Apr 2023) |
| Tax | 12.5% of ₹30,000 = ₹3,750 | At a 30% slab: ₹9,000 |
| Plus 4% cess | ₹3,900 | ₹9,360 |

The two purchases were held almost equally long, yet Purchase B pays ₹5,460 more because of its purchase date. The example ignores surcharge. The equity yearly exemption of ₹1.25 lakh does not apply to either purchase.

**Before this fix**, the app called both purchases "Hybrid" and long-term. It would have shown ₹3,900 for each, which understates Purchase B by ₹5,460.

**CA to confirm (4):** for Purchase A, the app uses 24 months and 12.5% with no indexation, because these are the seeded rules for sales after 23 July 2024. Please check this matches his reading for older debt units.

## What QA row DB-22 should show

Use a test family with one debt fund, or a Conservative Hybrid fund, bought in two purchases: one before 1 April 2023 and one on or after it. Both should be sold in the tax year being viewed, and the older purchase should have been held more than 24 months.

On **Tax & Gains**:

- the older purchase's gain is counted with the long-term gains taxed at 12.5% (the long-term line of the estimate);
- the newer purchase's gain is counted under **"Debt fund gains at your slab"**;
- if no tax slab is set for that member, the slab banner asks for one.

In the **tax export (PDF)** capital-gains schedule:

- the older purchase sits under **"Other long-term"**;
- the newer purchase sits under **"Slab-rate gains"**.

The labels "Other debt" and "Specified mutual fund" are the app's internal names for these two classes. They appear in Admin's tax rules, not on these screens.

The row fails if both purchases land in the same line or the same schedule section.

## Also in this fix (no tax-law content)

- **Index funds and ETFs** are now classified by the index in their name before anything else:
  - Nifty, Sensex and BSE index funds are equity;
  - S&P 500 and Nasdaq funds are international;
  - gilt, G-Sec, SDL and bond-index funds are debt;
  - gold and silver ETFs are gold and silver.

  In AMFI's list, 23 index funds (84 plan and option lines) that showed as "Other" because AMFI writes "NIFTY50", "Nifty200" or "NiftyIT" as one word are now equity. No index fund is left as "Other".
- **"Money Market" and other older or unusual debt headings** now classify as the right debt type without a daily alert. This includes "Liquid", "Floating Rate", "Gilt Fund with 10 year constant duration" and FMP headings. A heading on its own that is too vague to be sure it is debt ("Long Term", "Medium Term", "Short Term", "Interval Fund", "Government Securities") is not guessed: it shows as Other and raises the usual unknown-heading alert, unless it also says "Debt", "Bond", "Income" or "Gilt", or starts with "Debt Scheme -".
- **"N/A"** is now classified from the fund's name, or from its holdings file when the name is unclear, and no longer raises a daily alert. "N/A" is what the statement reader writes for a fund it cannot look up.
