# Gold and Real Estate: orchestrator handoff to the next Claude account (10 Dec 2026)

You are taking over as **orchestrator** of the Gold and Real Estate (GRE) build in the middle of round 2. The session was paused, not ended: continue exactly where it stopped. Same model as every earlier program (MF new features, Debt, Explore, Scorer V2): **Claude orchestrates and is the only one who commits and merges; Codex is the back-end worker (and front-end foundation, red tests, tooling); Antigravity is the front-end worker (screens from packets).** Up to 9 lanes at once (5 Codex + 4 Antigravity). The owner (Aditi, the person you talk to) pastes every prompt into Codex or Antigravity by hand and brings you the reports back.

## 0. Read first (in this order, about 6 files)
1. `Docs/orchestration/2026-12-10-gre-common-rules.md` (rules every worker follows; verified code names)
2. `Docs/orchestration/2026-12-10-gre-lane-board.md` (rounds, lane table, **carry-forward items**)
3. `Docs/superpowers/plans/2026-12-10-gold-real-estate-master-plan.md` (global constraints, Review Focus, Claude-owned tasks M-0..M-8)
4. `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md` (22 Codex tasks) and `...-frontend-packets-plan.md` (H-M1, FM-1, FE1a/b, red tests RT1-6, 13 Antigravity cards). Read only the task you are working on, not the whole file.
5. `Docs/gold-real-estate/PROGRAM-SCOPE.md` and the spec `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (**section 12 wins over every earlier section**).
6. Plan page with all mockups: `Docs/gold-real-estate/plan/2026-11-21-gold-real-estate-plan.html` (Build program chapter; tabs for Gold, Real estate, Shared, v2 and "Review screens (10 Dec)" W1-W10).
Model/orchestration precedent if you need it: `Docs/orchestration/delegation-log.md`, `2026-12-09-sv2-common-rules.md`, `2026-12-07-explore-common-rules.md`. Invoke the `model-orchestration` and `task-observer` skills per CLAUDE.md if available; the Codex-dispatch mechanics in model-orchestration do not apply (the owner pastes prompts by hand).

## 1. The owner's standing rules (binding)
- **Optimise tokens hard**, keep quality. (The owner's usage ran out on the last program; weekly limit on the previous account is nearly gone.) Read only what you need; one handoff or packet per worker; subagents in the background with tight briefs (under 25-line reports); do not re-read big plans; do not paste long files back.
- **Nothing is pushed unless the owner says so.** `batch/gre` is **local only** (never push it, never push lane branches). Docs commits to `leapswitch-redesign` are pushed only when asked.
- **Workers never commit, push, merge, stash, reset or check out. No sandbox git, no shell commands, no skills** (Codex has no pytest or WSL in its sandbox; it cannot run API TestClient or Postgres tests). **You run the tests.**
- **Every prompt you give the owner names: worker, folder to open, branch, new or reuse the folder**, in a fenced code block (format in section 6).
- **Do not edit CLAUDE.md, AGENTS.md or any other standing doc until Task M-7**, the last documentation step before the staging guide (then update all docs: CLAUDE.md, AGENTS.md, delegation-log, decisions, session.md, DEFERRED_FEATURES, etc.).
- **One combined staging deploy at the end; the staging guide (M-8) is written only on the owner's word.** Outreach emails are out of this program. Migrations are numbered by you at merge through `Docs/orchestration/mf-migration-ledger.md`; never write migration numbers into plans or handoffs.
- **Opus only at 3 named gates** (H-F1 done, H-G1 done, **H-X1 net worth still to come**) plus **one whole-branch freeze review** at the end. Sonnet (background subagent) reviews each merged handoff; read-only, "report under 25 lines, severity-ranked, file:line, failing scenario". Fix findings yourself when small (orchestrator-direct), otherwise send back to Codex as a fix handoff (precedent: `2026-12-10-gre-h-g1b-handoff.md`).
- Codex fallback order if its limit hits: Antigravity Sonnet 5.5, then Gemini, then all-Claude.
- The owner's approvals so far: all W1-W10 mockup wording; ADR-008 accepted; the 125-155 dev-day estimate; minors' gold out of the first release; Delhi Ready Reckoner **Claude transcribes, owner spot-checks**; SGB issue dates **derived from the subscription window and flagged** where unconfirmed; Opus gates approved; base branch = everything built so far (done, section 2). **Not yet approved by the owner:** the new reminder wording from H-F2 ("SGB redemption reminder", "Property value update reminder", "Rent renewal reminder", "Loan balance update reminder", "An SGB redemption date is approaching.", "A rent renewal date is approaching.", "Your loan balance is due for an update.", and tab names "Gold", "Real estate"). Ask before the release; it does not block building.
- Email address and other personal details of the owner stay private (never in external requests).

## 2. Where everything is (all on the owner's laptop, Windows; same machine you are on)
| What | Path | Branch |
|---|---|---|
| **Base (you merge here)** | `C:\Users\Dell\lanes\unifolio-gre` | `batch/gre` (local only) |
| Lane worktrees (Codex), **reused every round** | `C:\Users\Dell\lanes\unifolio-gre-f1`, `-f2`, `-g1`, `-r1`, `-r2` | one new branch per task, cut from `batch/gre` |
| Docs worktree (plans, plan HTML, research) | `C:\Users\Dell\Desktop\MVP v1\wt\docs` | `leapswitch-redesign` |
| Antigravity worktrees (from round 7) | `C:\Users\Dell\ag-gre-<card>` | `ag/gre-<card>` |
`batch/gre` = tag `sv2-rc` (Alembic 0084; MF new features, debt, Explore, Scorer V2) + `batch/debt-fixes-2` (`debt-rc3`; the manager's fixes, no migrations of its own) + the `leapswitch-redesign` docs. **`sv2-retire-rc` (0085, V1 retirement) is deliberately NOT in the base** (owner decision 9 Dec: merged only during the staging run; its 0085 collides with GRE's, so renumber it after the last GRE migration then; noted in the ledger). The manager may add further fixes: ask the owner whether to merge them in before a new round.
The docs plans were also copied into `batch/gre`, so you can read plans from either tree; **edit plans in `batch/gre`** (the working copy; the docs-branch copy was last pushed as commit `71ae4880` and is stale on carry-forward items).

## 3. State at handoff (10 Dec 2026, end of day)
**Round 1 complete and merged into `batch/gre`** (`git log` on batch/gre shows each "merge: H-xx"):
- H-F1 spine tables + lifecycle (Opus gate 1: PASS; its medium finding fixed: member removal when the member owns an asset now returns 409 `member_owns_asset`, plus owner index) , H-G1 gold rate engine (Opus gate 2: **FIX FIRST, fixes in flight, below**), H-F2 plumbing (settings, flags, notification kinds, `ConsentPurpose.ASSET_TRACKING`, `get_asset_user`, job-catalog entries, source_watch hosts), H-R1 PIN directory + stamp duty (Maharashtra provisional, no source URL; **Delhi unseeded: estimator returns None**), H-R2 price index (NHB RESIDEX) + estimate engine.
- **Migrations:** 0085 gre_spine, 0086 gre_metals, 0087 gre_plumbing, 0088 gre_consent_purpose, 0089 gre_price_index, 0090 gre_re_reference. `HEAD_REVISION` in `backend/tests/test_migrations.py` = "0090". Next free: **0091**.
- `batch/gre` HEAD at handoff: `92455991` (docs: round 2 handoffs) or later; check `git log -3`.

**Round 2 in flight (prompts handed to the owner; reports come back to you).** Each lane is already on its own branch, synced to `batch/gre`:
| Lane folder | Branch | Handoff |
|---|---|---|
| `unifolio-gre-f1` | `batch/gre-h-f3` | `Docs/orchestration/2026-12-10-gre-h-f3-handoff.md` (asset services: cash flows, valuations, liabilities, FIFO lots, XIRR adapter) |
| `unifolio-gre-g1` | `batch/gre-g1` | `...-gre-h-g1b-handoff.md` (nine fixes after Opus gate 2: purity keys, holiday/last-good-rate + provider, drift fit, block clearing, split in window, parser tolerance, etc.) |
| `unifolio-gre-f2` | `batch/gre-h-f4` | `...-gre-h-f4-handoff.md` (goldens + independent verifier; tests needing unbuilt engines start skipped, **you un-skip them as engines merge**) |
| `unifolio-gre-r2` | `batch/gre-h-r5` | `...-gre-h-r5-handoff.md` (pure loan/rent/yield engines, pulled forward from round 3) |
| `unifolio-gre-r1` | `batch/gre-h-fe1a` | `...-gre-h-fe1a-handoff.md` (front-end foundation part 1; Codex cannot run front-end checks: you run `Docs/orchestration/wave-fe-check.sh <lane> test` in WSL) |
**Not yet started in round 2:** **H-G2** (daily rate job, backfill, rates API; needs the G1 fixes merged **and the RBI parser checked against real notices**, see section 5) and **H-G3** (SGB master and schedule; blocked on the SGB review, section 5). Antigravity stays idle until round 7 (needs red tests, golden payloads, foundation, mockup manifest).

## 4. How to process a Codex report (the loop; this is what you do every time)
1. In the lane folder: `git add -A && git commit -m "wip <id>"`, then `git merge batch/gre` (brings the latest base; resolve any conflicts, usually `backend/app/models/__init__.py` import list and `services/real_estate/__init__.py`).
2. **Number migrations** (files arrive as `XXXX_gre_<what>.py` with `revision = "XXXX_gre_<what>"`, `down_revision = "0084"` or similar): rename to `00NN_gre_<what>.py`, set `revision = "00NN"` and `down_revision` to the previous number, drop the `# NUMBERED AT MERGE` line. **Pitfall that already bit once:** Codex may write single quotes (`revision = 'XXXX_...'`); check every file with `grep -n "^revision\|^down_revision" backend/alembic/versions/00[89]*`. Fix test files that open the migration by its old `XXXX_` filename (use the new name). Bump `HEAD_REVISION` in `tests/test_migrations.py`. Add new models to `backend/app/models/__init__.py` if the lane did not.
3. **Run tests** from `<lane>\backend` with Windows Python: `python -m pytest -p no:cacheprovider -q <the lane's test files>`. **`tests/test_migrations.py` takes about 9 minutes; run it once per merge batch, not per lane** (set `timeout` accordingly; run in background if needed). The lane's own migration-vs-models test is the fast check. API TestClient tests: run them yourself (they stall for Codex only). Postgres-only tests need `TEST_DATABASE_URL`; list them for the manager's staging run.
4. Commit in the lane (`feat(gre): H-xx ...` with the Co-Authored-By trailer from the system reminder), then in `C:\Users\Dell\lanes\unifolio-gre`: `git merge --no-ff batch/gre-h-xx -m "merge: H-xx <title>"`. Then update the lane board status and (for a new migration) the ledger.
5. Dispatch a background Sonnet reviewer on the merged files (brief template in section 1). Opus only at H-X1 and the freeze. Apply findings directly if small.
6. Reuse a lane folder for the next task: `git -C <lane> checkout -b batch/gre-h-<next> batch/gre` (after it is clean and merged).

## 5. Open items you must carry (also in the lane board "Carry-forward items")
- **SGB review (blocks H-G3 only).** Note: `Docs/gold-real-estate/research/data/2026-12-10-sgb-flagged-cells-review.md`; draft CSV `.../2026-12-10-sgb-series-draft.csv`. Confirmed from RBI: prices and windows for tranches 1, 58, 59, 62-67. **Unconfirmed: tranches 2 (and which tranche carries the 2,600 price), 60, 61, 5, 25.** Owner rule: a tranche loads only with confirmed price + subscription window; an unconfirmed issue date is **derived** (CSV date must fall 3-8 days after the window closes, else refuse) and stored with `issue_date_derived=true`; a later confirmation replaces it. The RBI SGB listing page is too large for the fetch tool (use the per-release URLs / GoI notifications). Ask the owner to confirm the remaining tranches from RBI.
- **Real RBI notice check before H-G2 (Opus gate 2 item 6).** H-G1's parser was written against synthetic notices. Get real RBI redemption notices (the spike saw 226 premature-redemption releases; wording "redemption price per unit"), save 4-6 as fixtures under `backend/tests/fixtures/gre/rbi_notices/`, confirm the parser (after the G1b tolerance fixes) reads them, then write H-G2's handoff.
- **Carry-forward** (details in the lane board): H-G3 and H-R6 migrations must add the two missing FKs (`gold_details.sgb_series_id`, `property_details.rr_zone_ref`) with explicit delete rules; H-R3 must fix the NHB label (must name the quarter the estimate falls in), store/read the link ratio in `app_settings`, show the `revised` flag, store the loader payload once per city and vintage, pass `expected_quarter`; the **duplicate-property check moved from H-R1 to H-R3**; **cash-flow kinds are eight** (spec 2.3), the plan's "nine" is a typo; clean-db scripts (`deploy/leapswitch/scripts/clean-db.sh`, `scripts/clean-staging-db.sh`) must clear asset tables before `DELETE FROM users` (staging guide and M-7).
- **Pre-existing failing test, not ours:** `tests/test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent` fails on the base (module order after the sv2/debt merges). Tell the manager. Also `test_watch_missed_runs.py::...[False]` fails on Windows ("Snapshot path must be absolute"), environmental.
- **Merge note to tell the manager:** `nav.warm_nav_history` is the union of Explore's and debt-fixes-2's versions (slot released during backoff; transient-error retries are now opt-in via `retry_errors`, set explicitly by `explore_nav_topup` and `backfill_scheme_nav_history`; 404/410 counted as "missing").
- **Delhi Ready Reckoner (Task M-2, yours):** the Delhi circle-rate PDF is a scanned image (5 pages); transcribe it, write an owner spot-check sheet, and load rows only after the owner checks. W10's example (1,07,02,341 / +26.14%) uses a placeholder rate until then. Maharashtra stamp-duty rows need verified source notifications (provisional, third-party guide).
- **Mockup tooling (Task H-M1, Codex, round 5):** the plan page draws its 56 mockups with JavaScript (`buildGold/buildEstate/buildShared/buildV2/buildW`), so Explore's `extract.py` cannot read them; H-M1 renders them to static files + manifest (`Docs/orchestration/gre-mockups/`) and generates packets. Antigravity packets must embed the mockup itself so the built screens look identical to the plan page.
- Docs commit pushed with this handoff includes the plan HTML (family XIRR tiles now 20.72%, matching the golden) and the updated SGB note.
- `Docs/orchestration/mf-migration-ledger.md` (in `batch/gre`) already lists 0085-0090.

## 6. Prompt format for Codex (give the owner one fenced block per lane, preceded by the four facts)
```
**Lane C<n>: <task>.** Worker: Codex. Folder `C:\Users\Dell\lanes\unifolio-gre-<lane>`. Branch `batch/gre-h-<id>`. Reuse the folder (or: New folder).

You are the backend worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/2026-12-10-gre-common-rules.md (note the bullets on model registration, shell, and decide-and-report)
4. Docs/orchestration/2026-12-10-gre-h-<id>-handoff.md (your task: H-<id>)
Work only in C:\Users\Dell\lanes\unifolio-gre-<lane> on branch batch/gre-h-<id>. Do only the task in the handoff. No shell commands, no git of any kind; Claude does all git. Do not run API TestClient or Postgres tests; list them under "For Claude to run". Reply with the CODEX REPORT block only.
```
Handoffs are short files (header, work-in line, read-first, "task queue: that one task", "what the plan leaves to you" decisions, report line); the plan section holds the test names and signatures, so do not copy it. Antigravity prompts follow the screenshot format the owner showed (Folder to open / Branch / new or reuse; "You are the frontend worker for Unifolio (Antigravity). Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md 2. Docs/orchestration/wave-common-rules.md (wins where they differ) ... Reply with the report block"); the packet itself is generated per the packet standard in the front-end plan (Task FM-3).

## 7. What comes next (lane board has the full list)
1. Process the five round-2 reports (section 4). 2. Real RBI notices -> H-G2 handoff; SGB confirmation -> H-G3. 3. **Round 3:** H-G4 gold services, H-R3 property services (+ duplicate check, + carry-forward fixes), H-F5 net-worth skeleton, H-X2 consent and sources support, and whatever is left. 4. Round 4: H-G5, H-R4 (APIs and golden payloads), H-G6a/b (depth), H-R6 (Ready Reckoner, Delhi). 5. Round 5: **H-X1 full net worth + Home merge (Opus gate 3)**, H-R7, H-FE1b, H-G7, H-M1. 6. Round 6: front-end red tests RT1-RT6 (6 Codex handoffs in 5 lanes). 7. Rounds 7-10: the 13 Antigravity cards, 4 at a time (cards ordered in the front-end plan), fidelity gate after each (`compare_gre.py`, max 2 correction packets per card). 8. Integration gate: full tests, Opus freeze review, tag `gre-rc`, **M-7 docs update**, then the staging guide only on the owner's word. Option the owner has not decided: pull card A-X1 forward to reach 9 lanes earlier.
Round boundary rule: a round ends when every handoff is reviewed and merged; write the next round's handoffs one round ahead at most; each round is a natural stopping point if usage runs low.

## 8. First thing to do on arrival
Say one line to the owner that you have taken over, run `git -C C:\Users\Dell\lanes\unifolio-gre log --oneline -5` and `git worktree list`, check each lane folder's `git status --short` to see which Codex lanes have written files, then wait for the owner to paste the first Codex report (they said they will give them to you). Keep replies short; end each turn with the wrap_up box and the next prompts.
