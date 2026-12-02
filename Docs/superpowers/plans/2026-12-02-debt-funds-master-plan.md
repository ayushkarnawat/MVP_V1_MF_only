# Debt Funds: Master Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Same orchestrator and workers strategy as the MF program: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from packets.** The MF plans are not changed by this program; this plan reuses their rules by reference: `2026-12-01-mf-new-features-master-plan.md` (global constraints, roles, gates), `2026-12-01-mf-antigravity-packet-standard.md` (packet sections and the fidelity gate; apply it with the debt reference below) and `2026-12-01-mf-cross-plan-contracts.md` (names it already fixes; ids are `uuid.UUID`).

**Goal:** Make debt and debt-like funds as accurate as equity funds in Unifolio: one classifier for every screen, the bond data fund houses already publish, debt screens, yardsticks and risk numbers, scenarios, and the special cases (side pockets, FMPs, TDS), released together as P0 to P5 (Q1).

**Architecture:** One new module `services/fund_classification.py` decides asset class, debt type, tax class and how it was decided; every caller switches to it (P0). The parser then keeps the debt columns it throws away today (P1). Screens, yardsticks, risk, scenarios and special cases read those facts (P2 to P5). Everything is additive; one migration (P1).

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic (numbered at merge), pytest; React, TypeScript, Vitest, tokens, lucide-react. No new dependency.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3 (commit `fa6c54f3`; all 44 questions decided 2 Dec; sections 6 work items, 8 change map, 9 mockups, 10 tax rules, 11 to 13 fit, 14 phases, 16 decisions). The page wins over every plan's prose.

## Plan index (all in `Docs/superpowers/plans/`)

| ID | Plan file | Work items | Size (spec) | Gate to start |
|---|---|---|---|---|
| P0 | `2026-12-02-debt-p0-classifier-plan.md` | W1 | Codex 3-4 d, AG 1 d | none |
| P1 | `2026-12-02-debt-p1-data-capture-plan.md` | W2 | Codex 5-7 d | P0 merged |
| P2 | `2026-12-02-debt-p2-screens-plan.md` | W3, W4 | Codex 3 d, AG 6-8 d | P1 merged and one monthly run of data (Q8) |
| P3 | `2026-12-02-debt-p3-yardsticks-risk-plan.md` | W5, W6 | Codex 5-7 d, AG 2-3 d | P0; MF Admin job registry; Q37 spike |
| P4 | `2026-12-02-debt-p4-scenarios-plan.md` | W7 | Codex 4-5 d, AG 2 d | P1 (duration, rating); product-owner sign-off of the spread table |
| P5 | `2026-12-02-debt-p5-special-cases-tax-class-plan.md` | W8, W9 | Codex 6-8 d, AG 3 d | MF P2-a merged (TDS type, lots); finance sign-off (Q29) |
W10 (debt score) is parked (Q25): the only work is the "Not scored yet" card inside P2. Q1: P0 to P5 are released together as one debt release; whether it joins the MF release is the owner's call.

## Decisions that bind the tasks (section 16 of the spec)

| Q | Rule the plans apply |
|---|---|
| Q2, Q3 | Arbitrage is its own "Arbitrage (cash-like)" slice by default with a switch to show it as disclosed equity; Equity Savings is Hybrid, split by look-through |
| Q4, Q5 | Eight debt types; classification computed by one function, no new columns, golden test on the AMFI file |
| Q6, Q7, Q12 | Fund-level debt numbers are `scheme_reported_valuation` metric rows; PRC as two numbers (rate class, credit class), riskometer 1 to 6; the 91-day T-bill yield is a dated series in `benchmark_index_history` |
| Q8 | No backfill; data fills from the next monthly run |
| Q9 to Q14 | Peer-median line plus printed returns table; Sharpe and beta hidden for overnight, liquid and money-market funds with a one-line reason; risk bands per debt type in thirds of the category's own spread |
| Q15, Q16, Q17 | Rate shock = modified duration; credit shock by rating with Reviewer-approved spreads; "If rates rise 1%" estimate shown, labelled; crisis windows use the fund's own NAV where it existed |
| Q18 to Q21 | Side-pocket cost split by NAV ratio on the segregation date (holding period from the original purchase); matured plans to Closed holdings; wound-up chip; TDS stored and shown as a credit, returns on the gross payout |
| Q22, Q23, Q24, Q33 | Tax class is built here (W9), computed; overrides in Admin › Reference data (CA as Reviewer); category rules plus declared treatment; children's, retirement, life cycle by look-through else plan name (low confidence) |
| Q26, Q27, Q31 | "Your debt" under the asset class on the Allocation tab; issuer concentration later; dashboard refresh speed out of scope |
| Q29 | The product owner signs off the finance items (Q15, Q18, Q21, Q23, spec section 10); the CA is only the Reviewer role in the Admin panel |
| Q30 | A debt-sleeve manager is listed as "Debt portion", never as the main manager of an equity index fund |
| Q34 | MF P2-a builds the `tds` transaction type and the lot handling; P5 adds screens and chips only |
| Q35, Q36 | P0 merges before MF 01, 07 and 08 are built on it; X-Ray's top 3 uses asset class Equity only |
| Q37 to Q41 | Daily T-bill job registered in Admin (spike first); peer-median minimum 5 as an Admin setting; two Journal events and one reminder kind; dated debt settings and a "Classes changed" list; one migration ledger, numbered at merge |
| Q42, Q43, Q44 | Lanes: AMC R1 takes the next free Codex lane first; P2's W3 merges before Explore Phase 1 ships; P0 adds the debt aliases to `canonical_category()` first, additive |

## Global Constraints (inherit the MF master plan's, plus)

- **P0 changes numbers users see today** (Equity Savings leaves Equity, debt index funds leave "Other", arbitrage gets its own slice). It ships with a before and after report per test family (P0 Task 11) and the stored results are rebuilt at deploy.
- Debt numbers are labelled by origin everywhere: `basis` = file footer, factsheet or computed, and `as_of`. An unknown value always carries a reason code and one fixed sentence (spec section 11); no bare dash.
- No advice wording: the rate estimate is "an estimate, not a forecast"; no recommending, ranking or "switch" anywhere.
- Tax rules are not coded here beyond the class per scheme and date (spec section 10); the rule table and tax lots belong to MF P2-a.
- Invented data only; the 15 fixture files under `backend/tests/fixtures/portfolio_disclosures/` and `factsheets/` are the real-shape samples.
- Never `git add -A` (another session's changes sit in the checkout); explicit paths only. Do not edit any MF plan, MF script or MF mockup file.

## Review Focus (cross-plan)

1. **A fund that changes class overnight:** an AMFI rename moves a family's donut. [P0 golden test; unknown heading goes to Other and to the Admin list, P0 Task 2 and P3 Task 9]
2. **Two plans in the same file:** `import_/parser.py`, `lot_rules.py`, `models/enums.py` (MF IN, 07, P5), `asset_allocation_lookthrough.py` (MF 01 and P0, P2), `canonical_category()` (P0 and Scorer V2). [Ownership table below]
3. **Partial data shown as complete:** a month with a late or hand-imported file. [P1 and P2 tests: every card says which date and source it uses]
4. **Money that does not add up:** weighted YTM over funds with unknown duration; family total versus members. [P2 tests]
5. **The old staging link:** additive migration and unchanged response fields. [Task M2 step 3]

## Ownership of shared files (one owner at a time; earlier merges first)

| File or area | Order |
|---|---|
| `services/analytics/asset_allocation_lookthrough.py` | P0 (arbitrage by class), then P2 (debt block); MF 01 only reads it |
| `services/analytics/scheme_universe.py` (`canonical_category`) | P0 only |
| `services/analytics/portfolio_disclosure_parsing.py`, `_writer.py` | P1 only |
| `services/fund_page/composition.py`, `risk.py`, `risk_bands.py`, `performance.py` | P2 (composition), then P3 (risk, performance) |
| `services/analytics/scenario_engine.py` | P4 only |
| `services/import_/parser.py`, `services/lot_rules.py`, `models/enums.py` | MF P1-0b, then MF P2-a (TDS), then P5 (consumes, no enum change) |
| `main.py` router lines, `config.py`, `features/mutual-funds/guards.test.ts` | Claude at merge |
| `features/individual-fund/*`, `features/mutual-funds/allocation/*`, `holdings/*`, `features/planning/*` | the plan that names them, in index order |

## Lanes, branches, folders

Integration branch per plan `batch/debt-p<N>` cut from the then-current program branch; Codex backend lanes `batch/debt-p<N>-be`, red-test lanes `-rt`; Antigravity clones `ag/<name>`. Folders under `C:\Users\Dell\lanes\unifolio-debt-p<N>[-<lane>]` and `C:\Users\Dell\ag-debt-p<N>`. Lane sharing follows the live board `Docs/orchestration/mf-codex-queue.md` and spec Q42; every prompt carries worker, folder to open, branch, new or reuse. Handoffs and packets are written by Claude at the start of each task (handoff template in `.claude/skills/model-orchestration/references/`).

## Antigravity reference (the debt mockups)

`Docs/orchestration/debt-mockups/` (its own `extract.mjs`; generated folders git-ignored; `manifest.json` lists 19 states in 6 sets): `FP` fund page (5 states), `AL` Allocation tab (4), `HT` Holdings and special cases (3), `SC` scenarios on the Planning page (2), `UK` unknown and why (2), `DA` Admin debt screens (3). Each state also renders in dark. Packets follow the MF packet standard: the state's reference markup of the new region verbatim, every string, test ids `debt-<item>-<element>`, a states table, tokens through the MF `token-map.md`, allowed and forbidden files, and the fidelity gate (Task M3). The mockup wins over prose.

## Task M0: Debt mockup reference (Claude, once)

- [ ] **Step 1:** `NODE_PATH=<checkout>/frontend/node_modules node extract.mjs ../2026-11-28-debt-funds-plan.html .` in `Docs/orchestration/debt-mockups`; expect "19 states in 6 sets".
- [ ] **Step 2:** render PNG and tree JSON per state with the same Playwright approach as the MF reference (`mf-mockups` tooling is reused as is, not edited): write `Docs/orchestration/debt-mockups/render.py` as a thin wrapper that imports it.
- [ ] **Step 3:** commit `extract.mjs`, `manifest.json`, `render.py`, `.gitignore` only.

## Task M1: Wave start and lanes (Claude)

- [ ] **Step 1:** `git fetch`; confirm the Alembic head against `Docs/orchestration/mf-migration-ledger.md`; cut each plan's branch from the program branch; add lane cases to `wave-fe-check.sh` for the new worktrees.
- [ ] **Step 2:** P0 starts first (Codex then AG-4 chips). P3 backend may start in parallel with P1 once its gates hold. P2 waits for P1 plus one monthly run; P4 and P5 wait for their gates.

## Task M2: Merge order, ledger and integration (Claude)

- [ ] **Step 1:** merge order P0, P1, P3, P2, P4, P5 into `batch/debt-candidate`, each `--no-ff` after its gates.
- [ ] **Step 2:** the one migration (P1) is numbered at merge from the ledger; add the row `plan, file, number, tables`.
- [ ] **Step 3:** after each merge run the affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build`, the guards; check the old staging link still answers (additive).

## Task M3: Fidelity gate and reviews (Claude)

- [ ] **Step 1:** per Antigravity task render the built screen at 1440x810, 1280x600, 1536x730, light and dark, in every packet state, next to the reference PNG; compare to the `.tree.json`; send an exact difference list until empty.
- [ ] **Step 2:** G1 adversarial review per Codex task; G2 Sonnet review per front-end task; whole-branch Sonnet review per plan; Opus only for the named final gate (the finance items in P5 once signed off).

## Task M4: One debt deploy guide (Claude)

- [ ] **Step 1:** write `Docs/orchestration/2026-12-xx-staging-deploy-guide-debt.md`: pre-checks, tag hash, the migration, back end, **stored-results rebuild**, front end, new cron lines (T-bill series, peer median) with their Admin registry rows, a first monthly portfolio run to fill the debt data (Q8), health, QA steps from every plan's "QA rows", rollback. Run by the manager's Claude; Claude writes the record.
- [ ] **Step 2:** the P0 before and after report is attached to the QA for the owner's look.

## Not in this program

Debt score (W10, parked), issuer concentration (Q27), official CRISIL or NSE debt indices (licence quote and the AMFI spike are owner tasks, Q10 and Q11), fund-manager hand imports (AMC plan), phone views, the dashboard price-refresh speed (Q31).
