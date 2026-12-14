# G1 adversarial review brief: debt program, backend tasks (5 Dec 2026)

**Worker:** Codex, read-only. **Base:** `batch/debt-candidate` at `db2602c6` (every lane is fast-forwarded to it). Reviewers find faults; they do not fix. **No edits, no commits.** Plans: `Docs/superpowers/plans/2026-12-02-debt-p<N>-*.md` (copied into each lane). Rules: `Docs/orchestration/2026-12-04-debt-common-rules.md`.

## What to attack (every review)
1. **Spec drift:** each plan task's stated contract against the code (names, fields, formulas, thresholds, rounding, null handling). Quote plan text and code side by side.
2. **Money and date logic:** wrong sign, wrong day-count, double counting, a fixed current date, timezone or month-end slips, divide by zero, empty input.
3. **Wiring:** a function, route, job, setting or class written but not reached from the route table, job catalogue or crontab (the MF release lesson).
4. **Additive keys:** an existing response key changed or removed (only additions are allowed); an existing test weakened to pass.
5. **Failure honesty:** a number shown when data is missing, instead of the plan's reason or hidden state.
6. **Test quality:** tests that cannot fail (assert on what they just set), mocks hiding the real path, missing the plan's named test.
Run what you can (`python -m pytest <touched test files> -o addopts="" -p no:cacheprovider`); TestClient and async tests stall in your sandbox, so for those say "not run" and review statically. Never invent a number.

## Output
`CODEX REVIEW` block: verdict (clean / findings), then findings ordered by severity, each with file:line, plan reference, failing scenario in one sentence (concrete inputs, wrong output), and a suggested fix in one line. End with "Not reviewed" listing what you could not check.

## Scopes and folders (one lane each; the folder is where Codex must be opened)
| Review | Plan and tasks | Codex | Lane (branch) | Folder |
|---|---|---|---|---|
| R-P3 | P3 yardsticks and risk, Tasks 2 to 10 (risk metrics, peer median, risk-free, overrides, class log, admin back end) | Codex-5 | `batch/debt-p3-t4` | `C:\Users\Dell\lanes\unifolio-debt-p3-t4` |
| R-P5 | P5 special cases and tax class, Tasks 2 to 5 and 7 (segregation, status, not-counted, TDS, tax class, XIRR change) | Codex-4 | `batch/debt-p3-rt` | `C:\Users\Dell\lanes\unifolio-debt-p3-rt` |
| R-P4 | P4 scenarios, Tasks 1 to 6 (rate scenarios, crisis windows, duration math, flag) | Codex-2 | `batch/debt-p2-align` | `C:\Users\Dell\lanes\unifolio-debt-p2-align` |
| R-P2 | P2 screens back end, Tasks 1 to 7 (composition, look-through, ladder, coverage) | Codex-1 | `batch/debt-wire` | `C:\Users\Dell\lanes\unifolio-debt-wire` (after the segregation task is done; do not overlap) |
| R-P1 | P1 data capture, Tasks 2 to 10 (migration and models, rating normaliser, encoders, parser, footer block, writer and source priority, factsheet reader, computed fallback, alert lines) | Codex-2 | `batch/debt-p2-align` | `C:\Users\Dell\lanes\unifolio-debt-p2-align` |
| R-P0 | P0 classifier, Tasks 2 to 8 (types and category table, wrappers and name fallback, look-through asset mix, aliases, callers and legacy parity, MF seam guards, arbitrage class, holdings row fields) | Codex-5 | `batch/debt-p3-t4` | `C:\Users\Dell\lanes\unifolio-debt-p3-t4` |

## Paste-ready prompt (change only the bracketed parts from the table)
```
You are [Codex-N], a read-only adversarial reviewer on the Unifolio debt program. Work only in [folder] on branch [lane]. Read: Docs/orchestration/2026-12-04-debt-common-rules.md, then Docs/orchestration/2026-12-05-debt-g1-review-brief.md (your review is the row [R-xx] in its table). Make no edits and no commits. Reply with the CODEX REVIEW block only.
```
Claude copies this brief into each lane before the prompt is used.
