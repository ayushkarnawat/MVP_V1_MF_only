# MF new features: orchestrator handoff (2 Dec 2026)

You are taking over as orchestrator mid-program. Continue exactly where the last session stopped.

## 1. How this program is run (do not change)

- **You write no product code.** Codex does back end and red tests; Antigravity (AG) does front end. You write copy-paste prompts, run every test, commit, merge, review and record. Merge conflicts also go to Codex or AG.
- **Prompts** are copy-paste blocks that name the folder, the branch and new or reused session. Keep replies short, plain words.
- **Lanes:** up to 5 Codex (called Codex-1, 2, 3, 4, 6) and 3 to 4 AG. Never give two chats the same folder. 2 to 3 tasks per Codex prompt. If Codex hits its limit, hold the prompts and send them together later.
- **Tests first:** Codex writes red tests; implementation follows; you run them. Codex cannot run Vitest or async/TestClient tests on Windows. AG runs no shell commands.
- **Owner:** questions go to the person you are talking to. Offer a recommendation. Record every answer in `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md` ("Program decisions"), commit, push.
- **Commits:** explicit paths only, never `git add -A`. Docs branch is `leapswitch-redesign`; push it each round. Do not touch `Docs/orchestration/2026-11-21-gold-real-estate-*` (another session's work).
- **Staging guide:** write and commit it only when told to. Then give a copy-paste prompt for the Claude that will run it.
- Agents/subagents only when asked. Sonnet for reviews; Opus only for named final gates. Decimal never float. No PAN storage, no CAS storage. Invented test data only. No emojis, never "her"/"his" in product copy.

## 2. Read in this order

1. This file.
2. `Docs/superpowers/plans/2026-12-01-mf-new-features-master-plan.md`, `...-cross-plan-contracts.md`, `...-owner-decisions.md` (approved wording lives here).
3. `Docs/orchestration/mf-codex-queue.md` (rulings per round), `delegation-log.md`, `mf-migration-ledger.md`.
4. `Docs/orchestration/2026-12-02-g1-review-findings.md`, `2026-12-02-vault-whatif-wording-draft.md`, `ui-common-rules-antigravity.md`.
5. The plan for whatever a report belongs to.

## 3. Machine setup

- All lane work is in local Git branches (`batch/*`, `mf-candidate`). **They must be on GitHub before another machine can continue** (see section 9).
- Lanes are worktrees under `<user>\lanes\unifolio-<name>` (branch `batch/<name>`); AG folders are clones `<user>\ag-<name>`. Recreate with `git worktree add <path> batch/<name>` and `git clone -b batch/<lane> <lane-folder> <ag-folder>` then `git checkout -b ag/<task>`.
- Paths below say `C:\Users\Dell`; substitute this machine's.
- Back-end tests (WSL): a venv with `backend/requirements-dev.txt` (here `~/cr-venv`). From the lane's `backend/`: `python -m pytest <paths> -q -p no:cacheprovider --basetemp=/tmp/<new dir> < /dev/null`. Create the parent of `--basetemp` first.
- Front-end tests (WSL): `Docs/orchestration/wave-fe-check.sh <lane> test|types|lint|build <paths>` with `UNIFOLIO_WT_ROOT` and `UNIFOLIO_AG_ROOT` set; needs a shared `~/cr6-fe/node_modules`. Full suite takes about 10 minutes: run in the background.
- Mockup references are git-ignored under `Docs/orchestration/mf-mockups/<set>/`. Regenerate with `extract.mjs` / `render.py` there (see the fidelity harness runbook), then copy the needed sets into each lane before prompting.
- Helpers in `Docs/orchestration/handoff-tools/`: `commit-lane.sh <worktree-name> "<msg>"`, `screen-check-run.sh`, `screen-check-files.py` (paths inside need adjusting).
- Git Windows gotcha: use `git.exe` with `C:/...` paths for lanes; add `< /dev/null` in loops.
- Test file names must be unique across folders. Lane Alembic files use `down_revision="0054"  # NUMBERED AT MERGE`, so `tests/test_migrations.py` fails until numbering. Settings and flags count only approved rows.

## 4. Where every part stands

| Plan | State |
|---|---|
| Wave 1 (P1-0a, 0b, ad-1, c1, c3, a) | Built and wired. Final review and screen-check differences left |
| P1-ad-2 Admin modules | AD2-1..3, 5..10 back end done; module pages wired. AD2-4 pipelines **deferred** (release without; hide its menu item). Screen fixes done once |
| P1-b Freshness | Done incl. review findings 1-5. Route/cron wiring check, Task 24 |
| P1-c2 Journal | Back end incl. findings 1-8 and Task 10; front end wired (tab, route, top bar, hosts). `job_registry` SQL seed still to apply after merge. 8 front-end failures (section 6) |
| P2-a Tax engine | Tasks 1-8 and Tax Information screen. Left: Tasks 9-11 remainder (route wiring of Tax Information still shows Coming soon; its old tests expect that), merge |
| P2-b1 Tax tab, report | Red tests for Task 8; Tax & Gains screens built (20/20), not tabbed. Left: Tasks 1-7, 10-13 |
| P2-b2 Vault | Back end 1-4 committed; 5-7 in progress. Card A built; red tests for Cards B, C, D. Left: 8 (ADR), 9 videos, 11 to 18 remainder |
| P3 What-If | `whatif_math` and Tasks 2-3 in progress; front-end red tests done. Left: 4-5, 7-10 |

Nothing is merged into `mf-candidate` yet.

**Branch heads and containment (2 Dec):** `batch/p2-a-be` 31b47d9b contains p1-ad-1, c1, c3, c2, ad2x, p3-be's base (not p1-ad-2-be's last commits, p1-a, p1-b, p1-0a). `p1-ad-2-be` 8770efd0. `p1-b-be` e03565ed (contains 0b). `p1-a-be` f60616ef. `p1-0a-be` 1177e500. `p2-b2-be` eee4c438 (+ uncommitted). `p3-be` 2c62d12b (+ uncommitted). `fe-int` 6938c4b0 (all wired front end). `fe-next` f6075730 (fe-int's earlier state + later red tests, Vault Card A, Tax & Gains). Merge `fe-next` and `fe-int` into each other before the next AG clone.

**Merge order into mf-candidate:** P1-0a, P1-0b, P1-ad-1, P1-c1, P1-c3, P1-a, P1-b, P1-c2, P1-ad-2, P2-a, P2-b2, P2-b1, P3.

## 5. In flight when the session paused

- **Codex-6** (`lanes\unifolio-p2-b2-be`, Vault Tasks 5-7) was still writing files at 19:15. **Codex-2** (`lanes\unifolio-p3-be`, What-If Tasks 1-3) likewise. Their reports will be given to you. For each: check no file is still changing, run tests (`tests/services/vault tests/api/test_vault_documents_routes.py tests/services/admin`; `tests/services/tax`), commit, then send the follow-up in section 7. Expect Vault tables missing from `services/admin/user_data.py` to fail `test_privacy.py`.
- **Not yet sent:** Codex-1's ruling (prompt P1 below). All AG lanes are free.
- AG-3's Tax & Gains report is **already handled**: committed, merged into fe-next, 20/20 pass. Its `CreateTaxReportDialog` placeholder is replaced in P2-b1 Task 11/13.

## 6. Known failures

- fe-int: 8 failed / 7,999 passed: `pageSections`, `registry`, `paths`, `wrappers`, `MutualFundsFrame` (stale: Journal tab added; the "New" badge makes the tab text "JournalNew"), `NoteThisButton` (expects `data-effect="open-note"`; the interactivity rule needs `open`: **ruling: keep `open`, update the test**), `XrayView` print, `ShellRoot /portfolio/equity` (also fails on the untouched base). Type error in `searchRegistry.test.ts`.
- p2-a: `tests/scripts/test_background_jobs.py::test_delete_expired_accounts_daily_runs_hard_delete_service`, `test_journal_nightly.py::test_nightly_generates_purges_and_notifies` (UNIQUE `notification_kinds.key`).
- Everywhere: `test_enrich::test_get_json_lazily...` (base), `tests/scripts/test_export_look_gate.py` needs PIL, two `test_sip` date tests (fixed on p2-a), `test_old_clients_ignore_new_funds` (fixed on ad-2), migration-head tests.
- Screen check: family capture cases fixed; rerun the whole harness after wiring. No capture/reference for Tax Information (set 07 item 05 unrendered; `TP` is tab placement, not Tax Information).

## 7. Next prompts (send now, in this order)

**P1. Codex-1**, `lanes\unifolio-p2-a-be`
```
Your merge follow-ups are committed. Ruling: yes, add tax_class to RealisedPart and populate it during replay. Then do P2-b1 Tasks 1 and 2 (L1 is 3500). Also fix tests/scripts/test_background_jobs.py::test_delete_expired_accounts_daily_runs_hard_delete_service and tests/scripts/test_journal_nightly.py::test_nightly_generates_purges_and_notifies (UNIQUE notification_kinds.key). Tests first. No @pytest.mark.asyncio. Do not commit. Reply with one CODEX REPORT block.
```

**P2. Codex-3**, `lanes\unifolio-fe-int` (tests only)
```
Tests only. Update stale front-end tests now that the Journal tab and route exist: lib/pageSections, shell/registry, shell/nav/paths, shell/routes/wrappers, MutualFundsFrame (the New badge is inside the tab), searchRegistry.test types. Ruling: NoteThisButton uses data-effect="open" (interactivity rule); update its test. Check XrayView "print renders hero and all three fund panels in order without controls" and report whether the test or the app is wrong. Do not commit. Reply with one CODEX REPORT block.
```

**P3. Codex-4**, `lanes\unifolio-fe-next` (after Codex-3 is out of any shared files)
```
Tests, fixtures, copy and types only. 1. Owner-approved Vault tutorial wording: CAMS "Choose the mutual fund. Enter your folio number and the email registered with it. Choose Since inception and PDF. Set a password and remember it. Then submit."; KFintech "Choose Folio and PDF. Select the fund and enter your folio number. Set a password and remember it. Fill in the security check, then submit." (replace vaultCopy.fillForm with one string per registrar). 2. Request links: https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement and https://mfs.kfintech.com/investor/General/AccountStatement. 3. Then P2-b1 Tasks 6 and 10 red tests. Stop and list any missing string. Do not commit. Reply with one CODEX REPORT block.
```

**P4. AG-1**, new clone `ag-vault-b` from `batch/fe-next` (copy mockup sets 05, VS, VX, VR, VF in)
```
You are the frontend worker for Unifolio. Work only in this folder. Run NO shell commands. Read Task 13 and the "Front-end rules" of Docs/superpowers/plans/2026-12-01-mf-p2-b2-vault-plan.md. Build Vault Card B so its red tests in frontend/src/features/mutual-funds/vault/ pass (GetStatementsDialog, UploadDrawer, RequestPlanDrawer, MakeAutomaticDialog, WhoseIsThisDialog), reusing Card A's vaultApi.ts, vaultLogic.ts and vault.module.css. Never edit tests, fixtures, copy or backend/**. Reply with files changed and anything missing.
```
Then Card C (Task 15) and Card D (Task 17) one after another, never in parallel (same folder).

**P5. AG-2**, new clone `ag-whatif` from `batch/fe-next` (copy sets 03, 08, RX)
```
You are the frontend worker for Unifolio. Work only in this folder. Run NO shell commands. Read Task 7 and the front-end rules of Docs/superpowers/plans/2026-12-01-mf-p3-what-if-plan.md. Build What-If Screen A so its red tests pass, using the existing copy, types and fixtures. Do not add the tab or route. Never edit tests, fixtures, copy or backend/**. Reply with files changed and anything missing.
```
Then Tasks 8 and 9 in the same clone.

**P6. After Codex-2's report is committed:** `What-If Task 4 (routes, fund search, save to Journal, copy parity), tests first; do not commit.` **After Codex-6's:** `Vault Task 18 back-end wiring (router, jobs, cron, member merge and deletion), tests first.` **After P1:** P2-b1 Tasks 3-5 to a free Codex in a lane branched from p2-a. **After P3:** AG for P2-b1 Tasks 7, 11, 12.

## 8. Your own work

1. **Finish the three Vault tutorial videos** (owner asked for them to be made by Claude, "as realistic as possible, just like the look 2 CAMS tutorial": `frontend/public/tutorial/how-to-request-from-cams.mp4`; sample its frames first).
   - Folder `Docs/orchestration/video/vault/`. `build.py` made a **first draft that the owner rejected as not realistic**. `capture.py` captures the real CAMS and KFintech forms step by step with invented values and never submits; run it to a scratch folder.
   - Known bug in `capture.py`: CAMS "Since inception" does not get selected (still shows Specific Period). Fix before composing.
   - Still to write: the compositor in look-2 style: title card with logo and four steps; browser window with tabs; real screenshots with camera zoom/pan per field; moving cursor; call-out cards; progress pill "Step n of 4"; caption pill; Unifolio request card, inbox and upload scenes; CAMS cyber-security pop-up closed first.
   - 1280x720 H.264 (use `imageio-ffmpeg`), silent. Chapters must match fixtures: CAMS and KFintech at 0, 13, 37, 52 s (64 s and 62 s); Gmail at 0, 12, 28, 44 s (50 s). Chapter names in `vaultCopy.ts`. Gmail screens are drawn illustrations unless the owner supplies screenshots.
   - Tell the owner: KFintech's folio form also has From Date and To Date, which the approved instruction does not mention; and CAMS's page says its statement shows only the last five transactions, so no copy may promise full history.
   - Owner reviews; then outputs go to `frontend/public/vault-tutorial/{cams-soa,kfintech-soa,gmail-forwarding}.{mp4,jpg}` plus transcripts.
2. Vault ADR (Task 8). Consent wording is already drafted and approved.
3. Release stage (section 10).

## 9. Before moving to another machine

The `batch/*` branches and `mf-candidate` exist only on the first machine unless pushed. Needed: `mf-candidate`, `batch/{p1-0a-be, p1-0a-store, p1-0b-be, p1-ad-1-be, p1-c1-be, p1-c3-be, p1-a-be, p1-b-be, p1-c2-be, p1-ad-2-be, ad2x-be, p2-a-be, p2-b2-be, p3-be, fe-int, fe-next, fe-fid, journal-wire, mf-m0}`, with p2-b2-be and p3-be committed first. If `git ls-remote origin "batch/*"` does not show them, stop and ask.

## 10. Left before staging

1. Finish waves 2 and 3 (section 4).
2. Videos and the Vault ADR.
3. Merge everything into `mf-candidate` in order; number the migrations (`mf-migration-ledger.md`).
4. Mount all routes, tabs and scheduled jobs; apply the job registry seed.
5. Full back-end and front-end suites; fix failures.
6. Rerun the screen check; AG fixes differences.
7. Independent reviews of unreviewed work (Vault, tax, What-If, Admin 5-10, Journal wiring), then one whole-release Opus review.
8. Staging guide, only when told. Postgres-only tests run on staging. CA approval of tax rules is already given (owner, 2 Dec).

Open items needing the owner: video review; real CAMS/KFintech sample statements were never supplied (Vault reading is proven only on invented samples); Vault consent text has had no legal review.
