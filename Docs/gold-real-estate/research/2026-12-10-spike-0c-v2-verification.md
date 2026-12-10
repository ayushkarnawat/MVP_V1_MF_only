# Spike 0c v2: independent re-verification of the gold-rate accuracy test (10 Dec 2026)

## Verdict

- **Caveat 1 closed.** A plain script (Python urllib, no browser) gets the real RBI pages, not a bot-check. Rebuilt from raw HTML, **all 28 anchors match the 0c table on price and every window date (0 mismatches).**
- **Test re-run: PASS holds, no headline number changes** (median 0.14%, mean 0.17%, max 0.44%, n=27).
- **Caveat 2 closed.** All four NAV breaks are real unit splits, not data errors.
- **Two things 0c missed:** RBI publishes about 200 anchors, not 28; and SEBI changed the gold ETF valuation basis on 1 Apr 2026.

## 1. Raw RBI access

- The index (HTTP 200, 176 KB) and `prid=63549` (HTTP 200, 112 KB) returned real text. No bot check, captcha or certificate problem. I fetched at about 0.8 s per page.
- The index lists 360 releases from 2015. 220 are dated Mar 2023 or later: **211 price notices** and 9 calendar notices.
- Parser: series, due date, price, window dates. 4 of 211 needed a manual patch (56808, 61435, 61953, 60361) because the wording differs. Weekly windows are expanded Monday to Friday with no holiday calendar. Output is in the scratchpad, not the repo.
- The notices collapse to **200 unique (price, window) anchors**: 172 three-day and 28 weekly (4-5 day). The last weekly window ended 25 Jul 2025.

## 2. The 28 anchors against raw HTML

- Price and windows: 28 of 28 match, including the 5-day 29 Jul to 2 Aug 2024 window.
- Issue prices (5,926; 6,199; 6,263) are nominal; the raw page states the Rs 50 online discount separately. 0c was right.
- **Missed releases:** about 169 further distinct windows exist from Apr 2023 to 7 Dec 2026 (0c used a subset). The newest windows (2-4 Dec and 3-7 Dec 2026) are after the 1 Dec anchor.
- **Engine finding:** one due date can carry two prices from two windows (12 May 2023: 6,154 and 6,115; 17 Sep 2024: 7,278 3-day and 7,196 5-day; 17 Mar 2025: 8,634 and 8,624). Store the window, never just the due date.

## 3. Prediction-error test with verified anchors

Same method as 0c: 22 ETF series (list rebuilt from the mfapi search), ratio = anchor / mean NAV over the window, 3x-jump rule plus 3% gate, median across ETFs, drift 1.08%/yr.

| Test | Lag | n | Mean | Median | Max |
|---|---|---|---|---|---|
| 28 anchors, drift | 1 | 27 | 0.17% | **0.14%** | 0.44% |
| 28 anchors, drift | 3 | 25 | 0.18% | 0.15% | 0.82% |
| 28 anchors, drift | 6 | 22 | 0.28% | 0.24% | 0.70% |
| 28 anchors, no drift | 6 | 22 | 0.81% | 0.92% | 1.41% |

Differences from 0c are rounding-level (lag 6 max 0.70% vs 0.69%; no-drift lag 6 mean 0.81% vs 0.80%, max 1.41% vs 1.43%).

**All 172 three-day anchors**, by days between calibration and target window (pairs overlap, so not independent):

| Gap | n | Median, drift | Max, drift | Median, no drift |
|---|---|---|---|---|
| 1-14 d | 302 | 0.10% | 0.88% | 0.10% |
| 15-45 d | 721 | 0.12% | 0.62% | 0.14% |
| 46-100 d | 1,061 | 0.16% | 0.88% | 0.21% |
| 101-200 d | 1,999 | 0.19% | 1.02% | 0.46% |
| 201-400 d | 3,381 | 0.20% | 1.28% | 0.95% |

- **Look-ahead removed:** drift estimated only from anchors up to the calibration date (n=121) gives median 0.12%, max 0.51%, no worse than fixed 1.08%.
- **Weekly windows as targets** (n=22): median 0.07%, max 0.71%.
- **PASS (median <= 0.75%) holds in every row.** Only the worst case passes 0.75% when calibration is over 100 days old.

## 4. The four NAV breaks: real splits

| ETF | Break | NAV ratio | Evidence found |
|---|---|---|---|
| Groww | 5 to 6 Feb 2026 | 0.1001 | Face value Rs 10 to Re 1, effective 6 Feb, new ISIN |
| LIC MF | 5 to 6 Mar 2026 | 0.0099 | Rs 100 to Re 1, record date 6 Mar (BSE and NSE notices) |
| Invesco | 29 to 30 Apr 2026 | 0.0102 | 100:1 on 30 Apr per one listing; another shows 17 Apr; no AMC notice found |
| DSP | 27 to 28 Aug 2026 | 0.1007 | Rs 10 to Re 1, 28 Aug (AMC notice via a news site) |

- Each break is on consecutive trading days with no gap, and the series continues smoothly on the new scale (Groww 144, 148, 153, 148, then 14.80, 15.05, 15.18).
- The same data shows 10 earlier splits in 9 ETFs (2015 to 2022), so splits recur.
- The web evidence is search summaries, not the AMC or exchange documents.

**Does our rule need a human?**
- **Break day:** no. The 3x rule drops all four. But the NAV *falls* in a split, so the spec must say "changes by more than 3x in either direction"; 4.2a says "jumped".
- **After the break:** the old ratio is 10-100x off, so the 3% rule drops the ETF until the next anchor recalibrates it (anchors now arrive about weekly). The recalibration window must not straddle the break.
- **A split under 3x (e.g. 2:1):** caught. Simulation of 773 cases (5 ETFs x 163 target windows) with one ETF's NAV scaled: dropped 0% at 1%, 1% at 2%, 40% at 3%, 99% at 4%, 100% at 5% or more (including 2:1). Final median error stayed 0.117-0.119%. Errors under about 3% pass but barely move the median.

## 5. Anchor gaps and SGB lifetime

| Set | n | Median gap | Max gap | >60 d | >90 d | >120 d |
|---|---|---|---|---|---|---|
| All distinct RBI windows, Apr 2023 to 7 Dec 2026 | 187 | 6 d | 35 d | 0 | 0 | 0 |
| 0c's 28 anchors | 28 | 42 d | 182 d | 5 | 2 | 1 |

- 0c's long gaps were an artefact of using 28 of about 200 anchors. Since 2025 the longest gap is 33 days.
- **120 days is sensible as a hard backstop but far too loose as a warning.** Calibration over 100 days old still gives median about 0.2% with drift, but max 1.0-1.3%. Suggest: warn at 45 days, `low_confidence` at 60, hard limit 120.
- **Last tranche:** 2023-24 Series IV, issued 21 Feb 2024 (RBI schedule notice, 8 Dec 2023), matures **21 Feb 2032**. First premature date 21 Feb 2029.
- Notices appear per tranche due date, so they should continue until the last final redemption around Feb 2032. I did not verify whether RBI publishes when nobody redeems. The index shows no issue after Feb 2024.
- **Gaps will widen later.** Once older tranches are gone, the four 2023-24 tranches leave half-yearly dates with gaps up to about 99 days (my calculation). I did not enumerate the 2022-23 tranches, so the start of that is unverified. After 2032 the anchor source ends and needs a successor.

## 6. Unconsidered production risks

1. **SEBI valuation change from 1 Apr 2026** (circular 26 Feb 2026; I read press summaries only). Gold is now valued at polled domestic exchange spot prices, not LBMA fixing with adjustments. In the data:
   - Cross-ETF spread (max-min over median): 0.93% median (Jan 2025 to Mar 2026), 0.09% from Apr 2026.
   - Error vs RBI: median 0.10% (n=116, before), 0.16% (n=40, after), max 0.62% and 0.51%. Still inside the bar.
   - The 1.08% drift came mostly from the old basis. Eight months is too short to re-fit; re-check quarterly. The 0.75% spread alert is now very loose.
2. **IBJA days and NAV days differ.** One window (Nov 2024) includes Saturday 2 Nov with no NAV; a NAV exists for Sunday 1 Feb 2026. Rule needed: skip that anchor or use only dates with NAVs (my test skipped them).
3. **Splits will recur:** alert on every break.
4. **mfapi is a third-party mirror.** It held all 22 ETFs for 9 Dec on 10 Dec, with no repeated NAVs in 2026; five ETFs each missed one day. I saw no publication timestamps, so the 06:00 job timing is unchecked.
5. **RBI wording changes** (weekly to 3-day mid-series; 63604 lists "Sep 16, Sep 15, Sep 11"). The parser must fail loudly.
6. Not tested: ETF suspension or merger, and the 999/995 factor.

## Could not verify

- AMC and exchange documents for the splits; the Invesco record date (17 vs 30 Apr).
- The SEBI circular text and AMFI's policy.
- Whether the RBI index page is complete.
- Raw IBJA prices, and mfapi against AMC-published NAVs.
