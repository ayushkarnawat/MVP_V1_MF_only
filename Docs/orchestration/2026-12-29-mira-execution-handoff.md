# Mira AI: handoff to the building chat

Written 29 December 2026. Planning is finished and **nothing is built yet**. The planning chat stopped just before run 0a. This file holds what that chat knew and the plans do not say.

## Start here

1. Read `Docs/superpowers/plans/2026-12-29-mira-master-plan.md` whole. It decides everything: rules, runs, contracts.
2. Read task T1 to T3 in `2026-12-29-mira-training-and-staging-plan.md`. Read other tasks only when their run comes.
3. Read the usage meter (5-hour and weekly) and tell the owner the two numbers.
4. Do run 0a in this order: **T1 → give the owner the wave 1 prompts → T2 → T3.** Wave 1 needs only T1, so Codex and Antigravity can work while Claude draws and writes.

Do not reopen the planning, add ideas, or rewrite the plans. If a plan contradicts the code, stop that part and say so.

## Where things are

| What | Where |
|---|---|
| Six plans | `Docs/superpowers/plans/2026-12-29-mira-*-plan.md` |
| The approved plan page, version 20 | `Docs/orchestration/2026-12-26-mira-ai-plan-v2.html` (2.3 MB with pictures inside: never print it). Live: "Mira AI Plan", https://claude.ai/artifact/YGzcLab6KxDZFKREfAWhP6 |
| The approved look | `Docs/orchestration/mira-reference/` (start with its README) |
| Packet cutter | `Docs/orchestration/lt-packets/cut.py --plan mira`; packets land in `Docs/orchestration/mira-packets/` |
| The 300 tested questions, scores | `Docs/orchestration/2026-12-29-mira-accuracy-test/`. **Never for Codex or Antigravity, never for training** |
| Where practice questions and voices come from | `Docs/orchestration/2026-12-29-mira-training-data-sources.md`, **on this laptop only**, not in git |
| Both speed test prompts | `Docs/orchestration/2026-12-29-mira-speed-test*-prompt.txt`, on this laptop only. Both tests are done |

Text of the plan page, when a task needs a detail (writes about 200 KB; search it, do not print it):

```bash
python -X utf8 -I -c "
import sys,html.parser as h
class P(h.HTMLParser):
    o=[];k=0
    def handle_starttag(s,t,a): s.k+=t in('script','style')
    def handle_endtag(s,t):
        s.k-=t in('script','style')
        if t in('p','li','tr','h1','h2','h3','h4','div','summary'): s.o.append('\n')
        if t in('td','th'): s.o.append(' | ')
    def handle_data(s,d):
        if not s.k: s.o.append(d)
p=P();p.feed(open(sys.argv[1],encoding='utf-8').read());open(sys.argv[2],'w',encoding='utf-8').write('\n'.join(x for x in (' '.join(l.split()) for l in ''.join(p.o).split('\n')) if x))
" Docs/orchestration/2026-12-26-mira-ai-plan-v2.html "<your scratchpad>/mira-plan.txt"
```

## Who works, and how

- **The owner carries every prompt and report by hand** between this chat and Codex or Antigravity. Up to nine lanes at once: five Codex, four Antigravity.
- Claude cuts packets, prepares lanes, runs tests, reviews, commits and merges. Codex: back end. Antigravity: all screens, file tools only. Claude Opus 5.6 on high: T-tasks. One Sonnet review per run. Opus for the final review of each wave.
- Codex out of quota: Antigravity takes the packet, then Claude. See the memory note on worker fallback.

**Every prompt to the owner has, above the code block:** worker, folder to open (full Windows path), branch, new or existing folder, new or same chat. Inside it: what to read in order, the folder and branch, the limits, and "reply with a report of at most 10 lines, all inside ONE fenced code block". Give prompts for every free lane that can start, without being asked, and say which reports are still owed.

## Preparing a lane (before its prompt goes out)

1. **A fresh clone per lane** from the repo folder, on its branch, with `origin` set to GitHub. Check `git log -1` equals the head of `leapswitch-redesign`.
2. **Hide the tested questions** in every Codex and Antigravity clone. In Git Bash, inside the clone. (Tried on a small test repo: the folder is gone from disk and a later commit does not delete it.)

```bash
MSYS_NO_PATHCONV=1 git sparse-checkout set --no-cone '/*' '!/Docs/orchestration/2026-12-29-mira-accuracy-test/'
ls Docs/orchestration/2026-12-29-mira-accuracy-test   # must say: No such file or directory
```

3. Create `backend/pytest_tmp` in Codex lanes.
4. Cut the packet with `--copy`, commit it inside the lane, and check the file is there and not empty.
5. **Codex lanes: run one existing test in Codex's own sandbox first**, with network off and on (two accounts are in use). `codex.exe` is under `(Get-AppxPackage OpenAI.Codex).InstallLocation`, `app\resources\codex.exe`. From the lane's `backend`:
   `codex.exe sandbox -c 'sandbox_mode="workspace-write"' -c sandbox_workspace_write.network_access=false powershell -NoProfile -Command 'python -m pytest <file> -q -p no:cacheprovider --basetemp=pytest_tmp/$(Get-Random)'`
6. Search existing tests for the rule a task changes and list the new values in the run note (`--note`).

Codex cannot run API (TestClient) or Postgres tests: Claude runs the first, the manager's Claude the second. Screens are checked in WSL with `Docs/orchestration/wave-fe-check.sh`.

## Where wave 1 stands (29 December 2026, evening)

Both workers had been started twice in the same folder, and the two chats damaged each other's files. Claude repaired both. **One chat per folder: close the old one before a new one starts.**

| Run | State |
|---|---|
| 1a, task A1 | Merged. 21 tables, migrations 0105 to 0110, consents, flags, `mira_explainer` and `mira_receipt` allowed. The Postgres tests (`test_mira_migrations_up_and_down_postgres`, `test_account_deletion_leaves_no_mira_row`) have not run: no Postgres on this laptop. They belong in the staging guide |
| 1a, tasks A2 and A3 | Merged after one Sonnet review. Claude fixed its findings and Codex's three open points: `portfolio.total_value` (Home's own function, moved to `home/context.py`), `mira_receipt` in the Vault, the setting `mira.packs_off` |
| 1f | Merged, `m1` to `m9` exact, Hindi replies of `m4`, `j4`, `n5` in Hindi script |
| Wave 2 screens 2f, 2g, 2h (F3, F4, F5) | Merged after three reviews. The live part of the 1,000 lives view was written again by Claude: it takes everything from the server. New in the contract: `GET /lives/setup`, `POST /goals/read`, `Do` of the kind `draft`, reaction `undo`. Note `3b.md` tells Codex |
| Wave 2 screen 2i (F6, F10) | Merged with 2i2 |
| Wave 2 back end (2a to 2e) | Packets cut, folders a to e brought up to date, prompts given to the owner. Workers list missing words; Claude writes them in `templates/working.py` at each merge |
| 2a (A4) and 2b (A5, A6) | Merged after one review each (21 and 18 findings), dormant until A7. `take_turn`, 144 new words by Claude. Corrections: **`2a2.md` and `2b2.md`**, both ready, folders a and b up to date. They come before all other Codex runs, because wave 3 needs them. Claude joins `Understood.pressure` to `guard.pressure` in `compose.py` when both are back |
| 2c (B1, B2, B4) | B1 merged, with six faults fixed by Claude. B2 and the rest of B4 are run 2c2 (`2c2.md`, both open points decided). It starts when a Codex place is free |
| **Codex places** | **At most three Codex chats at a time (owner, 29 December).** Give the next prompt only when fewer than three run, and bring that folder up to date first |
| **Back end for Antigravity** (30 December) | Codex has three places and Antigravity has no screens left, so the owner's fallback order applies: Antigravity (Sonnet 5.5) builds back-end tasks that nothing else waits for. Rules: `mira-reference/common-rules-antigravity-backend.md`; file tools only, Claude runs all tests. Out: **3e** (C6, C8) in `ag-mira-1`, **4d** (C9, five charts) in `ag-mira-2`, **4e** (C10) in `ag-mira-3`. **3d** (C3, C5) in `ag-mira-4` |
| 2d (C1, C2) | Merged after one review (16 findings); nothing calls it while Mira is off, but `DELETE /gold/holdings/{id}` and `DELETE /real-estate/properties/{id}` are live. Corrections: **`2d2.md`**, Codex, folder d. Then Claude adds the line of `mira_jobs_expire`. Not run: `functional_postgres/test_mira_jobs_pg.py` (staging guide) |
| T4 step 3, practice set | **Done 30 December**, `C:\Users\Dell\mira-data\`: 4,413 practice and 300 tuning rows, checked against the exam (none the same, one at 0.65 or closer). Only 489 practice rows are from real people: say so with every score. **The 200-row check is done** (owner's choice: two fresh Claude readers, no person): 197 the same, 1 wrong, 2 unclear, those 3 removed; 21 `will_not_do` rows added, now 4,431. The readers and the author are the same family of model, so this shows clear rules, not that people would agree. T5 can start once 2e2 is merged |
| 2e (A9, C7, A13) | Merged after one review (18 findings), dormant. The corrections are now two Antigravity runs, `5a.md` (Explore, assets, records, explain) and `5b.md` (month, training tools, Admin search box). `2e2.md` is replaced by them: do not start it |
| 2c2 (B2, rest of B4) | Merged after one review (15 findings), dormant. The corrections are Part 1 of **`3c.md`** (Part 1, B3, B7), ready in folder c |
| 3e (C6, C8), 4d (C9), 4e (C10), 3d (C3, C5) | **Finished:** the four correction runs 3e2, 4d2, 4e2, 3d2 are merged, checked point by point by two Sonnet readers, and Claude made the last repairs. Dormant. Left for Claude after 2d2: connect `sorter.choose_kind` in `api/mira/jobs.py` (the screen sends no `kind`); a finished job drops its fields and blocks; file bytes stay out of the part that is polled. Voice: the image has never been built, and a woman's voice must be chosen by ear (`MIRA_SPEAK_SID`); until then Mira does not speak from the server |
| **Wave 3 and 4 back end moved to Antigravity** (30 December) | Tasks that wait for nothing: **4a (A10, A11) folder 1, 4b (A12) folder 2, 3b (B5, B6) folder 3, 4f (C4) folder 4.** Migration 0111 (two kinds of notice) is in. After 4b Claude adds the line for `mira_nightly` at 01:45 IST |
| 2a2 (A4) | Merged. Claude finished the two open points: money in and out reads stored data only and counts like the page; `costs.regular_vs_direct` is built. "Missed SIP" no longer says "no SIP" when nothing was missed, and a sold fund neither blocks nor adds to it |
| 2b2 (A5, A6) | Merged in two parts, one review (13 findings on understanding). Rest in **`2b3.md`** |
| 2d2 (C1, C2) | Merged after one review (12 findings), all but two repaired by Claude. **Open for the owner:** the import page asks for a tick ("authorised to share this statement") before every file; the Mira job does not yet. Left: a gold split confirmed in Admin counts as the person's own change and blocks an Undo (rare). `POST /mira/jobs` without a `kind` sorts the files itself. Clean-up of waiting jobs is in the crontab and the catalog |
| 4a, 4b, 3b, 4f and their corrections 4a2, 4b2, 3b2, 4f2 (Antigravity) | **Merged 31 December**, dormant. Three reviews found 34 more faults (17 in "just say it", 6 in watches, memory and pages, 11 in goals and lives); Claude fixed them, each with a test. `mira-nightly` is in the crontab (01:45). Quotes: `SkillResult.quotes`, shown letter for letter, never kept |
| 5a (A9), 5b (C7, A13, A10), 4c (B8), 4g (B9) | **Merged 31 December**, dormant. Three reviews, 51 findings. 5b is finished (Claude), except the payments sheet, whose shape did not fit the screen. Corrections, Antigravity, all at the same time: **`5a2.md`** folder 1, **`4c2a.md`** folder 2 (worth a look, replay, payments sheet), **`4c2b.md`** folder 3 (buy, stop), **`4g2.md`** folder 4 (free conversation). Hidden test for 4g2: the reviewer's 122 replies stay with Claude |
| 5a2, 4c2a, 4c2b, 4g2 | **Merged 31 December**, dormant, finished by Claude. Unseen replies kept as `test_talk_unseen.py` |
| T5, the checker | **Trained three times; the third used 690 more real questions (31 December).** Kept: `C:\Users\Dell\mira-data\checker\` (279 MB, SHA-256 starts `8dadaa7f90168df1`, version 3, 5,727 practice rows, 1,179 from people, temperature 0.52). Tuning (400 questions): answers 74%, 95.3% of those right. New test of 287 real questions: 90.9% right when it answers (version 2: 76.0%), asks 19.5%. Old exam, third look: 92.1%, asks 27.8%. The 95% mark is still missed. Gate 2 is for the checker **with Gemma**, on the server. If the pair misses there: the stricter setting (0.97, temperature 0.69) so that Gemma gets more, then real questions of the testers. Upload to a private release needs the owner's yes. The lawyer's answer on the public set is open. Step 5 (voice clips) not started |
| 6a, 6b, 6c, 6d (T6 step 2) | **Merged 31 December.** Eight scripts in `backend/tests/mira_checks/`, one line each, all passing. Run: `python -m pytest tests/mira_checks/check_<name>.py -s`. Pairs 40 and pop-up 60 added by Claude the same day (`check_pairs.py`, `check_popup.py`). Left: circle (testers, on staging), the replay on staging data |
| For Claude after 3a2 | **Done 31 December.** Conversation repaired (ten faults); `asked_inputs.py` reads the fund, company, sector, category, term or paper a question names or asks for it; Mira's own checked words (`talk/converse.py::own_words`, flag `mira_model` plus an approved file) come after the figures, at most 6 seconds; suggestions (`advise.py`, flag `mira_suggestions`) and Explore's sorted list (everyone) answer in the conversation. Open: should "my" mean only the person while the whole family is on screen (owner) |
| 3a (A7, A8), 2b3, 3c (B3, B7) | **Merged 31 December**, dormant. Three reviews, 41 findings. 2b3 is finished (Claude). "The other you" is connected to the answers; Mira asks for the statement permission once. Corrections: **`3a2.md`** (folder a) and **`3c2.md`** (folder c), prompts given on 31 December |
| Order of the Codex places | 3c3 was the last Codex run in the plan: **merged 31 December**, all places are free. Eight faults left in it were repaired by Claude. 3a2 and 3c2 merged 31 December. Words: lists one to sixteen approved. **First Opus review of the whole build started 31 December** at `fdb61ee20` |
| First Opus review of the whole build | **Finished 31 December** at `fdb61ee20`: five reviewers, 74 points, 20 serious, **none repaired yet**. Packets, each with its whole report: **`7a.md`** conversation (Codex, folder a; its prompt goes out when one of the three other Codex runs is back, never more than three), **`7b.md`** figures (Codex, folder b), **`7c.md`** tasks and papers (Codex, folder d), **`7d.md`** data, admin, server (Codex, folder e), **`7e.md`** screens (Antigravity, `ag-mira-1`) |
| 7e, the screens | **Back and merged 31 December.** Read whole by Claude, no separate reviewer. Four gaps repaired: files shared while nobody was signed in are dropped, "1,000 lives" and the card on Home have an error guard, the approved picture-check screen has its yellow cell again, editing a goal cannot be lost. Its server side is still to be built (next row, point 5). New words: "New chat" / "नई बातचीत" (list 17) |
| The checker file, how it reaches the server | **Not uploaded.** The owner agreed on 31 December to a *private* release, but the GitHub repository is **public** (checked 31 December, readable without sign-in), so a release there would be public too. **The owner's choice, 31 December: by USB or Drive**, steps and fingerprints in `2026-12-31-mira-checker-hand-over.md`. No GitHub release. The staging guide starts from `C:\mira-checker` on the manager's laptop. Files: `C:\Users\Dell\mira-data\checker\`, fingerprint in the T5 row |
| 7b, 7b2, 7c, 7d: state on 1 January 2027 | **7b, 7b2 and 7d are checked, repaired and merged to `leapswitch-redesign`**, with Claude's own parts. 7b2: one review, no serious finding, 1 medium and 3 low; three repaired (a new family clash is told right after another pop-up, the later check is not blocked by funds without a twin, the "couldn't check" sentence is not counted as a finding). Left as is: the holdings mark does not see two payments of one person swapping amounts, or a changed date, because no screen edits a payment in place. 7c came in with 7c2 on 2 January, see its row below. All lanes are free, no task |
| 7a, the conversation | **Checked, repaired and merged to `leapswitch-redesign` on 1 January 2027**, alone, without 7b, 7c and 7d. One review: 4 serious, 5 medium, 1 low, all repaired by Claude. The largest: an ordinary word before ka/ki/ke counted as an unknown person, so 22 to 26% of the Hindi and Hinglish practice questions ended in "not found"; now about 2% by mistake on questions not used for the list (`ordinary_words.py`, `_OWNED` in `resolve.py`; counting script `C:\Users\Dell\mira-data\names`). Two schema tests stay red on `leapswitch-redesign` until 7c comes (screen types of 7e are ahead of the server). `fix/mira-w5` holds 7a too. Lanes a, c and e are free, no task |
| 7c and 7c2, tasks and papers | **Checked, repaired and merged to `leapswitch-redesign` on 2 January 2027.** One review of 7c2 (`81fda1f67`): 5 serious, 2 medium, 3 low, all ten repaired by Claude with tests seen red first (`tests/services/mira/test_7c2_review.py`). The serious ones: most one-time codes were shown, "kar do" was read as the number 2, parts of a weight were dropped, a price per gram was saved as the total, different promises counted as the same. All Mira groups, the routes and the ten check scripts pass. Not run: the Postgres lock test (`test_mira_job_locks_pg.py`, `test_mira_jobs_pg.py`), which belongs to staging. Known limit: each running task holds one extra database connection. |
| Security review of the whole build | **Done and repaired on 2 January 2027** (390 files since `8efdd362`, two readers). One high: Mira read a Vault that was on hold after a change of the family's head. Two medium: the new head inherited the old head's Mira chats and permissions; gold and property tasks skipped the asset permission and the switch. Repaired by Claude, tests seen red first (`tests/services/mira/test_security_review.py`). No way into another account's data was found. Only read, not tried on a running app. Left: complete front-end and back-end test runs, the record files. Note: between 00:00 and 05:30 in India 21 Vault withdrawal tests fail on this laptop, also without Mira; with `TZ=UTC0` they pass |
| Claude's own part (row below) | **Done** in `12a2ea80b`: points 1 to 5, except that a picture with more than 200 lines is still refused by the order check. Tests: all ten Mira groups (one test of 7b waits for 7b2), routes, admin, scripts. `test_snapshot_script...[False]` fails on Windows only (path form), also before this work |
| For Claude after 7a to 7e | (1) `advise.py`: ranges, spaced digits, number words, "10 thousand crore": read right or ask (`7a.md` point 5). (2) `skills/assets.py`: with the gold or property switch off say that this section is not available, not that Mira is off (`7a.md` point 15). (3) `numbers.py` `_COUNT`: महीनों, हफ्तों, mahino, hafton. (4) `reactions.py`: a repeated tap must not spoil Undo (`7b.md` point 10). (5) The server side of the contracts in `7e.md`: `open_cells` in check tables, `GET /mira/kept`, `POST /mira/order-check` answers `not_found` when the picture is no order, one goal for a repeated `new-` id, more picture lines than 200. (6) New words go to list 17. Then one check of each run, all tests, merge. No second Opus review (owner, 31 December). `GET /mira/kept`: `data` is true when saved chats or memories exist, because "delete everything" on that screen deletes exactly those |
| Staging guide | **Written 2 January 2027 on the owner's word:** `2027-01-02-staging-deploy-guide-mira.md`, tag `mira-rc1`. Found while writing it and repaired: no code put the six consent texts into Admin, so nobody could have said yes; the language model had no size limit for its text and no fixed version; `mira-model.sh` failed on an older Docker Compose; the web server would have held the live steps back. New: `app/scripts/mira_exam.py` |
| For the staging guide, found by the review | `python -m app.scripts.mira_library` loads the approved explainers (made in 7d); after a rollback the old code may not read the `mira` consent rows; `MIRA_MODELS_DIR` and `MIRA_SPEAK_SID` in `.env` |
| Wave 2, T4 | **Locked on 30 December 2026, version 1:** `C:\Users\Dell\mira-exam\mira-exam-v1.jsonl`, fingerprint in `LOCKED.txt`. 1,000 rows: 909 by Claude (700 + 209), 91 public. The right answers are Claude's proposals, accepted on the owner's word, **not checked row by row by the owner or the manager**. Say so whenever a score is given, and give three scores: first batch, second batch, public (the most honest). 15 rows have two right answers (`also_right`). Never train on any row (`work\used-in-exam.txt`). `sips.find_transaction` has 14 rows, not 15. Next: the practice set (T4 step 3) |
| Wave 3 screens 3f (F7, F8), 3g (F9), 3h (F11) and 2i2 | Joined and merged (Mira is off by its flag). Screens exact but for the few in "Known differences". Claude finished circle and pointer (2i2). 3f2, 3g2 and 3h2 came back and are merged after one review each; Claude made the last repairs |
| Wave 3 screen 3i (F12) | Merged after one review, repaired by Claude. **All twelve front-end packets (F1 to F12) are built. Antigravity has no packet left** |

**Left over from 1f, for a later run**
1. Done: "Save as PDF" waits for the report job and gives the file. Not yet tried with a real server.
2. Done: on the phone, permission and Mira's settings open inside Mira, and "Open …" goes to the four screens the phone has.
3. `TurnIn.sliders` is new in the contract: A7 must read it.
4. Done: all twelve card names are on their pages.
5. `types.ts` holds only names that `schemas.py` has too (a back-end test compares them). At each screen merge, move names the server does not have to `uiTypes.ts` or the feature's own API file.

**Known differences, screens (29 December)**
- `live-circle-*`: one percentage stands 8 px too far left. `j6`: two amounts are 4 px narrower. `n6`: small text in the drawn phone, which is only in the picture. `live-lang-*`: a browser's own select box, only in the picture; the app uses the menu of `j12`.
- `gallery-check.sh` with three browsers can measure before the fonts are there (all widths a few pixels less). Run such a screen again before believing it.

**Before staging:** `backend/tests/api/test_fund_page_golden.py` runs longer than 45 seconds on this laptop, with and without Mira (30 December). Find out why, or run it with a long limit.

**At the next merges**
- 2e (C7): the button "Add a payment" must be sent as `{ kind: "focus" }`.
- Notes `3d.md` and `3e.md` hold what the finished screens expect from C3, C5, C6 and C8.

**Prepared for later (29 December, evening)**
- Codex folders `unifolio-mira-b` to `-e` exist, exam hidden, tested in Codex's own sandbox with the network off and on. Before their prompts go out: fetch, merge `leapswitch-redesign`, cut the packet.
- Notes `3f.md` to `3i.md` for wave 3's screens are checked against the code. 3h and 3i need only 1f and can start as soon as an Antigravity folder is free. 3f and 3g wait for 2h.
- Note `4a.md` holds the two Admin permissions, so 3i can be cut once `mira.view` is in the front end's list of permissions.
- **Picture reader: works, tried in Chrome on 24 made-up pictures (29 December).** English 60 of 60 lines, every amount and date right, no request outside our site. 1 to 2 seconds a picture on the owner's laptop, 6 for the first. Hindi: numbers right, but a word can lose a vowel sign ("राशि" read as "राश"), so names from Hindi pictures need the person's look.
  - One reader for both languages (`rec.tar`, the Hindi one). The English one reads ₹ as 7: "₹50,000" became "750,000". Do not bring it back.
  - `det.tar` and `rec.tar` (13 MB) are in git, in `frontend/public/mira-reader/`. The engine (25 MB, 6 MB on the way) comes from `node_modules` at build time (`vite.config.ts`). The package's worker needs exactly `onnxruntime-web` 1.24.3, so `package.json` has an override.
  - For the staging guide: on the server check that `/mira-reader/ort/ort-wasm-simd-threaded.jsep.wasm` answers with the type `application/wasm`. Not tried: a phone, Safari.

## The wave 1 prompts

Send them only when T1 is done and the lane steps above have passed. Change a line only if T1 changed the fact behind it.

**1a. Codex.** Folder `C:\Users\Dell\lanes\unifolio-mira-a` (new), branch `batch/mira-a`, new chat.

```text
You are the back-end worker for Unifolio (Codex). Read, in order:
1. Docs/orchestration/ui-common-rules-codex.md
2. Docs/orchestration/wave-common-rules.md (wins where they differ)
3. Docs/orchestration/mira-reference/common-rules-codex.md (wins over both)
4. Docs/orchestration/mira-packets/1a.md (your task: A1, then A2, then A3)
Work only in C:\Users\Dell\lanes\unifolio-mira-a on branch batch/mira-a.
Run no git commands; Claude commits. Do not change frontend/**; reading it is fine. No test may reach a real website.
Run pytest from backend/ in PowerShell, always with "--basetemp=pytest_tmp/$(Get-Random)". Never reuse a folder name.
Write the tests first, show they fail, then implement.
Reply with the report from the rules file in point 3, at most 10 lines, all of it inside ONE fenced code block so I can copy it with one click. Nothing before or after the block.
```

**1f. Antigravity.** Folder `C:\Users\Dell\ag-mira-1` (new), branch `batch/mira-fe1`, new chat.

```text
You are the front-end worker for Unifolio's Mira, packets F1 and F2. Work only in this folder: C:\Users\Dell\ag-mira-1 (branch batch/mira-fe1, already checked out).

Read these first, in this order:
1. Docs/orchestration/ui-common-rules-antigravity.md
2. Docs/orchestration/mira-reference/README.md
3. Docs/orchestration/mira-packets/1f.md  (your task: F1 first, then F2)

Before you write any code, open every picture listed at the end of the packet. The result must look exactly like them, in light and dark.

Rules:
- The notes at the top of the packet win over the task text.
- Use the exact HTML in the packet: same tags, classes, order and texts, letter for letter. Do not redesign, add, rename or improve anything.
- Copy mira.css and mira-app.css as they are.
- File tools only: no shell, no npm, no tests, no git. Write the tests; Claude runs them.
- Touch only the files the packet names.
- When finished, compare your markup with the packet once more, line by line.

Reply with a report of at most 10 lines, all inside ONE fenced code block so I can copy it with one click: files created and changed, tests written, what you compared, known differences, and what Claude must run. Nothing before or after the block.
```

## The end: one review of everything, then wait for the owner (owner, 29 December 2026; changed 31 December)

The same way as Rule Radar and the AMC pipelines. **This replaces "one Opus review per wave"** in the master plan (token rule 4) and in T7 step 1. One Sonnet review per run stays.

1. Build everything that has to be built before staging: all runs of waves 1 to 4, T4, T5, T6.
2. **First Opus review of the whole build.** Fix everything it finds.
3. **No second Opus review** (owner, 31 December 2026: "lets skip the second opus review"). Each run of repairs is still checked once before it is merged, and all tests still run.
4. The rest of T7 (security review, full test suites, the record files) and everything else that staging needs.
5. Tell the owner that everything is done. **Then stop.** Do not write, offer or start the staging guide.
   **With the guide and the prompt, remind the owner to send the checker folder** `C:\Users\Dell\mira-data\checker` to the manager by USB or Drive (owner's request, 31 December; steps in `2026-12-31-mira-checker-hand-over.md`).
6. **Only on the owner's word:** write the guide (read `deploy-guide-standing-lessons.md` first), commit and push it with everything else the other laptop needs, and give the owner ONE copy-paste prompt in the chat for the manager's Claude.

The manager stages from **another laptop**: whatever is only here does not exist for them. Before the prompt goes out, check from a fresh clone of GitHub that the guide, the tag, the scripts and the fingerprints are there. The model files are too big for git: they need a GitHub release, and **uploading to a release needs its own yes from the owner**. The files marked "on this laptop only" above stay here.

## Decided, do not ask again

- All 54 packages in one staging deploy. The first models: Gemma 4 E4B (Google's smaller file, one-letter answers, helper file, facts read at login, four cores with the app first) and our own small checker. Qwen3.5 4B is the backup. Today's server, no extra cost.
- The picture reader for the browser (PaddleOCR's, free) is approved for F8. No other new package is.
- Claude draws the five missing screens and shows one picture of all five. The owner said yes on 29 December.
- Testers: the owner, the manager, the stakeholders. Suggestions are built, behind their own switch.
- Hindi, distress message, consent texts and the 40 explainers: checked and approved by the owner (29 December).
- Claude's questions are used to train the checker (owner, 29 December). They keep the label `claude`.
- The manager is the second person who corrects the exam (29 December).
- English and Hindi. Hindi typed in English letters is understood and answered in Hindi script. Silent unless a voice chat is open. No plans or prices. No AWS now.

## Still open

| What | Needed before |
|---|---|
| Done: yes to the public question sets (owner, 30 December). Keep to each licence; never an exam row | |

**Ask the owner at the time, for each of these:** uploading the checker to a GitHub release (T5), writing the staging guide and deploying (T8), any pull request to `main`, anything that costs money, any other new package.

## Care with this laptop and this owner

- It is the owner's own laptop with 7.7 GB of memory. **Never load Gemma or another big model here.** Say before anything heavy, one test suite at a time, delete downloads the same day and say so.
- Commands of about a minute, split into parts that run side by side. Never skip a check to save time.
- Plain, short English. Tables and short lists. Say what is not done or not checked.
- **QA round 4 is still open.** Its issues are written down only; do not fix them until the owner says so.
- No bare `git stash`: other chats share it. Others push to `leapswitch-redesign`: fetch first, and merge forward.
- Do not commit the two speed test prompts or the data sources list unless the owner asks.

## What was checked, and what was not

- Checked: every package has a task; every run starts after what it needs; packets of each kind cut without error; the saved look rebuilds 58 of 61 screens exactly (the other three are explained in the kit's README).
- Not checked by a program: dark mode and phone layouts. They are compared with the pictures.
- The plans have had no outside review, and the owner has not said that they read them in detail.
