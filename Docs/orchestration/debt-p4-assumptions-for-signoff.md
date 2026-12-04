# Debt scenarios: the assumptions for the product owner to sign off (draft of 4 Dec 2026)

**What this is.** Today the five "what if" market scenarios (Planning page) give every debt fund one guessed percentage by bucket (for example "Debt-long: -4.0%"). The new build replaces that guess with arithmetic on each fund's own numbers:

- **Rate move** = minus the fund's modified duration times the scenario's change in yields. A fund with duration 3.0 years and yields up 1.00 percentage point (pp) falls 3.0%. If yields fall, it rises.
- **Credit move** = minus duration times the spread widening for each rating bucket, weighted by how much of the fund sits in that bucket.
- A fund with no duration data is **not guessed**: it shows today's bucket number, labelled "assumption, no duration".
- Equity, gold, silver and overseas numbers are **not touched**. Historical crisis windows are a separate part of the build and need no sign-off here.

**What you are signing off.** The numbers in the tables below: one yield change and four spread wideners per scenario. They are finance assumptions, not facts, so they need your approval (Q29). They are stored as dated settings that a Reviewer approves in Admin; **nothing is shown to users until you approve, and the scenarios stay switched off until then.** The numbers below are **my drafts, not researched figures**: please have them checked against the market data your finance advisers use before approving.

**What the screen will say.** Every result is labelled an estimate, never a forecast. The formula ignores convexity (how duration itself changes when yields move far) and ignores interest earned along the way, so a large shock is slightly overstated for long-duration funds.

## 1. Yield change per scenario (percentage points, plus means yields rise)

| Scenario | Draft yield change | Why | Today's guess for a long-debt fund | New, for a fund with duration 4.0 |
|---|---|---|---|---|
| Strait of Hormuz closure | +1.00 | Oil shock; the RBI holds or hikes to defend the rupee against imported inflation | -4.0% | -4.0% |
| US recession + Fed pivot | -1.00 | The Fed cuts hard, global yields fall, Indian yields follow part of the way | +4.0% | +4.0% |
| AI/tech valuation bust | +0.25 | Risk-off only; a small yield rise, no rate-policy trigger | -2.0% | -1.0% |
| Rupee sharp depreciation | +1.50 | Like the 2013 taper tantrum: the RBI tightens to defend the currency | -6.0% | -6.0% |
| Indian equity "lost decade" | -0.50 | Slow growth lets the RBI ease gently; kept small because a decade is not a shock | +3.0% | +2.0% |

The new yield changes were chosen so that a typical long-duration debt fund lands close to today's guess for the four shock scenarios. The AI bust and lost-decade rows deliberately change: today's numbers there include interest earned over time, which an instant shock formula does not model. **Question 1: are these five yield changes acceptable?**

## 2. Spread widening per rating bucket (percentage points, applied on top of the yield change)

| Scenario | Government (sovereign) | AAA and A1+ | AA | A and below | Unrated |
|---|---|---|---|---|---|
| Strait of Hormuz closure | 0.00 | 0.10 | 0.40 | 1.50 | 2.00 |
| US recession + Fed pivot | 0.00 | 0.15 | 0.60 | 2.00 | 2.50 |
| AI/tech valuation bust | 0.00 | 0.05 | 0.20 | 0.75 | 1.00 |
| Rupee sharp depreciation | 0.00 | 0.15 | 0.50 | 1.75 | 2.25 |
| Indian equity "lost decade" | 0.00 | 0.00 | 0.10 | 0.30 | 0.50 |

Reasoning in one line each: government paper has no credit spread; the better the rating, the less it widens; the US recession has the widest spreads because it is the one scenario that hurts company earnings directly; the lost decade barely widens spreads. Unrated paper is assumed at least as bad as A and below. **Question 2: are these spread widenings acceptable, or should the finance advisers set them?**

## 3. What this does to an example fund

Fund: modified duration 3.0 years, holdings 26% government, 63% AAA, 9% AA, 2% A and below, 0% unrated.

| Scenario | Rate move | Credit move | Total estimated move | Today's guess for a long-debt fund |
|---|---|---|---|---|
| Strait of Hormuz closure | -3.00% | -0.39% | **-3.39%** | -4.0% |
| US recession + Fed pivot | +3.00% | -0.57% | **+2.43%** | +4.0% |
| AI/tech valuation bust | -0.75% | -0.19% | **-0.94%** | -2.0% |
| Rupee sharp depreciation | -4.50% | -0.52% | **-5.02%** | -6.0% |
| Indian equity "lost decade" | +1.50% | -0.04% | **+1.46%** | +3.0% |

The example is a typical high-quality fund, so the credit move is small. A fund full of AA and below paper would move several times more, which is the point of the change.

## 4. How a number becomes live (so nothing is surprise)

1. Engineering stores these tables as **unapproved drafts**. Unapproved rows are never read by the app.
2. You (or the Reviewer role you name) approve each row in Admin, with the date it applies from. Changing a number later is a new dated row, never an edit.
3. The hypothetical scenarios flag stays **off** until you say so, even after the rows are approved.

## 5. What I need from you

- Question 1: the five yield changes (approve / change which).
- Question 2: the spread table (approve / change which / hand to the finance advisers).
- Question 3: who is the Reviewer who approves the rows in Admin?
- Question 4: should the example fund above be a different one, to match a real fund you want to test with?

*Owner accepted the recommendations in chat on 4 Dec 2026 (see `decisions.md`). Yield changes and spreads accepted as drafts for building; rows stay unapproved in Admin until the owner approves them after the finance advisers check the numbers.*
