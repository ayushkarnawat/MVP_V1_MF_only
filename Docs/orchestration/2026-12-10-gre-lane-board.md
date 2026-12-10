# Gold and Real Estate: lane board (10 Dec 2026)

Rules: `2026-12-10-gre-common-rules.md`. Plans: `Docs/superpowers/plans/2026-12-10-gold-real-estate-*-plan.md`. Base `batch/gre`. Up to 5 Codex and 4 Antigravity lanes at once; a round ends only when every handoff in it is reviewed and merged. Slip rule: a handoff that fails review twice stops its lane. Each row: worker, worktree, branch, status.

| Round | Handoff | Lane folder (`C:\Users\Dell\lanes\...`) | Branch | Status (10 Dec evening) |
|---|---|---|---|---|
| R1 | H-F1, H-G1, H-F2, H-R1, H-R2 | -f1, -g1, -f2, -r1, -r2 | batch/gre-* | MERGED 0085 to 0090 (Opus gates 1 and 2 done) |
| R2 | H-F3 asset services | unifolio-gre-f1 | batch/gre-h-f3 | MERGED (23 tests); Sonnet review fixes = H-F3b |
| R2 | H-F3b review fixes (charges in XIRR, per-holding family XIRR, expiry setting `assets.xirr_valuation_max_age_months`, ordering) | -f1 | batch/gre-h-f3b | MERGED (85 asset tests) |
| R2 | H-R5 loan, rent, yield engines | -r2 | batch/gre-h-r5 | MERGED (27 tests) |
| R2 | H-R5b review fixes | -r2 | batch/gre-h-r5b | MERGED (66 RE tests) |
| R2 | H-F4 goldens and verifier | -f2 | batch/gre-h-f4 | MERGED (4 pass, 3 skipped: un-skip loan tests now, RR tests after H-R6) |
| R2 | H-G1b nine fixes after Opus gate 2 | -g1 | batch/gre-g1 | RED confirmed (39 failed); Codex implementation OWED (chat had no write access) |
| R2 | H-FE1a front-end foundation 1 | -r1 | batch/gre-h-fe1a | OUT with Codex |
| R3 | H-X2 consent and sources | -f2 | batch/gre-h-x2 | OUT with Codex |
| R3 | H-R3 property services (+carry-forwards) | -r2 | batch/gre-h-r3 | OUT with Codex |
| R3 | H-F5 net-worth skeleton | -f1 | batch/gre-h-f5 | OUT with Codex |
| R5 (pulled forward) | H-M1 mockup tooling | -m1 (new) | batch/gre-h-m1 | OUT with Codex |
| R2 | H-G2 rates job and API | | | BLOCKED: parser fails all 6 real RBI notices (fixtures in session scratchpad `rbi_notices\`); after H-G1b re-test, then handoff |
| R2 | H-G3 SGB master | | | BLOCKED: owner confirms tranches 2, 60, 61, 5, 25 from RBI |
| R3 | H-G4 | | | after H-G2 and H-G3 |
| R4 | H-R4 (draft handoff written), H-G5, H-G6a/b, H-R6 | | | PLANNED |
| R5 | H-X1 (Opus gate 3), H-R7, H-FE1b, H-G7 | | | PLANNED |
| R6 | H-RT1 to RT6 | | | PLANNED |
| R7 to R10 | the 13 Antigravity cards | `C:\Users\Dell\ag-gre-<card>` | `ag/gre-<card>` | PLANNED (needs manifest, foundation, red tests, golden payloads) |

Base state (10 Dec): `batch/gre` = `sv2-rc` + `batch/debt-fixes-2` + `leapswitch-redesign` docs; Alembic single head 0084; `sv2-retire-rc` left out until staging. Merge notes: `nav.warm_nav_history` is the union of Explore's and debt-fixes-2's versions (slot released during backoff; `retry_errors` opt-in, set explicitly by `explore_nav_topup` and `backfill_scheme_nav_history`).

## Carry-forward items (from reviews, 10 Dec)
- **H-G3 and H-R6 migrations must add the foreign keys** `gold_details.sgb_series_id -> sgb_series` and `property_details.rr_zone_ref -> rr_rates` (spec 2.6), with an explicit delete rule.
- **H-R3:** the NHB label ("NHB RESIDEX City · Mon YYYY") must name the quarter the estimate falls in, not a quarter that has not ended (16 May to 30 Jun 2025 must read Jun 2025, not Sep 2025); store the link ratio in `app_settings` (`re.nhb_link_ratio_by2018_to_by2024`) or read it from there; `_latest` ignores `on` (show the `revised` flag); the loader stores the full city payload on every quarter row (store once per city and vintage); pass `expected_quarter` in `main()` so a missing quarter alerts.
- **Staging guide and M-7:** `deploy/leapswitch/scripts/clean-db.sh` and `scripts/clean-staging-db.sh` run `DELETE FROM users` without clearing the asset tables first; they fail on the foreign key once any asset exists (add the asset tables, children first).
- **Plan correction:** cash-flow kinds are eight (spec 2.3), not nine.
- **Pre-existing:** `tests/test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent` fails on the base before any GRE work (module order); manager to look.
