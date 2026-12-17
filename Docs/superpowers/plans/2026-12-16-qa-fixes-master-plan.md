# QA Fixes: Master Implementation Plan (7 lanes: 3 Codex back end, 4 Antigravity front end)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. Claude orchestrates; Codex builds back-end tasks from handoff docs; Antigravity builds front-end tasks from packets and never reads this plan. Read this file first, then `2026-12-16-qa-fixes-backend-plan.md` and `2026-12-16-qa-fixes-frontend-packets-plan.md`. Steps use `- [ ]` checkboxes.

**Goal:** Fix the 45 items of the 16 Dec QA planning artifact so each screen looks exactly like its mockup and each number is computed by one source.

**Architecture:** Four API contracts (A to D) are frozen first with JSON fixtures, so the four front-end lanes build against fixtures while the three back-end lanes build the real endpoints. Seven lanes run in parallel on disjoint files, merge in a fixed order into one integration branch, then one combined staging deploy (only on the owner's word).

**Tech Stack:** Python/FastAPI/SQLAlchemy/Alembic (base head 0097), pytest; React/TypeScript/Vitest; live design tokens; Playwright (backend venv) for mockup rendering; `Docs/orchestration/wave-fe-check.sh <lane> test` in WSL.

**Spec:** `Docs/orchestration/2026-12-15-qa-ui-mockups.html` (the planning artifact: items, lanes, contracts, mockups 1 to 15; **it wins over this plan**), `Docs/orchestration/2026-12-15-qa-report.md` (evidence), standards `2026-12-07-explore-antigravity-packet-standard.md` and `2026-12-01-mf-antigravity-packet-standard.md`, fidelity runbook `2026-12-01-fidelity-harness-runbook.md`.

## Global Constraints

- **Off limits for every lane:** holdings-history backfill, rankings rebuild, Tax D3 and D4 (Tax-rules admin page, partial totals), Vault consent withdrawal. Tax engine items wait for the CA.
- **Mockup wins.** If a mockup, a packet sentence and an owner decision disagree, stop and report. Never invent layout, copy, colour or fields.
- **Copy:** existing wording never changes. New wording is only what the artifact shows, and is listed per packet under "New wording"; anything else is `TODO(copy)` and Claude gets it approved before merge. Proposed not-scored reason lines are **wording to be approved**.
- **Tokens, not hex:** live design tokens only, light and dark. The artifact draws in fixed hex; `Docs/orchestration/qa-fixes-mockups/token-map.md` (Task Q-0.1) maps them.
- **Money:** never summed on the client; API sends whole-rupee integers. New formatter `formatRupeesWhole(n: number): string` (Indian grouping, no abbreviation) in `frontend/src/lib/format.ts`; existing `formatRupees`, `formatCompactRupees` stay.
- **Percent:** 2 decimals max everywhere (`formatPercent`); overlap clamps at 100.
- **Dates:** calendar picker only, shown dd/mm/yyyy; no hard-coded "as of" (`dataDates.test.ts` enforces).
- **Test ids:** `qf-<area>-<element>` (for example `qf-sc-disclaimer`, `qf-home-wealth-bar`).
- **Migrations:** base head is 0097 (`sv2_retire_v1_drop_fund_scores`, already on the base). Claude assigns numbers at integration: 0098 `admin_reminders` (C1), 0099 stamp-duty rule columns (C2), 0100 gold duplicate flag (C2).
- **Flags:** every new behaviour is behind an existing flag or is pure front end; no new flag is added.
- **Nothing is deployed.** No deploy guide until the owner says so.
- **Codex cannot run API tests (TestClient stalls).** Codex runs unit and service tests; Claude runs API tests at integration.

## Review Focus

1. Home headline equals the Investments donut total equals the sum of members, including a household with a zero-value duplicate member (HM-1, HM-6).
2. A fund with no score, in each reason group, shows one line and no empty card or blank page area; with the score switch off nothing score-related renders (SC-6, SC-9).
3. A falling gold rate reads "down", never "up -₹"; a 1-year figure never appears with under 365 days of rates (GD-1).
4. Profile Documents with Vault consent not accepted or withdrawn shows the Vault empty state, not an error (MF-4).
5. Add data overlay: Back button and refresh while it is open return to the page behind it; an unresolved ARN name falls back to the ARN with a typed name, and a register timeout never breaks the strip (NV-1, MF-5).

## Token budget rules (the owner's usage must last through execution)

1. **Reference, do not copy.** Plans, handoffs and packets name artifact item IDs and mockup numbers; they never restate artifact prose.
2. **Packets are generated.** `packet_ref_qf.py` embeds the extracted mockup (html, png, dark png, tree json) into each packet. Claude writes only the delta (target 25 lines per packet): files, copy list, states, test ids, acceptance.
3. **Briefs carry paths, not contents.** Never paste file bodies into a worker brief or a chat reply.
4. **Quiet commands.** Run tests with `-q` and `| tail -n 25`; read a full log only on failure.
5. **Reviews are scoped.** Adversarial reviewer gets the diff and the handoff only. Sonnet for mid reviews; Opus only at the one whole-integration gate (Task Q-2.2).
6. **Report in 10 lines.** Each lane result goes to the chat in at most 10 lines; detail lives in `delegation-log.md`.
7. **Checkpoint at every wave.** At the end of each wave Claude overwrites `session.md` with: done, in flight, next, branch tips. A fresh session can resume from that file alone. Stop at a wave boundary rather than mid-wave if usage runs low, and say so.
8. **No exploratory subagents.** Use `git grep` with the exact file and line from the artifact; only the adversarial review gates use agents.

## File Structure

- Create: `Docs/orchestration/qa-fixes-mockups/` (extracted mockups, manifest, token map, tooling), `Docs/orchestration/qa-fixes-fixtures/` (contract JSON), `Docs/orchestration/qa-fixes-packets/` (generated front-end packets), `Docs/orchestration/qa-fixes-handoffs/` (Codex handoffs).
- Existing and reused: `Docs/orchestration/gre-mockups/` tooling (`extract_gre.py`, `packet_ref_gre.py`, `render_gre.py`, `compare_gre.py`, `token-map.md`) is the pattern to copy.
- Lane branches (proposed): `batch/q-c1-scorer-be`, `batch/q-c2-money-be`, `batch/q-c3-mf-explore-be`, `batch/q-a1-scorer-ui`, `batch/q-a2-home-gold-ui`, `batch/q-a3-mf-pages-ui`, `batch/q-a4-nav-explore-ui`; integration branch `batch/q-int`. Worktrees under `C:\Users\Dell\lanes\unifolio-q-<lane>`, from tag `gold-dispersion-rc7` (`1680b5cf`, 16 Dec; the newest line, includes the staged build 2fea02ef and migration 0097; the manager confirms it).

## Contracts (frozen in Task Q-0.2; fixtures in `qa-fixes-fixtures/`)

**A. Score card** (C1 produces, A1 consumes): adds to the existing score-card payload `plan: "direct" | "regular"` (lower case), `not_scored_reason: NotScoredReason | null`, `show_disclaimer: boolean`.
`NotScoredReason = "debt" | "liquid" | "arbitrage" | "index" | "sectoral_thematic" | "hybrid" | "solution_oriented" | "fund_of_funds" | "history_under_3_years" | "small_group" | "plan_unknown" | "data_missing"`. Permanent reasons (never "yet"): the first eight.

**B. Household wealth** (C2 produces, A2 consumes): extends the existing household aggregate allocation response with
`total_rupees: int`, `classes: [{key: "mutual_funds" | "gold" | "real_estate_net", value_rupees: int, share_pct: number /*1 dp*/, tracked: boolean}]`, `untracked: ("direct_stocks" | "fds_bonds" | "us_stocks")[]`, `market_change: {amount_rupees: int, pct: number, basis: "market_priced_assets"}`. Home headline, class bar and Investments donut all read this one object.

**C. Contact suggestions** (C3 produces, A3 consumes): `{groups: [{key: "distributors" | "houses" | "regulators", items: [{id: string, name: string | null, name_source: "amfi" | "sebi" | "static" | null, arn: string | null, detail: string}]}]}`.

**D. Gold and stamp duty** (C2 produces, A2 consumes): gold same-money payload gains `direction: "up" | "down" | "flat"`, `amount_rupees: int` (absolute), `rate_change_pct: number` (signed), `rate_direction`, `history_days: int`, `history_since: date`, `one_year_pct: number | null`; each holding row gains `xirr_hint: "needs_year" | null` and estimated rows gain `making_charge_pct: number`; stamp-duty request gains `purchase_date: date`, response gains `status: "ok" | "no_rules" | "needs_input"` and `source: {name: string, as_of: date} | null`.

## Tasks

### Task Q-0.1: Mockup tooling for this artifact

**Files:** Create `Docs/orchestration/qa-fixes-mockups/extract_qf.py`, `render_qf.py`, `compare_qf.py`, `packet_ref_qf.py` (copies of the `gre-mockups` equivalents pointed at the artifact), `manifest.json`, `token-map.md`.

**Interfaces:** Produces for each of mockups 1 to 15: `mk-<n>.html` (the section markup plus the artifact's `.mk` CSS), `mk-<n>.png`, `mk-<n>.dark.png`, `mk-<n>.tree.json`, and a `manifest.json` row `{n, title, items: [ids], states}`. `packet_ref_qf.py <n>` prints the embeddable block. `compare_qf.py <n> <screenshot>` returns a pass or fail with a per-region diff.

- [ ] **Step 1:** Write `extract_qf.py` test first (`test_extract_qf.py`): it asserts 15 files `mk-1.html`..`mk-15.html` exist, each contains `id="mk-<n>"`, and the manifest lists the item ids the artifact cites (mockup 12 lists `HM-1`, mockup 9 lists `MF-4`). Run `python -m pytest Docs/orchestration/qa-fixes-mockups -q` and expect FAIL.
- [ ] **Step 2:** Implement `extract_qf.py` (slice each `section.mk` from the artifact HTML, inline the `.mk` CSS), `render_qf.py` (Playwright from the backend venv, 1280 px wide, light and dark), `compare_qf.py` (adapt `compare_gre.py`), `packet_ref_qf.py`. Build `token-map.md` by taking `gre-mockups/token-map.md` and adding the artifact's colours: accent `#166534` and `#16a34a`, greys `#6b7280`, `#e8eaed`, `#f9fafb`, `#f3f4f6`; each maps to the live token the existing screens use for the same role.
- [ ] **Step 3:** Run the tests, expect PASS; render all 15 and eyeball mockups 1, 9, 12 against the artifact. Commit: `q-0: mockup tooling for the QA fixes artifact`.

### Task Q-0.2: Freeze contracts and fixtures

**Files:** Create `Docs/orchestration/qa-fixes-fixtures/contract-a-score-card.json`, `contract-b-wealth.json`, `contract-c-contacts.json`, `contract-d-gold-stamp.json`; `Docs/orchestration/qa-fixes-handoffs/contracts.md`.

**Interfaces:** Produces the four shapes above as TypeScript types (`frontend/src/types/qaFixes.ts`) and Pydantic models (`backend/app/schemas/qa_fixes.py`) with identical field names.

- [ ] **Step 1:** Write `backend/tests/unit/test_qa_fixes_contracts.py`: each fixture validates against its Pydantic model (`ContractAScoreCard`, `ContractBWealth`, `ContractCContacts`, `ContractDGoldStamp`). Contract B fixture uses mutual funds 10,480,872, gold 478,400, real estate net 18,000,000, total 28,959,272, shares 36.2, 1.7, 62.2. Expect FAIL (models missing).
- [ ] **Step 2:** Write the models and types, add each fixture, run `python -m pytest backend/tests/unit/test_qa_fixes_contracts.py -q`, expect PASS. Commit: `q-0: freeze contracts A to D with fixtures`.

### Task Q-0.3: Handoffs, worktrees, branches

**Files:** Create `Docs/orchestration/qa-fixes-handoffs/c1.md`, `c2.md`, `c3.md` (generated from the backend plan task by task), `Docs/orchestration/qa-fixes-packets/a1-*.md` .. `a4-*.md` (generated by `packet_ref_qf.py` plus the delta); append rows to `Docs/orchestration/delegation-log.md`.

- [ ] **Step 1:** For each lane create the worktree and branch from the confirmed base tag; record path, branch and base sha in the delegation log. Each handoff and packet names: worker, folder to open, branch, new or reuse.
- [ ] **Step 2:** Generate packets with `python packet_ref_qf.py <n>` and add the 25-line delta from the frontend plan. A packet is ready only when it lists its mockup files, copy list, states, token map reference, test ids, fixture path, check command and acceptance line.
- [ ] **Step 3:** Dispatch all seven lanes together. Overwrite `session.md` (wave 0 done, wave 1 in flight, branch tips). Commit docs: `q-0: handoffs and packets`.

### Task Q-2.1: Integration

**Files:** Modify only merge conflicts; create `Docs/orchestration/qa-fixes-integration-log.md`.

- [ ] **Step 1:** Merge into `batch/q-int` in order C1, C2, C3, A1, A2, A3, A4. Shared files and their winners: `profileNav.ts` (A3 owns, A4 adds nothing), `MutualFundsFrame.tsx` (A4), the shared consent component (A2, consumed by A4's Explore card). Resolve conflicts by taking the owner lane's version.
- [ ] **Step 2:** Run the API tests Codex could not: `cd backend && python -m pytest tests -q -k "qa_fixes or score_card or household or gold or contacts or explore" | tail -n 25`; expect 0 failures. Run the front-end check lane in WSL for each A-lane test set; expect green.
- [ ] **Step 3:** Run `compare_qf.py` for every mockup with its screenshot; each must pass. Commit the integration log.

### Task Q-2.2: Review gates

- [ ] **Step 1:** Every Codex task has had its adversarial review (diff plus handoff only). Findings are fixed or logged in `decisions.md`.
- [ ] **Step 2:** One Opus whole-integration review on `batch/q-int` against the artifact; fix confirmed findings; record in the delegation log.

### Task Q-3.1: Data-dependent items (start when the manager answers the section 7 checks)

- [ ] **Step 1:** Start these only after the named answer exists: SC-2 republish (D13 correction run, after the expense-ratio load), GD-1 (rate rows), GD-6 and GD-7 (stamp-duty sources, PIN directory loaded), MF-7 (SBI file loaded), MF-8 (Tax report `error_code`), EX-1 wording (consent published), EX-4 (news job run).
- [ ] **Step 2:** Each is its own small task in the backend or frontend plan, flagged "pass 2". Re-run the lane check and integration steps for them. Commit: `q-3: data-dependent items`.

### Task Q-4.1: Ready for deploy (does not deploy)

- [ ] **Step 1:** Overwrite `session.md`; list the final tag candidate and migrations 0098 to 0100; list the QA rows to re-run (the artifact's item list gives them). Stop and wait for the owner's word before writing any deploy guide.

## Self-review (run before dispatch)

Spec coverage: every artifact item id appears in the backend or frontend plan (`grep -o "[A-Z]\{2\}-[0-9]\+" ` over the artifact vs the two plans; no id missing except SC-8, closed, and SE-1, the manager's). Contract field names are identical in the Pydantic models, the TypeScript types and the fixtures. Lanes own disjoint files.

---

## As built (17 Dec 2026): where the code differed from this plan

Integration branch `batch/q-int` (base `batch/q-base` = `dc50108f`, on tag `gold-dispersion-rc7`). Read this before the staging guide; where it disagrees with the text above, this wins.

- **Identity:** the live code uses UUID user and member ids, not the integer `family_id` the contracts sketch. Contracts stay additive; new fields ride on the existing UUID-based responses.
- **Contract A (score card):** additive over the live `ScoreCard` (`not_scored_reason`, `show_disclaimer`, plan lower-cased `direct`/`regular`). The old fields are untouched.
- **Migrations:** `0098_admin_reminders` (the scorer-insight reminder) and `0099_stamp_duty_rule_source` (needs_signoff, source_kind). The planned migration 0100 was dropped: duplicate-of-folio is excluded at read time, so nothing is stored.
- **Grouped contacts:** a new route `GET /contacts/suggestions/grouped` (distributors, fund houses, regulators). The old suggestions route and its list response are unchanged. ARN name lookups: at most 5, in parallel, 4-second overall budget.
- **Household wealth:** one shared service feeds the Home summary and the Investments allocation (`wealth` field, nullable). Property counts net of loans; fund exposure stays in Mutual Funds; zero-value members are not listed.
- **Stamp duty (C2-7):** Mumbai-region rows (`metro_cess`) are on at 5% + 1% cess from 1 Apr 2022, women-only residential 1 point lower. Pune (`urban`) rows ship disabled (`needs_signoff`) until the second 1% is confirmed. Delhi unsupported. Purchase dates before 1 Apr 2022 return "not loaded; enter yours".
- **Scorer:** ranks use full-precision scores; the latest non-empty expense ratio is used when the month's is missing; the admin review lists `incomplete_reason`. Debt, index, liquid and other permanent-reason funds show a header chip and no card (mockup 14 dropped).
- **Not built / parked:** C3-2 Returns column (no code found where the plan said), C3-5 real Tax report fix (waits for the printing diagnosis), rebuild of November scores after the expense-ratio feed is loaded. Tax D3/D4, rankings rebuild, holdings-history backfill and Vault consent withdrawal stay with the manager.
- **Staging steps beyond the code:** printing diagnosis and fix, gold-rate backfill `--backfill-from 2026-10-10` (owner approved 17 Dec), AMFI expense-ratio feed check, Explore fit consent publish (needs legal sign-off), November SBI Liquid disclosure.
