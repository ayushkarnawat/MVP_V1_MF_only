# Explore: drafts for the owner to approve (OD-4 and OD-6), 7 Dec 2026
**APPROVED by the owner on 7 Dec 2026 (all choices as drafted).**

Written by Claude so the owner can review while Codex builds round 1. Nothing here blocks round 1. **OD-4 must be approved before Task X2-9; the OD-6 wording before Task X1-6.** Reply "approved", or change any line; the approved text goes into the plans as the exact strings.

## OD-4: the seven groups and the SEBI categories under each

The seven groups are the brief's (as drawn in S26): **Equity, Hybrid, Debt, Index & ETFs, International, Gold & Silver, Fund of Funds.** Each SEBI category sits in exactly one group. Codex checks every row against the real `scheme_category` values in the scheme table at X2-9 and reports any value this list does not cover (it lands in an "Other" bucket that is hidden from the home until a person assigns it, never guessed).

| Group | SEBI categories in it |
|---|---|
| **Equity** | Large Cap, Large & Mid Cap, Mid Cap, Small Cap, Multi Cap, Flexi Cap, Focused, Value, Contra, Dividend Yield, ELSS, Sectoral/Thematic |
| **Hybrid** | Conservative Hybrid, Balanced Hybrid, Aggressive Hybrid, Dynamic Asset Allocation / Balanced Advantage, Multi Asset Allocation, Arbitrage, Equity Savings, Retirement, Children's |
| **Debt** | Overnight, Liquid, Ultra Short Duration, Low Duration, Money Market, Short Duration, Medium Duration (shown with Short as "Short and Medium Duration" where the brief names it), Medium to Long Duration, Long Duration, Dynamic Bond, Corporate Bond, Credit Risk, Banking & PSU, Gilt, Gilt with 10-year constant duration, Floater |
| **Index & ETFs** | Index Funds, Other ETFs (an index or ETF that tracks an Indian equity or debt index) |
| **International** | Fund of Funds (Overseas), and any index fund or ETF that tracks a non-Indian index (named in the scheme name or its stated benchmark) |
| **Gold & Silver** | Gold ETFs, Silver ETFs, and the funds of funds that invest only in them |
| **Fund of Funds** | Fund of Funds (Domestic) that is not gold, silver or overseas |

Three choices for you (my pick first):
1. **Retirement and Children's funds go in Hybrid.** They are a "solution oriented" SEBI family and most hold a mix; the other choice is to hide them from the seven groups (reachable only by search).
2. **A debt index fund or debt ETF goes in Index & ETFs, not Debt.** The fund page still shows its debt metrics. The other choice is Debt.
3. **A foreign-index ETF goes in International** (not Index & ETFs), so "International" is everything that holds the world outside India.

## OD-6: the fit card

**Consent line (shown once, before the first "fit with my portfolio" result):**

> **See how this fund fits what you already own.**
> To show this, Unifolio compares this fund's stocks with the funds in your uploaded statements. It uses only data already in your account. Nothing is shared with the fund house or anyone else. You can turn this off at any time in Profile.
> [Show me]  [Not now]

"Not now" keeps the card locked with the prompt (S4b state); "Show me" stores the consent record and opens the card. The consent is its own purpose in the existing append-only consent records (Task X1-6 names the key); withdrawing it in Profile locks the card again.

**The two honest caveats on the card (they travel as codes; the wording is mine to confirm with you):**
- "Based on the stocks each fund held in its latest monthly disclosure, which can be several weeks old."
- "Overlap shows how much of this fund is in stocks you already own through your funds. A high number is not good or bad by itself; it shows how similar your holdings would be."

**Depth rule:** `explore.backfill_min_depth` is an Admin setting (whole number 1 to 1000) that decides when the warm-up of a not-held fund's price history counts a fund as having enough prices (Task X1-7). The plan's default is **60**; it is a setting, so it can be changed later without a release. Say if you want a different number.

Open a question only if you want a different tone: the wording is plain and says what is compared, who sees it and how to stop it.
