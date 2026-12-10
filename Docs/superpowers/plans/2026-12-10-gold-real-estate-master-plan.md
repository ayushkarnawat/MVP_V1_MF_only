# Gold and Real Estate: Master Implementation Plan (orchestrator view)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill (per-task handoff doc, adversarial review gate). Workers never read this file: Codex reads its handoff plus the common rules; Antigravity reads only its packet. Steps use checkbox syntax. **Nothing here starts until the owner says go.**

**Goal:** Build the Gold and Real Estate program of `Docs/gold-real-estate/PROGRAM-SCOPE.md` (phases F, G1, G2, R1, R2, R3-lite Delhi, X) with Claude orchestrating, Codex building the back end and the front-end foundation and red tests, and Antigravity building the screens so they match the approved mockups.

**Architecture:** One shared asset spine (10 user tables + 8 reference tables + 2 support tables) behind new routers `assets, gold, real_estate, networth, metals, places`; in-house engines in `services/metals/`, `services/gold/`, `services/real_estate/`, `services/networth/`; jobs through `run-job.sh`; reminders through `notifications.notify()`. Front end in three new feature folders. Codex lanes touch disjoint package folders; Claude owns every merge, migration number and commit.

**Tech Stack:** Python 3, SQLAlchemy, Alembic (SQLite + Postgres), pytest, Decimal only; React, TypeScript, Vitest; Playwright for mockup rendering; `wave-fe-check.sh` in WSL for front-end checks.

**Spec:** `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (**section 12 wins**), `PROGRAM-SCOPE.md`, PRD-07 and PRD-08 (requirement IDs, section 11 of each), the plan page `plan/2026-11-21-gold-real-estate-plan.html` (mockups G, R, S, V, W; Build program chapter = lane board), `review/` (three Opus reports), `research/` (spikes, `research/data/`).

**Companion plans:** `2026-12-10-gold-real-estate-backend-plan.md` (Codex tasks H-*), `2026-12-10-gold-real-estate-frontend-packets-plan.md` (H-M1, H-FE*, H-RT*, 13 cards).

## Global Constraints

Apply to every task in all three plans. Values copied from the spec.

- **Money:** `Decimal` only, `NUMERIC` columns, strings on the wire; round only on screen. Grams and area helpers: `GRAMS_PLACES = 0.0001`, `AREA_PLACES = 0.0001`. Ratios `NUMERIC(20,8)`, shares `NUMERIC(7,4)` (thirds allowed; one row may take the remainder).
- **One XIRR:** `services/analytics/xirr.py` (Newton from 0.1, bisection fallback). No second implementation.
- **Migrations:** additive, unnumbered `XXXX_gre_<name>.py`; Claude numbers at merge from `Docs/orchestration/mf-migration-ledger.md` and updates `HEAD_REVISION`. **No migration number appears in any plan, handoff or packet.** Both dialects tested. Categorical columns are `String` + `CheckConstraint` (never `enum_column`); `Uuid` keys; `JSON().with_variant(JSONB)`. Consent purpose uses `ALTER TYPE ... ADD VALUE` (precedents 0068, 0077).
- **Routes:** member route plus `/household/aggregate/*` route over one `compute_*(db, member_ids)`; every route behind `get_data_user` (never `get_current_user`); another user's member id answers 404.
- **Settings and flags:** `app_settings` + `KNOWN_SETTING_KEYS` + `feature_flags` `gold` and `real_estate`; **no `app_config`**; no new admin screen (reference tabs only).
- **Jobs:** registered in `job_catalog.CATALOG`; every outside host in the `source_watch` registry; gold-rate job at **07:00 IST or later** (after `explore-nav-topup` 06:17), refuses a NAV not dated that day.
- **Copy rules:** never name IBJA in product copy. Rate line: "Unifolio's estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ." Index wording: "Your value moved with the NHB Pune city index; your home may differ." Index label shows the quarter ("NHB RESIDEX Pune · Jun 2026"). Every exported estimate: "Not a valuation; not for tax, loan, legal or sale purposes". Ready Reckoner: "Reference rate for stamp duty, not market value". Wording marked "New wording" in the plan page needs the owner's approval before its packet.
- **Family performance rule (12.A.1):** P/L, return %, XIRR, "same money in gold", property appreciation and yield use only holdings with cost basis `purchase` or `estimated_from_rate`; rough, unknown-cost and gift holdings count in total value only, with the footnote "Returns exclude N holdings without a cost (₹X)".
- **Privacy:** every new table in `admin/user_data.USER_DATA`; erasure, export, member removal, merge covered by `assets.privacy`; locker items never in notifications, email digests or PDF export; no street address or latitude/longitude stored; outside co-owners as a relation only.
- **Workers never** commit, push, merge, stash, reset, check out or run API `TestClient` tests (Claude runs those, marked **[Claude runs]**). Fallback if Codex hits its limit: Antigravity Sonnet 5.5, then Gemini, then all-Claude.
- **Golden numbers:** family XIRR 20.72% (recorded 0.02-point deviation from the PDF's 20.74%); loan balance ₹45,00,648 needs the unrounded EMI ₹44,692.90 (rounded ₹44,693 gives ₹45,00,640.04); Ready Reckoner example ₹1,07,02,341 and +26.14%. Tolerances: percentages ±0.01 point, money to the rupee.

## Review Focus

The five inputs the spec implies but no single task's happy path covers, most likely first. Each has a named test in the owning task.

1. **A rough, gift or unknown-cost holding next to normal ones** (rough "about 200 g" beside real purchases): family P/L and XIRR must stay finite and exclude it, total value must include it. Tests `GP-4`, `GP-5` in H-G4; aggregator `test_rough_entry_in_total_not_in_returns` in H-X1.
2. **A gold ETF whose NAV splits (10x or 100x), or whose NAV for the day is missing**: the day's rate must not move and the ETF must drop out until recalibrated. Tests in H-G1 and H-G2.
3. **A loan with rate 0, with EMI at or below the monthly interest, or a solved rate outside 0 to 30%**: no crash, no nonsense balance, a clear rejection. Tests in H-R5.
4. **A member who owns an asset is removed or merged into another owner of the same asset**: removal must be blocked or hooked, merge must sum the shares to a total that is still 100. Tests in H-F1.
5. **Consent withdrawn, or a user with no feature consent**: every gold and property route answers 403, withdrawal erases the data, and nothing (notification, digest, export) mentions locker items. Tests in H-F2, H-G7, H-F1.

## Document map and who writes what

| Artifact | Owner | When |
|---|---|---|
| `Docs/orchestration/2026-12-10-gre-common-rules.md` (names verified on the base, rules for every worker; pattern: `2026-12-09-sv2-common-rules.md`) | Claude | Task M-1, before round 1 |
| Handoff per Codex task `Docs/orchestration/2026-12-10-gre-<id>-handoff.md` | Claude, from the backend plan task | Just before its round; never more than one round ahead |
| Packet per card `Docs/orchestration/2026-12-10-gre-<card>-packet.md` | Claude, generated by `make_packet.py` for GRE from the mockup manifest | Only when the packet is ready (below) |
| Lane board `Docs/orchestration/2026-12-10-gre-lane-board.md` (copy the table in the plan page's Build program chapter; update every round) | Claude | Task M-1 |
| `delegation-log.md` row per handoff and per packet | Claude | After each review |

## Claude-owned tasks (not delegated)

### Task M-0: Cut the base and run the day-one checks

**Files:** none created in the repo except the ledger entry; branch `batch/gre`.

- [ ] **Step 1:** Cut `batch/gre` from tag `sv2-rc`; merge `batch/debt-fixes-2` (`debt-rc3`); bring in the docs from `leapswitch-redesign`; **leave `sv2-retire-rc` out** (owner decision 9 Dec: V1 retirement merges during the staging run). Renumber the debt-fixes-2 migrations through the ledger; run the SQLite migration round trip.
- [ ] **Step 2:** Run PROGRAM-SCOPE section 6 checks: `alembic heads` single and equal to `HEAD_REVISION`; `explore-nav-topup` runs and yesterday's gold ETF NAVs exist by 07:00; which gold ETF schemes of HDFC, ICICI, Kotak, Axis have disclosures; the admin site accepts a new reference tab and settings key; `test_admin_privacy.py`, `test_migrations.py`, `dataDates.test.ts` and the `source_watch` coverage test are green before any change; ADR-008 accepted by the owner.
- [ ] **Step 3:** Record the result in `session.md`'s top section (one paragraph), not a new file. Any check that fails stops the program and goes to the owner.

### Task M-1: Common rules, router skeleton, lane board

**Files:** Create `Docs/orchestration/2026-12-10-gre-common-rules.md`, `Docs/orchestration/2026-12-10-gre-lane-board.md`; Create empty routers `backend/app/api/{assets,gold,real_estate,networth,metals,places}.py` each with `router = APIRouter()` and one `include_router` line in `main.py` (lanes then collide only on that line).

- [ ] **Step 1:** Write the common rules file: the Global Constraints above, plus a table of **names verified on `batch/gre`** (find each with `git show batch/gre:<path>`; a name not found is stop-and-report, never invented): `get_data_user`, `notifications.notify`, `KIND_SEED`, `job_catalog.CATALOG`, `KNOWN_SETTING_KEYS`, `feature_flags` helpers, `admin/user_data.USER_DATA` (+ `_FIELDS`, `_scope`), `auth/account_deletion.hard_delete_expired_accounts`, `dashboard/member_merge`, `import_/deletion._remove_member`, `analytics/rbi_release_discovery`, `analytics/xirr.xirr`, `core/decimal_utils`, `services/tax/reminders.py` (pattern), `source_watch` registry, `services/home/allocation.py`, `services/dashboard/instrument_allocation.py`; front end: `lib/format.ts` (`formatRupees`, `formatCompactRupees`), `lib/dataDates.ts`, route and shell files, feature-flag hook.
- [ ] **Step 2:** Worktree rule: each Codex lane `C:\Users\Dell\lanes\unifolio-gre-<lane>`, branch `batch/gre-<lane>`; Antigravity `C:\Users\Dell\ag-gre-<card>`, branch `ag/gre-<card>`. Every brief names worker, folder to open, branch, new or reuse.
- [ ] **Step 3:** Verify: `pytest -p no:cacheprovider -q backend/tests/test_migrations.py` green with the empty routers.

### Task M-2: Delhi Ready Reckoner table (R3-lite data)

**Files:** Create `backend/data/rr/delhi_2014.json` (or the path the H-R6 handoff names), `Docs/gold-real-estate/research/data/delhi-rr-2014-transcription-check.md`.

- [ ] **Step 1:** Claude transcribes the 5-page scan (8 locality categories, residential and commercial rates, units) into the JSON with `source_url` and a per-row `page` field.
- [ ] **Step 2:** Produce a spot-check sheet (12 random rows with page numbers) for the owner; the file loads only after the owner signs the sheet. W10's rate stays a placeholder until then.

### Task M-3: Per-round merge, numbering and review loop

- [ ] **Step 1 (every round):** For each returned handoff: read the CODEX REPORT; run the touched test files; **[Claude runs]** API tests; dispatch the Sonnet G1 review (it reads the diff and handoff only); fix small findings directly when the files are already loaded (log `worker=orchestrator`); merge `--no-ff` into `batch/gre`; assign migration numbers in merge order and update `HEAD_REVISION`; add the `delegation-log.md` row and the lane-board row.
- [ ] **Step 2:** Slip rule: a handoff that fails review twice stops its lane; the bundle is not widened; tell the owner.

### Task M-4: Gates (Opus approved by the owner on 10 Dec)

- [ ] **Gate 1, after H-F1 (spine and lifecycle):** Opus reviews models, `assets.privacy`, user-data registration, removal and merge hooks against Review Focus 4 and 5. **Gate 2, after H-G1 (rate engine):** Opus reviews quality gates, drift, anchors against Review Focus 2 and spec 4.2a/4.2b. **Gate 3, after H-X1 (net worth):** Opus reviews double counting, Home merge, performance rule against Review Focus 1. **Freeze review:** one whole-branch Opus review. No other Opus use.
- [ ] Each gate: give the reviewer the diff, the spec sections named, and nothing else; record findings and fixes in `decisions.md`'s G&RE entry only if a decision changed.

### Task M-5: Packet readiness and the front-end gate

Defined in the frontend plan (Task FM-3). A packet goes out only when: red tests merged, golden payload merged, shell and foundation merged, mockup manifest built, and the owner has approved the wording of any W-state it uses.

### Task M-6: Integration gate and freeze

- [ ] Full back-end suite, `tsc`, lint, build, `dataDates.test.ts`, fidelity gate over all cards, `source_watch` coverage; list the Postgres-only tests for the manager in the ledger; whole-branch Opus review; fix; tag `gre-rc`.

### Task M-7: Final documentation step (owner, 10 Dec: last step before the staging guide)

One pass after the freeze: `CLAUDE.md` and `AGENTS.md` (Gold and Real Estate in scope; Session State pointer); `Docs/orchestration/delegation-log.md` and the lane board; `decisions.md`; `session.md`; `log.md`; `DEFERRED_FEATURES.md` (demat import, silver, more Ready Reckoner states, NHB launch gate, minors' gold); ADR-008 status to Accepted; `Docs/PRDs/Database-Schema-Unifolio.md`; the migration ledger; PRD-07 and PRD-08 status lines; `Docs/gold-real-estate/README.md` and the plan page's status line; Home and Portfolio PRDs and design docs that call Gold and Real Estate out of scope; Debt, Explore and Scorer notes that list them as placeholders; the project memory notes. Nothing in this list is edited earlier.

### Task M-8: Staging guide

Written only on the owner's word, after M-7. Includes the Postgres-only test list for the manager, the NHB launch gate (ship without the index estimate if NHB's written yes is not in hand), and the feature flags `gold` and `real_estate` off until the owner flips them.

## Coverage: requirement IDs to tasks

| IDs | Where built |
|---|---|
| spine, lifecycle, GR-38, GR-40 plumbing, RR-41 | H-F1, H-F2, H-F3, H-F5 |
| GR-1 to GR-6, GR-8, GR-9, GR-12 to GR-20, GR-26, GR-27a, GR-28 | H-G1 to H-G5 (rate, SGB master, services, API) + A-G1 to A-G4 |
| GR-31 to GR-37 (benchmark, allocation, net-worth feed, splits) | H-G4, H-G6b, H-X1 |
| GR-7a/b/c, GR-10, GR-11, GR-21 to GR-25, GR-27b, GR-29, GR-30, GR-39, GR-41 | H-G6a, H-G6b, H-G7 |
| RR-1 to RR-6, RR-8 to RR-11, RR-14 to RR-16, RR-25 to RR-28, RR-33, RR-37, RR-39 | H-R1 to H-R4, H-R6 + A-R1 to A-R3, A-R5 |
| RR-7, RR-12, RR-13/13a, RR-17 to RR-24, RR-29 to RR-32, RR-34, RR-38, RR-40 | H-R3, H-R5, H-R7, H-G7 + A-R4 |
| RR-27 Delhi, RR-35, RR-36, GR-40 copy, data-sources page, Home regression | M-2, H-R6, H-X1, H-X2 + A-X1, A-X2 |
| GR-42, GR-43 (optional) | Not scheduled; first thing cut or added after G2 if the owner asks |

## Token and usage rules (apply to every session)

- Read a handoff or packet and the common rules only; cite spec and PRD section numbers instead of repeating them. Open a source file only to verify a name the handoff cites.
- Generate packets with `make_packet.py` from the mockup manifest; Claude writes only the header, reuse list, file list and prompt. Never retype a mockup.
- Re-run only touched test files in a round; one full run per gate. Sonnet reviews each handoff; Opus only at the three gates and the freeze.
- Write the next round's handoffs just before that round; do not draft the whole program at once. Keep `session.md` a pointer, not a log.
- Budget the orchestrator session: finish one round per sitting (handoffs out, reports reviewed, merged, board updated) and stop at a clean merge point.

## Self-review (writing-plans checklist, 10 Dec)

- **Coverage:** every IDs group above maps to a task; every spec section 12 rule appears in a task's tests (12.A in G4/X1/G6b, 12.B in G1/G3/G6a/G6b, 12.C in R2/R3/R5/R6, 12.D in G7, 12.E in F2/G7/X2, 12.F in M-0/F1/F2/G2).
- **Open items carried:** ADR-008 acceptance (M-0), SGB tranches 2, 5, 25, 59 to 65 still unchecked (blocks H-G3 load), owner approval of W1 to W10 wording (blocks packets), Delhi spot-check (blocks the zone picker), counsel on minors' gold and DPDP wording (before launch, not before build).
- **Mockup versus golden mismatch:** the plan page's G1 tiles show family XIRR 20.74%; the golden is 20.72%. Task FM-1 reconciles the illustrative numbers before the manifest is built.
