# Debt special cases and the tax class: finance sign-off list (draft of 4 Dec 2026)

**What this is.** Five finance points that change what users see in their holdings, returns and Tax & Gains. Each has a worked example with invented numbers so you can check the method. Three of them need your approval before the tax-facing code merges (A, B, C); the rest are recorded decisions you can confirm (D, E).

**Already decided, not re-asked.** Matured fixed-maturity plans move to a Closed holdings list with payout, gain and XIRR (Q19). A wound-up scheme shows a "Wound up" chip, value at the last NAV, recoveries as redemptions (Q20). The tax class follows spec section 10 including the categories MF parked as "Decision F" (you signed those off on 4 Dec).

## A. Side pockets: how cost is split (Q18)

When a fund puts bad paper in a side pocket, each investor gets new pocket units and the main fund's NAV drops. Today the pocket units get a cost of zero, so their gain shows as 100%, which is wrong.

**Method.** On the date of the split, split the investor's original cost in proportion to the two NAVs: main share = main NAV ÷ (main NAV + pocket NAV). The pocket's holding period starts at the original purchase date. The total cost never changes.

**Worked example.** Original cost ₹2,50,000. On the split date the main NAV is 38.12 and the pocket NAV is 6.73.

| | NAV | Share of cost | Cost after split |
|---|---|---|---|
| Main fund | 38.12 | 84.994% | ₹2,12,486.06 |
| Side pocket | 6.73 | 15.006% | ₹37,513.94 |
| Total | | 100% | ₹2,50,000.00 |

(The mockup shows ₹2,12,500 and ₹37,500; those are the same split rounded to 85 and 15 percent. The product uses the exact NAV ratio, and the rounding left over goes to the main fund so the two always add up to the original cost.)

**If a NAV is missing** on the split date, we do not guess: the pocket keeps today's zero-cost rule and the row is marked "approximate". If the pocket NAV is zero, the whole cost stays with the main fund.

**Question A: approve the NAV-ratio method and the holding period starting at the original purchase?**

## B. TDS on dividend payouts (Q21)

A payout of ₹800 with ₹80 of TDS deducted reaches the bank as ₹800 if the statement shows the net amount. For returns (XIRR) we count the gross inflow, ₹880, because the tax was money the investor earned, and we show the ₹80 as a tax credit.

**Two safeguards.** TDS never changes the number of units or the cost. And if a statement already prints the gross payout, no TDS is added a second time (the test names that statement).

**Question B: approve returns on the gross payout, with TDS shown as a tax credit?**

## C. The tax class per scheme and date (Q22, Q23, section 10)

The tax class decides which tax rule Tax & Gains applies. Test cases (each one is an automated test):

| Fund | Units bought | Class |
|---|---|---|
| Equity fund | any | Equity-oriented |
| Arbitrage fund, Equity Savings, aggressive hybrid | any | Equity-oriented |
| Liquid, corporate bond, gilt, banking and PSU debt fund | 31 Mar 2023 | Debt units bought before 1 Apr 2023 |
| The same fund | 1 Apr 2023 | Specified fund (slab rate, short-term whatever the period) |
| Debt index fund or debt ETF | by its debt class | follows the debt class above |
| Fund of funds with 70% in debt funds (by look-through) | after 1 Apr 2023 | Specified fund |
| Gold ETF or silver fund | any | Other non-equity |
| International fund of funds | any | Other non-equity |
| Conservative hybrid | any | Hybrid, between the two tests |

An override set by the CA in Admin always wins over the rule.

**The hard case you should know about.** The legal "65% test" is on the annual average of daily holdings. We only get month-end files, so we cannot run it exactly. We use the category rule plus the fund house's own declared tax treatment (Q23). Children's, retirement and life-cycle funds can change class as their mix changes: we use the file's look-through when we have it, else the plan name, and mark the result low confidence (Q24). Switching between plans stays a sale.

**Question C: approve the table above as the test cases, and the category-plus-declared-treatment method for the 65% test?**

## D. Long-held units with unknown cost (spec 3.4)

When a statement does not give the purchase cost for old units, the holding shows an "approximate" label and the units go in the unknown-date list in Tax & Gains. We never invent a cost. **Confirm?**

## E. What this does not change

Nothing in A to C changes any rate or threshold: the rates stay in the MF Tax & Gains rule table that the CA approves. This list only decides who falls into which class and how costs and payouts are counted.

## What I need from you

Answers to A, B, C and D (approve, change which). Until A and B are approved, Tasks 2 and 5 of the build do not merge; until C is approved, Task 7 does not merge. The build itself can proceed meanwhile.

*Owner accepted the recommendations in chat on 4 Dec 2026 (see `decisions.md`). A, B, C, D approved as drafted.*
