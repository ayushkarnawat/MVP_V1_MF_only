# AMC Pipelines: Master Implementation Plan (3 releases; Codex back end, Antigravity front end)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. Claude orchestrates and reviews; Codex builds back-end tasks from handoff docs; Antigravity builds front-end tasks from packets and never reads this plan. Read this file first, then `2026-12-22-amc-pipelines-backend-plan.md` and `2026-12-22-amc-pipelines-frontend-packets-plan.md`. Steps use `- [ ]` checkboxes.

**Goal:** Every fund house's holdings and factsheet arrive each month with a named reason when they do not, and the houses a person must download take one click per file and nothing else.

**Architecture:** Release 1 fixes the existing importers so November and December load correctly. Release 2 adds clear alerts, the smaller pipeline repairs and a server browser for houses whose page needs a real browser. Release 3 adds one intake service with two faces built from the same React panel: a Chrome side panel (the Collector, A2) and the Admin page (Collect, A2, and Drop files, A1).

**Tech Stack:** Python/FastAPI/SQLAlchemy/Alembic (head 0100), pytest, Playwright Chromium (already in the backend image); React/TypeScript/Vite/Vitest; Chrome Manifest V3; LeapSwitch VM cron.

**Spec:** `Docs/orchestration/2026-11-27-amc-data-pipelines-plan.html` (v15). **It wins over these plans**, except for the five corrections in "Where the plans differ from the artifact" below, which come from the code.

**Changed by the owner on 22 Dec 2026: one combined deployment.** All three releases go to staging together, before 31 December, not one by one. Wherever this plan still says "R1 by 29 Dec", "R2 by 7 Jan" or "R3 before 10 Feb", this wins. The order at the end: (1) all work of the three releases is finished and merged on one branch, full tests pass; (2) one Opus review of everything; (3) fixes; (4) a second Opus review; (5) fixes, if any; (6) the owner says so, and Claude writes **one** staging guide. The Release 1 guide of 22 Dec (`amc-r1-rc1`) is on hold and is the base for the combined one. Hard limit: staging and one holdings run before 02:20 on 31 December, or SBI's and LIC's November files are loaded by hand until 14 January. **Fallback, needs the owner's yes:** if the combined release is not ready on 29 December, deploy `amc-r1-rc1` alone.

**Nothing here starts until the owner says so.** That includes handoffs, packets, worktrees and mockup extraction.

## Global Constraints

- **Routes:** A2 (Collector) is the main route, in Chrome's side panel and in the Admin page. A1 (drop files) and the server browser are fallbacks.
- **A person clicks each file** (Q40). The Collector never clicks, requests or changes anything on a fund house's site.
- **A site's "no" is final.** The server browser stops at 401, 403, 406, 429, a human check, a login or a new declaration. No other name, no other address, no proxy. Never read, store or send Bandhan's key.
- **Copy:** existing wording never changes. New wording is only what the mockups show or what the front-end plan lists as "Wording to approve"; anything else is `TODO(copy)` and stops the packet.
- **Migrations:** 0101 `january_reminders`, 0102 `pipeline_intakes`. Claude renumbers at integration if the head has moved.
- **Never committed:** fund-house PDFs, CAS files, the letters folder, real holdings workbooks other than trimmed test fixtures in `backend/tests/fixtures/portfolio_disclosures/`.
- **Dates:** "today" in any job is the India date, `datetime.now(ZoneInfo("Asia/Kolkata")).date()`.
- **Period:** one meaning everywhere in new code: the **month end of the data** (`2026-12-31`), for holdings and factsheets. Factsheet rows are stored under the first day of the following month (`2027-01-01`); only `factsheet_reference_period(period)` converts.
- **Tests:** Codex cannot run TestClient tests (they stall); Claude runs them. The manager runs Postgres-only tests; they are listed in the staging guide.
- **Deploys:** one combined guide for all three releases, written only on the owner's word (22 Dec 2026). The manager deploys.
- **Out of scope:** the outside server-down service (Q36, skipped by the owner on 22 Dec, so nothing tells us when the whole server is down), vendor quotes (Q16), a "download all" button (Q40), AI agents, email inbox, a separate console, rerunning November scores.

## Review Focus

1. A house publishes a corrected file that we cannot read: members keep the good holdings, **and** the alert still fires (F5; Task R1-3).
2. The worker restarts in the middle of a check: the panel must not say "checking" forever (Task R3-4).
3. A check of a wrong or half-read file must leave every table exactly as it was, including alerts and stored files (Task R3-4).
4. An admin is deactivated, or the IP allow list excludes them, while their Collector key is still inside its 90 days: the key stops at once (Task R3-3).
5. A December factsheet is loaded in January and shows as December everywhere, never as "January" or "done for November" (Tasks R2-2 and R3-2).

## Where the plans differ from the artifact

| Artifact says | Code says | Plan does |
|---|---|---|
| Undo finds by-hand rows by `raw_file_reference` starting with `manual:` | `write_disclosure_batch` clears that field on every save; the marker is in `source_url` | Undo matches `source_url` starting with `manual:i<intake id>/`, so it removes exactly that intake's rows |
| New resolver kind `SERVER_BROWSER` | `lookthrough.py`, `fund_xray.py`, the backfill and the status script all test for `MANUAL`; a new kind would change what members see while the switch is off | The house stays `MANUAL` and its entry gets a `server_browser` field. Same behaviour, no side effects |
| Factsheet period is "first of month" | Rows are stored under the month they were **imported** in | One meaning of period, see Global Constraints |
| Undo for factsheets | Managers and ratios are stored per month and can be removed; benchmark names are stored once per fund and overwritten | Remove takes back managers and ratios. Benchmark names stay, and the result says so |
| "Not out yet" comes back in two days; "A fund was closed" | No table or address for either | Kept in the browser that pressed it. No server change |

## Waves and lanes

Capacity is seven lanes at a time: three Codex, four Antigravity (owner, 22 Dec). The work fills three Codex lanes in every wave but the last, and three Antigravity lanes. A fourth Antigravity lane would only split a packet in two and cost one more packet, review and merge, so it stays free for correction packets.

| Wave | When | Codex 1 | Codex 2 | Codex 3 | Antigravity 1 | Antigravity 2 | Antigravity 3 |
|---|---|---|---|---|---|---|---|
| 1 | go to 29 Dec | R1-1 with R1-4, then R1-2, R1-3 | R1-5, then R2-4 | R2-5, R2-7, R2-6 | | | |
| 2 | 29 Dec to 10 Jan | R2-1, then R2-3, then R2-9 | R2-2, then R3-1 | R3-6 | U1 | U5a | U6 |
| 3 | 11 to 27 Jan | R3-2, then R3-4, then R3-5 | R3-3 | R3-7 | U2 | U3 | U4 |
| 4 | 28 Jan to 9 Feb | corrections only | | | U5b | | |

**Runs:** Codex 19 (8, 6, 5, 0), Antigravity 7 (0, 3, 3, 1): 26, plus corrections (two at most each). R2-8 is Claude's own. One run is one handoff or packet.

**What must be finished before a run starts** (beyond the order inside its lane):
- R2-1: Release 1 merged. R2-2 only needs R2-4 (it touches no file of Release 1 except one catalogue and crontab line), so it starts on 22 Dec. R2-3: R2-1 and R2-2. R2-9: R2-3 (the manager's VM result came on 22 Dec: three items work).
- R3-1: M-2; started on 22 Dec on `batch/amc-r3-c2`. R2-6: its rule is fully defined, so it does not wait for the gold-rate query; the query only tells how many real gaps there were. R3-3: R3-1. R3-2: R3-1 and R2-3. R3-4: R2-9 merged or put off, because both change the importers.
- R3-6, U2, U5b: R3-0 done. U3 and U4 start on 22 Dec: at worst one line or one notice in them stays unused. U1, U5a, U6 only need M-1 to M-3 and the approved wording: no result in the R3-0 table changes these three screens, so they start on 22 Dec, during wave 1. U2, U3, U4: U1 merged. U5b: U2, U3, U4, U5a, U6 merged, and R3-5 in the integration branch.

**Branches and folders.** Base: the tip of `origin/leapswitch-redesign` when the run's wave starts, or the lane's previous branch. A new branch per release, so that work finished early is never deployed with an earlier release.

| Lane | Folder | Branches |
|---|---|---|
| Codex 1 | `C:\Users\Dell\lanes\unifolio-amc-c1` | `batch/amc-r1-c1`, `batch/amc-r2-c1`, `batch/amc-r3-c1` |
| Codex 2 | `C:\Users\Dell\lanes\unifolio-amc-c2` | `batch/amc-r1-c2`, `batch/amc-r2-c2`, `batch/amc-r3-c2` |
| Codex 3 | `C:\Users\Dell\lanes\unifolio-amc-c3` | `batch/amc-r2-c3`, `batch/amc-r3-c3` |
| Antigravity 1 to 3 | `C:\Users\Dell\ag-amc-1` to `ag-amc-3` | `ag/amc-<packet>`, cut from `batch/amc-r3-red` |
| Integration, Claude | `C:\Users\Dell\lanes\unifolio-amc-int` | `batch/amc-r1-int`, `batch/amc-r2-int`, `batch/amc-r3-int` |

**Shared files.** `portfolio_disclosure_client.py` is changed by Codex 1 only. `degraded.py` by R2-4, then R2-3, which starts from it. `amfi_factsheet_client.py` by R2-2, then R2-3, R2-9 and R3-4. `job_catalog.py` and `crontab.leapswitch` get one-line edits from several lanes; Claude merges them. Each packet owns its own files and its own copy file.

## Timeline

| By | What |
|---|---|
| Tue 29 Dec (31 Dec latest) | R1 on staging, and the holdings job run by hand once, so SBI and LIC load November automatically |
| 29 Dec to 14 Jan | Catch-up N1 to N9 (owner and manager; "Catch-up" below) |
| Thu 7 Jan | R2 part 1 on staging: R2-1 to R2-8 (dates, factsheet window, alerts, expense ratios, gold rate, score hold). The new factsheet window opens on 8 Jan |
| Sun 10 Jan | R2 part 2: R2-9 server browser, only the houses that passed on the VM |
| Wed 20 Jan | Last day for anything left over from R2. The score hold (R2-7) must be live before the score run on 22 Jan |
| Before 10 Feb | R3 on staging; first Collector round is the January files |

If R1 slips past 31 Dec, nothing is lost for good: SBI and LIC November files are loaded by hand until 14 January.

## Token budget rules

The owner's usage must last through execution. These are rules, not advice.

1. **One orchestrator session.** No exploratory subagents. The plans hold every file, line and name found so far; look up only what a task marks "check first".
2. **Reference, do not copy.** Handoffs name the task number in the back-end plan and add only: folder, branch, base sha, "check first" answers. Target 20 lines.
3. **Packets are generated by script** (Task M-3). Claude writes only the 25-line delta per packet.
4. **Quiet commands:** `pytest -q --basetemp=pytest_tmp/$(Get-Random) | tail -n 15` (own temp folder per lane, or parallel lanes delete each other's files); diffs with `--stat` first; never print a whole file that is over 200 lines.
5. **Reviews read the diff and the handoff only.** One Sonnet review per Codex task. Opus reads four things: R1-3, R2-9, R3-3 with R3-4, and the R3 integration diff. Nothing else goes to Opus.
6. **Worker reports are at most 10 lines:** sha, tests run, failures, deviations, open points.
7. **Two correction rounds at most** per task or packet. A third means the handoff was wrong: Claude fixes it directly.
8. **Checkpoint** `session.md` when a lane merges, so a new session can continue without rereading.
9. **Stop points.** Each release ends in a finished, deployable state. If usage is low, stop at the end of a release, never inside one.

## Contracts (frozen in Task M-2)

JSON fields are snake_case and identical in Pydantic (`backend/app/schemas/pipelines.py`) and TypeScript (`frontend/src/admin/features/pipelines/panel/types.ts`).

```ts
type Kind = "holdings" | "factsheet";
type Source = "extension" | "admin_collect" | "admin_drop";
type AlertKind = "refused" | "no_file_found" | "date_not_readable" | "could_not_read" | "weights_do_not_add_up" | "due_by_hand";
type DueStatus = "due" | "late" | "auto_failed" | "needs_look" | "saved";
type FileResult = "received" | "ok" | "wrong_month" | "wrong_house" | "no_table" | "unreadable";
type Blocker = "wrong_house" | "wrong_month" | "date_from_file_name" | "unreadable" | "few_matched" | "weight_failure";
type IntakeStatus = "open" | "checking" | "ready" | "needs_look" | "saved" | "removed" | "cancelled";

interface DueItem {
  kind: Kind; amc_name: string; short_name: string; by_hand: boolean; status: DueStatus;
  problem_count: number;                 // files or funds that need a look
  newest_period: string | null;          // month end, ISO
  last_month_files: string[];            // empty for automatic houses
  page_url: string; allowed_hosts: string[];
  hint: { pick: string; avoid: string | null };
  held_by_users: number; failure: AlertKind | null; intake_id: number | null; saved_at: string | null;
}
interface DueList { period: string; environment: "staging" | "production"; auto_save: boolean; total: number; done: number; needs_look: number; to_do: number; items: DueItem[]; }

interface IntakeFile {
  name: string; sha256: string; size: number; page_url: string | null; received_at: string; device_id: string | null;
  label: string;                         // file name without dates and extension, for the checklist
  date_found: string | null; date_from: "sheet" | "file_name" | null;
  result: FileResult; reason: string | null; other_house: string | null;
}
interface CheckResult {
  checked_at: string; matched: number; last_month_matched: number | null;
  date_found: string | null; date_from: "sheet" | "file_name" | null;
  weight_failures: { scheme: string; our_total: string; file_total: string | null; is_new: boolean }[];
  sheets: { file: string; sheet: string; scheme: string | null; rows: number; our_total: string | null }[];
  unmatched: { file: string; sheet: string }[];
  can_auto_save: boolean; blockers: Blocker[];
}
interface Intake {
  id: number; kind: Kind; amc_name: string; short_name: string; period: string; source: Source;
  status: IntakeStatus; waiting: boolean; error: "check_stopped" | null;
  files: IntakeFile[]; expected_labels: string[]; missing_labels: string[]; result: CheckResult | null;
  created_by_name: string; created_at: string; saved_at: string | null; saved_by_name: string | null;
  saved_count: number | null; removed_at: string | null; removed_reason: string | null;
}
interface UploadResult { duplicate: boolean; file: IntakeFile; intake: Intake; }
interface CollectorDevice { id: string; name: string; connected_at: string; last_used_at: string | null; files_this_month: number; expires_at: string; revoked_at: string | null; }
```

**Built on 22 Dec on `batch/amc-r3-int`; the code is now the reference.** "31 of 44 files" is 30 files on the server plus the one being sent, which only the browser knows; a label being sent is not counted as missing. `error` is a code; its words are in the front end.

Rules that go with them: percentages are strings with one decimal (`"88.4"`); `saved` with `saved_by_name: null` means saved by the rules; `waiting` is true while another check or save holds the worker; error bodies are `{"detail": "<code>"}` with codes `file_too_large`, `file_type_not_allowed`, `check_out_of_date`, `intake_closed`, `storage_unavailable`, `collector_key_invalid`, `origin_denied`.

Fixtures, in `backend/tests/fixtures/pipelines/` and imported by the front-end tests: `due_list.json`, `intake_ready_edelweiss.json`, `intake_collecting_hsbc.json`, `intake_problems_jm.json`, `intake_needs_look_hsbc.json`, `intake_error.json`, `history.json`, `collectors.json`, `due_list_empty.json`, `due_list_admin.json` (the Admin table, where Edelweiss is already saved and Kotak is late). **Their values are exactly the values drawn in the mockups** (300 schemes, 31 of 44 files, 88.4%, 228 schemes, 9 of 21 done), so a built screen can be compared with its mockup.

---

## Orchestrator tasks (Claude)

### Task M-0: Start of each release

- [ ] **Step 1:** `git fetch`; read `session.md` and the newest `decisions.md` entries only; confirm the Alembic head (`cd backend && python -m alembic heads`, expect `0100…` before R1).
- [ ] **Step 2:** Create the wave's worktrees with `git worktree add <folder> -b <branch> origin/leapswitch-redesign`. Record folder, branch and base sha in `Docs/orchestration/delegation-log.md`.
- [ ] **Step 2b:** Before a handoff goes out: search the existing tests for the rule the task changes and list each value that changes; run one test in the lane with Codex's own sandbox (`codex.exe sandbox python -m pytest …`).
- [ ] **Step 3:** For each Codex task write `Docs/orchestration/amc-<task>-handoff.md` (rule 2 above), copy it into the lane folder, commit it there, and `ls` it before giving the owner the prompt. Each prompt names worker, folder to open, branch, and new or reused.

### Task M-1: Mockup reference set (needed by the packets only)

**Files:** Create `Docs/orchestration/amc-mockups/extract_amc.py`, `test_extract_amc.py`, `token-map.md`, `manifest.json`, and the output files. Reuse `gre-mockups/render_gre.py`, `compare_gre.py` and `packet_ref_gre.py` by import; do not copy them.

The mockups are drawn by script inside `.desk[data-k="A2C"]` (6 states) and `.desk[data-k="ADM"]` (4 states). The extractor opens the artifact with Playwright, clicks each `.desk-tabs button`, and takes the inner HTML of `.desk-sc`.

| Id | Screen | Id | Screen |
|---|---|---|---|
| `a2c-1` | Collector tab: connect this browser | `adm-1` | Collect (A2) in the Admin page |
| `a2c-2` | This month in the side panel | `adm-2` | Drop files (A1) |
| `a2c-3` | You download, it does the rest | `adm-3` | Check before saving |
| `a2c-4` | A house with many files | `adm-4` | History and Remove |
| `a2c-5` | Wrong file caught | | |
| `a2c-6` | Saved, next house | | |

- [ ] **Step 1:** Write `test_extract_amc.py`: asserts 10 ids in the manifest; `a2c-4` contains `31 of 44 files`; `adm-2` contains `up to 60 MB each`; `adm-4` contains `Remove this month?`; every id has `.html`, `.png`, `.dark.png` and `.tree.json`; for `a2c-2` to `a2c-6` the tree's root is the 440 px `.spn` panel only, not the drawn fund-house page behind it.
- [ ] **Step 2:** Run it, expect FAIL (no files). Write the extractor. Run again, expect PASS.
- [ ] **Step 3:** Write `token-map.md`: one row per colour used in the ten states, mapped to the live Admin token. The panel is drawn with fixed colours (`#22C55E`, `#15803D`, `#B42318`, `#92400E`, `#B45309`, `#ECECEC`, `#F3F3F3`, `#F6FDF8`, `#F3FBF6`, `#DCEFE2`, `#FDF1DE`, `#F3D9A8`, `#717171`, `#9A9A9A`, `#111`, `#fff`, `#DFDFDF`, `#BDBDBD`), so the dark picture is rendered by replacing them through this table. A colour with no matching token is listed for the owner, not guessed.
- [ ] **Step 4:** Look at the ten light and ten dark pictures once in a contact sheet. Commit: `amc: mockup reference set`.

### Task M-2: Freeze the contracts

**Files:** Create `backend/app/schemas/pipelines.py`, the ten fixtures, `backend/tests/services/intake/test_pipeline_contracts.py`, `frontend/src/admin/features/pipelines/panel/types.ts`, `frontend/src/admin/features/pipelines/panel/contracts.test.ts`.

- [ ] **Step 1:** Write the Python test: each fixture parses with its model, `model_dump(mode="json")` equals the file, and unknown fields are refused (`extra="forbid"`). Write the TypeScript test: each fixture is assigned to its type with `satisfies`, and `Object.keys` of the first item equals the key list in the contract.
- [ ] **Step 2:** Run both, expect FAIL. Write models, types and fixtures. Run both, expect PASS.
- [ ] **Step 3:** Commit `amc: freeze pipeline contracts`, and merge into every Release 3 lane before it starts.

### Task M-3: Packet generator

**Files:** Create `Docs/orchestration/amc-packets/make_packet_amc.py` (thin wrapper over `gre-mockups/make_packet_gre.py`), and deltas `Docs/orchestration/amc-packets/<packet>.delta.md`.

- [ ] **Step 1:** The generated packet holds, in this order: folder, branch and base sha; the mockup's HTML word for word; the two pictures' paths; the element table (text, x, y, width, height, font size, weight, line height, colour token, padding, radius) from `.tree.json`; the token table; the delta; the failing test file's path; the acceptance list. It has no reference to any plan.
- [ ] **Step 2:** Check one packet by hand: every visible string of the mockup is in the element table, and no `#` colour is left without a token. The script exits with an error if either is untrue.

### Task M-4: Gate per Codex task

- [ ] **Step 1:** Read the worker's report; run the task's own tests; one adversarial Sonnet review of the diff with the handoff. Opus instead of Sonnet for the four named reviews.
- [ ] **Step 2:** Fix or return confirmed findings (two rounds at most). Log the result in `delegation-log.md`.

### Task M-5: Integration per release

- [ ] **Step 1:** Merge lanes into `batch/amc-r<n>-int` in table order; renumber migrations if needed; check one head.
- [ ] **Step 2:** Run the API tests Codex could not, then the whole back-end suite once: `cd backend && python -m pytest tests -q -x --ignore=tests/functional_postgres | tail -n 15`. For R3 also `wave-fe-check.sh amc-int test`, `types`, `lint`, `build` (add the line `amc-int) SRC="$WT/unifolio-amc-int/frontend" ;;` to the script).
- [ ] **Step 3:** Merge to `leapswitch-redesign` (R1 and R2 as small direct merges; R3 as one PR, because it adds an Admin page). Update `session.md`, `backend.md`, `database.md`, `log.md`, `DEFERRED_FEATURES.md`.
- [ ] **Step 4:** Tell the owner what is ready. Write the staging guide only when asked. It must include the release's rows from "What the guide must cover".

**What the guide must cover**

| Release | Rows |
|---|---|
| R1 | `OPS_ALERT_EMAIL` set to the three addresses, separated by commas (the reminders use it). Install the new crontab. Migration 0101. Check the India date in the reminder job. Run the holdings job by hand once, before 1 January. Then `status.py` again |
| R2 | New crontab. `SERVER_BROWSER_ENABLED=true` only after the switch-off run looked right. One backup restored into a throw-away database on the VM, never into staging, then dropped |
| R3 | Migration 0102. `COLLECTOR_EXTENSION_ORIGIN`. The 64 MB limit in the Caddyfile. `INTAKE_AUTO_SAVE=false`. Postgres-only tests |

## Owner and manager steps

### Before R1 (read-only, manager's Claude, already asked)
- [ ] `status.py` for 30 Nov and `server_browser_check.py` on the VM. Its result decides which houses R2-9 covers.

### Catch-up N1 to N9 (artifact section 15A), straight after R1 is on staging
- [ ] Follow the artifact's table in order. The 116 files for six houses are in the owner's two ZIPs; Bandhan needs 61 more files (the owner has 16 of 77).
- [ ] Gate: `status.py` shows each house on 30 Nov or a written reason. November scores are not recalculated (owner, 22 Dec).

### Task R3-0: Three browser behaviours, tested with the owner in real Chrome (about 30 minutes)
Do this before any R3 code. Claude writes a throw-away test extension and page in the scratchpad; nothing is committed except the result in `decisions.md`.
- [ ] **1** A download started by a click on a fund house's site is placed in `Downloads/Unifolio/2026-12/HSBC/` by the extension. Try one xlsx, one zip and one pdf.
- [ ] **2** The side panel is given `Downloads/Unifolio` once and reads that file; then again after Chrome is fully closed and opened.
- [ ] **3** The Admin page (staging, HTTPS) does the same without the extension.
- [ ] Decide by this table and write it down:

| Result | Then |
|---|---|
| All pass | Build as planned |
| 1 fails | Files stay in Downloads root; the panel asks for the file with a picker; checklist unchanged |
| 2 fails | Fallback 1 of artifact 7.3: the extension asks for the same address once more. This is a second request to the site, so ask the owner first |
| 3 fails | The Admin page keeps Drop files only; Collect is hidden there. The side panel is unaffected |

### Task R3-8: One full house, end to end (owner with Claude, on staging)
- [ ] Connect the owner's browser. Load ITI (1 file) through the side panel, check, save. Fund page shows the new month after the 06:30 run.
- [ ] Remove it with a reason; the earlier month shows after the next run. Load it again through the Admin page's Collect tab, then once more by dropping the file ("same file" is recognised).
- [ ] Load HSBC (44) with one file left out on purpose, and one October file. Both are named correctly.
- [ ] Revoke the key; the side panel shows "Connect again" at its next request.
- [ ] After a full month in which every house was saved by hand, the owner decides whether to set `INTAKE_AUTO_SAVE=true`.

### January checks
The seven reminders (Task R1-5) go to the three people from the server. The same dates are in the calendar file in the letters folder.

## Coverage

| Artifact | Task |
|---|---|
| F1, F2, F6 | R1-1, R2-1 (F6) |
| F3, F10, F11 | R1-2 |
| F5, F9 | R1-3 |
| F8 | R1-4 |
| F4 | R2-1 |
| F7 | R2-2 |
| Section 5 alerts, DU-9 | R2-3, R2-4 |
| Section 13: expense ratios, gold rate, score hold, restore test | R2-5, R2-6, R2-7, the R2 guide row |
| DU-1, DU-2, DU-5 | R2-8 |
| Section 8A server browser | R2-9 |
| Section 10 tables | R3-1 |
| Section 11 modules, addresses, details | R3-1 to R3-5 |
| Section 7 Collector | R3-0, R3-6, R3-7, U1 to U5 |
| Section 8 Admin page | U1 to U6 |
| Section 12 front end | U1 to U6 |
| Section 15A catch-up, 15B checks | Catch-up above, R1-5 |
| Server-down alert (Q36) | Skipped by the owner |
| Later: Trust, ICICI, Axis, HSBC and Bandhan's 76 per-fund files in the server browser | Not planned here |
