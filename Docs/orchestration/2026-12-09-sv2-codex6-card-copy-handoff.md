# Handoff: sv2-codex6-card-copy (Codex-6: SF-1a, the score card wording changed to the 3 Dec approved list)
**Status:** OPEN (9 Dec 2026, wave 1, front-end copy only; no layout). **Parent plan:** `Docs/superpowers/plans/2026-12-09-scorer-v2-frontend-packets-plan.md`, "Copy conflict ... DECIDED" note and the SF-1 "Also in this card" paragraph; rules `Docs/orchestration/2026-12-09-sv2-common-rules.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-sv2-copy` (worktree, branch `batch/sv2-copy`, cut from `batch/sv2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. Claude runs the front-end checks (`wave-fe-check.sh`); you cannot run them here.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-09-sv2-common-rules.md`.

## Your task
In `frontend/src/features/explore/exploreCopy.ts` the object `exploreScoreCardCopy` (lines near 738 to 775) holds the built score card wording. The owner decided on 9 Dec that the 3 Dec approved wording wins. Change exactly these values, and the code and tests that render or assert them (`components/ScoreCard.tsx`, `ScoreCard.test.tsx`, `ScoreChip` if it shows a band word, `fixtures/score.json` only if a string is stored there, the Explore pages' tests that assert the old strings; find them with `git grep -n "Sortino ratio\|How the score works\|Rank {rank}\|Score held since\|Not scored" frontend/src`):

| Key | New value |
|---|---|
| `barLabels.sortino` | `Sortino` |
| `rank` | `Rank {rank} of {peers} · {category}, {plan} plans · as of {date}` (the component must pass `plan` and `date`: use `plan` (Direct or Regular) and `score_as_of` formatted like other dates in this file, e.g. `30 Nov 2026`; the payload already has both) |
| `methodLink` | `How is this calculated` |
| `notes.provisional` | `Provisional: under 7 years of history, scored on 3 years` |
| `notes.small_peer_group` | `Only {n} funds in this group` |
| `notes.held` | `Being reviewed` (no date placeholder; update the code that fills `{date}`) |
| `notScored.plan_unknown` | `Not scored: plan type unknown` |
| `notScored.out_of_scope` | `Not scored yet: our score covers diversified equity funds for now` |
| `notScored.small_group` | `Not scored: fewer than 6 funds in this group` |
| `notScored.history_under_3_years` | `Not scored: under 3 years of history` |
| `growthTwin` | `Scored on the Growth plan of this fund` |

Add one new key `notScored.data_missing`: `Not scored: too much data missing`, and render it when the payload's `text_key` is the backend's "too much data missing" key (find it in `backend/app/services/explore/score_card.py::NOT_SCORED_TEXT_KEYS`; if no such key exists there, add the Copy key only and list it under Decisions; do not change the backend).

**Do not change:** `notes.data_incomplete`, `barNeutral` (the layout card SF-1 handles those with the new per-bar line), `weight`, `cardTitle`, `cardSub`, `peersChartName`, `peersCaption`, `asOf`, `changeUp`/`changeDown`/`changeSame`, `notScored.no_published_score`, the methodology page copy, or any layout, class or token. Update the comment above the object to say: wording changed to the 3 Dec approved list by owner decision 9 Dec 2026.

## Rules specific to this task
- Tests first: change the assertions in the existing tests to the new strings, then the code. You may edit the tests that assert the old strings (this is the one exception to "never edit another lane's test"); list every test file you edited.
- No literal copy outside `exploreCopy.ts` (the copy test enforces it); keep UTF-8 and the `·` character exactly as typed above.
- Backend untouched. No new files other than none.

## Report
CODEX REPORT block per `wave-common-rules.md`; list edited test files; "For Claude to run:" the front-end test command for the Explore folder (`wave-fe-check.sh ex-sv2-copy test`).
