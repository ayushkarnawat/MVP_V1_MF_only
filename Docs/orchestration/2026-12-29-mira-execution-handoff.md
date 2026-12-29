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

## When 1a and 1f come back

1. **At the 1a merge, Claude adds:** `mira_explainer` to `ck_content_versions_kind` (model and migration 0106, not yet deployed), and a required `covers: str` in the `@skill` decorator, filled for the three trial skills. The wave 2 notes rely on both.
2. **At the 1f merge:** new Hindi-script reply texts for `m4` (then `j4`, `n5`) in markup, fixture and pictures.
3. Wave 2 run notes are ready in `Docs/orchestration/mira-packets/notes/2a.md` to `2i.md`, checked against the code before wave 1. Read them once against what 1a and 1f really built, then cut with `--note`. A test cut of all nine worked on 29 December.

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
| The lawyer's look at the public question sets | Training on those sets |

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
