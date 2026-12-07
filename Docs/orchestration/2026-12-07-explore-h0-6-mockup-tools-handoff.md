# Handoff: explore-h0-6-mockup-tools (H0-6: packet_ref.py (Task M2))
**Status:** DRAFT (written 7 Dec 2026 during round 1; becomes OPEN when Claude has merged round 1 and cut this worktree). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-master-plan.md`; program rules `Docs/orchestration/2026-12-07-explore-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-m2-tools` (new worktree, branch `batch/m2-tools`, cut from `batch/explore-candidate` **after round 1 is merged**). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-07-explore-common-rules.md` (read its last bullet: no skills, no sandbox git), `Docs/superpowers/plans/2026-12-07-explore-master-plan.md` (your task, and "Names verified in `debt-rc`" in the master plan).

## Your task queue
Task M2, steps 1 and 2 only: the test and `packet_ref.py`. Steps 3 to 5 (the render run and `token-map.md`) are Claude's: you cannot run a browser, and `token-map.md` is already written (`Docs/orchestration/explore-mockups/token-map.md`).

## What the plan leaves to you (decisions made here)
- Standard library only (the page is parsed with `html.parser`). Files: `Docs/orchestration/explore-mockups/packet_ref.py`, `Docs/orchestration/explore-mockups/test_packet_ref_strings.py`. Read `manifest.json` and one state file (for example `S2/01-a-results-in-groups.html`) first to see the shape: a state file is the drawing (`m-wrap`) plus the numbered notes (`ol.steps`), linking `../_plan.css`.
- CLI: `python packet_ref.py <set> [state]` (set like `S2`, state the 1-based number or file stem; no state prints every state of the set in order, each under a heading with its label and caption).
- Output for one state, in this order: (1) **Strings:** every visible text node of the drawing in reading order, one per line, exactly as written (HTML entities decoded, whitespace collapsed, `Rs` kept as drawn; do not paraphrase; skip the script and style content); (2) **Elements:** for each element that carries visible text or a class starting `m-`, one line `tag.class1.class2 | inline style properties` (only the `style=""` attribute, each property on the same line separated by `; `); (3) **Notes:** the numbered notes under the drawing, copied verbatim with their numbers and the marks (`changed`, `new`).
- The test: for `S2` state 1 the output contains the exact strings of that state and none of the strings that appear only in `S2` state 2; add one more test for a state that has a `<script>` block (the output must not contain script text); and one that the notes of a state are printed in full. Use `subprocess` or import the module's function `render_state(set_id, state) -> str`; expose that function.
- Never edit `extract.py`, `manifest.json` or the state files.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed (from your own edits; git may be unavailable), tests written and run (or BLOCKED with the one-line error), Postgres-only tests for the ledger, open questions, drift found.
