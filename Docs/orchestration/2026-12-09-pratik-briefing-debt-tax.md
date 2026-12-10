# Briefing for Pratik: three tax questions on debt and fund-of-funds classes

*Written 9 Dec 2026 for the owner to read aloud. It describes the code now on the staging server (branch `batch/debt-fixes`). Fund names come from AMFI's full scheme list of 4 Dec 2026 (14,492 plan lines). Nothing here states tax law as settled. Where the app makes an assumption about the law, it is marked **for Pratik to confirm**.*

---

## 0. Cheat sheet: the three questions

**Q1. Funds of funds.** Should a fund of funds (a fund that buys other funds) count as an equity fund for tax only when 90% or more of its money is in listed equity ETFs, so that one holding actively managed equity funds does **not** count?

☐ Yes  ☐ No  ☐ Other: ______________________________

**Q2. The older "35% in Indian shares" test.** For sales made in 2023-24 and 2024-25, should the app use the older test (not more than 35% in Indian shares) instead of today's test (more than 65% in debt)?

☐ Yes, model the old test  ☐ No, keep one test  ☐ Other: ______________________________

**Q3. Conservative Hybrid.** Is it right to tax every Conservative Hybrid fund as a specified mutual fund on its category alone, and to switch to the fund's monthly holdings file only when the app has read at least 90% of that file?

☐ Yes  ☐ No  ☐ Other: ______________________________

---

## 1. Funds of funds

**The question in plain words.** A fund of funds does not buy shares or bonds itself. It buys units of other funds. The app has to decide whether to tax it like an equity fund or like "other funds".

**What the app assumes today (for Pratik to confirm).** Our reading of section 112A, as written in the repo notes, is this: a fund of funds counts as equity-oriented only if at least 90% of its money is in listed ETFs that are themselves equity funds. One that holds ordinary, actively managed equity funds does not count.

The app follows that reading under the old AMFI heading "Fund of Funds". Under the two modern domestic headings ("Other Scheme - FoF Domestic" and "Fund of Funds Scheme (Domestic)"), it does not yet. There, any fund whose name says "Equity" is taxed as equity-oriented.

**What it costs if the app is wrong.** Say an investor gains ₹1,00,000 after 18 months.
- Taxed as **equity-oriented**: the gain is long-term after 12 months. It is covered by the yearly ₹1.25 lakh exemption, so tax is **₹0**, if there are no other equity gains that year.
- Taxed as **fund of funds**: the gain is short-term until 24 months, so it is taxed at the slab rate. At 30% plus 4% cess, that is **₹31,200**.

### 1(a) Funds left in "Other" (9 funds, 32 plan lines)

The app gives each of these the asset class **Other** and the tax class **Fund of funds**. That means long-term after 24 months at 12.5%, and slab rate before that. They stay in "Other" because the name does not say clearly what is inside. Words like "Multi Factor", "Multi Sector", "Multi-Asset" or "BHARAT 22" could mean shares, debt or a mix. If the fund house's monthly holdings file has been loaded, the app uses the holdings instead of the name. What each fund holds below is read from its name only. The repo has no holdings files for these funds.

| Fund (AMFI name) | Plan lines | What it holds, going by its name |
|---|---|---|
| Axis Multi Factor Passive FoF | 4 | Index funds or ETFs that each follow a "factor" share index, such as momentum or value |
| Kotak Multi Factor Passive FOF | 2 | Same idea as above |
| Mirae Asset Multi Factor Passive FOF | 4 | Same idea as above |
| Motilal Oswal Multi Factor Passive Fund of Funds | 2 | Same idea as above |
| ICICI Prudential Multi Sector Passive FOF (including its "Dividend Option" line) | 4 | Index funds or ETFs that each follow one sector of the share market |
| Tata Multi Sector Passive FOF | 6 | Same idea as above |
| Kotak Multi Sector Omni FOF | 4 | Sector funds. "Omni" means it may hold both active funds and index funds |
| Nippon India Multi - Asset Omni FoF | 4 | Funds across shares, debt and gold or silver, both active and passive |
| ICICI Prudential BHARAT 22 FOF | 2 | Units of the BHARAT 22 ETF, which holds shares of 22 government-linked companies |

**Point to flag.** ICICI Prudential BHARAT 22 FOF looks like it holds one listed equity ETF. If so, under the 90% reading it may be equity-oriented, and the app may be over-taxing it. The same could be true of the passive factor and sector FoFs, but only if they hold listed ETFs and not index funds. **For Pratik to confirm.**

### 1(b) Taxed as equity-oriented although the name names no ETF or index (10 funds, 34 plan lines)

All of these are under the modern domestic headings. The app taxes them as **equity-oriented**, with **Equity** as the asset class, because the name says "Equity".

| Fund (AMFI name) | Plan lines | Holds |
|---|---|---|
| HDFC Diversified Equity All Cap Active FOF | 4 | Active equity funds |
| ICICI Prudential Diversified Equity All Cap Active FOF | 2 | Active equity funds |
| Quantum Diversified Equity All Cap Active FOF | 4 | Active equity funds |
| Union Diversified Equity All Cap Active FOF | 4 | Active equity funds |
| WhiteOak Capital Diversified Equity Small Cap Active FOF | 2 | Active equity funds |
| ICICI Prudential Diversified Equity All Cap Omni FOF | 4 | Active and passive equity funds |
| Kotak Diversified Equity All Cap Omni FOF | 4 | Active and passive equity funds |
| Mirae Asset Diversified Equity Allocator Passive FOF | 4 | Passive equity funds, possibly index funds rather than ETFs |
| Motilal Oswal Diversified Equity Flexicap Passive Fund of Funds | 2 | Same as above |
| Nippon India Diversified Equity Flexicap Passive FoF | 4 | Same as above |

The first seven are the clear case. Under the 90% reading they would **not** be equity-oriented. The last three depend on whether they hold listed ETFs. A further 116 plan lines (29 funds) under the same headings name an ETF or an index, for example "Groww Nifty 200 ETF FOF". The app taxes those as equity-oriented, and that looks consistent with the 90% reading.

**If Pratik says Yes to Q1:** the modern headings get the same rule as the old heading. A fund of funds that names no ETF or index stays shown as Equity in the allocation, but is taxed as "Fund of funds". We would also look again at BHARAT 22 and the passive FoFs.

---

## 2. The "specified mutual fund" test and the two earlier tax years

**What the app uses for every sale.** A fund is a "specified mutual fund" if more than 65% of its money is in debt and money-market instruments. For a fund of funds, 65% or more is enough. That is the meaning set by the Finance (No. 2) Act 2024, as recorded in the repo's explainer. For units bought on or after 1 April 2023, gains on these funds are taxed at the slab rate, however long the units are held.

**The older test.** According to the same explainer, for sales in 2023-24 and 2024-25 the test was different: the fund counted as specified if it had **not more than 35% in Indian shares**.

**Why it matters mainly for Multi Asset funds.** The two tests disagree only when a fund has little in Indian shares and also little in debt. That happens when gold, silver or foreign shares make up the rest. Multi Asset Allocation funds work this way. AMFI lists 37 of them (152 plan lines), and the app taxes all of them as "Hybrid". A Balanced Hybrid fund holds 40 to 60% in shares, so it usually fails both tests and gets the same answer either way. It could differ only if part of its shares were foreign. AMFI lists 5 of these (20 plan lines). The difference goes one way only: the old test can make a fund specified when the new test does not, but never the other way round.

**Which real funds would change?** We cannot tell from the repo. It does not hold monthly asset mixes for these funds in a form we could read for this note. Here are two worked examples instead:

| Example fund | Indian shares | Debt | Gold / foreign | Old test (≤35% Indian shares) | New test (>65% debt) |
|---|---|---|---|---|---|
| A: a Multi Asset fund | 30% | 50% | 20% gold | Specified | Not specified (Hybrid) |
| B: a Balanced Hybrid fund | 45% | 55% | none | Not specified | Not specified |

**A note on the rupee effect (our reading, for Pratik to confirm).** For those two years, the change of class may not change the tax amount:
- Units bought on or after 1 April 2023 and sold by 31 March 2025 were held less than 24 months. They are taxed at the slab rate under either class.
- Units bought earlier are covered by the older rules in both classes.

If that is right, the difference is mainly which line of the return the gain goes on.

Also, the app currently ships tax rules for **2026-27 only**. It shows no tax report for 2023-24 or 2024-25 until someone adds rule tables for those years in Admin.

**If Yes (model the old test):** for sales before 1 April 2025, the app would use the "not more than 35% in Indian shares" test, based on the fund's holdings file. We would also add rule tables for 2023-24 and 2024-25 so those years can be reported.

**If No:** the app keeps one test for every sale. We add a short note on any earlier-year report saying that the newer test was used.

---

## 3. Parag Parikh Conservative Hybrid Fund

**What it holds.** The repo has the fund house's holdings file for 30 September 2026. Out of about ₹3,454 crore:
- about **74%** in government and state bonds and AAA company bonds;
- about **10%** in shares (for example Petronet LNG, Coal India, ITC, Power Grid);
- about **12%** in REITs (property trusts such as Embassy Office Parks and Brookfield India);
- about **4%** in cash, Treasury bills and a liquid fund.

The fund's own summary puts shares and REITs together as "Equity & Equity related: 22.24%".

**Why the category and the holdings file could disagree.** SEBI's Conservative Hybrid category means 75 to 90% debt. But REITs are neither shares nor bonds, and the mix moves every month. In a month with more REITs or shares, the bond share could fall towards 65%. The holdings file would then say "not specified" while the category still says "specified".

**What the app does today.**
- It taxes every Conservative Hybrid fund as **specified** from its category. That covers 19 funds and 147 plan lines.
- It uses the holdings file instead only when it could read at least 90% of the fund's money into known types: shares, debt, cash, gold or silver, and REITs.
- If less than 90% is read, it ignores the file and keeps the category.

For September 2026, if the app reads the file as expected, debt plus cash comes to about 75 to 78%. That is above 65%, so both routes give **specified**. They agree this month.

**Rupee example.** An investor buys ₹1,00,000 on 1 May 2023 and sells on 1 Dec 2026 for ₹1,30,000, a gain of ₹30,000.
- As **specified** (bought after 1 April 2023): slab rate. At 30% plus cess, that is **₹9,360**.
- As **Hybrid**: long-term after 24 months at 12.5%. Plus cess, that is **₹3,900**.

So a wrong call moves the tax by ₹5,460 on this one purchase.

**Question for Pratik (Q3):** is taxing on the category alone right, and is following the holdings file in a month when it shows 65% debt or less right?

☐ Yes to both  ☐ Category only, ignore holdings files  ☐ Other: ______________________________

---

## 4. Already agreed with Pratik: what the app now does

| Agreed rule | What the app does now | Matches? |
|---|---|---|
| Conservative Hybrid is a specified mutual fund | Taxed as specified, but still shown as Hybrid in the allocation. The holdings file can re-check it when at least 90% of it is read | ☐ |
| Index funds and ETFs are classed by what they track | Nifty, Sensex and BSE are equity; S&P 500 and Nasdaq are international; gilt, SDL and bond indices are debt; gold and silver are gold and silver | ☐ |
| Purchase date decides for debt units | Specified units bought before 1 Apr 2023 are long-term after 24 months at 12.5%, with no indexation. Units bought on or after that date are taxed at slab, always | ☐ |
| The three thresholds | Equity-oriented: 65% or more in Indian shares. Specified: more than 65% in debt (a fund of funds: 65% or more). Anything in between: Hybrid | ☐ |
| Boundary cases | Exactly 65% debt is not specified, but a fund of funds at exactly 65% is. Exactly 65% Indian shares is equity-oriented | ☐ |
| A clear name decides first | A name that clearly names the asset (an index, gilt, liquid, gold) decides before a holdings file. A vague name ("Income Plan") does not | ☐ |
| Old "Fund of Funds" heading | Equity-oriented only when the name names an ETF or an index. Otherwise taxed as "Fund of funds" | ☐ |
