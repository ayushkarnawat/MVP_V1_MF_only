# Debt P1 fixture map (hand-read 4 Dec 2026, Claude)

Read from `backend/tests/fixtures/portfolio_disclosures/` (asof 2026-09-30). Tasks 3 to 8 of `2026-12-02-debt-p1-data-capture-plan.md` assert these values. "Yield scale" is per column: fraction (0.0519 = 5.19%) or percent.

| File (sheet) | Rating column header | Yield column header | Row yield scale | Sample bonds (name, rating, yield as printed) | Footer found |
|---|---|---|---|---|---|
| bandhan-debt-funds (ON, LF) | `Industry / Rating` | `YTM` | fraction | `Canara Bank` CRISIL A1+ 0.051928; `91 Days Tbill (MD 08/10/2026)` SOVEREIGN 0.052; `5.74% GOI (MD 15/11/2026)` SOVEREIGN 0.053348 | none |
| canara-robeco-liquid (LI) | `Industry / Rating` | `Yield %` | percent | `7.68% Indian Railway Finance Corporation` CRISIL AAA 6.38; `HDFC Bank Ltd (14/12/2026)` CARE A1+ 6.32 | Modified Duration 0.1619 years; Annualised Portfolio YTM **0.0642 (fraction)**; Macaulay 0.1722; Average Maturity 0.1625 years; also riskometer columns in the table |
| mirae-asset-liquid (MACMF) | `Industry ^/ Rating` | `YTM` | fraction | `7.55% REC Ltd. (MD 31/10/2026)` CRISIL AAA 0.06325 | Modified duration 0.16; Annualised Portfolio YTM 0.0649 (fraction); Macaulay 0.17; Residual (Average) Maturity **62.2 (days)** |
| lic-consolidated-debt (LDBOND, LDGETF) | `Industry / Rating` | `Yield` | fraction | `7.48% National Bk for Agriculture & Rural` CRISIL AAA 0.0779; `7.3% Government of India` SOVEREIGN 0.07797 | LDBOND: Average maturity `9 Years`, YTM **7.25 (percent)**, Macaulay `4.22 Years`, riskometer and Potential Risk Class block; LDGETF: `9.22 Years`, 7.24, `6.95 Years` |
| franklin-templeton-long-term (FILTF) (.xls) | `Rating` (ISIN is the first column) | `YTM` | percent | `7.50% Tamil Nadu SDL (24-Apr-2031)` SOVEREIGN 7.568006125 | none (risk-o-meter text only) |
| icici-prudential-overnight (OVERNITE) | `Industry/Rating` (also `Coupon`) | `Yield of the instrument` (also `Yield to Call @`) | percent | `364 Days Treasury Bills` SOV 5.2; `91 Days Treasury Bills` SOV 5.2 | `6. Average Maturity | 0.00 years`; riskometer blocks |
| helios-overnight (HOF) (.xls) | `Rating / Industry^` | `YTM %` (also `YTC % ##`) | n/a (no rated rows sampled) | repo/TREPS rows | Annualised Portfolio YTM 5.13; Macaulay `1 Day`; Residual Maturity `1 Day` |
| sundaram-fixed-income (SFRLTP, SFRSTP) | `Rating / Industry` | `YTM (%)*` (also `Yield to call date %`) | percent | `Indian Railway Finance Corporation Ltd` ICRA AAA 7.695; `LIC Housing Finance Ltd - 7.7% - 16/05` CRISIL AAA 7.875 | SFRLTP: YTM 7.622140966999586; Macaulay 2.2067808594333838; Average Maturity 2.7859511935755363 years; SFRSTP: 7.589868706775871, 2.052002241047861, 2.354507861407259 |
| pgim-india-liquid (Liquid) | `Rating$` | `% Yield` | percent | `8.15% Tata Steel Ltd.` CARE AA+ 5.935; `8.95% Bharti Telecom Ltd.` CRISIL AAA 7.1976 | Average maturity `0.1`; YTM 6.19; Macaulay `0.08 years` |
| baroda-bnp-paribas-overnight (YR51) | `Rating` | `YTM~` (also `YTC^`, a column named `null`) | n/a | repo/TREPS rows | numbered list: Average Maturity (11), Macaulay (17), Annualised Portfolio YTM (18), text after the label |
| choice-overnight (Sheet) | `Rating / Industry^` | `YTM %` (also `YTC % ##`) | n/a | repo/TREPS rows | `(8) Annualised Portfolio YTM : 5.06%` (label and value in one cell); `(9) Macaulay Duration : 1 day` |
| monarch-overnight-monthly (MNOVNFD) (.xls) | `Industry^ / Rating` | `YTM %` | n/a | repo/TREPS rows | `6. Macaulay Duration : | 1 Day`; `7. Annualised Portfolio YTM : | 0.0525` (fraction) |

**Pitfalls the tests must cover (found in these files):**
1. A yield-to-call column sits beside the yield column (`Yield to Call @`, `YTC %`, `Yield to call date %`): never read it as the yield.
2. The row yield and the footer YTM can use different scales in one file (Canara Robeco: rows percent, footer fraction; LIC: rows fraction, footer percent). Decide each scale separately.
3. Footer values carry unit text (`4.22 Years`, `1 Day`, `9 Years`) or are a bare number in days (`62.2`); label and value may share one cell (`: 5.06%`); labels are numbered (`(8)`, `6.`).
4. Every sheet of a multi-sheet file has its own footer.
5. Maturity forms in names: `(MD 15/11/2026)`, `(24-Apr-2031)`, `(14/12/2026)`; year-only forms are not dated.
6. Rating cells: `CRISIL A1+`, `CARE A1+`, `ICRA AAA`, `CARE AA+`, `SOVEREIGN`, `SOV`.
Files not checked: whiteoak, unifi, union, tata (zip) and the arbitrage files; Task 11 records them in the coverage list when Claude runs the parser over every fixture.
