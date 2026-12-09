# Scorer V2 lane board (9 Dec 2026)

Capacity: 5 Codex lanes and 4 Antigravity lanes at once. Plans: `Docs/superpowers/plans/2026-12-09-scorer-v2-{master,backend,frontend-packets}-plan.md`. Base `batch/sv2` = `explore-rc` + docs. Lanes live in `C:/Users/Dell/lanes/unifolio-sv2-<name>`; Antigravity folders `C:/Users/Dell/ag-sv2-<card>`.

| Wave | Lane | Task | Worker | Branch | Status |
|---|---|---|---|---|---|
| 0 | universe | SB-2 | Codex-1 | `batch/sv2-universe` | OPEN (handoff written) |
| 0 | inputs | SB-3 | Codex-2 | `batch/sv2-inputs` | OPEN (handoff written) |
| 0 | mapping | SB-14 | Codex-3 | `batch/sv2-mapping` | OPEN (handoff written) |
| 0 | mockups | SF-0 | Claude | on `leapswitch-redesign` | in progress |
| 1 | pipeline | SB-4, SB-5 (+SB-6), SB-7 (+SB-1) | Codex | `batch/sv2-pipeline` | waits for universe and inputs; G0 before SB-7 |
| 2 | job / admin / api | SB-8, SB-9, SB-10 | Codex x3 | | |
| 3 | home / insights, red tests, cards | SB-11, SB-12 (+SB-13), SB-17, SF-1..SF-5 | Codex, Antigravity | | |
| 4 | dry-run script, R2, tag `sv2-rc` | SB-15 | Codex, Claude, Opus | | |
| 5 | retire V1 | SB-16, SF-6 | Codex x2 | | |
