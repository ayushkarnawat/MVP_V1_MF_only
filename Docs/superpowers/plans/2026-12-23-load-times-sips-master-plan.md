# Load Times and Stopped SIPs: Master Implementation Plan (Codex back end, Antigravity front end)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. Claude orchestrates, tests and reviews; Codex builds back-end tasks from handoffs; Antigravity builds front-end tasks from packets and never reads this plan. Read this file, then `2026-12-23-load-times-sips-backend-plan.md` and `2026-12-23-load-times-sips-frontend-packets-plan.md`. Steps use `- [ ]` checkboxes.

**Goal:** Pages, analytics and PDF reports open in seconds with exactly the same data on screen, and a SIP shows as Stopped after three missed payments.

**Architecture:** The app reads prices the daily jobs already saved, solves XIRR with one fast calculator, reads index history once per rebuild and stops rewriting history on every visit. The front end loads less at the start and asks less often. SIP status is worked out from each SIP's own due dates; nothing new is stored for it. One admin page shows the slow parts of each week.

**Tech Stack:** Python 3, FastAPI, SQLAlchemy, Alembic (head 0102), pytest; React, TypeScript, Vite, Vitest; Playwright; Caddy.

**Spec:** `Docs/orchestration/2026-11-17-batch-a4-load-times-investigation-report.html` (v7), both tabs. **It wins over these plans**, except for "Where the plans differ from the artifact" below. Reference kit: `Docs/orchestration/lt-reference/` (read its README).

**Nothing here starts until the owner says so** (plans approved and started 24 Dec). That includes handoffs, packets, lanes and the test round.

## Global Constraints

- **Test first, keep only what helps (owner, 23 Dec).** A fix goes into the app only if (1) all tests pass, (2) the screens show the same data, (3) it is faster than today, even a little. Otherwise the original stays. LT-10 and LT-12 do not aim at speed: kept if they work and nothing gets slower. SIP fixes are judged by right answers.
- **"Faster" means:** both versions run 10 times, in turns, on the same data; the new middle value is lower **and** the new one wins at least 8 of the 10 pairs. No other page may lose by the same rule.
- **Never a wrong number.** Money stays exact `Decimal`. The only allowed difference in any reply is an XIRR beyond 9 decimals.
- **One commit per fix**, message starting `LT-n:` or `SP-n:`, so that a fix can be taken out alone.
- **SIP rule:** Stopped after **3** missed payments; a payment is missed 7 days after its due date.
- **The old XIRR calculator is deleted** once the new one has passed. It is not kept for tests.
- **Copy:** existing wording never changes. New wording is only what the front-end plan lists as approved.
- **PDF look:** exactly as today, except the four lists named in LT-3.
- **Migration:** one, `0103_page_speed`; Claude renumbers at integration if the head has moved (the Rule Radar plan also adds one).
- **"Today"** in jobs and SIP code is the India date.
- **Data:** invented data only. Real CAS statements are never opened or committed.
- **Branches:** nothing is merged into `leapswitch-redesign` until the AMC release (`amc-all-rc1`) is on staging and checked. One combined deploy from the manager's laptop, after everything is built and two Opus reviews are done.
- **Who runs what:** Codex cannot run TestClient tests, Claude does. The manager runs Postgres-only tests; they are listed in the staging guide.

## Review Focus

1. A fund bought today has no saved price: the page must fetch that one fund, not show it as worth nothing (B1).
2. A price arrives for an old month while the member is not looking: the next visit shows it, not tomorrow's (B5).
3. A deploy happens while somebody has the app open: the next click must not end in an empty page (F2).
4. A SIP that skipped two payments and carried on, and a quarterly SIP between payments, stay active everywhere, including the Journal (S1, S2).
5. Two people sign in one after the other in the same browser tab: the second is asked for Gold consent again (F1).

## Where the plans differ from the artifact

| Artifact says | Code says | Plan does |
|---|---|---|
| Codex builds the PDF changes (LT-3) | They are React files and pictures only | Antigravity builds them: Codex is the back-end worker, Antigravity the front-end worker (owner, 23 Dec) |
| Top Fund Pairs prints a box with a bar per entry | `TopPairs.tsx` already prints a table, one line per pair, at most 15 pairs | It only gets the shorter names and the new line. Top Holdings by Fund changes as described |
| Only the ring logo is too large for the PDF | `print/logos/logo-transparent.png` is 2,037 px wide, and the new size test would refuse it | It is resized to 1,000 px too (cover and document pages) |
| `benchmark.py` calls a new helper (LT-4) | Remembering inside `get_index_level_on_or_before` needs no change in `benchmark.py`, and it can be emptied when new index rows are saved during the rebuild | Done that way |
| Statement uploads save their time when they end (LT-12) | The upload is one request, `POST /imports/parse`, which is timed anyway | No second timer. The clock starts when the file has arrived, so a slow connection does not count |
| "Average, week before", also for "Last 4 weeks" | Not defined | Always the seven days before the first day shown |
| Lab results for LT-1 | The lab never downloaded any price | The build downloads a fund that has none, so LT-1 is timed again with the final rule |

## Tasks, lanes and order

**Seven lanes can run at the same time: 3 Codex and 4 Antigravity (owner, 24 Dec).** "Run" means one prompt to a worker.

| Phase | Who | What | Runs | Needs |
|---|---|---|---|---|
| 0 Prepare | Claude, Codex 1 | M-1 script and rules, M-2 synthetic files, B0 measuring script | 1 Codex | the owner's "start" |
| 1 Test round | Claude | **M-3.** One table for the owner: fix, today, with the fix, keep or not | none | phase 0 |
| 2 Build, wave 1 | Codex 1 / 2 / 3 | B1 + B3 / B2 / B6 | 3 Codex | the owner has seen the table |
| | Antigravity 1 / 2 / 3 / 5 | F1 / F2 / F3 / F5 | 4 Antigravity | same; F1 and F3 build against frozen payloads |
| | Claude | M-4 Caddy settings (LT-7) | none | same |
| 3 Build, wave 2 | Codex 1 / 3 | S1 + S2 / B4 + B5 | 2 Codex | B1 merged into `batch/lt-int` (both change `investment_withdrawal.py`) |
| | Antigravity 4 (`ag-lt-4`) | F4 (SIP screens) | 1 Antigravity | frozen payload only |
| 4 Put together | Claude | M-5 steps 1 and 2: merge, all tests, measure again | none | all kept tasks; the owner's yes to PDF lists 3 and 4 |
| 5 Final reviews | Claude | M-5 steps 3 to 6: Opus review 1, fixes, Opus review 2, fixes, tag | none | phase 4 |
| 6 Staging | Claude, manager | M-6: guide and prompt; one deploy from the manager's laptop | none | phase 5; to deploy: AMC on staging and checked |

**Runs:** Codex 6 and Antigravity 5, so 11 in all, plus corrections (two at most each). A task whose fix fails the test round is skipped, and its run is saved.

No two tasks running at the same time share a file. Lanes: `C:\Users\Dell\lanes\unifolio-lt-c1` to `-c3` on `batch/lt-c1` to `batch/lt-c3`; `C:\Users\Dell\ag-lt-1`, `-2`, `-3`, `-5` on `ag/lt-f1`, `-f2`, `-f3`, `-f5`; F4 has its own folder `ag-lt-4` on `ag/lt-f4` (24 Dec: `ag-lt-2` still had F2); integration `C:\Users\Dell\lanes\unifolio-lt-int` on `batch/lt-int`, cut from `origin/leapswitch-redesign`.

## Token budget rules

The owner's usage must last through execution. These are rules, not advice.

1. **One orchestrator session, no exploratory subagents.** The plans hold every file and name found so far. Look up only what a task marks "check first".
2. **Handoffs and packets are cut by script** (M-1). Claude never retypes a task. A handoff adds at most 10 lines: folder, branch, base, answers to "check first".
3. **Never read back a generated packet;** the script's own check says whether it is complete.
4. **Reviews read the diff and the task only.** One Sonnet review per Codex run; Claude looks at front-end pictures once per packet. **Two** Opus reviews in the whole program, both at the end (M-5, owner 24 Dec): the first reads the whole build, the second the fixes and what they touch.
5. **Quiet commands:** `-q | tail -n 15`, `git diff --stat` first, no whole file over 200 lines.
6. **Worker reports: 10 lines at most, in one code block.**
7. **Two correction rounds at most;** then Claude fixes the rest directly.
8. **Do not repeat what is proven.** The test round reuses `lt-reference/`; no new lab, no new pictures except where a task asks for one.
9. **Stop points:** after every phase everything is committed and `session.md` says what is next. If usage is low, stop there, never inside a phase's task.

## Contracts (frozen; both workers build against these)

```jsonc
// LT-5: GET /household/aggregate/portfolio-summary gets one field. null for a single member's summary.
"member_totals": [{ "id": "<member uuid>", "value": "11001573.00" }]   // same members, same order as "members"

// SP-4: each row of GET …/sips/monthly gets one field, false by default
"expected": true

// LT-12: GET /admin/api/page-speed?week=this|last|4   (permission system.view)
{ "week": "this", "from": "2026-12-21", "to": "2026-12-27",
  "slow_parts": 6, "total_parts": 74, "slow_requests": 25, "total_requests": 9412,
  "slowest": { "part": "Full report", "average_ms": 112000 },            // null when nothing is recorded
  "rows": [ { "key": "job:pdf_full", "page": "PDF reports", "part": "Full report",
              "average_ms": 112000, "max_ms": 211000, "slow": 6, "count": 9,
              "previous_average_ms": 108000 } ] }                         // null when the week before has none
```
`rows` is sorted by `average_ms`, largest first, then by `key`. A week is Monday to Sunday, India time. `4` is this week and the three before it.

---

### Task M-1: Cutting script and worker rules (Claude, 10 minutes)

**Files:** Create `Docs/orchestration/lt-packets/cut.py`, `Docs/orchestration/2026-12-23-lt-common-rules-codex.md`.

- [x] **Step 1:** `cut.py <ID> [--lane <folder>] [--branch <name>] [--note <file>]`. Reads the plan that has the heading `### Task <ID>:` or `## Packet <ID>:`, takes the text up to the next heading of the same level, and writes `lt-packets/<ID>.md` in this order: lane lines, note, that plan's "Global Constraints", the section, then every file named in a line `**Attach:** path, path` inside a code block (pictures are listed by path). It exits with an error if the heading or an attached file is missing. `--copy` also copies the packet and its pictures into the lane folder, under the same path.
- [ ] **Step 2:** Codex rules: copy `2026-12-22-amc-common-rules-codex.md` with three changes: base head `0102`; drop the lines about fund houses' sites and disclosure files; add "The reference kit shows an idea, not the code to paste. Write it as the task says, with tests."
- [ ] **Step 3:** `python cut.py B1 && python cut.py F3`; expect two files, each with its attachments. Commit `lt: cutting script and Codex rules`.

### Task M-2: Synthetic SIP files (Claude, 15 minutes)

**Files:** Create `Docs/CAS Files/synthetic/gen_sips.py` (from `lt-reference/sip/gen.py`, output `pdfs/sips/`), the 33 PDFs, `pdfs/sips/expected.json`; `Docs/CAS Files/synthetic/gen_load_family.py` with two more files: a statement with 3,500 transactions in 45 funds, and a family of six with a hidden duplicate member.

- [x] **Step 1:** Generate in a throw-away folder in WSL, copy the PDFs in, all with the password of the other synthetic files.
- [x] **Step 2:** Write `expected.json` **by hand from the table in Task S1**, never from the code's output.
- [x] **Step 3:** Commit `synthetic: 28 SIP cases and two load-time files`.

### Task M-3: The test round (Claude; the owner decides on its table)

Nothing in the project changes. Everything runs in `~/lt-harness` in WSL from `lt-reference/`.

- [ ] **Step 1: Two servers side by side,** today's code and today's code with one fix. `measure_pages.py` (B0) runs both, 10 times in turns.
- [ ] **Step 2: Each fix alone, then in build order on top of the ones already kept:** LT-2, LT-1, LT-4, LT-6, LT-5. What is still open for each: LT-1 its own share, with the final rule (a fund without a price is downloaded); LT-2 old against new on every case named in Task B2; LT-5 with and without, after LT-2.
- [ ] **Step 3: Front end, with `cap*.py`:** LT-8 time until the login button works, code split / logos / login picture each alone, 10 Mbit a second; LT-9 time until the Overview tab is complete, at normal speed and with a CPU four times slower; LT-11 time until Gold is complete on the second visit; LT-10 a normal rebuild must appear no more than 15 seconds later than today.

> **Result of the test round (24 Dec):** keep LT-1 to LT-7, LT-8 logos, LT-10 (rhythm changed), LT-11; LT-12 is judged on its branch. Not built: LT-9 and the LT-8 login picture. LT-8 code split: only the three print pages are split off (login 0.86 to 0.71 s, Explore unchanged); splitting the phone app too is not built, because it made the Explore fund page slower. LT-7 passed 35 checks with real Caddy 2.11.9. Numbers: artifact section 4.

- [ ] **Step 4: LT-3:** one full family report, all 24 sections, today, with the small logos, and with the two finished lists. Also note the fund names of the QA household, so that `shortFundName` (F5) covers the real endings.
- [ ] **Step 5: LT-7:** Caddy on the laptop in front of the lab, with today's file and the new one (Task M-4): time of the analytics reply at 10 Mbit a second; compression and long-kept files judged separately.
- [ ] **Step 6: Same data:** `measure_pages.py --same` compares every reply; `cmp.py` compares the page text of Overview, Portfolio, Explore fund page and Gold.
- [ ] **Step 7:** Write the results into section 4 of the artifact ("Where each fix stands today": the state becomes **Keep** or **Keep the original**, with the numbers) and into `decisions.md`. Send the owner one table. LT-12, Top Holdings by Fund and the rest that has no prototype are judged on their own branch before the merge, by the same rule.
- [ ] **Step 8:** Stop the lab's programs and remove `~/lt-harness`.

### Task M-4: Compression and long-kept files, LT-7 (Claude)

**Files:** Modify `deploy/leapswitch/Caddyfile`. Test `deploy/leapswitch/test_caddyfile.sh` (Caddy in Docker with a stub API and two small static folders).

- [ ] **Step 1: Checks that fail today:** a JSON reply from the API site has `Content-Encoding: zstd` or `gzip` and is equal after unpacking; a PDF download is byte for byte the same; `/assets/<existing file>` has `Cache-Control: public, max-age=31536000, immutable`; `/assets/missing.js` answers 404 without that header, on all three static sites; `/`, `/admin.html` and a deep link such as `/portfolio` answer 200 with `no-cache`.
- [ ] **Step 2: Change:** `encode zstd gzip` in the API site and in the three static sites (they have `encode gzip` today). A snippet `(immutable_assets)`, imported by the three static sites: `handle /assets/*` with `file_server` and no `try_files`, and the long header only when the file exists (`file` matcher); the existing `try_files … file_server` moves into a second `handle`. The admin site keeps `/admin/api/*` first.
- [ ] **Step 3:** `caddy validate`, run the checks, commit `LT-7: compress replies, keep hashed files, 404 for missing ones`. If only one half passed the test round, only that half is committed.

### Task M-5: Integration and the two Opus reviews (Claude)

- [ ] **Step 1:** Merge each lane into `batch/lt-int` as it passes. Order: B1, B3, B2, B4, B5, B6, S1, S2, then F1 to F5 and M-4. After B3 and B6 are both in, Claude adds the timing of the analytics rebuild (B6, step 3) to `recompute_household_analytics`, with its test. After each merge run the touched tests; after the last, the full back-end and front-end suites, split over parallel runs.
- [ ] **Step 2:** Run the whole measurement once more on `batch/lt-int`, and the 28 SIP cases through the real import.
- [ ] **Step 3: Opus review 1, the whole build.** Reads the full diff against `leapswitch-redesign` and the Review Focus lists of the three plans. Three questions first: is any number different; can a page show an old price without its date; can a running SIP be called Stopped?
- [ ] **Step 4:** Fix the findings, each with a test. Findings that are not fixed are listed for the owner with the reason, and in `decisions.md`.
- [ ] **Step 5: Opus review 2.** Reads the fixes, everything they touch, and checks that each finding of review 1 is really closed. Fix what it finds. If it finds something serious, tell the owner before going on.
- [ ] **Step 6:** Full suites and the measurement of the pages touched by the fixes once more. Tag `lt-sips-rc1`. PRD-03 FR-6 gets the new SIP rule; `backend.md`, `database.md`, `log.md`, `session.md` are updated.

### Task M-6: Staging, one deploy on the manager's laptop

The owner has given the word for the guide in advance (24 Dec): it is written once M-5 is complete, without asking again.

- [ ] **Step 1: Claude writes the staging guide,** `Docs/orchestration/<date>-lt-sips-staging-guide.md`, for the manager's Claude: exact tag, one command at a time, what each must answer, when to stop, and the way back. In this order:
  1. Check that staging runs the AMC release and that it was checked. If not, stop.
  2. Backup, then the "before" numbers with today's version: `measure_pages.py`, one full PDF, the SIP list of the QA household, the number of folios with an empty `last_seen_as_of` (if there are any, `scripts/backfill_source_layer.py --apply`).
  3. The Postgres-only tests.
  4. Back end with migration `0103_page_speed`, then the front ends, then the Caddyfile.
  5. The "after" numbers: the same measurements, three full PDFs in a row, the SIP list again.
  6. A report in one code block, which the owner sends back.
- [ ] **Step 2:** Commit and push the guide, then give the owner **one prompt for the manager's Claude**: folder, branch, tag, path of the guide, what it may not do, the report wanted.
- [ ] **Step 3:** When AMC is on staging and checked, merge `batch/lt-int` into `leapswitch-redesign`. If anything had to be merged by hand, run the full suites again and move on with a new tag, in the guide and the prompt too. Only then does the owner send the prompt.
- [ ] **Step 4:** From the manager's report, fill the "after" column of section 9 and explain every difference in the SIP list. **A fix that brings nothing here is taken out again,** with its numbers shown to the owner.
- [ ] **Step 5:** If a full report takes a minute or less, change `EXPORT_LONG_NOTE` in `frontend/src/features/export/useExportJob.ts` to the approved sentence: "A full report with all 24 sections can take up to a minute. You can keep using Unifolio; it will be ready to download here."
- [ ] **Step 6:** After one week, look at the Page speed page and bring the owner the top of the list.
