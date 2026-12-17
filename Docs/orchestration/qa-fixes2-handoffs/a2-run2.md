# Packet a2-run2: remove the unused scoreBand helper; donut hover numbers; clean-ups after run 1

**Folder to open:** `C:\Users\Dell\ag-q2-a2` (NOT ag-q-a2). **Branch:** `batch/q2-a2-ui` (reuse). **Worker:** Antigravity (frontend only). **Rules:** same as your run-1 packet (read `2026-12-16-qf-common-rules-antigravity.md`, `ui-common-rules-antigravity.md`, `wave-common-rules.md`). Run no shell and no git. Do not touch `backend/**`. **Do not stop for small drift:** follow what the code does, list it under decisions. Stop only if a task needs a file outside its list. **Spec:** `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html`. Run 1 of your lane is merged into `release/qa-fixes-2`; your branch is behind it: Claude has merged it into your branch before this run (check `git`-free: your folder already holds the merged files).

## Task A2-7 (R2-9): delete the unused old score band helper
`frontend/src/lib/format.ts` still has an old `scoreBand()` (Strong / Good / Fair / Weak / Poor words) that no screen uses. Prove it is unused (search every import and the test files), delete it and its tests only, and report what you found. Test: run the file's remaining tests. Do not touch `frontend/src/features/explore/types.ts` (its `scoreBand` is a different, live schema name).

## Task A2-8 (R2-13 front end): donut hover for Real estate
The Investments allocation donut hover shows Invested, Gain and XIRR. The API now sends `invested` and `gain_loss` for the Real Estate bucket (XIRR stays null). Find the donut hover component (`git`-free search: `Invested` in `frontend/src/features/portfolio` or `dashboard`), and make it show the two values when present, and a dash only for a field that is null. Tests: `real_estate_hover_shows_invested_and_gain`, `hover_dash_only_for_null_fields`.

## Task A2-9: clean-up
Make sure no `TODO(copy)` for the four owner-approved round-2 strings remains (search `TODO(copy)` in your run-1 files) and that the two Past holdings and Gold date tests from run 1 still pass.

## Report
Per task DONE/BLOCKED, files changed, test files, decisions, what you could not check.
