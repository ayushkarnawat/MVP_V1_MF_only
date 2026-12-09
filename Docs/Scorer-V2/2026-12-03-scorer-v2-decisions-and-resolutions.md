# Scorer V2: decisions and resolutions (3 Dec 2026)

This is the single record of everything settled for Scorer V2.0 between 1 and 3 Dec 2026.
Every other plan (Explore v3, debt funds, MF Central / P1-0b; the MF new features and Admin AD-2 plans are built and do not change)
follows this file. The build plan page is
`2026-12-01-scorer-v2-reconciliation-and-build-plan.html` (this folder); the spec is
`Unifolio_Fund_Score_v2_Developer_Specification_2026-11.pdf` (Pratik, v2.0). Nothing here is
built. Build order: MF new features program, then Explore, then Scorer V2.

## 1. The formula (Pratik's v2.0, with his weight correction of 3 Dec)

| Bucket | Metric | Weight in the PDF | Weight now |
|---|---|---|---|
| Performance | P(Median) weighted median rolling return | 20% | 20% |
| Performance | P(Hit) hit rate against the benchmark | 15% | 15% |
| Risk | P(Capture) UpCap / DownCap | 25% | 25% |
| Risk-adjusted | P(IR) information ratio | 10% | 10% |
| Risk-adjusted | P(Sortino) | 10% | **15%** |
| Valuation | S(PE) relative P/E score | 5% | **10%** |
| Cost | P(TER) inverted expense-ratio percentile | 5% | 5% |
| | **Total** | **90%** | **100%** |

The PDF's weights summed to 90%, so all 25 scores in its worked example were computed on
90 points and test T9 ("weights sum to 1.00") failed. Pratik confirmed on 3 Dec that the
missing 10% goes 5% to Sortino and 5% to valuation. The config asserts the sum is 1.00.

**Worked example recomputed** (Large Cap Regular, 25 funds, the PDF's own component
percentiles, unrounded): the order barely changes. The top 11 keep their places; three
pairs lower down swap by one place each (Baroda/Franklin 12-13, ABSL/SBI 15-16,
Kotak/Groww 21-22). Every score rises by 5 to 10 points (5 from P/E plus 5% of the Sortino percentile), because every fund in the example scores 100 on P/E
and that 100 now carries 10% instead of 5%.

| Fund | PDF score (90%) | Now (100%) | Band now |
|---|---|---|---|
| DSP | 74.5 | 84.2 | Excellent |
| Nippon (the worked fund) | 70.8 | **77.7** | Good, rank 2 of 25 |
| Bandhan | 67.8 | 74.0 | Good |
| Invesco | 65.2 | 72.8 | Good |
| Taurus | 63.3 | 68.8 | Good |
| Mahindra (last) | 19.5 | 26.1 | Weak |

Eleven funds move up one band (DSP to Excellent; Taurus, Edelweiss, Canara, HSBC to Good;
Baroda, HDFC, ABSL to Average; Union, Kotak, Groww to Below Average). Section 3 (R2) explains why
this is intended. The test fixture is rebuilt from §9.4 with the new weights.

## 2. Missing data: as the spec says (confirmed by Pratik, 3 Dec)

A component that cannot be computed scores a neutral **50**, and the record carries
`DATA_INCOMPLETE:<metric>`. The other weights are never stretched over the gap. If the
missing weight is **more than 25%** the fund is not scored; exactly 25% is still scored
(Taurus, missing only capture, still gets a score). Why not re-spread: in the example DSP
has no information ratio. With 50 it scores 74.5 (PDF basis); re-spreading the weights would
have given 77.3, so the missing data would have helped it.

## 3. Pratik's 16 clarifications: all closed (12 by us or you, P2 by Pratik, the last 4 from his own spec text)

| # | Question | Answer | How |
|---|---|---|---|
| P1 | Risk-free rate | Average of month-end 91-day T-bill yields over the scoring window (section 6) | Our call; ranks barely move (Spearman 0.998 against 6.5%) |
| P2 | Weights sum to 90% | Sortino 15%, P/E 10% | **Pratik, 3 Dec** |
| P3 | Test fixture | Built from §9.4 | Our call |
| P4 | Large Cap benchmark | Nifty 100 TRI | Owner, 3 Dec (only one of his two options we have data for) |
| P5 | Fund P/E source | Computed by us from holdings only; never the factsheet P/E | Owner, 3 Dec (his table says "one provider for all funds") |
| P6 | Benchmark P/E | NSE's published index P/E; Multi Cap built from its three parts (section 7) | Our call, FYI to Pratik |
| P7 | 3-month P/E history | Backfilled (section 8); works from day one | Owner, 3 Dec |
| P8 | Low holdings coverage | Coverage below 60% gives NULL P/E, so 50 + flag | Our call, matches `VALUATION_MIN_COVERAGE` |
| P9 | "84 months" | 85 month-end points (84 monthly returns) | Our call |
| P10 | Provisional rule | As the spec says: 36-month window, horizons 12 and 36 | Owner, 3 Dec; **confirm R3** |
| P11 | Ranks | Full-history funds ranked; provisional funds scored but not ranked; ties share the rank | Our call |
| P12 | IR or alpha | Always IR; alpha is display only | Our call |
| P13 | Style tag | Not in V2.0 | Our call |
| P14 | QA hold | A held fund shows its last published score; the first month has nothing to compare and is exempt | Our call |
| P15 | Which TER month | AMFI `R_TER` / `D_TER` for month t | Our call (definition change of Apr 2026 checked: harmless, one month is used) |
| P16 | Index funds | Excluded by category plus the index flag | Our call |

Also settled: the band comes from the score rounded to one decimal; a metric with fewer
than 2 non-NULL peers is NULL; downside deviation averages over all months.

**The last four, closed from the spec text on 3 Dec (no question to Pratik needed):**
- **R2, missing P/E = 50 while peers score 100.** §6.3 sets every NULL component to 50, and
  Pratik confirmed on 3 Dec to follow the spec for missing data. §9.5 says himself that "the
  valuation penalty is rarely triggered" and that S(PE) is 100 for every full-history fund in
  his example, and he still moved 5% more onto valuation. So the near-constant 100 and the
  5-point cost of a missing P/E are known to him and intended. Missing P/E is rare (coverage
  under 60%); the Phase 0 check counts it per category.
- **R3, provisional hit rate.** §6 is explicit: provisional funds use the latest 36 months with
  horizons {12: 1/3, 36: 2/3}. One 36-month window is the arithmetic consequence. Provisional
  funds are flagged and not ranked (P11), so the effect is contained.
- **Capture monthly or annualised.** §5.3's formula is explicit: G = (Π(1 + r))^(1/|X|) − 1,
  a monthly geometric mean. We build exactly that. His example's capture values came from an
  NGEN export (which annualises), which is why ours will differ; he says so in §9.1.
- **P/E bases and the Multi Cap blend.** Information, not a question.

**FYI to Pratik: not sent** (owner, 3 Dec). Nothing waits on it; the drafted note stays in
the build plan page as a record of what we assumed.

## 4. Owner decisions

| # | Decision | Answer |
|---|---|---|
| O1 | Funds outside the 11 categories (hybrid, index, debt, sectoral, international, solution) | **"Not scored yet"** with the reason, never a blank or a fake score |
| O2 | Metric definitions across the app | **One definition: V2's.** Explore, the fund page and V2 share one metric library (Pratik §5) |
| O3 | Portfolio score | **Fund level only.** No portfolio or household roll-up number. V2 reappears on every surface where any older score was ever shown, in a better form (section 10) |
| O4 | IDCW plans | Scored through the Growth twin, else "Not scored" |
| O5 | QA hold reviewer | **The owner**, in Admin, **plus an email alert** (`SCORER_V2_ALERT held=…` line, ATTENTION email) |
| O6 | Band words | **Pratik's words** (Excellent, Good, Average, Below Average, Weak) plus a counsel check of the wording |
| O7 | Sectoral / thematic | **One pool, flagged**, in Explore. The 255-fund reclassifier is **dropped**: V2.0 does not score sectoral funds, so nothing needs it |
| O8 | Risk-free rate | **One dated 91-day T-bill series** for the whole app (section 6) |
| O9 | Peer groups | **One rule everywhere** a fund is ranked against its category: below 6 funds, no score or rank; 6 to 9, shown with a "small peer group" flag; categories never merged |
| O10 | Switchover | **Replace V1 everywhere as soon as V2's first values exist, and delete all older scorer code** in the same release (section 9) |

## 5. Scope

Scored: Large Cap, Large & Mid Cap, Mid Cap, Small Cap, Multi Cap, Flexi Cap, Focused,
ELSS, Value, Contra, Dividend Yield. Direct and Regular separately, Growth only (IDCW via
the Growth twin). Everything else, including hybrid and index funds, shows "Not scored yet"
in V2.0. Hybrid and index were in the old 11-component October design; v2.0 dropped them
on purpose, and the benchmark research for them is parked for a later version.

Benchmarks: Large Cap Nifty 100 TRI; Large & Mid Cap Nifty LargeMidcap 250 TRI; Mid Cap
Nifty Midcap 150 TRI; Small Cap Nifty Smallcap 250 TRI; Multi Cap Nifty 500 Multicap
50:25:25 TRI; Flexi Cap, Focused, ELSS, Value, Contra, Dividend Yield Nifty 500 TRI. Fixed
per category, never the factsheet benchmark.

## 6. Risk-free rate: one dated 91-day T-bill series (O8)

**What needs it.** V2's Sortino (the target return each month and the excess return), the
fund page's Sharpe and Explore's Sharpe and alpha. Today all of them use one hard-coded 6.5%
(`backend/app/config.py:9`, shown on the fund page's risk card).

**Why a series, not a typed number.** A typed number is right for one day only. V2 looks
back 7 years: the 91-day T-bill was about 3.3% in 2020-21 and about 7% in 2023-24, so a
single 6.5% overstates the safe return of 2020-21 by about 3 points and makes every fund's
Sortino of that period look worse than it was. The debt plan already decided (Q12, Q37, 2 Dec)
to load a dated 91-day T-bill series for debt Sharpe. Building it once and using it
everywhere removes conflict C6 (the Admin plan listed "the risk-free rate" as a typed setting
too).

**Sources.**
- Going forward, daily: the debt plan's `tbill-series-daily` job reads a published daily
  91-day T-bill yield (Q37; its spike confirms access and terms first; FBIL's daily T-bill
  benchmark is the first candidate).
- History, one-off: RBI's weekly 91-day auction results (Weekly Statistical Supplement table
  10 and the Handbook of Statistics table). They give the implicit yield at the cut-off price,
  actual/365, uniform-price auctions since Nov 1998. Weekly is enough for month-end values.
  The backfill covers at least Jan 2016 onward, so the oldest window of the first run is
  fully covered.
- Each stored value keeps its source (`auction` or `daily`), so the switch between them is
  visible.

**Storage.** As the debt plan decided: `benchmark_index_history` with `index_name =
'tbill_91d'`, value = yield in percent. No new table.

**How each user computes it.**
- V2: the annual risk-free rate for a fund's window is the mean of the 85 month-end yields
  (37 for provisional funds). Month-end yield = the last value on or before the month-end.
  The yield is converted to an effective annual rate, (1 + y × 91/365)^(365/91) − 1, because
  the fund's CAGR is compounded too. MAR = (1 + rf)^(1/12) − 1, as in the spec.
- Fund page and Explore (daily, 3 years): the mean of the daily yields over the same 3 years.
  The card's line becomes "Risk-free rate: 91-day T-bill, 5.62% average over the period"
  (the debt plan's mockup wording).

**Admin's part.** Admin › Rules & settings holds which series is used (`tbill_91d`) and how
old the latest value may be before an alert (starting value 7 days). It does **not** hold a
typed rate. The series shows in Admin › Jobs with its freshness. If the series is stale the
job logs `TBILL_SERIES_STALE days=…`, the last value carries forward, and the V2 monthly run
records the staleness in the run summary; it never falls back to 6.5% silently. The 6.5% in
`config.py` is removed when the series lands.

**Effect.** Ranks barely move (Spearman 0.998 between the series and a flat 6.5% on the
example), but the printed Sortino and Sharpe numbers become honest for each period.

## 7. Multi Cap benchmark (checked 3 Dec)

SEBI Multi Cap funds must hold at least 25% each in large, mid and small caps. The matching
index is the Nifty 500 Multicap 50:25:25. Plain Nifty 500 is about three quarters large caps,
so against it a Multi Cap fund looks like a winner in every mid and small cap rally and a
loser in every fall. That would bend hit rate, capture and IR, which make up 50% of the score.

**Is it over-engineering? No.** The work is small:
- The index is **already in our 79-index registry** (`benchmark_registry.py:59`, marked
  "unverified"). Its total-return series was checked live on 1 Dec: daily from 1 Apr 2005,
  5,374 rows. Marking it verified is one line.
- `benchmark_selection.py:109` keeps Nifty 500 for Multi Cap only because "its series is not
  yet checked". V2 uses its own fixed category map, so this line need not change for V2; the
  fund page can switch too (same one-line change), noted for Explore.
- NSE publishes no P/E for it. Its P/E is built from the three parts, which V2 must load
  anyway for the Large Cap, Mid Cap and Small Cap categories:
  `PE = 1 / (0.50/PE_Nifty100 + 0.25/PE_Midcap150 + 0.25/PE_Smallcap250)`.
  This is a few lines of code and no new data.

## 8. P/E history (P7) and the monthly P/E data

V2 needs a 3-month average of fund P/E and benchmark P/E.

- **Stock P/E.** Today `StockMaster` keeps one current value, overwritten daily from NSE's
  `PE_{DDMMYY}.csv`. New table `stock_valuation_monthly(isin, month_end, pe, pb, source)`,
  snapshotted at each month-end, backfilled from NSE's archive of the same daily files
  (downloadable back to at least Nov 2024).
- **Fund P/E.** New table `fund_pe_monthly(scheme_id, month_end, pe, coverage_pct,
  disclosure_as_of)`, computed from each month's holdings disclosure (lands around the 10th)
  with the month-end stock P/E. Coverage below 60% gives NULL. We keep 6 months of holdings,
  so the first run already has 3 months.
- **Benchmark P/E.** Extend `refresh_index_valuations` (today Nifty 50 and 500 only) to the
  six indices V2 needs and backfill. NSE's endpoint returns arbitrary ranges (2019 to 2026 in
  one call).
- Computed P/E only, never the factsheet P/E (P5).

## 9. Switchover (O10): replace V1 at once, delete every older scorer

The release that ships V2:
1. Migrations, then the data backfills (T-bill history, stock and benchmark P/E, fund P/E).
2. Run `scorer-v2-monthly` once for the latest month-end, so the first values exist on deploy
   day. The owner gets the run summary email (the first month has no QA hold, P14).
3. The front end in the same release reads only V2. Every surface that showed an older score
   shows V2 (section 10).
4. **All older scorer code is deleted in that same release**: V1 (`scorer.py`, its endpoints,
   types, components, flags, tests, the print path) and any remains of the A09 composite
   ranking. The exact list is in the build plan page, section "Scorers to retire".
No shadow period and no "beta" badge, by the owner's choice.

## 10. Where the score shows

Fund level only. The full list of surfaces (today, before hiding, and the V2 form of each)
is in the build plan page, section "Where the score shows". Funds outside scope always show
"Not scored yet" with the reason; small peer groups show the flag; provisional funds show
"Provisional: under 7 years of history" and no rank.

## 11. Rules every other plan follows

- One peer rule (O9) for V2, Explore pool ranks, the category ranking card, and the debt
  plan's peer-median line (6 funds; the October "merge to 15" groups are dropped).
- One metric library (O2): Sortino, capture, IR, alpha, Sharpe follow Pratik §5 everywhere.
- One risk-free series (O8).
- Explore reads the published monthly V2 score; it never recomputes a score.
- Debt funds: "Not scored yet: our score covers diversified equity funds for now."
- MF Central and CAS change nothing in the formula; only scheme mapping (ISIN, plan, option)
  matters, and must give the same scheme for both routes.
- Admin: no change to the built AD-2 plan; each plan registers its own settings, jobs and Admin-home items through AD-2's hooks (section 12).
- Shared contracts: uuid ids, `app_settings` / `get_setting`, `job_registry` / `JobSpec`
  matching the crontab, `run-job.sh`, `*_ALERT` lines, the migration ledger, kebab-case job
  name `scorer-v2-monthly`.

## 12. Second pass, 3 Dec: the last open items closed

| Item | Answer |
|---|---|
| Admin panel | The AD-2 plan is built and is **not** changed. Later plans plug in through its built hooks: the debt plan's W6 registers `risk_free.series` (default `tbill_91d`) and `risk_free.max_age_days` (default 7) with `register_setting_spec` and its job with a `JobSpec`; Scorer V2's Phase 4 registers `scorer-v2-monthly` (`JobSpec`), the held-scores list (`register_today_provider`), the publish and keep-held actions, and the `SCORER_V2_ALERT` line. Explore registers `explore.score_visible`. |
| Explore before the scorer | Explore builds the scorer's foundations and its score display (owner direction, 3 Dec): `option_kind`, the peer-rule helper, the category benchmark map, the TER gap, the empty `fund_score_v2` table and J2's copy of it, the score components on Pratik's §9.4 fixture, the shared metric library, and the monthly P/E tables. The score stays off (`explore.score_visible`) until Scorer V2's first published month. Explore never shows a V1 score. Table in Explore v3, section 13. |
| Sharpe band words | Stay as live (Weak, Fair, Good). "Good Sharpe" does not contradict a "Good" score, and built wording does not change. |
| Legal gate | Explore 0G O1 (1 Dec) governs: the owner signs off scores, ranks and their words; counsel reviews before the commercial launch with the licence review (covers O6's band-word check). |
| PDF export | **Yes**: a "Fund scores" section at the end of the M4 report, same table as Other Analytics. Existing pages stay identical (image comparison rule). |
| Extras | **Yes, both**: a Home "Worth a look" card when a held fund drops a band month on month, and one fund-page Insight line when a score changes band. |
| Copy | **Approved as drafted** (list below). |

**Approved copy (3 Dec).** Title "Unifolio Fund Score". Bands: Excellent, Good, Average,
Below Average, Weak. Rank line "Rank {r} of {n} · {category}, {plan} plans · as of {date}".
Bars: Rolling returns, Beats benchmark, Market capture, Information ratio, Sortino,
Valuation, Cost. States: "Provisional: under 7 years of history, scored on 3 years"; "Only
{n} funds in this group"; "Not computable: {metric}, set to neutral"; "Being reviewed"; "Not
scored yet: our score covers diversified equity funds for now"; "Not scored: under 3 years of
history"; "Not scored: fewer than 6 funds in this group"; "Not scored: too much data
missing"; "Not scored: plan type unknown"; "Scored on the Growth plan of this fund". Group
title "Fund scores"; count line "{k} of {n} funds scored; {m} not scored yet". Any string not
in this list (for example the Home card and Insight sentences) is drafted at build and goes to
the owner before merge, as for every release.

**What is left is execution, not questions.** The Phase 0 staging counts were run the same
day (section 13.1). Every remaining step (the debt plan's T-bill source spike, the price gap
repair, counsel's review before commercial launch, the build itself) has a place in a plan and
a rule for each outcome (section 13.2).

**Pratik (owner, 3 Dec, later):** the optional FYI note is **not sent**. Nothing waits on it;
it stays in the build plan page only as a record of what we assumed.

## 13. Phase 0 staging counts (run 3 Dec) and the execution gates

### 13.1 What the staging database shows

Read-only queries on the staging database (`ls-redesign`), 3 Dec 2026, temporary tables
rolled back. In scope: 655 active Growth rows in the 11 categories, Direct and Regular.

**Peer pools.** The spec counts only full-history funds (at least 84 monthly returns) in a
peer set: §9.1's example says "25 Large Cap Regular plans with ≥ 7 years history (5
provisional ... excluded)", and §7's pipeline skips a category and plan below 6 before the
provisional run starts. Counted by first stored NAV on or before 30 Nov 2019:

| Category | Direct (full / provisional) | Regular (full / provisional) | Result |
|---|---|---|---|
| Large Cap | 24 / 6 | 24 / 6 | scored |
| Large & Mid Cap | 23 / 3 | 23 / 3 | scored |
| Mid Cap | 19 / 9 | 19 / 9 | scored |
| Small Cap | 18 / 8 | 17 / 8 | scored |
| Multi Cap | 7 / 16 | 8 / 17 | scored, **"small peer group"** flag |
| Flexi Cap | 23 / 14 | 23 / 14 | scored |
| Focused | 16 / 11 | 16 / 11 | scored |
| ELSS | 30 / 7 | 30 / 7 | scored |
| Value | 12 / 8 | 13 / 8 | scored |
| Contra | 3 / 0 | 3 / 0 | **not scored**: "Not scored: fewer than 6 funds in this group" |
| Dividend Yield | 4 / 5 | 4 / 5 | **not scored** (the whole group, provisional funds included, as §7 skips it) |

Contra and Dividend Yield holders see the not-scored line; the group starts scoring by
itself in the month it reaches 6 full-history funds (Dividend Yield's provisional funds pass
7 years from 2027). These counts are before the duplicate rule below, so Multi Cap Regular
may be 7.

**Prices: a real gap, now a gate.** 128 of the 655 rows have no NAV after 8 to 9 Oct, 2 to 3
Nov or 23 Nov (whole groups: Contra Regular, Dividend Yield both plans, Large & Mid Cap
Regular, Large Cap Regular, Value Direct, and a few single funds). Cause:
`refresh_nav_daily.py` refreshes held funds and the peers of held categories only, so a
category nobody on staging holds goes stale. Fix already planned: Explore's J1 (today's price
for every live fund, Phase 1) plus a one-off gap repair (the backfill script selecting by
depth, Explore section 9). Gate: J1 runs and the repair is done before Explore Phase 2's J2
first runs and before Scorer V2's Phase 3 dry run. (Once repaired, most of these rows have
all 85 month-ends: they miss only November 2026.)

**Fund P/E coverage.** 544 of 655 rows have holdings, and every one of them reaches the 60%
coverage line (average 89% to 97% of equity weight with a stock P/E, by category). 111 rows
have **no holdings at all**: their fund houses' latest files wait for a hand upload
(Bandhan 20, Mahindra Manulife 18, Invesco 18, HSBC 17, JM Financial 12, Taurus 8, Sundaram 8,
five more with 2 each). Rule (spec §6.3): their P/E is NULL, so 50 with
`DATA_INCOMPLETE:pe`; 10% is under the 25% limit, so they are still scored. The monthly hand
upload (the AMC pipelines plan and Admin's Data pipelines due list) cuts the number. Holdings
exist for Aug to Nov 2026, enough for the 3-month P/E average.

**Benchmarks and other inputs.** All six TRI series are present to 2 Dec 2026 (Nifty 100 from
2003, Nifty 500 from 1995, LargeMidcap 250, Midcap 150, Smallcap 250 and Multicap 50:25:25
from Apr 2005). Index P/E: only Nifty 500, from 5 Oct 2026 (Explore Phase 4 extends and
backfills, as planned). T-bill series: not there yet (debt W6, as planned). Stock P/E: 1,125
of 1,408 stocks, current to 2 Dec.

**Archive ranges, settled by arithmetic.** The first run needs 3 months of stock and index
P/E (the 3-month average) and T-bill values back to Nov 2019 (85 month-ends). NSE's daily P/E
archive goes back to at least Nov 2024, its index endpoint to 2019, and RBI's auction tables
to 1998. Nothing older is needed.

**Plan type unknown.** 2 rows have no plan in the name or the master (Bank of India ELSS Tax
Saver Fund - Growth; Bank of India Large & Mid Cap Fund - Growth): "Not scored: plan type
unknown" (rule exists).

**Duplicate rows (orchestrator call, from the spec's "one Growth series per fund").** 3 funds
have two Growth rows for one plan: HSBC Multi Cap Regular (two AMFI codes), Sundaram Small Cap
Direct (two codes), Nippon India Multi Cap Regular (an "Institutional Plan Growth" beside the
normal one). Explore's peer helper counts one row per fund and plan: legacy plans
(Institutional, Retail) are left out, and between two codes the row with the latest NAV wins,
then the longer history. The left-out row shows the kept row's score, like an IDCW holding.

**Renamed funds (orchestrator call).** A fund moved to a new AMFI code (for example "Sundaram
Dividend Yield Fund (Formerly Known as Principal ...)") counts history from its first stored
NAV under that code. V2.0 does not stitch histories across codes; the Phase 3 dry run lists
funds whose name says "formerly" and whose history starts after Nov 2019, for you to see.

### 13.2 Execution gates: where each one lives and what happens if it fails

| Gate | Plan and step | If it fails |
|---|---|---|
| Phase 0 counts | Done 3 Dec (13.1) | — |
| T-bill daily source spike (Q37) | Debt plan W6, before the job is built | The same job loads RBI's weekly 91-day auction result each week instead (weekly is enough for month-end values and period averages) and `risk_free.max_age_days` starts at 10. Never a typed rate. |
| RBI auction backfill from Jan 2016 | Debt plan W6; Scorer V2 Phase 1 checks it exists | Scorer V2 Phase 1 runs it (already in its phase list) |
| J1 price top-up for every live fund | Explore Phase 1 | Explore Phase 1 cannot ship; unheld funds would show old prices |
| One-off price gap repair (13.1) | Explore, before Phase 2's J2 first runs | J2 and Scorer V2 do not start; the repair is rerun |
| Duplicate and legacy rows | Explore Phase 2, the peer helper's tests | Counted twice; the helper's test fails |
| Monthly hand upload of holdings | Each month before the scorer's run (AMC pipelines plan, Admin Data pipelines) | P/E 50 with `DATA_INCOMPLETE:pe`, still scored |
| Index P/E backfill and Multi Cap blend | Explore Phase 4 | Valuation NULL, so 50 and flagged, for that category |
| Staging dry run (85 month-ends, peer counts against 13.1, tests T10/T11 = 77.7 and 84.2) | Scorer V2 Phase 3 | No release; fix and rerun |
| A gap found in a later month | Every monthly run | That fund keeps last month's published score with "Being reviewed" (the QA hold, P14) and is listed in the run summary until J3 or the backfill fills the gap |
| MF Central `planMode` / `schemeOption` | MF Central spike, first UAT payload | Holdings from that route show "Not scored: plan type unknown" until mapped |
| New sentences (Home card, Insight) | Scorer V2 build | Owner approves before merge |
| Counsel review | Before the commercial launch, with the licence review (Explore 0G O1) | Wording changes go to you; scores or ranks can be hidden at once with the Admin switches (`explore.score_visible`, the rank switch) |

With these, Scorer V2 planning is closed: every question is answered, every check that could
be run now has been run, and every remaining step has a place in a plan and a rule for each
outcome.

## 14. Built status, 9 Dec 2026 (what the code now contains)

Read from the Explore integration branch `batch/x4` (tag `explore-rc`, to be re-cut after the Opus fixes). It is not merged into `leapswitch-redesign` and not deployed; the Explore staging guide is written but not run. No decision above changed.

**Built (Explore's groundwork, as section 11 and Explore v3 section 13 asked):**

| Item | Where |
|---|---|
| `option_kind` | `services/explore/normalise.py`, migration 0076 |
| Peer rule (under 6 not scored, 6 to 9 flagged) | `services/explore/peer_rule.py`; minimum read from setting `debt.peer_min_funds` (default 6) |
| Category benchmark map (11 categories, Multi Cap = `nifty500_multicap_50_25_25`, all verified) and TER gap in bps | `services/explore/benchmarks.py` |
| Metric library (rolling, recency weights, weighted median, hit, capture, IR, Sortino, alpha, beta, R², drawdown, percentile, P/E score) | `services/metrics/library.py`; 25 tests plus cross-check and the §9.4 fixture |
| Weights, bands, 50-neutral, 25% missing cap | `services/explore/score_config.py`; tests reproduce 77.7, 84.2 and all 25 example rows |
| Monthly P/E tables (stock by ISIN, fund by scheme, index by key) | migration 0081; job `valuation-monthly` (21st, 07:15); `scripts/backfill_stock_pe.py`; `services/explore/valuation_archive.py` |
| Empty `fund_score_v2` and J2 | migration 0079; J2 is job `explore-metrics` (06:45) and only copies a PUBLISHED row |
| Score card, methodology page, switch | `/explore/funds/{id}/score`, `/explore/score/methodology`, `ScoreCard`, `explore.score_visible` (default off) |
| T-bill series and risk-free settings (debt W6) | `tbill-series-daily`, `tbill_backfill.py`, `risk_free.series`, `risk_free.max_age_days`, stale alert |

Alembic head on `batch/x4` is 0083. The Scorer V2 migration takes the next number from the ledger at merge.

**Not built:** the monthly pipeline, universe and history gates, provisional run, QA hold and `scorer-v2-monthly` job (Phase 3); the Admin held-scores list, publish and keep-held actions and the `SCORER_V2_ALERT` line; re-pointing the fund page card, Home, Other Analytics, mobile, Insights and the PDF section (Phase 4); deleting V1 and the A09 leftovers (Phase 5). V1 is still live: `scorer.py` is still imported by `fund_page/score.py`, `api/analytics.py` and `recompute.py`, and the `FundRanking*` types are still in the front end.

**Three small points to settle at the start of Phase 3 (none reopens a decision):**

1. `fund_score_v2` as built has key `(scheme_id, as_of)`, a `methodology_version` column (where the plan said `formula_version`), `tier` (FULL or PROVISIONAL) and `status` (DRAFT, PUBLISHED, HELD). It has no `held_reason` and no `published_at`. Proposed: add both in the Phase 3 migration (additive, the table is empty), and keep the built names.
2. The plan's code layout (`scorer_v2/config.py`, `scorer_v2/metrics.py`) is superseded by where Explore put the pieces. Proposed: `scorer_v2/` holds only the universe, pipeline and job and imports the library and config from their built locations; no second copy.
3. The dry run (Phase 3 exit) needs the P/E backfill and the T-bill history loaded on staging. Add "backfills confirmed for the last 3 month-ends" as the first step of Phase 3; the rule if one is short is the same as section 13.2.
