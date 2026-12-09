# Debt Funds: Master Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Same orchestrator and workers strategy as the MF program: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from packets.** The MF plans are not changed by this program; this plan reuses their rules by reference: `2026-12-01-mf-new-features-master-plan.md` (global constraints, roles, gates), `2026-12-01-mf-antigravity-packet-standard.md` (packet sections and the fidelity gate; apply it with the debt reference below) and `2026-12-01-mf-cross-plan-contracts.md` (names it already fixes; ids are `uuid.UUID`).

**Goal:** Make debt and debt-like funds as accurate as equity funds in Unifolio: one classifier for every screen, the bond data fund houses already publish, debt screens, yardsticks and risk numbers, scenarios, and the special cases (side pockets, FMPs, TDS), released together as P0 to P5 (Q1).

**Architecture:** One new module `services/fund_classification.py` decides asset class, debt type, tax class and how it was decided; every caller switches to it (P0). The parser then keeps the debt columns it throws away today (P1). Screens, yardsticks, risk, scenarios and special cases read those facts (P2 to P5). Everything is additive; one migration (P1).

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic (numbered at merge), pytest; React, TypeScript, Vitest, tokens, lucide-react. No new dependency.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3 (commit `fa6c54f3`; all 44 questions decided 2 Dec; sections 6 work items, 8 change map, 9 mockups, 10 tax rules, 11 to 13 fit, 14 phases, 16 decisions). The page wins over every plan's prose.

## Baseline after the MF release (4 Dec 2026) and what it changes

The MF new features program is **built and on staging**: tag `mf-rc2` (`0408153f`), Alembic head **0069** (the fix release changed no tables). The code is on `mf-candidate` and `mf-fix` on origin; `leapswitch-redesign` does not contain it yet. So: **every debt branch is cut from `mf-rc2`** (or the branch the owner names; Task M1 confirms), debt migrations take **0070 and up** from `Docs/orchestration/mf-migration-ledger.md` at merge, and the old pre-release plans' "MF is still being built" assumptions are gone. Do not touch `mf-rc2` or `mf-fix`. Reports say "the LeapSwitch VM behind `ls-redesign`" (the word "staging" alone caused confusion).

**MF names verified in `mf-rc2` on 4 Dec (the plans use these, not the pre-build names):**

| Need | Real name and place |
|---|---|
| Read a setting, a flag | `services/settings.py`: `get_setting(db, key, default, *, on=None)`, `flag_enabled(db, key, *, account_id=None)`, `clear_settings_cache()` |
| Register a setting | `services/admin/settings_admin.py`: `SettingSpec(kind, min, max, default)` (kinds: int, decimal, time, bool, str, exit_load, month_day, percent_list, corporate_actions, domain_list, registrar_map), `register_setting_spec(key, spec)`, `register_setting_family(prefix, spec)`; both raise `setting_spec_exists` on a second registration |
| Register a job | `services/admin/job_catalog.py`: one `_job(name, cron, *argv, expected=, late=, display=, requires_setting=)` line in `CATALOG`; scripts in `backend/scripts/jobs/`; the crontab line in `deploy/leapswitch/crontab.leapswitch`; wrapper `deploy/leapswitch/scripts/record-wrap.sh` |
| Admin Today line | `services/admin/today.py`: `register_today_provider(key, order, fn(db, now))`; lines via `_line(kind, text, area, tone)` in `today_modules.py` |
| Admin Reference data | `services/admin/reference.py`: `rows(db, actor, tab, status)`, `set_tax_class`, `register_tax_class_admin`; screen `frontend/src/admin/features/reference/ReferencePage.tsx` |
| Outside address registry | `services/source_watch/registry.py`: `SourceEntry(name, url, expected_host, kind, used_by, users_sent_here, cadence, expected_status, json_keys, url_setting)` |
| Tax class, TDS, lots | `services/tax/classes.py` (`TaxClass`, `tax_class_for(scheme, on)`), `models/enums.py` `TransactionType.TDS`, `services/tax/lots.py` (`build_lots`, `income_lines`), `Scheme.tax_class_override` |
| Seams | `services/tax/classes.py` `tax_class_for` (the classifier plugs in, P5); `services/analytics/fund_xray.py` `is_equity_oriented(scheme)` and `services/dashboard/synopsis.py` `mix_for_band(summary)` stay as built (guard tests only) |

**Lessons from the MF release (report of 4 Dec, 13 problems; standing lessons 10 to 15) and where each plan applies them:**

| Lesson | How it bit MF | Rule for debt | Where |
|---|---|---|---|
| Routes written but never mounted | Contacts, Folio health, Freshness and Reminders answered 404 on staging | Every new route has a mount test (no login gives 401, never 404) and its include line is a named step | P3 Task 10, wiring audits |
| Screen and API disagree on paths and shapes | Admin "Send code" called the wrong path; Journal screens expected shapes the API never sent | Front-end fixtures are captured from the real routes (Task M5), never invented; `check_wire.py` compares every API path in the front end with the backend route table | every Codex-RT task |
| Jobs that cannot run from cron | A wrapper without the executable bit; `docker compose exec` fell back to SQLite | Catalogue line, crontab line, wrapper permission test; jobs run with `run --rm -T` against Postgres; each new job is run once by hand the way cron runs it and its Admin record shown | P3, deploy guide |
| Postgres-only tests lack migration seed rows | Six tests failed in the rehearsal | A test that builds its own schema seeds the reference rows it needs; Postgres-only tests are listed in the ledger and run on a Postgres copy before freeze | P1, P3, P5 |
| Date rot | A Vault test used a fixed date | Tests inject the clock; no fixed "today" literal | all plans |
| Placeholder routes left behind | `/profile/tax` still said "Coming soon" | The task that builds a screen removes the placeholder and tests the route | P3 Task 13 |
| Deploy hygiene | Low disk, a no-op rollback image, secrets without an off-VM copy | The debt deploy guide copies standing lessons 1 to 15 and the new ones (Task M4) | M4 |
| Wiring | Several things worked in tests and not on staging | Every plan ends with a Claude wiring audit on the release candidate | each plan's last task |

## Plan index (all in `Docs/superpowers/plans/`)

| ID | Plan file | Work items | Size (spec) | Gate to start |
|---|---|---|---|---|
| P0 | `2026-12-02-debt-p0-classifier-plan.md` | W1 | Codex 3-4 d, AG 1 d | none |
| P1 | `2026-12-02-debt-p1-data-capture-plan.md` | W2 | Codex 5-7 d | P0 merged |
| P2 | `2026-12-02-debt-p2-screens-plan.md` | W3, W4 | Codex 3 d, AG 6-8 d | P1 merged (built and tested on fixtures; real data only appears after the release, see the note below) |
| P3 | `2026-12-02-debt-p3-yardsticks-risk-plan.md` | W5, W6 and the app-wide risk-free series | Codex 5-7 d, AG 2-3 d | P0; the Q37 and RBI spike (P3 Task 1) |
| P4 | `2026-12-02-debt-p4-scenarios-plan.md` | W7 | Codex 4-5 d, AG 2 d | P1 (duration, rating); product-owner sign-off of the spread table |
| P5 | `2026-12-02-debt-p5-special-cases-tax-class-plan.md` | W8, W9 | Codex 6-8 d, AG 3 d | P0 and P3 merged; finance sign-off (Q29) (the MF tax engine and TDS type are already built) |
**Data and QA (Q1, Q8):** there is no real debt data on the VM until the release is deployed and the first monthly portfolio run has happened. So P2 to P5 are built and accepted on fixtures and wire samples, and every QA row that needs real bond data is run after that first run; before it, QA checks the "no file yet" and "file late" states.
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
| Q35, Q36 | W1 merges first. MF 01, 07 and 08 were built before it (the 2 Dec stopgap). Owner answers 4 Dec: X-Ray's top 3 stays as MF built it (Q36 superseded for X-Ray); the Overview Mix stays at four slices; the Decision F categories take their section 10 answers (product owner signed off); nothing may break |
| Q37 to Q41 | One app-wide risk-free series (`risk_free.series` default `tbill_91d`, `risk_free.max_age_days` default 7), a daily job plus a backfill from 2016 using RBI's weekly auctions (spike first; weekly fallback with 10 days); peer-median minimum **6**, a "small peer group" flag at 6 to 9, categories never merged; two Journal events and one reminder kind; dated debt settings and a "Classes changed" list; one migration ledger, numbers from 0070 assigned at merge |
| Q42, Q43, Q44 | Lanes: the MF program is done so lanes are free; P2's W3 merges before Explore Phase 1 ships; P0 adds only the rename aliases to `canonical_category()` (additive); the sectoral reclassifier is dropped and Scorer V2.0 scores diversified equity only, so debt funds show "Not scored yet" |

## Global Constraints (inherit the MF master plan's, plus)

- **P0 changes numbers users see today** (Equity Savings leaves Equity, debt index funds leave "Other", arbitrage gets its own slice). It ships with a before and after report per test family (P0 Task 11) and the stored results are rebuilt at deploy.
- Debt numbers are labelled by origin everywhere: `basis` = file footer, factsheet or computed, and `as_of`. An unknown value always carries a reason code and one fixed sentence (spec section 11); no bare dash.
- No advice wording: the rate estimate is "an estimate, not a forecast"; no recommending, ranking or "switch" anywhere.
- Tax rules are not coded here beyond the class per scheme and date (spec section 10); the rule table and tax lots belong to MF P2-a.
- Invented data only; the 15 fixture files under `backend/tests/fixtures/portfolio_disclosures/` and `factsheets/` are the real-shape samples.
- Never `git add -A` (another session's changes sit in the checkout); explicit paths only. Do not edit any MF plan, MF script or MF mockup file.
- Plugging into the built MF code must not break anything: every MF test stays green except tests a plan names for an intended change (and the owner has said yes to); any other failure stops the task.
- Base is the tag `mf-rc2` (Alembic 0069); use the verified MF names in the Baseline section; apply the lessons table; tests inject the clock; every new route, job, setting, Today line and screen route is proven by a wiring audit on the candidate.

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

Integration branch per plan `batch/debt-p<N>` cut from the tag `mf-rc2` (or the branch the owner names, Task M1); Codex backend lanes `batch/debt-p<N>-be`, red-test lanes `-rt`; Antigravity clones `ag/<name>`. Folders under `C:\Users\Dell\lanes\unifolio-debt-p<N>[-<lane>]` and `C:\Users\Dell\ag-debt-p<N>`. The MF program is done, so the Codex and Antigravity lanes are free for debt; Explore Phase 1 follows W3 (Q43). Every prompt carries worker, folder to open, branch, new or reuse. Handoffs and packets are written by Claude at the start of each task (handoff template in `.claude/skills/model-orchestration/references/`).

## Antigravity reference (the debt mockups)

`Docs/orchestration/debt-mockups/` (its own `extract.mjs`; generated folders git-ignored; `manifest.json` lists 19 states in 6 sets): `FP` fund page (5 states), `AL` Allocation tab (4), `HT` Holdings and special cases (3), `SC` scenarios on the Planning page (2), `UK` unknown and why (2), `DA` Admin debt screens (3). Each state also renders in dark. Packets follow the MF packet standard: the state's reference markup of the new region verbatim, every string, test ids `debt-<item>-<element>`, a states table, tokens through the MF `token-map.md`, allowed and forbidden files, and the fidelity gate (Task M3). The mockup wins over prose.

## Task M0: Debt mockup reference (Claude, once)

- [ ] **Step 1:** `NODE_PATH=<checkout>/frontend/node_modules node extract.mjs ../2026-11-28-debt-funds-plan.html .` in `Docs/orchestration/debt-mockups`; expect "19 states in 6 sets".
- [ ] **Step 2:** render PNG and tree JSON per state with the same Playwright approach as the MF reference (`mf-mockups` tooling is reused as is, not edited): write `Docs/orchestration/debt-mockups/render.py` as a thin wrapper that imports it.
- [ ] **Step 3:** commit `extract.mjs`, `manifest.json`, `render.py`, `.gitignore` only.

## Task M1: Wave start and lanes (Claude)

- [ ] **Step 1:** `git fetch`; confirm with the owner which branch debt is cut from (default `mf-rc2`, head 0069); confirm the Alembic head against `Docs/orchestration/mf-migration-ledger.md`; cut each plan's branch from it; add lane cases to `wave-fe-check.sh` for the new worktrees.
- [ ] **Step 2:** P0 starts first (Codex then AG-4 chips). P3 backend may start in parallel with P1 once its gates hold. P2 waits for P1 merged only (it is built on wire samples and fixtures; Q1 releases everything together and Q8 fills data from the first monthly run after the release, so waiting for data would stall the build); P4 and P5 wait for their gates.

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
- [ ] **Step 3:** the guide copies `Docs/orchestration/deploy-guide-standing-lessons.md` (1 to 15 and later): disk of at least 10 GB and a build-cache prune before the rehearsal, a rehearsal of the migrations up, down, up on a copy, the `:previous` image check, the backup confirmed in the bucket, a detached run, each new job run once by hand as cron runs it, and the wiring proofs of every plan. The only new settings are `risk_free.series` and `risk_free.max_age_days` (Admin, not `.env`); no new secret.

## Task M5: Wire samples and the wire check (Claude, once, before the first Codex-RT task)

- [ ] **Step 1:** write `backend/scripts/dump_wire_samples.py`: runs the real routes of each debt plan against the synthetic households with the test client and writes each response as JSON under `frontend/src/**/fixtures/wire/`; front-end fixtures import these files, so no shape is invented (MF release problems 4 and 7).
- [ ] **Step 2:** write `backend/scripts/check_wire.py`: reads every path string in the front-end `api.ts` files and fails when one is not in the FastAPI route table (`app.openapi()`); add `backend/tests/scripts/test_check_wire.py::test_known_bad_path_fails`. Run it at every merge.

## Not in this program

Debt score (W10, parked), issuer concentration (Q27), official CRISIL or NSE debt indices (licence quote and the AMFI spike are owner tasks, Q10 and Q11), fund-manager hand imports (AMC plan), phone views, the dashboard price-refresh speed (Q31).
