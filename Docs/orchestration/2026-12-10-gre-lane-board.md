# Gold and Real Estate: lane board (10 Dec 2026)

Rules: `2026-12-10-gre-common-rules.md`. Plans: `Docs/superpowers/plans/2026-12-10-gold-real-estate-*-plan.md`. Base `batch/gre`. Up to 5 Codex and 4 Antigravity lanes at once; a round ends only when every handoff in it is reviewed and merged. Slip rule: a handoff that fails review twice stops its lane. Each row: worker, worktree, branch, status.

| Round | Lane | Handoff | Worktree | Branch | Status |
|---|---|---|---|---|---|
| R1 | C1 | H-F1 spine and lifecycle (Opus gate 1) | `C:\Users\Dell\lanes\unifolio-gre-f1` | `batch/gre-f1` | MERGED 0085 (Opus gate 1 pending) |
| R1 | C2 | H-G1 gold rate engine (Opus gate 2) | `C:\Users\Dell\lanes\unifolio-gre-g1` | `batch/gre-g1` | MERGED 0086 (Opus gate 2 pending) |
| R1 | C3 | H-F2 plumbing | `C:\Users\Dell\lanes\unifolio-gre-f2` | `batch/gre-f2` | MERGED 0087, 0088 |
| R1 | C4 | H-R1 PIN directory and stamp duty | `C:\Users\Dell\lanes\unifolio-gre-r1` | `batch/gre-r1` | OPEN |
| R1 | C5 | H-R2 price index and estimate engine | `C:\Users\Dell\lanes\unifolio-gre-r2` | `batch/gre-r2` | MERGED 0089 |
| R2 | C1 to C5 | H-F3, H-G2, H-G3, H-F4, H-FE1a | (cut after R1 merges) | | PLANNED |
| R3 | | H-G4, H-R3, H-F5, H-R5, H-X2 | | | PLANNED |
| R4 | | H-G5, H-R4, H-G6a, H-G6b, H-R6 | | | PLANNED |
| R5 | | H-X1 (Opus gate 3), H-R7, H-FE1b, H-G7, H-M1 | | | PLANNED |
| R6 | | H-RT1+RT2, H-RT4, H-RT3, H-RT5, H-RT6 | | | PLANNED |
| R7 to R10 | A1 to A4 | the 13 cards (order in the front-end plan) | `C:\Users\Dell\ag-gre-<card>` | `ag/gre-<card>` | PLANNED |

Base state (10 Dec): `batch/gre` = `sv2-rc` + `batch/debt-fixes-2` + `leapswitch-redesign` docs; Alembic single head 0084; `sv2-retire-rc` left out until staging. Merge notes: `nav.warm_nav_history` is the union of Explore's and debt-fixes-2's versions (slot released during backoff; `retry_errors` opt-in, set explicitly by `explore_nav_topup` and `backfill_scheme_nav_history`).

## Carry-forward items (from reviews, 10 Dec)
- **H-G3 and H-R6 migrations must add the foreign keys** `gold_details.sgb_series_id -> sgb_series` and `property_details.rr_zone_ref -> rr_rates` (spec 2.6), with an explicit delete rule.
- **H-R3:** the NHB label ("NHB RESIDEX City · Mon YYYY") must name the quarter the estimate falls in, not a quarter that has not ended (16 May to 30 Jun 2025 must read Jun 2025, not Sep 2025); store the link ratio in `app_settings` (`re.nhb_link_ratio_by2018_to_by2024`) or read it from there; `_latest` ignores `on` (show the `revised` flag); the loader stores the full city payload on every quarter row (store once per city and vintage); pass `expected_quarter` in `main()` so a missing quarter alerts.
- **Staging guide and M-7:** `deploy/leapswitch/scripts/clean-db.sh` and `scripts/clean-staging-db.sh` run `DELETE FROM users` without clearing the asset tables first; they fail on the foreign key once any asset exists (add the asset tables, children first).
- **Plan correction:** cash-flow kinds are eight (spec 2.3), not nine.
- **Pre-existing:** `tests/test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent` fails on the base before any GRE work (module order); manager to look.
