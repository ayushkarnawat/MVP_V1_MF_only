# Handoff: explore-h4-1-metric-library (H4-1: the shared metric library, Task X4-1; Opus reviews it once, against the spec)
**Status:** OPEN (8 Dec 2026). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md` (Task X4-1); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x4-lib` (existing worktree, branch `batch/x4-lib`, cut from `batch/x4`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Opus review follows** (once, against the spec text pasted below).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X4-1 (and its "Global Constraints", which say: metric library uses the 91-day T-bill series and computed P/E only; Scorer V2 reuses the library unchanged), then this file. The Scorer V2 spec PDF is at `Docs/Scorer-V2/Unifolio_Fund_Score_v2_Developer_Specification_2026-11.pdf` (its table text extracts badly; everything you need from it is pasted in section A below, and the decisions file `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` overrides the PDF where they differ: the PDF's weights were corrected by Pratik on 3 Dec).

## Your task queue
Task X4-1 only. It is **pure functions**: no database, no clock, no I/O, no SQLAlchemy, no settings. **You CAN and SHOULD run every test in this task locally** (they are synchronous and need no database): `cd backend && python -m pytest tests/services/metrics -q -p no:cacheprovider`. Pytest collection alone takes about 80 seconds here; wait up to 5 minutes, run it once per attempt, and do not retry a stalled run in a loop. Run one pytest at a time (a shared temp folder is used). If one of the cross-check tests (section C) cannot even import the existing app module in your sandbox, write it anyway, say so, and list it under "For Claude to run:"; the other tests must still run and pass.
Order of work: (1) write all tests and the fixture file, run once, show they fail on import; (2) write `library.py`; (3) run until green; (4) cross-check file; (5) encoding check and report.

**Files.**
- Create `backend/app/services/metrics/__init__.py` (re-exports every public name of `library.py`, with `__all__`) and `backend/app/services/metrics/library.py`.
- Create `backend/tests/services/metrics/__init__.py`, `test_library.py` (every function, T1 to T6, insufficient data), `test_library_cross_check.py` (section C), `test_library_spec_9_4.py` with its fixture `spec_9_4_fixture.py` (section A.7), `test_library_no_float.py` (copy the tokenizer guard of `backend/tests/services/fund_page/test_fund_page_no_float.py`, pointed at `backend/app/services/metrics/**` only).
- **Modify: nothing.** Do not touch `fund_page/`, `analytics/scorer.py`, `analytics/risk_metrics.py`, `explore/`, Admin code, any setting or any job. Existing functions are only *imported by the cross-check tests*, never edited. The plan lists one test file (`test_library.py`); splitting it into the files above is a small deviation that is yours to make.
- The library imports only `decimal`, `datetime`, `collections.abc`, `typing` (and `dataclasses` if you need it). Nothing from `app.*`, nothing from `math` or `statistics` (they work in floats). Square roots are `Decimal.sqrt()`, powers are `Decimal ** Decimal`.

## Wave-start check (first prompt only)
Before the first task, confirm these exist as described in your base, and report any drift under Open questions (do not fix it): `app/services/fund_page/risk.py` (`PriceRow`, `max_drawdown(rows)`, `beta(fund_values, benchmark_values)`), `app/services/fund_page/peers.py` (`_rolling_value(start, end, years)`), `app/services/analytics/risk_metrics.py` (`rolling_12m_returns(series)`, `compute_downside_deviation(returns)`, `month_end_dates`, `monthly_returns`), and that `app/services/metrics/` does not exist yet. Checked by Claude on `dc13cc5d` on 8 Dec: all exist, `metrics/` is absent.

## Decisions already made (so you do not stop to ask)

**What the library is.** One definition of every Fund Score metric, written on Pratik's section 5 (pasted in A), used by Explore's fund page tabs (X4-6, X4-7, X4-8) and by Scorer V2 unchanged. Plan decision O2 (Scorer V2 decisions file, 3 Dec): "one definition: V2's".

**Interfaces.** The plan lists eleven functions. Your file has these, all in `library.py`. Plan names and argument orders are kept; where a return type gains `| None` that is deliberate (a plan decision: "None when data is insufficient"). Additions are marked NEW and are small deviations that are yours to build; Claude reports them to the owner.

```
HALF_LIFE_MONTHS = 36                      # spec 4.3 (see A.2)
PE_SAFE, PE_ZERO = Decimal("1.30"), Decimal("1.80")
MIN_DOWN_MONTHS = 12
CAPTURE_BOUNDS = (Decimal("20"), Decimal("200"))   # percent points

def rolling_returns(prices: Sequence[tuple[date, Decimal]], h_months: int) -> list[Decimal]
def recency_weights(n: int, half_life_months: int = HALF_LIFE_MONTHS) -> list[Decimal]            # NEW
def weighted_median(values: Sequence[Decimal], weights: Sequence[Decimal]) -> Decimal | None
def hit_rate(fund: Sequence[Decimal], bench: Sequence[Decimal],
             weights: Sequence[Decimal] | None = None) -> Decimal | None
def capture(fund: Sequence[Decimal], bench: Sequence[Decimal],
            direction: Literal["up", "down"]) -> Decimal | None
def capture_ratio(fund, bench, *, min_down_months: int = MIN_DOWN_MONTHS,
                  bounds: tuple[Decimal, Decimal] = CAPTURE_BOUNDS) -> Decimal | None             # NEW
def information_ratio(fund, bench) -> Decimal | None
def monthly_rate(annual_rate: Decimal) -> Decimal                                                  # NEW
def sortino(returns: Sequence[Decimal], rf: Sequence[Decimal]) -> Decimal | None
def alpha(fund, bench, rf: Sequence[Decimal]) -> Decimal | None
def beta(fund, bench) -> Decimal | None
def r_squared(fund, bench) -> Decimal | None
def max_drawdown(prices: Sequence[tuple[date, Decimal]]) -> Decimal
def percentile_average_rank(values: Sequence[Decimal], x: Decimal) -> Decimal | None
def pe_score(rel_pe: Decimal | None, *, safe=PE_SAFE, zero=PE_ZERO) -> Decimal | None             # NEW
```

Why the three NEW functions: `pe_score` is Pratik's section 5.6 and tests **T1, T2 and T3** are tests of it (the plan's interface list omits it, but its test list includes T1 to T3, so the function must live here). `capture_ratio` is section 5.3's final line and **T6** is a test of its data-error rule (the plan's `capture(..., direction)` only gives one side). `recency_weights` is the `w(i)` of section 5.1 that `weighted_median` and `hit_rate` both need; without it each caller would retype the formula. `monthly_rate` is the `(1 + y) ** (1/12) - 1` that Sortino's MAR and alpha both use.

**Units (one line in each docstring, and a test that pins each).** Returns, hit rate, alpha and information-ratio inputs are **fractions** (0.12 is 12 percent; hit rate is 0 to 1; alpha is an annual fraction). `capture` returns **percent points** (85.13), because the spec's bounds are in percent; `capture_ratio` is a plain ratio (0.974). `max_drawdown` returns **percent points, zero or negative** (-33.33), because the existing fund-page function does and the two must match. `percentile_average_rank` and `pe_score` are 0 to 100. Sortino, IR, beta, R-squared are plain ratios (R-squared 0 to 1). Callers convert at the edge (`plain(x, 4)`, times 100); the library never rounds and never formats.

**Arithmetic.** `Decimal` only; each function runs inside `with localcontext() as ctx: ctx.prec = 50` so powers and roots are accurate. Never `float`, `int / int`, or `Decimal(float)`. Results are returned **unrounded**; rounding is the caller's. A power with a base that is not positive is not computed: return `None` (see per-function rules).

**Gating.** The library gates only on *mathematical definability* (lengths agree, a denominator is not zero, a set is not empty) and on the two gates the spec puts inside a formula (capture's 12 down-months and its 20 to 200 bounds). **Sample-size gates such as "36 months before a risk number" belong to the callers** (X4-7 has `test_under_36_months_marks_provisional_or_unavailable`). Do not add a minimum-history rule to any function.

**Per-function rules.**
- `rolling_returns`: `prices` is **one price per consecutive calendar month, oldest first** (the caller aligns month-ends the way `analytics/risk_metrics.py::month_end_dates` and `_walk_series` do; the dates need not be the last day of the month, but each date's `(year, month)` must be exactly one month after the previous one). Violations (a gap, a repeat, descending order) are a caller bug: raise `ValueError`. `h_months < 1`: `ValueError`. Fewer than `h_months + 1` points: `[]`. Otherwise one value per index `i >= h_months`: `(p[i] / p[i-h]) ** (12 / h) - 1`, oldest window first. If any price in the series is `<= 0`, return `[]` (a wound-up scheme carries a NAV of 0; stricter than the fund page's `_rolling_value`, which skips just that window; this is deliberate so that fund and benchmark windows never silently shift). Exponent is `Decimal(12) / Decimal(h_months)`; when `h_months == 12` use the ratio directly (no power) so it is exact.
- `recency_weights(n)`: `w(i) = 0.5 ** (age / half_life)` with `age = n - 1 - index` (the last element is age 0, the latest month), normalised to sum 1. `n == 0` returns `[]`.
- `weighted_median`: sort by value ascending (stable; ties keep input order), normalise the weights by their total, return the **first value at which the cumulative weight is `>= 0.5`** (compare `cumulative * 2 >= total` so there is no division rounding). `None` for: empty input, unequal lengths, any negative weight, total weight zero.
- `hit_rate`: `sum(w(i) * 1[fund(i) > bench(i)])` with **strict greater-than**; `weights=None` means `recency_weights(len(fund))` (the sequences are oldest first). `None` for empty or unequal lengths, or a weights list of a different length.
- `capture`: `U = months where bench > 0`, `D = months where bench < 0` (a month with bench exactly 0 is in neither). `G_X(r) = (product of (1 + r_t) over X) ** (1 / |X|) - 1`. Returns `G_X(fund) / G_X(bench) * 100`. `None` if the set is empty, `G_X(bench)` is zero, lengths differ, or any `1 + r <= 0` in the set. This function has **no** minimum-months or bounds rule (those are `capture_ratio`'s; the displayed up and down capture stay available when the ratio is a data error).
- `capture_ratio`: `capture(up) / capture(down)`. `None` if either side is `None`, or `|D| < min_down_months`, or `UpCap` or `DownCap` (percent) is **outside** `[20, 200]`. The bounds are inclusive (exactly 20 or exactly 200 is inside); to make "exactly" survive power arithmetic, **round each percent to 6 decimal places (half-even) before comparing to the bounds**; return the unrounded ratio.
- `information_ratio`: `e = fund - bench` per month; `TE = sample_stdev(e) * sqrt(12)` (divisor n-1); `IR = mean(e) * 12 / TE`. `None` if n < 2, lengths differ, or `TE == 0`.
- `sortino`: `rf` is a sequence of **effective annual risk-free rates as fractions** (0.06 is 6 percent), one per month-end of the window (it may be one longer than `returns`: 85 yields for 84 returns); `rf_annual` is their **mean**. `MAR = monthly_rate(rf_annual)`. `DD = sqrt(mean over ALL months of min(r - MAR, 0) ** 2) * sqrt(12)`. `CAGR = product(1 + r) ** (12 / n) - 1`. `Sortino = (CAGR - rf_annual) / DD`. `None` if `returns` or `rf` is empty, `DD == 0`, or any `1 + r <= 0`. (Converting a published T-bill yield to an effective annual rate is the caller's job, Scorer V2 decisions file section 6; the library does not know about T-bills.)
- `alpha`: Jensen's alpha, **display only** (decisions P12). OLS of `(fund_t - rfm_t)` on `(bench_t - rfm_t)` where `rfm_t = monthly_rate(rf_t)`; `alpha = intercept * 12` (arithmetic annualisation, the same convention as the information ratio's `mean * 12`). `rf` must have **exactly one entry per return** (the caller aligns), otherwise `None`. `None` if n < 2, lengths differ, or the benchmark's excess-return variance is zero.
- `beta`, `r_squared`: on the **raw monthly (or daily) returns** `fund` and `bench`, as the fund page's `beta` does: `beta = cov / var(bench)`; `r_squared = cov**2 / (var(bench) * var(fund))`. `None` if n < 2, lengths differ, or a needed variance is zero. For a constant risk-free rate this equals the excess-return regression exactly; with a varying rate the two differ by a tiny amount, which is accepted and noted in the docstring.
- `max_drawdown`: running peak over the price column; returns the worst `(p / peak - 1) * 100` (zero or negative). **Same algorithm as `fund_page/risk.py::max_drawdown`.** Empty input or no fall returns `Decimal("0")`, as the existing function does. (This is the one function whose return type is not `Decimal | None`: the plan says `-> Decimal`.) A price `<= 0` is skipped for the peak test exactly as the existing code does (`if peak > 0`).
- `percentile_average_rank(values, x)`: `P = (rank - 1) / (N - 1) * 100` where rank 1 is the worst, ties take the **average rank**, `N = len(values)`. `x` must be one of the values (it is the fund's own value in the peer set): if it is not, raise `ValueError`. `N < 2` returns `None`. A metric where lower is better (TER) is inverted by the caller passing negated values (spec pipeline: `P[ter] = pct_rank(-m[ter])`); the library has no `invert` flag.
- `pe_score(rel_pe)`: `100` if `rel_pe <= safe`; `0` if `rel_pe >= zero`; otherwise `100 * (zero - rel_pe) / (zero - safe)`. `None` in, `None` out. It is **not** a percentile and low P/E is never rewarded (spec 5.6). The "RelPE below 0.60 raises a data-check flag" is the scorer's (X4-14 / Scorer V2), not here.

**Out of this task (do not build).** The score weights, the band words, the seven-component aggregation, the `DATA_INCOMPLETE` and `PE_DATA_CHECK` flags, the 84-month and 36-month windows, eligibility and peer-set gating (spec sections 6.2 to 6.4, tests T7 to T12): that is X4-14 (score card data) and Scorer V2. The weights are read from Scorer V2's config there, never hard-coded in `library.py`. Also not here: Sharpe, volatility, beta gating by shared dates, T-bill reading (`analytics/risk_free.py` stays as it is).

**Hand-computed oracles are authoritative.** Spec section 10 has T1 to T6 only for `pe_score`, `percentile_average_rank` and the capture bound. For every other function the spec gives formulas but no worked numbers, so the expected values in section B were computed by Claude with a separate script (Decimal, 60 digits). **Never change an expected value to make your code pass.** If your code and an oracle disagree by more than `1e-9`, re-read the formula in section A; if you still disagree, leave that one test red, report it under Open questions with both numbers, and stop for that function only; finish the rest.

**Test helpers (put at the top of `test_library.py`).**
```python
def close(a, b, tol="1e-9"):  assert a is not None and abs(a - Decimal(b)) <= Decimal(tol), (a, b)
def month_series(prices, start=(2019, 1)):   # (date, Decimal) pairs, one per consecutive month, day = last day of month
```
Compare to oracles with `close` (12 decimals are given, tolerance `1e-9`); cross-checks use 6 decimals (`abs(a - b) < Decimal("0.0000005")`). Never `==` on a non-terminating `Decimal`. Never use today's date.

---

## A. The spec, pasted (Scorer V2 Developer Specification v2.0, Pratik, Nov 2026; section numbers are his)

### A.1 Conventions (spec section 5 intro)
All metrics use month-end data over the same window for every fund in the category: the latest EVAL_MONTHS months ending at t. Monthly return `r_t = NAV_t / NAV_(t-1) - 1`; benchmark returns are computed the same way from the Total Return Index (never the price index). "84 months" is 85 month-end points giving 84 monthly returns (decisions P9). Direct and Regular are separate series.

### A.2 Configuration (spec 4.3, defaults; the PDF table extracts scrambled, the values below are from the decisions file's transcription and agree with the PDF's own text)
| Key | Default | Meaning |
|---|---|---|
| EVAL_MONTHS | 84 | common evaluation window (months) |
| PROV_MONTHS | 36 | window for provisional funds |
| HORIZONS | {12: 0.20, 36: 0.40, 60: 0.40}; provisional {12: 1/3, 36: 2/3} | rolling horizons (months) and blend weights |
| HALF_LIFE | 36 | recency half-life of rolling windows (months) |
| PE_SAFE / PE_ZERO | 1.30 / 1.80 | valuation penalty band |
| PE_AVG_MONTHS | 3 | months averaged for fund and benchmark P/E |
| MIN_DOWN_MONTHS | 12 | minimum benchmark down-months for capture |
| CAPTURE_BOUNDS | [20, 200] | Up or Down Capture (percent) outside this range is a data error, so NULL |
| MAX_MISSING_WEIGHT | 0.25 | above this, not scored |
| MIN_CATEGORY_N | 10 (flag) / 6 (score) | peer-set thresholds |
Only HALF_LIFE, PE_SAFE, PE_ZERO, MIN_DOWN_MONTHS and CAPTURE_BOUNDS are used by this task. The others belong to X4-14 / Scorer V2.

### A.3 Section 5.1 Median rolling return (the `rolling_returns`, `recency_weights`, `weighted_median` definitions)
```
for h in {12, 36, 60}:
    R_h(i) = (NAV[i] / NAV[i-h]) ^ (12/h) - 1          # every month-end i with i-h inside the window
    w(i)   = 0.5 ^ (age(i) / HALF_LIFE), normalised to sum 1      # age 0 = latest month-end
    Median_h = weighted_median(R_h, w)
Median = 0.20*Median_12 + 0.40*Median_36 + 0.40*Median_60
```
"Over 84 months this gives **73, 49 and 25 windows**. weighted_median = first value, in ascending order, at which cumulative weight >= 0.5." (This task builds `rolling_returns` and `weighted_median`; the blend and the windows are the caller's. The window counts are a test: 85 prices give 73, 49, 25 windows for h = 12, 36, 60.)

### A.4 Section 5.2 Hit rate vs benchmark
```
Hit_h = sum_i w(i) * 1[ R_h,fund(i) > R_h,bench(i) ]      # strict >
Hit   = 0.20*Hit_12 + 0.40*Hit_36 + 0.40*Hit_60            # 0 to 1, store as %
```
"Benchmark windows must use exactly the same start and end dates as the fund's windows."

### A.5 Sections 5.3 to 5.7 and 6.1
```
5.3 Capture ratio (25%)
  U = {months: r_bench > 0},  D = {months: r_bench < 0}
  G_X(r) = ( product_{t in X} (1 + r_t) ) ^ (1/|X|) - 1          # monthly geometric mean
  UpCap   = G_U(fund) / G_U(bench)
  DownCap = G_D(fund) / G_D(bench)
  Capture = UpCap / DownCap
  Edge cases: if |D| < MIN_DOWN_MONTHS, or UpCap or DownCap (as %) is outside CAPTURE_BOUNDS,
  set Capture = NULL (data error, section 6.3).

5.4 Information Ratio (10%)
  e_t = r_fund,t - r_bench,t                      # TE = 0 -> NULL
  TE  = stdev(e_t, ddof=1) * sqrt(12)
  IR  = mean(e_t) * 12 / TE
  Jensen's alpha option: compute alpha and R^2 from OLS of (r_fund - rf) on (r_bench - rf).
  A category may use annualised alpha in place of IR only if every scored fund has R^2 >= 0.70.
  The choice is made per category per run, never per fund. Default: IR.
  (Decisions P12, 3 Dec: always IR; alpha is display only.)

5.5 Sortino Ratio (10%; 15% after Pratik's 3 Dec correction)
  MAR = (1 + rf_annual)^(1/12) - 1                # rf_annual = mean of the window's month-end yields
  DD  = sqrt( mean( min(r_t - MAR, 0)^2 ) ) * sqrt(12)       # mean over ALL months; DD = 0 -> NULL
  Sortino = (CAGR_fund - rf_annual) / DD

5.6 Valuation penalty, S(PE) (5%; 10% after the correction)
  RelPE = mean_3m(PE_fund) / mean_3m(PE_bench)
  S(PE) = 100                              if RelPE <= 1.30
        = 100 * (1.80 - RelPE) / 0.50      if 1.30 < RelPE < 1.80
        = 0                                if RelPE >= 1.80
  Not a percentile. Low PE is never rewarded. RelPE < 0.60: keep score, raise a data-check flag.

5.7 Cost, P(TER) (5%)
  Rank ter_total within category and plan type; lower TER = higher percentile.

6.1 Percentile rank
  P(x) = (rank(x) - 1) / (N_x - 1) * 100
  rank 1 = worst, rank N_x = best; ties take the average rank
  N_x = number of eligible funds with a non-NULL value of x
```
Display-only metrics (spec section 11): max drawdown, up and down capture, Jensen's alpha, beta, R-squared, tracking error. The spec gives no formula for the alpha annualisation, beta or max drawdown beyond "OLS" and "annualised"; see the Open question at the end (alpha times 12 is decided here).

### A.6 Spec section 10, test cases (the table as printed; T7 to T12 are not this task)
| ID | Input | Expected | This task |
|---|---|---|---|
| T1 | `pe_score(1.20)`, `pe_score(1.30)` | 100, 100 | yes |
| T2 | `pe_score(1.55)` | 50.0 | yes |
| T3 | `pe_score(1.80)`, `pe_score(2.40)` | 0, 0 | yes |
| T4 | `pct_rank([1, 2, 2, 4])` | `[0, 50, 50, 100]` (ties averaged) | yes |
| T5 | `pct_rank` of TER `[1.5, 2.0, 2.5]` | `[100, 50, 0]` (inverted) | yes |
| T6 | DownCap = 3.62% | capture = NULL; component 50, flag | yes (the NULL; the 50 and the flag are the scorer's) |
| T7 | IR missing, all else present | missing_weight = 0.10, scored, flag `DATA_INCOMPLETE:ir` | no (X4-14) |
| T8 | capture and IR and Sortino missing | missing_weight = 0.45 > 0.25, not scored | no |
| T9 | weights | sum exactly 1.00 (the PDF's own weights sum to 0.90; corrected 3 Dec to Sortino 15%, S(PE) 10%) | no |
| T10 | example fixture, Nippon India Large Cap Regular | 70.8 on the PDF weights; **77.7 on the corrected weights**, band Good, rank 2 of 25 | arithmetic only (A.7) |
| T11 | example fixture, DSP Large Cap Regular | 74.5 on the PDF weights; **84.2 on the corrected weights**, flag `DATA_INCOMPLETE:ir` | arithmetic only (A.7) |
| T12 | same fund, Direct vs Regular | never ranked in the same peer set | no |

**Source status (what could not be found).** (1) The fixture file the spec names, `unifolio_example_scores.csv`, is not in the repository or anywhere under the project folders; the decisions file (P3) already says the fixture is **rebuilt from section 9.4**, which is what A.7 does. (2) Section 9.4 contains each fund's seven **component percentiles**, not the raw metric values, so no test can reproduce a percentile from raw data; the library tests use rank positions instead (B.8). (3) The spec has **no worked numeric example for** rolling returns, weighted median, hit rate, up/down capture values, IR, Sortino, alpha, beta, R-squared or max drawdown (section 9 uses NGEN-reported numbers and normal-distribution approximations, and says itself that production numbers will differ). Their oracles in section B are Claude's. (4) T1 to T6 are the only spec test cases for library functions; the plan's phrase "Pratik's tests T1 to T6" means exactly these.

### A.7 Section 9.3 and 9.4: the worked example (spec section 9; real data from an NGEN export mixed with assumed values, "a calculation walkthrough for developers, not a published rating")
Section 9.3, Nippon India Large Cap Fund, Regular (G), Large Cap peer set of 25 (rank 1 = best):

| Component | Nippon value | Rank (best = 1) | Percentile formula | Score |
|---|---|---|---|---|
| Median rolling return | 11.05% | 3 of 25 | (23 - 1) / (25 - 1) x 100 | 91.7 |
| Hit rate vs benchmark | 70.0% | 2 of 25 | (24 - 1) / (25 - 1) x 100 | 95.8 |
| Capture ratio | 0.974 (Up 85.13 / Down 87.40) | 7 of 24 | (18 - 1) / (24 - 1) x 100 | 73.9 |
| Information Ratio | -1.01 | 9 of 24 | (16 - 1) / (24 - 1) x 100 | 65.2 |
| Sortino Ratio | 0.46 | 16 of 25 | (10 - 1) / (25 - 1) x 100 | 37.5 |
| Valuation S(PE) | RelPE 1.063 (23.38 / 22.00) | n/a | RelPE <= 1.30 | 100.0 |
| TER (lower is better) | 1.61% | 4 of 25 | (22 - 1) / (25 - 1) x 100 | 87.5 |

(In the formula, the first number is the rank counted from the worst. Capture and IR have 24 funds because Taurus has no capture ratio, a data error, and DSP has no IR.)

Section 9.4, the 25 rows, **component percentiles exactly as printed** (P(Med), P(Hit), P(Cap), P(IR), P(Sort), S(PE), P(TER)), with the PDF's own score (computed on the PDF's 90-point weights 20/15/25/10/10/5/5) and, **last column, the same percentiles on the corrected weights 20/15/25/10/15/10/5** (decisions file section 1) computed exactly (no rounding of the inputs) by Claude on 8 Dec. The decisions file's corrected-score list (one decimal) is in the column before it. Flags: DSP `ir 50` (IR missing, set to 50), Taurus `capture 50` (data error, set to 50).

| # | Fund (Regular, Growth) | P(Med) | P(Hit) | P(Cap) | P(IR) | P(Sort) | S(PE) | P(TER) | PDF score | Published corrected (1 dp) | Exact corrected |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | DSP Large Cap Fund | 79.2 | 83.3 | 95.7 | 50.0 | 93.8 | 100.0 | 58.3 | 74.5 | 84.2 | 84.245 |
| 2 | Nippon India Large Cap Fund | 91.7 | 95.8 | 73.9 | 65.2 | 37.5 | 100.0 | 87.5 | 70.8 | 77.7 | 77.705 |
| 3 | Bandhan Large Cap Fund | 87.5 | 87.5 | 78.3 | 82.6 | 22.9 | 100.0 | 41.7 | 67.8 | 74.0 | 73.980 |
| 4 | Invesco India Large Cap Fund | 95.8 | 91.7 | 56.5 | 56.5 | 52.1 | 100.0 | 45.8 | 65.2 | 72.8 | 72.795 |
| 5 | Taurus Large Cap Fund | 100.0 | 100.0 | 50.0 | 100.0 | 8.3 | 100.0 | 0.0 | 63.3 | 68.8 | 68.745 |
| 6 | Edelweiss Large Cap Fund | 58.3 | 41.7 | 91.3 | 69.6 | 62.5 | 100.0 | 29.2 | 60.4 | 68.5 | 68.535 |
| 7 | Canara Robeco Large Cap Fund | 70.8 | 45.8 | 69.6 | 78.3 | 52.1 | 100.0 | 70.8 | 60.0 | 67.6 | 67.615 |
| 8 | HSBC Large Cap Fund | 54.2 | 58.3 | 65.2 | 47.8 | 93.8 | 100.0 | 33.3 | 56.7 | 66.4 | 66.400 |
| 9 | AXIS Large Cap Fund | 25.0 | 29.2 | 87.0 | 95.7 | 43.8 | 100.0 | 75.0 | 53.8 | 61.0 | 61.020 |
| 10 | ICICI Pru Large Cap Fund | 75.0 | 75.0 | 30.4 | 4.3 | 70.8 | 100.0 | 100.0 | 51.4 | 59.9 | 59.900 |
| 11 | PGIM India Large Cap Fund | 8.3 | 8.3 | 100.0 | 91.3 | 79.2 | 100.0 | 12.5 | 50.6 | 59.5 | 59.540 |
| 12 | Franklin India Large Cap Fund | 50.0 | 54.2 | 52.2 | 73.9 | 43.8 | 100.0 | 50.0 | 50.4 | 57.6 | 57.640 |
| 13 | Baroda BNP Paribas Large Cap Fund | 83.3 | 79.2 | 13.0 | 26.1 | 75.0 | 100.0 | 54.2 | 49.6 | 58.4 | 58.360 |
| 14 | HDFC Large Cap Fund | 62.5 | 70.8 | 17.4 | 8.7 | 83.3 | 100.0 | 91.7 | 46.3 | 55.4 | 55.420 |
| 15 | SBI Large Cap Fund | 41.7 | 50.0 | 43.5 | 34.8 | 29.2 | 100.0 | 95.8 | 42.9 | 49.3 | 49.365 |
| 16 | Aditya Birla SL Large Cap Fund | 37.5 | 33.3 | 34.8 | 13.0 | 100.0 | 100.0 | 83.3 | 41.7 | 51.7 | 51.660 |
| 17 | Mirae Asset Large Cap Fund | 20.8 | 12.5 | 60.9 | 39.1 | 66.7 | 100.0 | 79.2 | 40.8 | 49.1 | 49.135 |
| 18 | Tata Large Cap Fund | 66.7 | 62.5 | 8.7 | 30.4 | 58.3 | 100.0 | 37.5 | 40.6 | 48.6 | 48.550 |
| 19 | UTI-Large Cap Fund | 4.2 | 0.0 | 82.6 | 87.0 | 0.0 | 100.0 | 62.5 | 38.3 | 43.3 | 43.315 |
| 20 | Union Largecap Fund | 16.7 | 20.8 | 47.8 | 60.9 | 16.7 | 100.0 | 20.8 | 32.2 | 38.0 | 38.045 |
| 21 | Groww Large Cap Fund | 33.3 | 37.5 | 26.1 | 43.5 | 22.9 | 100.0 | 4.2 | 30.7 | 36.8 | 36.805 |
| 22 | Kotak Large Cap Fund | 29.2 | 25.0 | 4.3 | 0.0 | 87.5 | 100.0 | 66.7 | 27.8 | 37.1 | 37.125 |
| 23 | JM Large Cap Fund | 45.8 | 66.7 | 0.0 | 21.7 | 4.2 | 100.0 | 8.3 | 27.2 | 32.4 | 32.380 |
| 24 | LIC MF Large Cap Fund | 0.0 | 16.7 | 39.1 | 52.2 | 12.5 | 100.0 | 25.0 | 25.0 | 30.6 | 30.625 |
| 25 | Mahindra Manulife Large Cap Fund | 12.5 | 4.2 | 21.7 | 17.4 | 33.3 | 100.0 | 16.7 | 19.5 | 26.1 | 26.125 |

The PDF prints rank order by the PDF score (rows 12 and 13 are Franklin then Baroda). On the corrected weights the order is the same except that Baroda moves above Franklin, Aditya Birla above SBI, and Kotak above Groww (decisions file section 1); the "Exact corrected" column gives that order: DSP 1, Nippon 2, Bandhan 3, Invesco 4, Taurus 5, Edelweiss 6, Canara 7, HSBC 8, Axis 9, ICICI 10, PGIM 11, Baroda 12, Franklin 13, HDFC 14, Aditya Birla 15, SBI 16, Mirae 17, Tata 18, UTI 19, Union 20, Kotak 21, Groww 22, JM 23, LIC 24, Mahindra 25.
Spec-section-9 caveats that matter to a developer: the capture, IR and Sortino values in the example come from an NGEN export that annualises them, so **our monthly-geometric-mean capture will not reproduce 85.13 or 87.40**; and the percentiles in the table are rounded to one decimal, so the "Exact corrected" column differs from the published score by up to 0.06 (for example SBI 49.365 against the published 49.3, which the build page derived from the unrounded rank fractions). That is why the test in B.9 uses two checks.

---

## B. Tests to write, with exact expected values

Every test below is a separate `def test_...` with the name given or a close one. Fixtures are hard-coded in the test file or built with integer arithmetic; **no `float`, no `random`, no clock**.

### B.1 `rolling_returns`
Dates: use `month_series` (consecutive months). Prices:
- **A** (monthly compounding, 37 points `p_i = 100 * 1.01 ** i`, exact `Decimal` arithmetic): every window of every horizon equals `1.01 ** 12 - 1 = 0.126825030131969720661201`. `h=12` gives 25 values; `h=36` gives 1 value; `h=3` gives 34 values (annualised by `** 4`); `h=1` gives 36 values (by `** 12`). All compared with `close`. This pins the `12 / h` exponent for four different h.
- **B** (14 points): `100 102 101 105 103 108 107 111 110 115 112 118 121 119`.
  - `h=12` -> `[0.210000000000, 0.166666666667]` (121/100 - 1; 119/102 - 1).
  - `h=3` -> 11 values; first three `0.215506250000` (1.05 ** 4 - 1), `0.039796166071`, `0.307403149446`.
  - `h=6` -> 8 values; first `0.144900000000` (1.07 ** 2 - 1), last `0.149338527717` (119/111 squared - 1).
- **C** (`100, 110, 121`, `h=1`) -> two values, each `2.138428376721` (1.1 ** 12 - 1).
- `test_window_counts_match_spec_84_months`: 85 points (`p_i = 100 * 1.01 ** i`): `h=12`, `36`, `60` give exactly **73, 49, 25** values.
- Edge cases: fewer than `h+1` points -> `[]`; `h_months=0` -> `ValueError`; a date gap (Jan then Mar), a repeated month, descending dates -> `ValueError`; a series with one price `0` or negative -> `[]`; empty input -> `[]`.

### B.2 `recency_weights` and `weighted_median`
- `recency_weights(1) == [1]` (close); `recency_weights(0) == []`; `recency_weights(2, half_life_months=1)` -> `[0.333333333333, 0.666666666667]`; `recency_weights(4)` -> `[0.242826718787, 0.247547426508, 0.252359907826, 0.257265946879]`; `recency_weights(37)`: first / last = `0.5` (age 36 is one half-life) and the sum is `1` to `1e-12`.
- `weighted_median`: `[10, 20, 30, 40]` with equal weights `[1,1,1,1]` -> `20` (the first value with cumulative weight `>= 0.5`, so the lower of two middles: pins `>=`); `[3, 1, 2]` with `[1, 1, 1]` -> `2`; `[1, 2, 3]` with `[0.5, 0.2, 0.3]` -> `1` (cumulative exactly 0.5); `[5, 1, 3]` with `[0.1, 0.6, 0.3]` -> `1`; `[1, 2, 3]` with `[0.2, 0.2, 0.6]` -> `3`; the same with unnormalised weights `[2, 2, 6]` -> `3`; `[1, 2, 3, 4]` with `recency_weights(4)` -> `3` (cumulative 0.2428, 0.4903, 0.7427); a tie `[2, 2, 1]` with `[0.25, 0.25, 0.5]` -> `1`. Input order must not matter: shuffle a case and expect the same value.
- `None` for: empty, unequal lengths, a negative weight, total weight zero.

### B.3 `hit_rate`
- fund `[0.10, 0.20, 0.05, 0.30]`, bench `[0.10, 0.10, 0.10, 0.10]`: with explicit equal weights `[0.25] * 4` -> `0.5` (the first month is a tie, which is **not** a hit: strict greater-than); with `weights=[0.1, 0.2, 0.3, 0.4]` -> `0.6`; with the default (recency weights, n = 4) -> `0.504813373387`.
- All months beat -> `1`; none -> `0`.
- `None` for empty, unequal lengths, or a `weights` list of the wrong length.

### B.4 `capture` and `capture_ratio`
Series L (24 months): `bench = [0.02, -0.01] * 12`.
- `fund = [0.03, -0.005] * 12`: `capture(up) = 150.000000000`, `capture(down) = 50.000000000`, `capture_ratio = 3.000000000`.
- Small case, 4 months: bench `[0.02, -0.01, 0.03, -0.02]`, fund `[0.03, -0.005, 0.02, -0.01]`: `capture(up) = 100.000000000`, `capture(down) = 49.978707355`, and `capture_ratio` is `None` (only 2 down-months, under 12). This also proves that `capture` itself has no minimum.
- **T6**: bench L, `fund = [0.03, -0.000362] * 12` -> `capture(down) = 3.620000000` and `capture_ratio is None` (down capture below 20).
- Bounds: `fund = [0.05, -0.005] * 12` -> up capture 250 -> `capture_ratio is None`. Boundaries are **inside**: `fund = [0.03, -0.002] * 12` -> down 20.000 -> ratio `7.5`; `fund = [0.03, -0.02] * 12` -> down 200 -> ratio `0.75`; `fund = [0.04, -0.005] * 12` -> up 200, down 50 -> ratio `4`.
- Minimum down-months: bench with 11 down-months and 13 up-months (`[0.02, -0.01] * 11 + [0.02, 0.02]`) and any sensible fund -> `capture_ratio is None`; exactly 12 down-months passes.
- A bench month of exactly `0` is in neither set (add a case: it must not change the result of the 24-month case when appended with a fund return of `0.07`, and neither count may change).
- `None`: unequal lengths; an empty up or down set (bench all positive, `capture(down)`); `1 + r <= 0` inside a set.

### B.5 `information_ratio`
fund `[0.03, 0.01, 0.02, 0.04]`, bench `[0.02, 0.00, 0.02, 0.03]`: excess `[0.01, 0.01, 0, 0.01]`, sample stdev exactly `0.005`, TE `0.017320508076`, **IR = 5.196152422707** (= 3 * sqrt(3)). `None` for: one month; unequal lengths; constant excess (TE = 0, for example fund = bench + 0.01 every month).

### B.6 `sortino` and `monthly_rate`
`monthly_rate(0.06) = 0.004867550565` (1.06 ** (1/12) - 1); `monthly_rate(0) = 0`.
returns `r = [0.02, -0.01, 0.03, -0.02]`:
- `rf = [0]`: DD (annual) `0.038729833462`, CAGR `0.059000097937`, **Sortino = 1.523375978236**.
- `rf = [0.06, 0.06, 0.06, 0.06]`: MAR `0.004867550565`, DD `0.050182839625`, **Sortino = -0.019925179011**.
- `rf = [0.04, 0.06, 0.05, 0.07]` (mean 0.055): **Sortino = 0.081231652495**, and it equals `sortino(r, [0.055])` (the mean is what matters; five yields for four returns is allowed).
- `None` for: empty `returns`; empty `rf`; no month below MAR (`[0.01, 0.02, 0.03]` with `rf = [0]`: DD = 0); `1 + r <= 0`.

### B.7 `alpha`, `beta`, `r_squared`
Series: bench `[0.01, 0.02, -0.01, 0.03]`, fund `[0.017, 0.032, -0.013, 0.047]` (fund = 0.002 + 1.5 * bench).
- `beta = 1.5`, `r_squared = 1`, `alpha(rf = [0, 0, 0, 0]) = 0.024` (monthly intercept 0.002, times 12).
- `alpha(rf = [0.06] * 4) = 0.053205303392` (closed form: `12 * (0.002 + 0.5 * monthly_rate(0.06))`; the test asserts the number and may also assert the closed form).
- Noisy series, bench `[0.01, 0.02, -0.01, 0.03, 0.00, -0.02]`, fund `[0.015, 0.01, -0.02, 0.04, 0.01, -0.01]`: `beta = 0.985714285714`, `r_squared = 0.777306122449`; `alpha(rf = [0] * 6) = 0.030857142857`; `alpha(rf = [0.04, 0.06, 0.05, 0.07, 0.05, 0.05]) = 0.030119720558` (excess-return regression with a varying rate: this is the case where `alpha` is *not* the same as the raw regression).
- `None` for: n < 2; unequal lengths; benchmark with zero variance (`beta`, `alpha`, `r_squared`); fund with zero variance (`r_squared` only); `alpha` with `rf` of the wrong length.

### B.8 `max_drawdown`, `percentile_average_rank`, `pe_score` (T1 to T5)
- `max_drawdown` on `100 120 90 110 80 100` (monthly dates) -> `-33.333333333333` (peak 120, trough 80; the earlier 120 -> 90 fall is only -25). Rising series -> `0`. Empty or one price -> `0`. A series that falls, recovers above the old peak and falls less -> the larger of the two falls (write the case and its hand value in the test).
- `percentile_average_rank`:
  - **T4**: `values = [1, 2, 2, 4]`, results for each element `[0, 50, 50, 100]` exactly.
  - **T5**: TER `[1.5, 2.0, 2.5]` inverted by negation (`[-1.5, -2.0, -2.5]`): `[100, 50, 0]` exactly.
  - Section 9.3 reproduced from rank positions: with `values = 1..N` and `x` at rank-from-worst `k`: `(k=23, N=25) -> 91.666666667` (published 91.7), `(24, 25) -> 95.833333333` (95.8), `(18, 24) -> 73.913043478` (73.9), `(16, 24) -> 65.217391304` (65.2), `(10, 25) -> 37.500000000` (37.5), `(22, 25) -> 87.500000000` (87.5). Also assert each, rounded half-up to one decimal, equals the published figure.
  - Ties: `[5, 5, 5]` -> `50` for each (average rank 2); `[1, 1, 3]` -> `[25, 25, 100]` (ranks 1.5, 1.5, 3 give `(0.5 / 2) * 100 = 25`, `25`, `100`).
  - A non-terminating case: values `1..4`, `x = 2` -> `33.333333333` (`(2 - 1) / (4 - 1) * 100`).
  - `N = 1` -> `None`; `x` not in values -> `ValueError`.
- `pe_score` (**T1, T2, T3**): `1.20 -> 100`, `1.30 -> 100`, `1.55 -> 50` (exactly), `1.80 -> 0`, `2.40 -> 0`; plus `1.425 -> 75`, `1.70 -> 20`, `1.31 -> 98`, `0.40 -> 100` (low P/E is never rewarded), `None -> None`.

### B.9 Spec section 9.4 as a fixture (`spec_9_4_fixture.py`, `test_library_spec_9_4.py`)
Type the 25 rows of A.7 into `spec_9_4_fixture.py` as `Decimal` strings (name, the seven percentiles, `pdf_score`, `published_corrected`). Real fund-house names are fine (they are the spec's own example, not personal data). Tests, using **test-local weights** (the score weights live in X4-14; do not put them in `library.py`):
- `test_fixture_has_25_rows_and_pdf_weights_sum_to_90`: local `PDF_W = 20/15/25/10/10/5/5` sums to 90, `CORRECTED_W = 20/15/25/10/15/10/5` sums to 100.
- `test_pdf_scores_reproduce_spec_within_0_06`: weighted sum on `PDF_W` / 100 is within `0.06` of each row's printed `pdf_score` (this catches a typing error in the fixture).
- `test_corrected_scores_exact_and_published`: weighted sum on `CORRECTED_W` / 100 **equals** the "Exact corrected" column (3 decimals, exact `Decimal` equality: the inputs have one decimal and the weights are integers) and is within `0.1` of the "Published corrected" column. Spot rows asserted by name: DSP `84.245`, Nippon `77.705`, Bandhan `73.980`, Invesco `72.795`, Taurus `68.745`, Mahindra `26.125`.
- `test_corrected_order`: sorting by the corrected score descending gives the 25-name order listed under the table in A.7; Nippon is rank 2.
- Do **not** compute bands or the missing-component rule here (X4-14 does, with the real config).
The plan's `test_example_9_4_reproduces_nippon_77_7_and_dsp_84_2` against the real weights is written in X4-14 (it says "once the score weights exist"); leave it unwritten here and mention in the report that the fixture file is ready for it.

### B.10 `test_insufficient_data_returns_none` and `test_no_float_anywhere`
- One parametrised test listing, for **every** function above, an input that is insufficient and the expected result (`None`, `[]`, or `Decimal("0")` for `max_drawdown`), as stated in the per-function rules.
- `test_no_float_anywhere`: the tokenizer guard from `test_fund_page_no_float.py`, over every `*.py` under `backend/app/services/metrics/`; no bare `float` name and no float-literal token (so write constants as `Decimal("0.5")`). Also assert that every public function, given `Decimal` inputs, returns `Decimal` (or a list of them), never `int` or `float` (use `isinstance` in a few of the tests above).
- `test_units_pinned`: `capture` returns 150 for a 1.5x up capture (percent points), `max_drawdown` is `<= 0` and in percent, `rolling_returns` is a fraction (0.21 not 21), `hit_rate` between 0 and 1.

---

## C. Cross-checks against existing code (must match to 6 decimals)
File `test_library_cross_check.py`. Build deterministic series with integer arithmetic (no `random`, no float), for example `p[i+1] = p[i] * (1 + Decimal((i * 37) % 17 - 6) / Decimal(400))` from 100 (about 90 monthly points) and a different multiplier (such as `(i * 53) % 19 - 7`) for the benchmark; an 800-point daily series for drawdown and beta built the same way (it must include at least one fall of more than 10 percent and one recovery above the old peak, assert that in the test so it cannot silently become trivial). Compare with `abs(a - b) < Decimal("0.0000005")`.

| New function | Must equal | Test |
|---|---|---|
| `max_drawdown` | `app.services.fund_page.risk.max_drawdown(rows)` (percent, zero or negative; same `PriceRow` tuples) | `test_max_drawdown_matches_fund_page` on the daily series; also on a monotonic series and on an empty list (both 0) |
| `beta` | `app.services.fund_page.risk.beta(fund_values, benchmark_values)` on the same return lists (the existing function takes returns, as does the library; build them with `app.services.fund_page.risk.daily_returns`) | `test_beta_matches_fund_page`; also the `None` cases agree (length mismatch, fewer than 2, zero benchmark variance) |
| `rolling_returns`, `h=12` | `app.services.analytics.risk_metrics.rolling_12m_returns(series)` with the leading `None` positions removed | `test_rolling_12m_matches_existing_series` on the monthly series |
| `rolling_returns`, `h=12, 36, 60` | `app.services.fund_page.peers._rolling_value(start, end, years)` for years 1, 3, 5 (a private helper; import it in the test only; it is the fund page's rolling card and its Explore twin must agree) | `test_rolling_matches_fund_page_rolling_value` for every window of the monthly series (all three horizons) |
| `sortino` with `rf = [0]` | the downside part of `app.services.analytics.risk_metrics.compute_downside_deviation(returns)`: with MAR 0 the spec's DD is that function's value times `sqrt(12)`, so `sortino(r, [0]) == CAGR / (compute_downside_deviation(r) * sqrt(12))` | `test_sortino_zero_rf_downside_matches_v1_helper` (compute `CAGR` in the test from the product of `1 + r`; it proves the library did not change the downside definition, only annualised and rf-adjusted it) |

**Intentional differences (do not "fix" them, do not cross-check them, and say so in a comment):** `analytics/scorer.py::_score_rank_and_percentile` (V1) uses `(N - rank) / N * 100`, the library uses Pratik's `(rank - 1) / (N - 1) * 100` with average ranks; V1 is deleted when Scorer V2 ships (decisions O10), not by this task. The fund page's Sharpe (`fund_page/risk.py::compute_risk`) uses daily data and a simple mean of the T-bill percent series; the library has no Sharpe. `fund_page/peers.py::_rolling_value` skips one window that has a non-positive price, the library returns `[]` for the whole series (documented above). There is **no existing function** to match for `weighted_median`, `hit_rate`, `capture`, `capture_ratio`, `information_ratio`, `alpha`, `r_squared`, `recency_weights`, `pe_score`; `explore_fund_metrics` has no column for them (J2 leaves them null; X4-6 to X4-8 read them from this library), so those are covered by the hand oracles in section B only.

---

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger (none expected); drift found). Under **Decisions** list every choice you made that this handoff did not make. Add a table "test -> status" for sections B and C, with the command you ran and its result line. Also report the exact list of public names in `__init__.py`. Run the encoding check from the common rules and paste its (empty) output. A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.

## Notes for Claude (not for the worker; Claude reads these at review and for the Opus brief)
- Opus reviews once, against section A of this file (the PDF is the source; the decisions file overrides the weights). Review focus: the geometric-mean capture (monthly, not NGEN's annualised), `weighted_median`'s `>= 0.5` rule and tie handling, `recency_weights` age direction (last element is age 0), the average-rank percentile with ties, `capture_ratio`'s rounded-bound comparison, the `rf` handling in `sortino` (mean of yields) and `alpha` (one per return), the no-float guard, that nothing outside `services/metrics` changed, and that sample-size gates were not slipped into the library.
- Merge order afterwards: commit in the lane, merge `batch/x4-lib` into `batch/x4`; X4-6, X4-7, X4-8 and X4-14 handoffs consume the library; X4-14 writes `test_example_9_4_nippon_77_7_good_rank_2_and_dsp_84_2_excellent` on `spec_9_4_fixture.py`.
- The `unifolio_example_scores.csv` named in the spec does not exist in the repo; the fixture is rebuilt from section 9.4 (decisions P3). Tell the owner only if she asks.
