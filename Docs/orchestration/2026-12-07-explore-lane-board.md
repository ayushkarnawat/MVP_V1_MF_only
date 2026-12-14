# Explore: Lane Board (9 lanes: 5 Codex, 4 Antigravity)

**Status:** plan only, nothing started. Plans: `Docs/superpowers/plans/2026-12-07-explore-master-plan.md` and the X0 to X4 plans beside it. Tasks (X1-5 and so on) are the plans' units; **handoffs (H-ids) are what a worker receives**: small tasks are bundled, big ones stand alone, and each Antigravity card needs one Codex red-test handoff (RT) before its packet goes out. A round is up to five Codex handoffs and up to four Antigravity packets at once; Claude's own work (packets, gates, deploy guides) runs in the same rounds.

## Corrected count

| | Plan tasks | Handoffs after bundling |
|---|---|---|
| Codex backend | 44 | 24 |
| Codex front-end foundation | 8 (incl. the split of X1-13) | 8 |
| Codex red tests (not counted before; one per 2 to 4 cards) | 0 | 12 |
| Codex tooling (M2) | 1 | 1 |
| **Codex total** | **53** | **45** |
| Antigravity packets | 29 | 29 (plus correction packets, at most 2 per screen) |

(The earlier "57 tasks, about 46 bundled" left out the red-test handoffs and counted conditional work; this table is the one to use. J3 is conditional and not in the 45.)

## Bundles (handoff to tasks)

| Handoff | Tasks | Why together |
|---|---|---|
| H0-1 | X0-1 partitions and guard | alone; **Opus review** |
| H0-2 | X0-2 history table and archive | alone |
| H0-3 | X0-4 raw files, X0-6 sector map | both small, independent |
| H0-4 | X0-7 scheme facts | alone |
| H0-5 | X0-3 read helper, X0-5 backfill runner | both need H0-2's table |
| H0-6 | M2 mockup tools | tooling |
| H0-7 | X0-7b keep the factsheet PDFs (added 7 Dec: the monthly job keeps no files) | needs X0-4 and X0-7 merged; first free Codex slot from R3 |
| H1-1 | X1-2 normaliser, X1-1 columns and backfill | the backfill calls the normaliser |
| H1-2 | X1-3 held set | alone (measured first) |
| H1-3 | X1-4 not-held branch | alone |
| H1-4 | X1-5 search | alone (L) |
| H1-5 | X1-6 portfolio fit | alone |
| H1-6 | X1-7 J1, X1-8 gap repair | same file |
| H1-7 | X1-9 settings, X1-10 overview, X1-11 calc series | three small modules, each its own file |
| H1-8 | X1-12 shell | alone; both reviewers |
| H1-9a, H1-9b | X1-13 foundation, split: **a** copy, format, hooks, combobox, empty state, tabs descriptor (no backend needed); **b** api, types, fixtures from goldens, replay engine | lets Antigravity start a round earlier |
| H1-10 | X1-14 frame mode and fixes | alone |
| H1-RT1 | red tests for card X1-15 | |
| H1-RT2 | X1-16, X1-19, X1-20, X1-21 | |
| H1-RT3 | X1-17, X1-18 | |
| H2-1 | X2-1 metrics table | |
| H2-2 | X2-2 peer rule, X2-3 score table, X2-4 benchmarks | three small, one package |
| H2-3 | X2-5 read-only loader | |
| H2-4 | X2-6 J2 | **Opus review** |
| H2-5 | X2-7 J4, X2-10 search on stored key, X2-11 score read | all read the metrics table |
| H2-6 | X2-8 lists | |
| H2-7 | X2-9 groups and Top 5, X2-13 explainers wiring | needs OD-4 answered; Claude drafts the content first |
| H2-8 | X2-12 watchlist | |
| H2-9 | X2-14 shared table, routes | |
| H2-RT1, RT2, RT3 | cards X2-15 and 16; X2-17 and 19; X2-18, 20 and 21 | |
| H3-1 | X3-1 screener, X3-4 stock lookup | |
| H3-2 | X3-2 compare | |
| H3-3 | X3-3 similar funds, X3-5 scenarios | |
| H3-4 | X3-7 routes, tray, filters | |
| H3-RT1, RT2 | cards X3-8 and 9; X3-10 and 11 | |
| H4-1 | X4-1 metric library | **Opus review** |
| H4-2 | X4-2 tables, X4-3 P/E | |
| H4-3 | X4-4 holdings changes, X4-5 sectors | share the month helper |
| H4-4 | X4-6 rolling stats, X4-7 risk | both use the library |
| H4-5 | X4-8 report card | |
| H4-6 | X4-9 expenses, X4-10 AUM and flows | |
| H4-7 | X4-11 manager, X4-12 news | |
| H4-8 | X4-13 scheme details and exit-load readers | |
| H4-9 | X4-14 score card data | |
| H4-10 | X4-15 foundation | |
| H4-RT1 to RT4 | cards X4-16, 19, 22; X4-17, 18, 21; X4-20, 23, 25; X4-24, 26 (regrouped by data affinity, 8 Dec; RT4 includes X4-26 layout, no RT4b) | READY 8 Dec: lanes `C:\Users\Dell\lanes\unifolio-explore-x4-rt1` to `-rt4`, branches `batch/x4-rt1` to `batch/x4-rt4`, New, cut from `batch/x4`; RT4 waits for Claude to add the score front-end types |

## The board

C1 to C5 are Codex lanes (worktrees `C:\Users\Dell\lanes\unifolio-explore-x<N>-<lane>`, branches `batch/x<N>-be` and `-rt`, merged `--no-ff` into `batch/x<N>`, then into `batch/explore-candidate`); A1 to A4 are Antigravity lanes (clones `C:\Users\Dell\ag-explore-x<N>`, branches `ag/x<N>-<card>`). "Reserve" lanes take G1 fixes and correction work, so a review finding never idles a full lane.

| Round | C1 | C2 | C3 | C4 | C5 | A1 to A4 |
|---|---|---|---|---|---|---|
| R1 | H0-1 | H0-2 | H0-3 | H0-4 | H1-1 | idle (nothing buildable yet) |
| R2 | H0-5 | H0-6 | H1-2 | H1-3 | H1-8 | idle |
| **X0 integration gate** (local; no early deploy, OD-7 C) | | | | | | |
| R3 | H1-4 | H1-5 | H1-6 | H1-7 | H1-9a | idle |
| R4 | H1-9b | H1-10 | H1-RT1 | H1-RT2 | H2-1 | idle |
| R5 | H1-RT3 | H2-2 | H2-3 | H2-8 | H2-9 | X1-15 search, X1-16 home, X1-20 variants, X1-21 states |
| R6 | H2-4 (J2) | H2-6 | H2-5 | H2-7 | H2-RT1 | X1-17 fund page, X1-18 calculator, X1-19 fit, one correction slot |
| R7 | H2-RT2 | H2-RT3 | H3-1 | H3-2 | H3-4 | X1 corrections (the fidelity gate loop) |
| **X1 integration gate** (local) | | | | | | |
| R8 | H3-3 | H3-RT1 | H3-RT2 | H4-1 (library) | H4-2 | X2-15 category, X2-16 fund house, X2-17 home v3, X2-18 watchlist |
| R9 | H4-3 | H4-4 | H4-5 | H4-6 | H4-7 | X2-19 score chip, X2-20 and X2-21, X3-8 screener, X3-9 compare |
| R10 | H4-8 | H4-9 | H4-10 | reserve | reserve | X3-10, X3-11, X2 and X3 corrections |
| **X2 and X3 integration gates** (local) | | | | | | |
| R11 | H4-RT1 (`x4-rt1`, READY) | H4-RT2 (`x4-rt2`, READY) | H4-RT3 (`x4-rt3`, READY) | H4-RT4 (`x4-rt4`, READY after the score types) | reserve | X3 corrections, idle lanes spare |
| R12 | reserve | reserve | reserve | reserve | reserve | X4-16, X4-17, X4-18, X4-19 |
| R13 | reserve | reserve | reserve | reserve | reserve | X4-20, X4-21, X4-22, X4-23 |
| R14 | reserve | reserve | reserve | reserve | reserve | X4-24, X4-25, X4-26, one correction slot |
| **X4 integration gate, then freeze: merge candidate, tag `explore-rc`** | | | | | | |

14 rounds. Codex is full only in R1 to R9; the last third is Antigravity-bound. The Antigravity lanes cannot start before R5 because a packet needs the shell, the foundation, a golden payload and the red tests first.

## Rules for the board

1. **Router skeleton first (Claude, Task M1):** commit an empty `backend/app/api/explore.py` that includes one sub-router per endpoint module (`api/explore_<name>.py`), so lanes only collide on one include line, resolved at merge. Each lane keeps its own test and golden file names.
2. **A packet goes out only when:** its card's red-test handoff is merged, its endpoint's golden exists, the shell and foundation are merged, and any owner approval it needs (OD-1 to OD-6) is recorded.
3. **Claude per round:** merge the finished handoffs in dependency order, run the checks myself (API tests only on Claude's machine), dispatch the Sonnet G1 review per handoff (not per task), then write and send the next packets from the mockup tool. G1 findings go to the reserve lane.
4. **Gates and the one deploy:** each wave ends with its integration gate on the developer machine (tests, types, lint, build, guards, fidelity gate, reviews) and merges into `batch/explore-candidate`; nothing is deployed per wave. When every wave is merged and the owner says so, Claude writes the one staging guide (master plan Task M4), freezes (`explore-rc`), commits it and gives the owner the prompt for the manager's Claude. Checks needing the VM or real data are carried in each wave's last task into that guide. **OD-7 decided C (7 Dec):** no early X0 release; the whole build must freeze in time for the partitions to be live before 2 Jan 2027, 06:00 IST. Tripwire: if the candidate is not frozen by about 24 Dec, Claude tells the owner and proposes the early X0-1 release.
5. **Opus only three times:** H0-1, H2-4, H4-1.
6. **A lane never holds two writers on one file:** the bundles above were chosen so no two same-round handoffs touch one file; the one shared file is the router include line.
7. **Slip rule:** if a round's handoff fails its review twice, Claude stops that lane, tells you what is blocked, and does not widen the bundle.
