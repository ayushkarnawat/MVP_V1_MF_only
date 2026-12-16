# Review prompts for the QA fixes program (Claude uses these; scoped to the diff and the handoff only)

## Codex lane review (Sonnet subagent, read-only, one per lane run)
```
Adversarial read-only review. Make no edits and no git writes.
Repo worktree: <lane folder>. Branch <branch>. Review commits <base>..HEAD against Docs/orchestration/qa-fixes-handoffs/<run>.md and the artifact items it names.
Work through: (1) every named test exists with the exact name and asserts the stated values; (2) each implementation matches the stated signature and contract field names in backend/app/schemas/qa_fixes.py; (3) nothing outside the lane's owned files changed; (4) nothing from the off-limits list (holdings-history backfill, rankings rebuild, Tax D3/D4, Vault consent withdrawal); (5) money on contracts is whole-rupee int, percent rounding as stated; (6) migrations: number, downgrade, model registered; (7) try to break each change with an input class the tests skip (empty family, None, zero, duplicate member, 365 days exactly).
Report at most 12 lines: confirmed defects with file:line, then doubts. No praise.
```

## Antigravity lane check (Claude, after the report; no subagent)
1. `git diff --stat <base>..HEAD`: only the packet's files; no `backend/**`; no other lane's files.
2. Search the diff for literal colours (`#`, `rgb(`), pixel sizes outside tokens, emoji, inline user-facing strings outside the copy files; each `TODO(copy)` matches `2026-12-16-qa-fixes-approved-wording.md`.
3. Run `Docs/orchestration/wave-fe-check.sh <lane> test` in WSL; read only the tail.
4. Screenshot each built screen at 1280 and 1440, light and dark, with the fixture; run `python qa-fixes-mockups/compare_qf.py <n> <png>` for each mockup; read the diff image for any band over threshold.
5. Check every state the packet lists (loading, empty, error, flag off) has a test and renders.
