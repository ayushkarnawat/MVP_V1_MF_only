# Spike 0c: in-house 999 gold rate from gold ETF NAVs, accuracy vs RBI SGB prices (1 Dec 2026)

## Verdict: PASS (with caveats)

Pass condition: median absolute error <= 0.75% against RBI anchors. Predicting anchor k+1 from NAVs alone, calibrated on anchor k, gives a median absolute error of **0.14%** (mean 0.17%, max 0.44%, n=27). Calibrating 6 anchors back (about 9 months) still gives median 0.24%, max 0.69%. The result holds only with a quality gate and a drift correction (below).

## Method and data

- **Anchors:** 28 RBI releases, Apr 2023 to 1 Dec 2026 (26 redemption prices, 2 issue prices). Prices and dates were read from the RBI press releases (prid pages) via a page-summarising fetch tool, so I have not checked them against the raw HTML. RBI pages state only the 3-day average, not daily prices. Two things differ from the plain 3-day rule:
  - The 5 Aug 2024 final redemption uses a 5-day Monday-Friday average (29 Jul to 2 Aug).
  - The Jun and Dec 2023 issue prices are the nominal figure before the Rs 50 online discount.
- **NAVs:** mfapi.in, 25 gold ETF series downloaded. 22 were usable. IDBI, Canara Robeco and R*Shares are discontinued, so I dropped them. Coverage grows from 11 ETFs at the first anchor to 21 at the last (several ETFs launched in 2023 to 2025).
- **Ratio:** `ratio = anchor_price / mean(NAV over the window dates)`. Prediction is `median over ETFs of ratio_k x drift correction x mean NAV over the target window`.
- **Drift correction:** `exp(1.08%/yr x years since calibration)`, using the median drift across ETFs estimated over all anchors. That is a mild look-ahead, because the estimate uses all anchors, including the ones being predicted.

Scripts and raw NAVs are in the agent scratchpad, not the repo.

## Anchors (date: price Rs per unit, window)

| Date | Rs | Window |
|---|---|---|
| 15 Apr 2023 | 6,063 | 11, 12, 13 Apr |
| 16 Jun 2023 (issue) | 5,926 | 14, 15, 16 Jun |
| 15 Dec 2023 (issue) | 6,199 | 13, 14, 15 Dec |
| 12 Feb 2024 | 6,263 | 7, 8, 9 Feb |
| 16 Apr 2024 | 7,260 | 10, 12, 15 Apr |
| 5 Aug 2024 (final) | 6,938 | 29 Jul to 2 Aug (5 days) |
| 17 Sep 2024 | 7,278 | 12, 13, 16 Sep |
| 4 Nov 2024 | 7,929 | 29, 30, 31 Oct |
| 10 Dec 2024 | 7,644 | 5, 6, 9 Dec |
| 16 Jan 2025 | 7,825 | 13, 14, 15 Jan |
| 11 Feb 2025 | 8,499 | 6, 7, 10 Feb |
| 11 Mar 2025 | 8,596 | 6, 7, 10 Mar |
| 28 Apr 2025 | 9,600 | 23, 24, 25 Apr |
| 11 Jun 2025 | 9,646 | 6, 9, 10 Jun |
| 11 Aug 2025 | 10,070 | 6, 7, 8 Aug |
| 11 Sep 2025 | 10,905 | 8, 9, 10 Sep |
| 18 Nov 2025 | 12,476 | 13, 14, 17 Nov |
| 11 Dec 2025 | 12,801 | 8, 9, 10 Dec |
| 22 Jan 2026 | 14,853 | 19, 20, 21 Jan |
| 7 Mar 2026 | 16,063 | 4, 5, 6 Mar |
| 15 Apr 2026 | 15,009 | 9, 10, 13 Apr |
| 19 May 2026 | 15,904 | 14, 15, 18 May |
| 10 Jun 2026 | 15,275 | 5, 8, 9 Jun |
| 22 Jul 2026 | 14,218 | 17, 20, 21 Jul |
| 11 Aug 2026 | 14,957 | 6, 7, 10 Aug |
| 9 Sep 2026 | 15,355 | 4, 7, 8 Sep |
| 15 Oct 2026 | 14,725 | 12, 13, 14 Oct |
| 1 Dec 2026 | 12,469 | 26, 27, 30 Nov |

Every window date had a NAV in the Nippon series, so there were no holiday gaps in the sample.

## (c) Prediction error from NAVs alone (median across ETFs, gated)

"Lag" is the number of anchors between calibration and target. Average gap: lag 1 = 49 days, lag 3 = 142, lag 6 = 271.

| Rule | Lag | n | Mean abs err | Median abs err | Max |
|---|---|---|---|---|---|
| No drift correction | 1 | 27 | 0.19% | 0.16% | 0.57% |
| With drift correction | 1 | 27 | 0.17% | **0.14%** | 0.44% |
| No drift correction | 3 | 25 | 0.41% | 0.36% | 1.14% |
| With drift correction | 3 | 25 | 0.18% | **0.15%** | 0.82% |
| No drift correction | 6 | 22 | 0.80% | 0.92% | 1.43% |
| With drift correction | 6 | 22 | 0.28% | **0.24%** | 0.69% |
| With drift correction | 10 (avg 440 days) | 18 | 0.23% | 0.22% | 0.80% |

- **Monthly rule:** the "recalibrate on the previous anchor, with drift correction" test is the lag-1 row. Restricted to gaps of 45 days or less (n=17) it gives median 0.11%, max 0.44%. Anchors are not exactly monthly, so true monthly recalibration was not directly testable.
- **Without drift correction**, the error grows with calibration age, so a stale calibration fails the 0.75% bar at lag 6. This is the main reason to apply the correction.
- **Sensitivity:** dropping the 5-day anchor leaves the lag-1 median at 0.15%. Dropping that anchor and the 2 issue-price anchors leaves it at 0.15%.

## (a) Cross-ETF consistency

After calibrating on the previous anchor, 21 clean ETFs agreed with each other within about 0.1% to 1.2% (max/min spread; median 1.05% over the older anchors, 0.1% to 0.3% in some 2026 windows). Single-ETF median errors at lag 1 were 0.10% to 0.45%, with all but Invesco, LIC, DSP, Groww and Tata (0.32%) at or below about 0.3%. UTI's median error was 0.21% and its max 1.25%.

**Four ETFs show a one-off 10x or 100x unit change in 2026.** I cannot tell from mfapi whether these are real splits or data errors:

| ETF | Break (NAV before to after) |
|---|---|
| Groww Gold ETF | 5 to 6 Feb 2026 |
| LIC MF Gold ETF | 5 to 6 Mar 2026 |
| Invesco India Gold ETF | 29 to 30 Apr 2026 |
| DSP Gold ETF | 27 to 28 Aug 2026 |

If these ETFs are included, a plain mean of the ETF estimates has a max error of 6% at lag 1 and 15% at lag 6. The **median is unaffected**. Their single-ETF max error is 90% to 99% at the break, which is why a quality gate is needed.

## (b) Ratio drift (price / NAV, which rises slowly as the expense ratio eats NAV)

- The median across ETFs is **+1.08% per year**. Reliable per-ETF values (n=28, residual SD about 0.2% to 0.5%) range from 0.84% to 1.34% per year: Kotak 1.05, SBI 1.21, HDFC 1.15, ICICI 0.96, Axis 1.08, ABSL 1.03, Nippon 1.23, UTI 0.84, Mirae 1.06, Edelweiss 1.34, Baroda 1.34.
- Equivalently, grams of gold per unit fall about 1.1% per year. Bandhan (n=10, short history) shows -0.19% per year, so it is not reliable yet.
- That is higher than the stated expense ratios I would expect, but I did not check the TERs, so I do not know why.
- The drift fit for Invesco, DSP, LIC and Groww is meaningless because of the unit breaks.

## Timing: does the NAV of day t reflect gold on day t?

Yes. Shifting the NAV window by one trading day in either direction raises the lag-1 median error from 0.14% to 0.57% (back one day) and 0.53% (forward one day). The max error rises to 4.3% and 2.9%. Same-day alignment is right. I did not find any NAV-date versus IBJA-close timing problem in these windows.

## Disclosure check (step 5)

HSBC Gold ETF portfolio statements, downloaded from NSE archives and read as plain text (HSBC is not among my 22 ETFs):

| Statement | Quantity | Market value (Rs lakh) | MV / qty | x 999/995 | Model estimate | Difference |
|---|---|---|---|---|---|---|
| 30 Sep 2026 | 443,000 | 65,392.56 | Rs 14,761/g | Rs 14,821/g | Rs 14,828 | +0.05% |
| 31 Oct 2026 (NAV of Fri 30 Oct) | 485,000 | 67,817.55 | Rs 13,983/g | Rs 14,039/g | Rs 14,041 | +0.01% |

- **Quantity is grams, not kilograms.** 485,000 g x about Rs 14,000/g is about Rs 678 crore, which matches the market value of 67,817.55 lakh. If it were kg, the price would be 1,000 times too low. The instrument is named "GOLD 995 Finnese", i.e. 995 fineness.
- Without the 999/995 adjustment the model is off by about 0.4% to 0.45%, so the adjustment is needed.
- **Caveat:** the AMC values gold at the same domestic price it uses for its NAV, so this confirms the 999/995 factor and the unit, not independent IBJA agreement. The model estimates used the Sep 9 and Oct 15 anchors. Nippon's Sept 2026 product note I found shows only "GOLD 995 1KG BAR 98.35%" and no quantity, and I did not find an SBI or Nippon gold quantity.

## Biggest errors (lag 1, median, drift-corrected)

| Anchor | Signed error | Gap since calibration | Likely cause |
|---|---|---|---|
| 7 Mar 2026 | -0.44% | 44 days | The calibration anchor's window (22 Jan 2026) was the most volatile in the sample (6.9% NAV range across its 3 days), so the ratio carried more noise |
| 5 Aug 2024 | +0.40% | 111 days | 5-day weekly average window, so a different basis from the 3-day calibration |
| 15 Apr 2026 | +0.40% | 39 days | Calibration window had a 1.9% range; target window was calm (0.14%) |
| 22 Jul 2026 | +0.39% | 42 days | Moving gold, 1.5% range in target window |
| 16 Apr 2024 | -0.36% | 64 days | Target window (10, 12, 15 Apr) is non-contiguous (11 Apr absent); 1.9% range |

These explanations are hypotheses, not proven. Absolute error correlates only weakly with window volatility (r = 0.22 for the target window, 0.37 for the calibration window). The likely floor is noise between IBJA's daily close and NAV pricing times, of order 0.1% to 0.4%.

## Recommendations

1. **Use the median** across ETFs. Do not use a plain mean: rebased or split ETFs wreck it. The median was as good as a trimmed mean (0.14% vs 0.16% median error at lag 1).
2. **Quality gates:**
   - Drop any ETF whose NAV changes by more than about 3x in a day (or whose implied price is more than 3% from the cross-ETF median).
   - Require at least 3 clean ETFs, ideally 5. Subset tests: 1 ETF gave a worst-case median of 0.29%, 5 ETFs 0.17%, 8 ETFs 0.11%, so more ETFs mainly reduce tail risk, not typical error.
   - Re-calibrate immediately after any detected unit break.
3. **Recalibrate on every new RBI anchor** (RBI publishes redemption prices roughly monthly) and **apply the drift correction** (about 1.1%/yr, re-estimated as anchors accrue). Without it, errors exceed the 0.75% bar by about 6 months.
4. Use only 3-day-window anchors (or convert the 5-day final-redemption windows to the same basis), and always use 999 fineness (x 999/995 for the 995 disclosures).
5. Treat the displayed rate as an estimate (about +/-0.45% observed worst case), not an official IBJA rate. Residual NAV-vs-IBJA timing noise cannot be removed from NAVs alone.

## What I could not do

- I did not see raw IBJA daily prices; RBI gives only 3-day averages.
- I did not verify the NAV series against AMC sources (mfapi is a third-party mirror).
- I did not find a Nippon, SBI or HDFC gold-quantity disclosure. Only the HSBC statements were readable.
- I did not check the 2026 unit breaks against AMC notices.
