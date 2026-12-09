# Scorer V2 lane board (9 Dec 2026)

Capacity: 5 Codex lanes and 4 Antigravity lanes at once. Plans: `Docs/superpowers/plans/2026-12-09-scorer-v2-{master,backend,frontend-packets}-plan.md`. Base `batch/sv2` = `explore-rc` + docs. Lanes live in `C:/Users/Dell/lanes/unifolio-sv2-<name>`; Antigravity folders `C:/Users/Dell/ag-sv2-<card>`.

| Wave | Lane | Task | Worker | Branch | Status |
|---|---|---|---|---|---|
| 0 | universe | SB-2 | Codex-1 | `batch/sv2-universe` | MERGED into `batch/sv2` (15 tests) |
| 0 | inputs | SB-3 | Codex-2 | `batch/sv2-inputs` | MERGED into `batch/sv2` (15 tests) |
| 0 | mapping | SB-14 | Codex-3 | `batch/sv2-mapping` | CAS side MERGED (2 tests); MF Central route not built (plan on hold), cross-route and empty-ISIN tests move to the MF Central plan |
| 0 | mockups | SF-0 | Claude | on `leapswitch-redesign` | APPROVED 9 Dec with the 3 Dec wording |
| 1 | api (SB-10, Codex-5) | SB-10 | Codex | `batch/sv2-api` | OPEN |
| 1 | copy (SF-1a, Codex-6) | SF-1a | Codex | `batch/sv2-copy` | OPEN |
| 1 | home (SB-11, Codex-7) | SB-11 | Codex | `batch/sv2-home` | OPEN |
| 1 | insights (SB-12 part 1, Codex-8) | SB-12 | Codex | `batch/sv2-insights` | OPEN |
| 3 | rt-fs (SB-17 for SF-3, SF-4, SF-5, Codex-9) | SB-17 | Codex | `batch/sv2-rt-fs` | OPEN |
| 3 | rt-sf12 (SB-17 for SF-1, SF-2, Codex-10) | SB-17 | Codex | `batch/sv2-rt-sf12` | OPEN |
| 2 | job (SB-8 + SB-15, Codex-11) | SB-8, SB-15 | Codex | `batch/sv2-job` | OPEN |
| 2 | admin (SB-9 + SB-13 corrected, Codex-12) | SB-9, SB-13 | Codex | `batch/sv2-admin` | OPEN |
| 3 | rt-sf7 (SB-17 for SF-7 Admin page, Codex-13) | SB-17 | Codex | `batch/sv2-rt-sf7` | OPEN |
| 1 | pipeline | SB-4, SB-5 (+SB-6), SB-7 (+SB-1) | Codex | `batch/sv2-pipeline` | waits for universe and inputs; G0 before SB-7 |
| 2 | job / admin / api | SB-8, SB-9, SB-10 | Codex x3 | | |
| 3 | home / insights, red tests, cards | SB-11, SB-12 (+SB-13), SB-17, SF-1..SF-5 | Codex, Antigravity | | |
| 4 | dry-run script, R2, tag `sv2-rc` | SB-15 | Codex, Claude, Opus | | |
| 5 | retire V1 | SB-16, SF-6 | Codex x2 | | OWNER 9 Dec: runs only AFTER staging passes; V1 stays until then. Postgres tests run by the manager during staging (put in the guide). |

| Extra | e2e chain test (Codex-14, `batch/sv2-e2e`, `unifolio-sv2-e2e`) | handoff `2026-12-09-sv2-codex14-e2e-handoff.md` | open | |
| Extra | SB-16 backend retirement PREPARED, NOT MERGED until staging passes (Codex-15, `batch/sv2-retire`, `unifolio-sv2-retire`) | handoff `2026-12-09-sv2-codex15-retire-be-handoff.md` | open | |

**Open item (9 Dec):** `FundScoreSection.test.tsx > does_not_show_old_diagnostics_when_scheme_changes_and_aborts_on_unmount` (Codex-10 red test) runs to its last line (all asserts pass, `signal.aborted` is true) but the run then reports "Hook timed out in 10000ms" at the file's `beforeEach`/`afterEach(cleanup)`. Component verified correct; the hang is in the test's cleanup. Tried: resolving the pending promise, `cleanup()` instead of `view.unmount()`. Fix before the full run (R2).
| Extra | SF-6 front-end retirement PREPARED, NOT MERGED until the manager's staging run (Codex-16, `batch/sv2-retire-fe`, `unifolio-sv2-retire-fe`) | handoff `2026-12-09-sv2-codex16-retire-fe-handoff.md` | open | |
