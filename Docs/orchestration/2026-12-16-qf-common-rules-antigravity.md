# QA fixes program: extra rules for Antigravity (read after the two standing rule files)

- **The mockup wins.** If a mockup, the task text and the existing screen disagree, build the mockup's **After** panel and list the disagreement in your report. Never invent layout, copy, colour, fields or states.
- **Look:** calm and premium: one accent colour, neutral greys, thin borders, generous spacing, no gradients, no emoji, no multi-colour chips. The mockups draw in fixed hex; use the live design token for the same role (`qa-fixes-mockups/token-map.md`). Never a literal colour, size or radius. Light and dark must both work.
- **Existing screens keep their wording and structure.** Only what the mockup changes changes. The shell (sidebar, top bar, theme toggle) is not rebuilt.
- **Copy:** existing strings stay. New wording is only what your task lists under "New wording"; any other string is `TODO(copy)` with the placeholder the task gives. Copy lives in the feature's copy file, never inline.
- **Data:** build against the contract fixture through the real API hook, typed with `frontend/src/types/qaFixes.ts`. Money is never summed on the client; the API sends whole-rupee integers. Use the existing formatters; the only new one is `formatRupeesWhole` where a task says so.
- **States:** every screen task lists loading, empty, error and flag-off; each has a test.
- **Test ids:** `qf-<area>-<element>`.
- **Tests:** write the Vitest tests the task names, with file tools. You cannot run them; Claude runs `wave-fe-check.sh` after you and compares your screens with the mockups.
- **Desktop 1280 and 1440 px.** Mobile is out of scope.
- **Never touch:** `backend/**`, another lane's files, or anything on the off-limits list (holdings-history backfill, rankings rebuild, Tax D3 and D4, Vault consent withdrawal).
- **Shell and git:** run no shell commands at all and no git; this machine blocks them and a blocked command stops your whole task. Claude does all checks and commits.
