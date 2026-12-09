# Briefing: what changed in the next three plans (3 Dec 2026)

> **Status 9 Dec 2026:** the debt plan's risk-free pieces and Explore (including the scorer's groundwork) are built; Scorer V2 itself is not started. See `2026-12-03-scorer-v2-decisions-and-resolutions.md` section 14. The rules below are unchanged.

For the intern, before moving from the new features and Admin panel to the next plans.
Nothing here changes what you are finishing now.

## 1. Order of work

1. **Now:** finish the MF new features and the Admin panel (staging). **No change to either
   plan.** Later plans plug into the Admin panel through hooks it already has
   (`register_setting_spec`, `JobSpec` in `job_catalog`, `register_today_provider`). Nobody
   edits the Admin code for them.
2. **Next: debt funds plan** (`Docs/orchestration/2026-11-28-debt-funds-plan.html`).
3. **Then: Explore** (`Docs/orchestration/2026-12-01-explore-feature-decisions-v3.html`).
4. **Then: Scorer V2** (folder `Docs/Scorer-V2/`).

Each changed plan has a "Changed 3 Dec 2026 for Scorer V2" note at the top or at the changed
section. The single source of truth is
`Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md`. If a plan disagrees with
it, the decisions file wins; raise it with Claude, don't pick one yourself.

## 2. Where to read

| Folder or file | What it is |
|---|---|
| `Docs/Scorer-V2/00-RESUME-HERE.md` | Start here for the scorer |
| `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` | Every decision, the formula, the rules |
| `Docs/Scorer-V2/2026-12-01-scorer-v2-reconciliation-and-build-plan.html` | Build plan: architecture, screens, phases, tests, what to delete |
| `Docs/Scorer-V2/Unifolio_Fund_Score_v2_Developer_Specification_2026-11.pdf` | Pratik's spec (weights corrected: Sortino 15%, P/E 10%) |
| This note | The briefing |
| Decisions file, section 13 | Staging counts and the execution gates (what to check, where, and what happens if it fails) |

## 3. Seven rules that now apply in every plan

1. **One score, computed once a month by Scorer V2.** No other feature computes a score.
   Explore and the fund page read the published monthly row.
2. **One metric library** for Sortino, alpha, up/down capture, information ratio, Sharpe:
   Pratik's §5 formulas, built once.
3. **One peer rule.** Under 6 funds in a group: no score, no rank. 6 to 9: shown with a
   "small peer group" flag. Categories are never merged.
4. **One risk-free rate:** a dated 91-day T-bill series. The fixed 6.5% in `config.py` goes.
   Admin stores which series and how stale it may get; nobody types a rate.
5. **Computed P/E only** for anything score-related, never the factsheet P/E.
6. **Out-of-scope funds** (hybrid, index, debt, sectoral, international, solution) show
   "Not scored yet: our score covers diversified equity funds for now". V2.0 scores 11
   diversified-equity categories, Direct and Regular separately, Growth only.
7. **Old scorers are deleted** in Scorer V2's release: the V1 Fund Quality Score and the
   leftovers of the old A09 composite ranking. Don't build anything new on them.

## 4. Debt funds plan: what changed

- **W6 (risk numbers) now owns the risk-free series for the whole app,** not only debt:
  - the `tbill-series-daily` job (daily yield going forward; a spike checks source and terms first, Q37);
  - a one-off backfill from January 2016 from RBI's weekly 91-day auction results, each value
    stored with its source;
  - the two Admin settings `risk_free.series` (default `tbill_91d`) and `risk_free.max_age_days`
    (default 7), registered with `register_setting_spec`, plus the job's `JobSpec`;
  - the `TBILL_SERIES_STALE` alert. The fund page Sharpe moves to the series too.
- **Peer-median line:** minimum 6 (was 5), flag at 6 to 9, never merged. Still an Admin setting.
- **Merged peer groups from October** (Gilt with 10-year Gilt, duration merges, minimum 15):
  dropped.
- **Debt funds are not scored** in V2.0; the card says "Not scored yet: our score covers
  diversified equity funds for now".
- **W1 (classifier) still goes first**; its new category aliases are what V2 later uses.
- Overall reminders for the debt plan: P0 to P5 built in order; migration numbers come from
  the one ledger at merge (Q41); the finance items are signed off by the product owner with
  the CA as Reviewer in Admin (Q29); W3 (debt fund page) merges before Explore Phase 1 ships (Q43).

## 5. Explore: what changed (the biggest change)

Explore comes just before the scorer, so **Explore now builds the scorer's groundwork and
its screens**, switched off until the scorer's first month exists:

| Explore builds | Phase |
|---|---|
| `option_kind` normaliser and column (growth, idcw_payout, idcw_reinvest, bonus, other) | 1 |
| The one peer-rule helper (6 / 6 to 9 / never merge) | 2 |
| Fixed benchmark per category (Multi Cap: Nifty 500 Multicap 50:25:25) | 2 |
| TER gap to the same-plan category median, in bps | 2 |
| Empty `fund_score_v2` table; J2 copies its latest PUBLISHED row | 2 |
| Score screens: band chip, score and band columns and sort, score card with 7 bars and every state, methodology page draft, all tested on Pratik's example data | 2 and 4 |
| Shared metric library, test-first (Pratik §5, tests T1 to T6) | 4 |
| Monthly P/E tables: `stock_valuation_monthly` (backfilled from NSE's archive), `fund_pe_monthly` (computed only), index P/E plus the Multi Cap blend | 4 |

Also:
- **J2 never computes a score.** It computes returns, risk and return ranks and copies the
  score from `fund_score_v2`.
- **Explore never shows the V1 score.** The score stays off through the setting
  `explore.score_visible` until Scorer V2's release.
- **Band words:** Excellent, Good, Average, Below Average, Weak ("Strong" is gone). Sharpe band
  words stay as they are on the fund page.
- **Sectoral/thematic** is one pool with a flag; no reclassifier.
- **Q9, Q15 and Q17 to Q25** are now locked as decided in 0G.
- **Legal:** the owner signs off; counsel reviews before the commercial launch.

## 6. Scorer V2: what is left for it after Explore

- **The monthly job `scorer-v2-monthly`:** windows, gates, provisional run, percentiles, the
  weighted sum, flags, and the QA hold (a score that moves more than 15 points waits for the
  owner).
- **Admin, through the existing hooks:** the job, the held-scores list on the Admin home, the
  publish and keep-held actions, and the `SCORER_V2_ALERT` line that emails.
- **Re-point every place the old score showed to the components Explore built:**
  - fund page card
  - Home "Worth a look" chip and card, plus a new card when a held fund drops a band
  - Other Analytics "Fund scores" group and the mobile tab (fund level only, no portfolio number)
  - a fund-page Insight when a score changes band
  - a new "Fund scores" section at the end of the PDF report
- **Release day:**
  1. Run the first month.
  2. Switch everything on.
  3. Delete V1 and the A09 leftovers. The list is in the build plan, "Scorers to retire".
- **Copy:** the score's wording is already approved (decisions file, section 12). Any new
  sentence goes to the owner before merge.

## 7. MF Central and CAS import

- **The score formula doesn't care how a fund arrived.** Both routes must map a holding to
  the **same `scheme_id`** (ISIN plus plan plus option). The scorer and Explore key on it,
  and Direct and Regular get different scores.
- **MF Central's plan and option fields** (`planMode`, `schemeOption`) are unverified. The
  MF Central spike must check them; the parity notes cover one scheme per plan and option
  (P1-0b plan).
- **Unknown plan type** (CAS rows can be "unclassified"): "Not scored: plan type unknown",
  never a guess.
- **IDCW holdings** show the score of the Growth plan of the same fund and plan.
- **Admin's MF Central page** (quota and usage) is unaffected.

## 8. Don'ts

- Don't compute a score outside Scorer V2's job.
- Don't use 6.5% or any typed risk-free number.
- Don't use a 5-fund minimum or merge categories.
- Don't use the factsheet P/E for anything score-related.
- Don't add code that depends on `scorer.py`, `fund_scores`, `SHOW_FUND_QUALITY_SCORES` or
  the `FundRanking*` types.
- Don't edit the Admin panel code to add a setting or job; register it through the hooks.
- Don't change existing on-screen wording without the owner.

## 9. Execution gates (staging counts run 3 Dec)

The staging counts were run on 3 Dec (decisions file, section 13). What they mean for your
work, plan by plan:

- **Debt plan, W6:** the T-bill spike comes first. If no daily source passes on access or
  terms, the same job loads RBI's weekly 91-day auction result each week instead, and
  `risk_free.max_age_days` starts at 10. The RBI backfill from January 2016 runs either way.
- **Explore, Phase 1:** J1 (today's price for every live fund) is required. On staging, 128
  of 655 diversified-equity Growth rows have no price after 8 Oct to 23 Nov, because
  `refresh_nav_daily.py` only refreshes categories someone holds.
- **Explore, before J2's first run:** a one-off price gap repair (the backfill script
  selecting by depth). J2 does not start until it is done.
- **Explore, peer helper:** count one row per fund and plan. Leave out legacy plans
  (Institutional, Retail), then keep the row with the latest NAV, then the longer history.
  Test the three real cases: HSBC Multi Cap Regular, Sundaram Small Cap Direct, Nippon India
  Multi Cap Regular.
- **Peer sets for the score count full-history funds only** (at least 84 monthly returns).
  On today's data Contra (3) and Dividend Yield (4) are under 6, so they show "Not scored:
  fewer than 6 funds in this group"; Multi Cap (7 and 8) gets the "small peer group" flag.
  The other 8 categories have 12 to 30.
- **Holdings files:** 111 rows have no holdings yet (hand-upload houses such as Bandhan,
  Mahindra Manulife, Invesco, HSBC, JM Financial). Their P/E is set to 50 with
  `DATA_INCOMPLETE:pe` and they are still scored. Every fund that has holdings passes the 60%
  P/E coverage line.
- **Scorer V2, Phase 3:** a staging dry run. It checks 85 month-ends, the peer counts above,
  and tests T10 and T11 (77.7 and 84.2). No release until it passes.
- **Later months:** if a fund has a price gap, it keeps last month's score with "Being
  reviewed" and appears in the run summary.
- **Counsel** reviews before the commercial launch, not before staging. Scores or ranks can
  be hidden at once from Admin if needed.
