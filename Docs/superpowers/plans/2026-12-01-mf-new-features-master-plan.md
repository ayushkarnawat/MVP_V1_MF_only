# MF New Features: Master Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. This program runs the **orchestrator and workers** strategy of M1 to M4: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from very detailed packets.** This master plan decides order, lanes, shared-file ownership, migration order, gates and the one release. Each batch plan (index below) carries its own tasks.

**Goal:** Ship every item of the MF new features plan (N1, N2, IN, NT, AD, A, 01, 02, C, 04, 06, 08, 07, 05, 03, X) in one release, deployed together once everything is done (decision Q1), with the front end built to match the plan's mockups exactly.

**Architecture:** One shared source layer first (IN: both ways in write the same tables), then 15 items on top of it in the plan's three build orders. Thirteen batch plans (P3-x folded into P2-b1, owner 1 Dec), each producing working, tested software on its own, merged in a fixed order into one program candidate branch. Shared files have one owner at a time (map below). Every screen is built from an extracted reference of the plan's own mockup state (`Docs/orchestration/mf-mockups/`, described in `2026-12-01-mf-antigravity-packet-standard.md`), never from prose alone.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic (head 0054 on 1 Dec 2026), Pydantic, pytest, Playwright (print), pypdf, pyotp (approved Q62; deferred: Admin sign-in is the email code only for now, owner 1 Dec), Amazon SES. React 19, TypeScript, Vite, Vitest (`fireEvent`, no user-event), Tailwind tokens, lucide-react, TipTap free extensions only (Journal, approved Q30).

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` as committed in `cbcf5189` (v12, 1 Dec; every question decided; sections 3 "Two ways in", 4 "Items in detail", 5 "MF Central", 6 "The debt plan", 7 "Execution"). The page is the design and wins over every plan's prose. Related and not changed here: `2026-11-27-amc-data-pipelines-plan.html` (the Ops console is built inside AD module 4), `2026-11-23-mfcentral-integration-plan.updated.html`, `2026-11-28-debt-funds-plan.html` (v2; 44 questions open; its classifier is a gate, see Task M2).

## Plan index (all in `Docs/superpowers/plans/`)

| ID | Plan file | Items | Lane (wave) |
|---|---|---|---|
| P1-0a | `2026-12-01-mf-p1-0a-sources-notify-store-plan.md` | N1, N2, NT core, encrypted document store | Codex-1 (1) |
| P1-0b | `2026-12-01-mf-p1-0b-two-ways-in-plan.md` | IN (rules T1 to T15, facts, coverage, quota, tests S1 to S16) | Codex-2 (1) |
| P1-ad-1 | `2026-12-01-mf-p1-ad-1-admin-core-plan.md` | AD shell, sign-in with authenticator, roles, audit chain, job recording, missed-run watcher | Codex-4 (1), AG-3 |
| P1-ad-2 | `2026-12-01-mf-p1-ad-2-admin-modules-plan.md` | AD modules 3 to 16 | Codex-4 (2), AG-3 |
| P1-a | `2026-12-01-mf-p1-a-family-overview-plan.md` | A (Add family member), 01 (Overview synopsis) | AG-1 (1, 2), Codex-5 (2) |
| P1-b | `2026-12-01-mf-p1-b-freshness-folio-health-plan.md` | 04, 06, NT screens (bell, page, settings) | Codex-1 (2), AG-4 |
| P1-c1 | `2026-12-01-mf-p1-c1-xray-plan.md` | 08 | Codex-5 (1), AG-2 |
| P1-c2 | `2026-12-01-mf-p1-c2-journal-plan.md` | 02 | Codex-2 (2), AG-2 |
| P1-c3 | `2026-12-01-mf-p1-c3-contacts-plan.md` | C | Codex-6 (1), AG-1 |
| P2-a | `2026-12-01-mf-p2-a-tax-lot-engine-plan.md` | Tax lot engine, rule table, tax class, TDS type, Tax Information | Codex-1 (3) |
| P2-b1 | `2026-12-01-mf-p2-b1-tax-tab-report-plan.md` | 07 tab, Capital Gains and Tax Report, and X Export and Reports (P3-x folded in, owner 1 Dec) | Codex-1, Codex-4, AG-1 (3) |
| P2-b2 | `2026-12-01-mf-p2-b2-vault-plan.md` | 05 Vault (storage use, requests, forwarding, screens) | Codex-4, AG-2 (3) |
| P3 | `2026-12-01-mf-p3-what-if-plan.md` | 03 What-If | Codex-2 (3) |

"Wave" is the lane board in section 7 of the spec (gates decide waves, not the calendar). Every plan's own Task 0 creates its branch and folders from the rules below. **Names and signatures that cross plans are fixed in `2026-12-01-mf-cross-plan-contracts.md`; no plan changes them.** Packets follow `2026-12-01-mf-antigravity-packet-standard.md`.

## Who builds what

| Role | Does | Does not |
|---|---|---|
| **Claude (orchestrator)** | Lane setup, every contract (interfaces, shapes, test names and ids), every handoff and packet, the mockup extraction and style sheets, shell edits (routes, registry, TopBar, tab bar, `main.py` router lines, settings), merges, commits, **runs every API, async and Postgres test itself**, real-browser screenshots and the fidelity gate, reviews, docs, the deploy guide | Write product code (a worker does), delegate design or interfaces, deploy (the manager's Claude does, at the owner's go) |
| **Codex (backend worker)** | Back-end rules, models, migrations (written, not numbered), routes, jobs, scripts; front-end foundation (types, small shared helpers with unit tests, API functions, fixtures, **red tests**) | Run FastAPI `TestClient`, async or Postgres tests in its sandbox (it writes them, tries once, reports BLOCKED, Claude runs them), use WSL, commit, choose a migration number |
| **Antigravity (frontend worker)** | UI components and CSS from a packet; red tests first (shows them fail), then builds; checks through `wave-fe-check.sh` | Touch `backend/**`, edit a red test, commit, change any string or class a packet does not name |
Fallback when a worker runs out: Antigravity with Claude Sonnet 5.5 high, then Gemini, then inline in Claude. Capacity (owner, 1 Dec; was 5 + 4, then 6 + 4): **8 Codex lanes and 4 Antigravity lanes at once (12 in parallel)**; Codex-7 and Codex-8 are red-test lanes beside Codex-3, on disjoint files.

## Global Constraints (every plan inherits these)

- **One release, one deploy** (Q1). Numbers 1, 2, 3 are build order inside it. The old staging link shares the database and back end, so **every migration is additive** (new tables, new nullable columns, new enum values; nothing dropped, renamed or made stricter) and routes keep their shape.
- **Both ways in, always.** Every item works for CAS-only, MF Central-only and mixed members; nothing reads "the CAS" or "MF Central" directly, only the shared tables (spec section 3). No MF Central button, link or claim until the Admin flag is on.
- Money and rates are `Decimal`, never floats; the client never adds money; rupees round half-up only for display. Rates, limits and thresholds come from `app_settings` / the rule table with effective dates, never from code.
- **Insight, not advice:** no ranking, suggesting, "switch now" or recommendation wording anywhere. Standard line on every new screen: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks." Every new screen has the member and family switch and a "Data as on" line.
- **Copy:** every string is taken from the mockup state it implements (the mockup wins over the prose); plain words; "pp" is never used, differences are written with %; no emojis; icons are lucide line icons; a string no mockup shows is new and listed in the packet for the owner.
- **Colours only through app tokens** (`--ui-*`, `--shell-*`, `--pos*`, `--neg*`, `--warn*`; the map is in the packet standard); hex only in token CSS files. Palette source: `Docs/orchestration/2026-11-18-palette-reference-for-workers.md`.
- Front-end guards: every `<button` has `data-clickable` and a `data-effect`; no `parseFloat`, `toFixed`, `Intl.`, `console.`, `any`; features may not import other features; `components/` may not import `features/*`; `features/mutual-funds/guards.test.ts` asserts an exact file count (Claude bumps it at merge). Phone UI (`frontend/src/mobile/**`) is out of scope for every plan.
- **Privacy and security:** no PAN, token, password, QR, OTP or file body in any log, test, document or repository file; invented data only; personal values encrypted with a hash for comparison (spec section 3); the owner's sign-in email never enters a repository file. New outside addresses go into the N2 source registry (a test enforces it).
- Tests first, always; run only the affected tests; red test files are fixed once written. A finding closes only when fixed test-first or accepted by the owner. Backend changes are additive; no new dependency beyond the ones named in Tech Stack without the owner's yes.
- **Never `git add -A`** (another session has pending changes in the main docs checkout, among them the deleted `2026-11-21-gold-real-estate-plan.html`); always explicit paths.

## Review Focus (cross-plan)

1. **A migration the old link cannot survive:** a plan that drops, renames or tightens a column breaks the old staging link on the shared database. [Task M2 reviews every migration before numbering; the P1-0b and P2-a plans each carry a test that the old routes still answer after upgrade.]
2. **Two plans changing one file:** merge order follows the ownership map; a lane's folder is cut from the branch that already contains the earlier plan. [Task M2]
3. **Mixed-source double counting:** a CAS and an MF Central pull of the same period adding rows twice, or a newer statement with nothing new being refused (today's live gap). [P1-0b tasks for T1 to T15, T10 first; the one real-data parity check in Task M5]
4. **Secrets and the admin origin:** the Admin panel on its own origin with its own users, TOTP secrets and recovery codes encrypted or hashed, no customer account able to become an admin. [P1-ad-1; the Opus security gate in Task M4]
5. **A lane waiting on a gate starts anyway:** a screen built before its contract or before the classifier or the encrypted store exists. [The wave table in Task M1 and each plan's "Waits for" line]

## Ownership map for shared files (one owner at a time; the earlier plan merges first)

| File or area | Plans in merge order |
|---|---|
| `backend/app/services/import_/{parser,confirm_people,people}.py`, `models/transaction.py` | P1-0b, then P1-b (fact writes), then P2-a (TDS type) |
| `backend/app/models/enums.py` | P1-0b, then P2-a |
| `backend/app/main.py` (router includes), `backend/app/config.py` | Claude adds each plan's lines at merge; plans never edit them |
| `backend/alembic/versions/*` | the ledger in Task M2 |
| `backend/app/services/notifications/*` | P1-0a only (other plans call `notify`) |
| `backend/app/services/analytics/portfolio_insights.py` | P1-a (01), then P1-b (freshness field) |
| `backend/scripts/run-job.sh` path `deploy/leapswitch/scripts/run-job.sh` | P1-0a (N2 layer 2), then P1-ad-1 (job recording) |
| `frontend/src/shell/layout/TopBar.tsx` | P1-b (bell), then P1-c2 (Note button) |
| `frontend/src/shell/registry/*`, `shell/routes/*` | Claude adds each route at merge |
| `features/mutual-funds/frame/MutualFundsFrame.tsx` and the tab list | Claude, one task per plan that adds a tab: P1-c2 (Journal), P2-b1 (Tax & Gains), P2-b2 (Vault), P3 (What-If) |
| `features/mutual-funds/overview/OverviewPage.tsx`, `SummaryStrip.tsx` | P1-a only |
| `features/mutual-funds/guards.test.ts`, `frontend/src/lib/pageSections.ts` | Claude at merge; P2-b1 owns the section ids |
| `features/profile-v2/*` | P1-a (Family Members), P1-b (Folio health, Notifications settings), P2-a (Tax Information), in that order |
| `features/home/*` (members chip) | P1-b only |
| `features/holdings/*` (X-Ray inside Holdings) | P1-c1 only |
| `frontend/src/admin/**` (new, separate shell) | P1-ad-1, then P1-ad-2, then P2-b2 and P2-b1 only add their modules' routes through Claude |

## Lanes, branches, folders and tags

- Integration branch per plan `batch/<id>` cut from the program branch `mf-candidate` (itself cut from `leapswitch-redesign` at start and refreshed at each gate); Codex backend lanes `batch/<id>-be`; red-test lanes `batch/<id>-rt`; Antigravity clones `ag/<name>` merged into `batch/<id>`. Worktrees `C:\Users\Dell\lanes\unifolio-<id>[-<lane>]`; Antigravity clones `C:\Users\Dell\ag-<id>`; never the main checkout.
- Tags: annotated `mf-rc` on the final candidate, pushed. Every worker prompt carries above its code block: **worker, project folder to open, branch, new or reuse** (owner rule, 23 Nov).
- Codex handoff: `Docs/orchestration/2026-12-xx-<id>-<task>-handoff.md` from `.claude/skills/model-orchestration/references/handoff-doc-template.md`, one line in `Docs/orchestration/delegation-log.md`. Antigravity packet: `...-<task>-packet.md` from the packet standard, **very detailed**; the standard defines the sections, the mockup reference, the style sheet and the fidelity gate.

## Task M0: The mockup reference (Claude, once, before the first Antigravity packet)

**Files:**
- Already committed: `Docs/orchestration/mf-mockups/extract.mjs`, `manifest.json` (219 states in 27 sets; generated folders are git-ignored).
- Create: `Docs/orchestration/mf-mockups/render.py`, `Docs/orchestration/mf-mockups/token-map.md`, `Docs/orchestration/mf-mockups/.gitignore`.

**Interfaces:**
- Produces: for every state `<set>/<NN>-<slug>.html` (light) and `.dark.html`; `<set>/<NN>-<slug>.png` and `.dark.png` (1440 px wide, full page); `<set>/<NN>-<slug>.tree.json` (every visible element: tag, class, own text, box x, y, w, h, and computed font-size, font-weight, line-height, color, background, border, radius, padding, gap); `token-map.md` (mockup variable to live token).

- [ ] **Step 1:** run `NODE_PATH=<checkout>/frontend/node_modules node extract.mjs ../2026-11-26-mf-new-features-plan.html .` in `Docs/orchestration/mf-mockups`; expect "219 states in 27 sets".
- [ ] **Step 2:** write `render.py` (Playwright Chromium from the backend venv): `render(state_html: Path) -> None` writes the PNG and the tree JSON beside it. Run on one set; open one PNG and compare it by eye with the plan page.
- [ ] **Step 3:** write `token-map.md`: every colour, radius, font and spacing value the `.app` CSS uses, beside the live token it equals (`--p` to `--ui-page`, `--cd` to `--ui-card`, `--el` to `--ui-elevated`, `--dv` to `--ui-divider`, `--tx` to `--ui-text`, `--tm` to `--ui-text-muted`, `--bi` to `--shell-border-input`, `--tb` to `--shell-text-body`, `--dis` to `--shell-text-disabled`, `--ac` to `--shell-accent`; the rest from `styles/palette-tokens.css`). A colour with no token is escalated to the owner, never hard-coded.
- [ ] **Step 4:** commit the two scripts and `token-map.md` only (explicit paths). Authoritative sets per item are in the packet standard; sets SO, 01, 08, EX and VP are superseded history and are never implemented.

## Task M1: Wave start and lane setup (Claude, before each wave)

- [ ] **Step 1:** `git fetch`; confirm the Alembic head (0054 on 1 Dec) and that `origin/leapswitch-redesign` has no unmerged migration; cut `mf-candidate`; create each starting plan's branch and folders from that plan's Task 0.
- [ ] **Step 2:** add `case` lines to `Docs/orchestration/wave-fe-check.sh` for the integration worktrees (before the generic `ag-*)` line); run `wave-fe-check.sh <lane> types` on an untouched lane to prove it.
- [ ] **Step 3:** record each plan's baseline (affected test files) and the Alembic head in the execution log; note any drift between the plans and the code.
- [ ] **Step 4:** wave 1 starts Codex-1 (P1-0a), Codex-2 (P1-0b), Codex-4 (P1-ad-1), Codex-5 (P1-c1), Codex-6 (P1-c3, own lane from 1 Dec); AG-1 (A and Add family member), AG-2 (08 screens), AG-3 (Admin shell), AG-4 (bell and page, from P1-b's contract). Wave 2 starts when its gate in section 7 of the spec is met; wave 3 likewise. A lane waiting on a gate is not started.

## Task M2: Merge order, migration ledger and integration (Claude, per plan)

- [ ] **Step 1: Merge order** into `mf-candidate`, each `--no-ff` after that plan's gates: P1-0a and P1-0b (independent, back end first), P1-ad-1, P1-c1, P1-c3, P1-a, P1-b, P1-c2, P1-ad-2, P2-a, P2-b2, P2-b1 (its X part saves reports in the Vault, so it follows P2-b2), P3.
- [ ] **Step 2: Migration ledger.** Lanes write migrations without a final number. At merge, Claude numbers them in merge order starting at the then-current head (0054 plus the migrations already merged), checks each is additive (Review Focus 1), and records `plan, file, number, tables` in `Docs/orchestration/mf-migration-ledger.md`. Other programs (debt, Explore, AMC pipelines, MF Central) take numbers from the same ledger.

| Plan | Tables and columns written (numbers assigned at merge) |
|---|---|
| P1-0a | `source_checks`; `app_settings`, `feature_flags` (tables and readers; P1-ad-1 adds the writers); `notification_kinds`, `notifications`, `notification_deliveries`, `notification_preferences`, `email_suppressions`; `stored_objects` (encrypted document store) |
| P1-0b | `folio_facts`, `folio_fact_history`, `member_coverage`, `folio_sightings`, `source_differences`, `mfc_hits`; `transactions.external_ref`; `folios.last_seen_as_of`, `last_seen_source`, `units_check`; `imports.source_cas_type` value `mfcentral` |
| P1-ad-1 | `admin_users`, `admin_sessions`, `admin_audit_log`, `job_registry`, `job_executions` |
| P1-ad-2 | `admin_notes`, `content_versions`, `privacy_requests`, `email_events`, `site_banners` |
| P1-b | `folios.fix_marked_at`, `folios.last_seen_import_id`, `folios.missing_dismissed_at`, `household_members.reminders_off_at` |
| P1-c1 | none |
| P1-c2 | `journal_notes`, `journal_note_types`, `journal_note_links`, `journal_note_versions`, `journal_collections`, `journal_attachments`, `portfolio_events` |
| P1-c3 | `contacts`, `escalation_directory`, `arn_directory` additions |
| P2-a | `tax_rules`, `member_tax_profiles`, `schemes.tax_class`, `schemes.tax_class_override`, `transaction_type` value `tds` |
| P2-b2 | `vault_documents`, `statement_requests`, `statement_inboxes`, `statement_inbox_items`, `statement_passwords` (spec names; replaces the draft `vault_requests`) |
| P3, P2-b1 (X part) | none (reports use `vault_documents`, kind `report`) |

- [ ] **Step 3:** after every merge run the full affected back-end and front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build`; the guards (`guards.test.ts` files) must be green; run the old-link check (Review Focus 1).
- [ ] **Step 4: Debt plan gates.** If the debt plan's P0 (classifier) has merged, P1-a's Mix and P2-a's tax class read it; if not, they use today's rules and the debt plan's Q35 is the owner's decision. Nothing in these plans picks a debt answer.

## Task M3: Fidelity gate for every Antigravity task (Claude, per task)

- [ ] **Step 1:** Antigravity's report arrives; Claude merges the clone branch into the plan's branch and runs the task's tests through `wave-fe-check.sh`.
- [ ] **Step 2:** Claude renders the built screen in a throwaway browser harness with the packet's invented-data fixtures at **1440x810** (the mockup's width) and also **1280x600** and **1536x730**, light and dark, in every state the packet lists, and places each beside the reference PNG.
- [ ] **Step 3:** compare against the reference's `.tree.json`: text per element verbatim, font size and weight, spacing, radius, colours through tokens, element order, icons. Every difference is sent back as an exact list (selector, expected value, found value). A task is done only when the list is empty or the owner accepts a named difference.

## Task M4: Reviews and gates (Claude)

- [ ] **Step 1:** per backend task G1 (adversarial review of Codex work, owner-relayed `/codex:adversarial-review` or an independent Sonnet reviewer); per front-end task G2 (Sonnet review) plus M3; per plan a whole-branch Sonnet review.
- [ ] **Step 2: Named Opus gates** (owner is told first): the Admin sign-in, roles and audit chain (P1-ad-1); the encrypted store and crypto-shredding (P1-0a); the Vault inbox and forwarding (P2-b2); the whole-release review before staging.
- [ ] **Step 3:** the CA signs the 2026-27 rule table and the case suite (P2-a gate); the owner reviews the What-If disclaimer and the vault consent text (P3 and P2-b2 gates).

## Task M5: One deploy guide, the QA round and the release (Claude)

- [ ] **Step 1:** write `Docs/orchestration/2026-12-xx-staging-deploy-guide-mf.md` in the style of the M4 and QA-round guides: pre-checks, tag hash, new required settings (the plans list them: SES inbound and feedback endpoints, admin origin, `ADMIN_*` secrets, encryption key reference), backup, back end then migrations, **stored-results rebuild**, front end, cron lines (source check, reminders, event jobs, job recording), health, step-by-step QA, rollback. The manager's Claude runs it; Claude writes the deploy record.
- [ ] **Step 2:** one real-data parity check before release: the same investor imported by CAS and by MF Central (MF Central plan's pilot) gives the same units, rows and gains, folio by folio.
- [ ] **Step 3:** one QA round (new checklist from every plan's "QA rows"), then freeze: merge `mf-candidate` into `leapswitch-redesign`, tag `mf-rc`, push; give the owner the prompt for the manager's Claude (project folder, branch, tag, guide path).

## Self-review notes (Claude, when writing)

- Spec coverage: N1, N2, IN, NT, AD (16 modules), A, 01, 02, C, 04, 06, 08, 07, 05, 03, X each map to a plan in the index; the MF Central section 5 prompt, section 6 debt touch points and the section 8 decisions are inputs to those plans, not separate work.
- Not in this build, by the spec: connecting a mailbox (R4, Q50), auto-import of a forwarded CAS, phone push, family sharing of notes, our own per-folio statement, phone views.
