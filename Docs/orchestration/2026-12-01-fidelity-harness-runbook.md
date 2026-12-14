# Fidelity harness runbook (master plan Task M3), 1 Dec 2026

A throwaway tool; never merged to `mf-candidate`. Branch `batch/fe-fid` (worktree `C:\Users\Dell\lanes\unifolio-fe-fid`) = `batch/fe-all` (every plan's front end merged) + the harness lanes (`ag/fid-core`, `ag/fid-b`, `ag/fid-c`). Files: `frontend/fidelity/` (types.ts, withApp.tsx, main.tsx, capture.py, compare.py, cases/*.tsx).

1. Refresh the WSL mirror (also installs deps): `wsl.exe -d Ubuntu -- env UNIFOLIO_WT_ROOT=/mnt/c/Users/Dell/lanes bash "<repo>/Docs/orchestration/wave-fe-check.sh" fe-fid lint src`
2. Start the page: `cd ~/cr6-fe-fe-fid && npx --no-install vite --config fidelity/vite.fidelity.config.ts` (port 5199). Case page: `http://localhost:5199/?case=NT/01&theme=light`.
3. Capture one case at a time (one failing case must not stop the run): `python capture.py http://localhost:5199 <out> --case <ID> --themes light,dark --sizes 1440x810,1280x600,1536x730` with `~/cr-venv/bin/python` (Playwright browsers installed 1 Dec).
4. Compare: `python compare.py <out> <repo>/Docs/orchestration/mf-mockups --summary` or `--case <ID>` for detail. References (`*.png`, `*.tree.json`, `.dark`) are rendered by `mf-mockups/render.py` (all 27 sets rendered 1 Dec in worktree `unifolio-mf-m0`, copied into the docs worktree, git-ignored).
5. Trust order: NT-style whole-component matches are reliable; the text-pairing can mismatch same-text elements (e.g. a scope label against a whole button): confirm a difference by looking at both PNGs before sending it to a lane.

Status 1 Dec: 82 of 84 cases captured (A/06 and AM/07, the picker, failed to render); bell and notifications page match closely; Freshness (FR 2-10, 04 2-8), NT 3, Admin 8-13 and 15-18 have no built/wired component yet. Re-run after the wiring tasks.
