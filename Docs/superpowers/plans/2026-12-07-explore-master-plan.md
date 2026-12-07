# Explore: Master Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, release by release. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Same strategy as the MF and debt programs: **Claude orchestrates; Codex builds the back end, the red tests and the front-end foundation; Antigravity builds the front-end screens from packets.** This plan reuses by reference: `2026-12-01-mf-new-features-master-plan.md` (roles, gates), `2026-12-01-mf-cross-plan-contracts.md` (fixed names; ids are `uuid.UUID`), `2026-12-02-debt-funds-master-plan.md` (baseline table, MF lessons) and, for every Antigravity packet, `2026-12-07-explore-antigravity-packet-standard.md` (this program's version of the MF standard).

**Goal:** Let a signed-in user explore every live mutual fund in the market (search, categories, fund houses, screener, compare up to 3, nine-tab fund page, SIP and lumpsum calculator, watchlist) and see how a fund fits their own portfolio, with scores and ranks built but switched off, and the groundwork Scorer V2 needs built on the way.

**Architecture:** One new package `backend/app/services/explore/` and one router `backend/app/api/explore.py` (every endpoint a GET except the watchlist; money and percentages are Decimal strings). One narrow reference table `explore_fund_metrics`, rewritten nightly by J2, makes list pages a read. The existing fund page (`services/fund_page/`, `features/individual-fund/`) is reused for the not-held fund; a shared metric library `services/metrics/` is written test-first for Scorer V2. Everything is additive. Jobs, settings and flags register through the Admin hooks; nobody edits Admin code.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic (numbered at merge), pytest; React 19, TypeScript, Vitest, react-router 7, Tailwind, home-built charts, lucide-react. No new dependency (pg_trgm is a Postgres extension, optional, behind a dialect guard).

**Spec:** `Docs/orchestration/2026-12-07-explore-feature-decisions-v4.html` (v4; section 00 first, then 0A to 0G, then sections 1 to 20; section 0 wins). Scorer V2 rules: `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md`. The mockups are the design: `Docs/orchestration/explore-mockups/` (42 states, `manifest.json`).

## Baseline on 7 Dec 2026 and what it changes

MF new features: built, on the LeapSwitch VM behind `ls-redesign` (`mf-rc2`, Alembic 0069). Debt: built and frozen as `debt-rc` (`d2be5d75`, migrations 0070 and 0071), staging deploy not yet recorded. Explore: nothing built. **Task M1 asks the owner which branch every Explore branch is cut from** (recommended: `debt-rc` / `batch/debt-candidate`, because Explore reuses the debt fund page W3, the T-bill series W6, the classifier W1 and the peer-median code). Explore migrations take **0072 and up** from `Docs/orchestration/mf-migration-ledger.md` at merge. Reports say "the LeapSwitch VM behind `ls-redesign`".

**Names verified in `debt-rc` on 7 Dec (use these):**

| Need | Real name and place |
|---|---|
| Settings and flags | `services/settings.py`: `get_setting`, `flag_enabled`; register with `services/admin/settings_admin.py` `register_setting_spec(key, SettingSpec(kind, min, max, default))` |
| Jobs | `services/admin/job_catalog.py` one `_job(...)` line; script in `backend/scripts/jobs/`; crontab line in `deploy/leapswitch/crontab.leapswitch`; wrapper `deploy/leapswitch/scripts/record-wrap.sh` |
| Admin Today card | `services/admin/today.py` `register_today_provider` |
| Holdings diff engine (X-Ray) | `services/analytics/disclosure_diff.py` |
| Holdings retention | `services/analytics/portfolio_disclosure_retention.py`: `RETAIN_MONTHS = 6`, `prune_old_batches(db, today)`; archive bucket env `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` |
| Risk-free series, peer median, classifier | `services/analytics/risk_free.py`, `tbill_series.py`, `peer_median.py` (setting `debt.peer_min_funds`, default 6), `services/fund_classification.py` |
| Fund page | `services/fund_page/summary.py` (404 for a not-held fund at line 103), `score.py`; front end `features/individual-fund/FundPageFrame.tsx`, `OverviewPage.tsx` |
| Partitions | migration 0001: `nav_history_<year>` and `transactions_<year>` plus `_default`, Postgres only |
| Shell | `frontend/src/shell/routes/<id>.route.tsx` (id equals file name), `shell/nav/paths.ts`, `shell/registry/registry.test.ts`; CODEOWNERS needs both reviewers under `frontend/src/shell/` |

## Global Constraints

- Decimal only; money, units and percentages travel as strings; never `float` (extend the no-float guard test to `services/explore/` and `services/metrics/`).
- Every endpoint is a GET behind `get_data_user`, except the watchlist (GET, PUT, DELETE). A section that cannot compute returns HTTP 200 `{"status": "unavailable", "reason": <code>}`.
- Every list carries `as_of`, `computed_at`, category, plan and per-row `data_flags`; older than 36 hours is flagged stale.
- Wording: plain words; no "pp"; no emojis; no em dashes added; no "best", "recommended", "invest now". Explore never shows the v1 score. `explore.score_visible` stays off; ranks stay hidden behind per-page flags until the owner signs off (Q4, O1).
- Peer rule, one helper: under 6 funds no score or rank; 6 to 9 "small peer group"; categories never merged. One risk-free series (the debt plan's); never a typed 6.5%. Computed P/E only for anything score-related.
- Existing on-screen wording never changes without the owner. Explore home, category and fund pages use the existing `SchemeLogo` for every fund house mark; initials in a mockup are never copied.
- Front end: desktop only (1024 px and wider), light and dark through tokens only (no hex outside token CSS), no new dependency, copy in `exploreCopy.ts` with an exact-string test, every section loads and fails on its own.
- Migrations additive, working downgrade, SQLite round-trip test; Postgres-only parts get a test under `backend/tests/functional_postgres/` and are run by the manager on the VM (listed in the ledger).
- Reports and handoffs name the project folder to open, the branch, and new or reuse (owner rule, 23 Nov).

## Review Focus (the failure modes the spec implies; each has a test in the owning task)

1. A fund with under 3 years of prices, or no holdings file: every tab shows a stated reason ("Too new to show returns", "This fund house's holdings file is not available to us yet"), never a blank or a zero (X1-6, X4-8).
2. A fund held by one member only: Family Combined says "You already hold this fund"; a member scope says "Held by Asha"; never "Not held by <first member>" when nobody holds it (the two `selectedMember` bugs) (X1-3, X1-8).
3. Pool rows that are not one plan per fund: two Growth rows for one plan, a legacy Institutional or Retail plan row, IDCW and bonus variants (X2-2, X1-2).
4. A typed ISIN, an AMFI code, a typo, "dir", "reg", "idcw" spellings, or one letter in the search box (X1-2, X1-5).
5. A user with no statement yet, or a household whose look-through is not computed: the fit card is locked or says "Your portfolio is still being analysed", and the rest of the page works (X1-4, X1-9).

## How this program runs

**Order of work (7 Dec):** MF new features (done) → debt (built, staging deploy next) → **Explore** → Scorer V2. Releases follow the owner's default order (0G), each a separate plan:

| Plan file | Release | What the user gets | Tasks |
|---|---|---|---|
| `2026-12-07-explore-x0-data-fixes-plan.md` | 0 (before 20 Dec; hard limit 2 Jan 2027 06:00 IST) | 2027 and 2028 partitions and a yearly guard; holdings archived before deletion; raw files kept; 36-month backfill started; scheme-facts extraction started | 8 |
| `2026-12-07-explore-x1-search-fund-page-plan.md` | 1 | Explore in the sidebar; search (funds, fund houses, managers, stocks); any fund opens (Overview, Portfolio, Performance, Risk first); at a glance; Performance with the SIP and lumpsum calculator; fit with your portfolio; held badge | 22 |
| `2026-12-07-explore-x2-metrics-categories-plan.md` | 2 | Metrics table and J2; home with seven groups and top funds; category and fund-house pages with explainers; watchlist; score columns (off) | 22 |
| `2026-12-07-explore-x3-screener-compare-plan.md` | 3 | Screener; compare up to 3; similar funds; stock reverse lookup; scenarios | 12 |
| `2026-12-07-explore-x4-research-depth-plan.md` | 4 | Holdings tracker with the month picker; sectors; rolling returns; risk with the metric library; report card; AUM and flows; expenses; manager; news; scheme details; score card (off) | 27 |

Release numbers follow the owner's default order in plan section 0G, which wins over section 13's older "Phase 1 to 6" grouping (for example the watchlist is release 2, not Phase 5).

## Owner decisions (7 Dec 2026: OD-1 to OD-6 "go with the defaults"; OD-7 option C)

All seven are decided and recorded in `decisions.md`; the table keeps the reasoning. Tripwire for OD-7: the single deploy must be frozen and handed to the manager in time for the partitions to be live before 2 Jan 2027, 06:00 IST. If the candidate is not frozen by about 24 Dec, Claude tells the owner at once and proposes the early X0-1 release; this is not decided here.

| # | Item | Why it matters | Default used | Needed before |
|---|---|---|---|---|
| OD-1 | **Conflict in the plan:** Q17 A says a fund-page tab appears when its data is ready; 0G says release 1 has all nine tabs "each with data or Data unavailable". Which one? | Decides whether AUM and Flows, Expenses, Fund Manager, News and Scheme Details show in X1 | Hidden until ready (Q17 A); one flag per tab in `fundTabs.ts`, so changing it is a one-line edit | X1-17 packet |
| OD-2 | Report card and "what changed" on Overview: they need the metrics table. Ship them in X1 computed on demand, or when J2 and the diff engine feed them (X2 and X4)? | On-demand means a pool load per request, which J2 exists to avoid | Hidden until X4-8 | X1-17 packet |
| OD-3 | Base branch for every Explore branch (Task M1) | The debt release is not yet recorded as on staging | `debt-rc` | M1 |
| OD-4 | The written mapping of SEBI categories to the brief's seven groups (X2-9) | Home tabs and "Top 5" lists depend on it | Claude drafts; owner approves | X2-9 |
| OD-5 | Composed screens with no mockup: fund-house page, similar funds, stock lookup, scenarios block, category explainer block (and the score card if the Scorer V2 page cannot be extracted) | A packet may not invent a look | Composition from named mockup regions, owner approves in the packet's section 2 | each packet |
| OD-6 | Wording for the fit card's consent line (X1-6) and the depth rule `explore.backfill_min_depth` default 60 (X1-7) | Both are my proposals, not yet decided | As stated | X1-6, X1-7 |
| OD-7 | **Decided C (7 Dec): everything in the one deploy.** Timing conflict. One combined deploy at the end vs the 1 Dec decision that the 2027 partitions deploy by about 20 Dec (hard limit 2 Jan 2027, 06:00 IST) and that holdings stop being deleted | After 1 Jan, new price rows land in the default partition and the 2027 partition can no longer be created without moving rows; every day without the history table loses another month of holdings | (Recommended A, an early X0 release; the owner chose C because the build will finish by 2 Jan) | decided |

Out of this build (owner, 1 Dec): PDF report, "Ask about this fund", compare beyond 3 (Q23, Q25).

**Task cycle (every Codex task; defined once here, not repeated):** (1) Codex commits red tests on the `-rt` branch naming each test and its assertions; (2) run them, they fail for the stated reason; (3) implement the named signatures; (4) tests pass, plus `check_wire.py` and the no-float guard; (5) commit; (6) **G1 adversarial review** by a fresh reviewer (Sonnet) before it counts as done; (7) Claude runs the checks itself and merges onto the release candidate branch. API tests run only on Claude's machine (Codex's sandbox stalls on TestClient). Every route task also adds a **mount test** (no login gives 401, never 404) and a **golden payload** under `backend/tests/golden/explore/`. Front-end fixtures are copies of those goldens, never invented.

**Antigravity task cycle:** Claude writes the packet from the standard (reference files, strings, ids, tokens, states, allowed files) and generates its reference sections with `explore-mockups/packet_ref.py` (Task M2); Antigravity builds against the Codex red tests; Antigravity runs **no commands** unless the packet allows `wave-fe-check.sh`; Claude runs tests, types, lint and the **fidelity gate** (look gate), sends back exact differences (at most two correction packets per screen), then the owner approves the screenshots. Shell files need both reviewers.

**Lanes and branches (as MF and debt):** program branch `batch/explore-candidate` (cut per Task M1); one integration branch per wave `batch/x<N>`; Codex lanes `batch/x<N>-be` and red-test lanes `batch/x<N>-rt`; worktrees `C:\Users\Dell\lanes\unifolio-explore-x<N>[-<lane>]`; Antigravity clones `C:\Users\Dell\ag-explore-x<N>` on `ag/x<N>-<card>`; each wave merges `--no-ff` into the candidate after its integration gate; migrations written unnumbered (`# NUMBERED AT MERGE`), Claude numbers them from the ledger. Backend packets are merged first so Antigravity always builds against a real payload.

**Model use (token discipline):** Codex is the default worker; Sonnet runs G1 and mid-release reviews; Opus runs only the whole-release gate named at the end of each plan (X0: partitions migration; X2: J2 and the pool rules; X4: metric library). Nothing is delegated that Claude can settle in one read.

## Program tasks

### Task M1: Base branch, ledger rows, owner sign-offs (Claude and owner)
- [ ] **Step 1:** ask the owner for the base branch (recommended `debt-rc`); cut `batch/explore-candidate` from it; record the commit in this plan's tracking note.
- [ ] **Step 2:** add Explore rows to `mf-migration-ledger.md` (unnumbered files: X0-1, X0-2, X0-6, X1-1, X2-1, X2-3, X2-4, X4-1; each with its additive check).
- [ ] **Step 3:** confirm the two settings Explore registers: `explore.score_visible` (bool, default false), and a flag family `explore.rank_visible.<page>` for `home`, `category`, `screener`, `compare`, `fund_page` (default false each).
- [ ] **Step 4:** write the Explore PRD note and the shell contract change note (v1.7 to v1.8: a new main row "Explore", routes, the held-funds `ComparePage` reconciliation of section 12.7) as docs; owner reviews. Commit.

### Task M2: Mockup reference tools (Codex, small)
**Files:** `Docs/orchestration/explore-mockups/extract.py` (built 7 Dec, committed), `.../packet_ref.py` (new), `.../render.mjs` (new, copy of the MF render script), `.../token-map.md` (new, Claude).
**Produces:** `python packet_ref.py <set> [state]` prints, for a mockup state: the verbatim visible strings in reading order; every element with its tag, classes and inline style properties; and the numbered notes under it. `render.mjs` writes `.png` (1440 px) and `.tree.json` (every visible element with text, box, computed font, colour, border, radius, padding, gap) for every file in `manifest.json`; PNGs and trees are git-ignored and regenerated.
- [ ] **Step 1:** test `test_packet_ref_strings.py`: for `S2` state 1 the output contains the exact strings of that state and no string from `S2` state 2.
- [ ] **Step 2:** implement `packet_ref.py` (standard library only). **Step 3:** run `render.mjs` on all 42 states; check three trees by hand against the page. **Step 4:** Claude writes `token-map.md` (each mockup colour, font and radius to the live token, from `frontend/src/styles` tokens). **Step 5:** commit.

### Task M3: The fidelity gate (Claude, per screen)
Runs after every Antigravity screen, as the MF standard describes: render the built screen at 1440x810, 1280x600 and 1536x730 for every state in the packet, beside the reference PNG and `.tree.json`; output an exact list (selector, expected, found); send back until empty; a named difference is accepted only by the owner. The mockups are the light reference; dark is checked by tokens (every value maps to a token that has a dark value) and by eye against the live app's dark theme.

## Gates: two kinds (one combined deploy at the end)

**Nothing is deployed per release.** Like the MF and debt programs, each wave merges into `batch/explore-candidate` after its **integration gate** (developer machine: tests, types, lint, build, guards, the fidelity gate, the named reviews); the owner's manager stages everything **once**, after the whole Explore plan is built, from one guide (Task M4). Checks that need the VM or real data are not release blockers per wave; they are **post-deploy checks** carried in each wave's last task ("Integration gate and carry-over list") into that one guide. The wave plans list both.

Post-deploy checks the guide must carry (summary): X0: Postgres-only tests, a 2027 row in the 2027 partition, the raw-file bucket, crontab lines; X1: the 30-name search sample on the real scheme list, the one-off price gap repair then `explore.gap_repair_done`, J1 for five nights, cold fund-page timings; X2: first J2 run (under 15 minutes, under 1 GB) and five nights, category page under 300 ms; X3: J2's added runtime; X4: valuation backfill, the 36-month holdings backfill, coverage counts. Because J2 refuses to run until the gap repair is done and J1 needs five nights, **the guide ends with observation days after the deploy**, as the debt guide did with its first monthly run.

## Task M4: One Explore deploy guide and the freeze (Claude; only when the owner says)

- [ ] **Step 1:** when every wave has merged and the owner says so, write `Docs/orchestration/2026-12-xx-staging-deploy-guide-explore.md` in the debt guide's format (`2026-12-05-staging-deploy-guide-debt.md`) and `deploy-guide-standing-lessons.md`: pre-checks, tag hash, new settings (Admin, not `.env`, plus `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`), backup, migrations rehearsed up, down, up on a copy, back end, **stored-results rebuild**, front end, the new cron lines with their Admin registry rows, each new job run once by hand as cron runs it, the Postgres-only tests from the ledger (step 7a), the gap repair, the carried post-deploy checks, QA rows from every plan, rollback.
- [ ] **Step 2: freeze:** merge `batch/explore-candidate` into `leapswitch-redesign`, tag `explore-rc`, push; commit the guide; give the owner the prompt for the manager's Claude (project folder, branch, tag, guide path). Claude writes the deploy record from the manager's report.
- [ ] **Step 3:** one QA round after Explore (and, as the owner decides, with the other pending QA checklists).

## Self-review record (to fill at the end of each plan)

Spec coverage, step scan, type consistency, Review Focus tests present, proportion. Each phase plan ends with its own table.
