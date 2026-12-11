# Gold and Real Estate: lane board (10 Dec 2026; closed 11 Dec 2026)

Rules: `2026-12-10-gre-common-rules.md`. Plans: `Docs/superpowers/plans/2026-12-10-gold-real-estate-*-plan.md`. Base `batch/gre`. Up to 5 Codex and 4 Antigravity lanes at once; a round ends only when every handoff in it is reviewed and merged. Slip rule: a handoff that fails review twice stops its lane. Each row: worker, worktree, branch, status.

| Group | Items | Status (10 Dec, late night) |
|---|---|---|
| Backend foundation and engines | H-F1 to H-F5, H-G1/G1b to G9, H-R1 to R7, H-X2, H-X1/X1b, H-M1 | MERGED. Migrations 0085 to 0096 (ledger). Opus gates 1, 2, 3 done (gate 3: fix round X1b merged) |
| Front-end foundation | H-FE1a, H-FE1b | MERGED |
| Red tests | H-RT1 to RT6b | MERGED (only unbuilt components red) |
| Antigravity cards merged | A-X1, A-R1, A-R2, A-R3, A-R4, A-R5, A-G1, A-G2 | MERGED, tests green |
| Antigravity cards out | A-G3 (ag-gre-g3), A-G4 (-g4), A-G5 (-g5), A-G6 (-g6), A-X2 (-x2) | prompts given; reports owed |
| Wiring phase 1 (Claude) | gold and real-estate dashboards live, consent gate | in progress (Sonnet worker) |
| Checks | migrations test at head 0096 | running |
| Still to do | wiring phase 2 (detail, past, price source, add flows, valuation, loan/rent, RR, Home dialog and tiles, data sources page, Add data menu), fidelity pass, full regression, Postgres-only tests, M-7 docs, M-8 guide (on owner's word), whole-branch Opus freeze review, `gre-rc` tag | PLANNED |

Base state (10 Dec): `batch/gre` = `sv2-rc` + `batch/debt-fixes-2` + `leapswitch-redesign` docs; Alembic single head 0084; `sv2-retire-rc` left out until staging. Merge notes: `nav.warm_nav_history` is the union of Explore's and debt-fixes-2's versions (slot released during backoff; `retry_errors` opt-in, set explicitly by `explore_nav_topup` and `backfill_scheme_nav_history`).

## Carry-forward items (from reviews, 10 Dec)
- **H-G3 and H-R6 migrations must add the foreign keys** `gold_details.sgb_series_id -> sgb_series` and `property_details.rr_zone_ref -> rr_rates` (spec 2.6), with an explicit delete rule.
- **H-R3:** the NHB label ("NHB RESIDEX City · Mon YYYY") must name the quarter the estimate falls in, not a quarter that has not ended (16 May to 30 Jun 2025 must read Jun 2025, not Sep 2025); store the link ratio in `app_settings` (`re.nhb_link_ratio_by2018_to_by2024`) or read it from there; `_latest` ignores `on` (show the `revised` flag); the loader stores the full city payload on every quarter row (store once per city and vintage); pass `expected_quarter` in `main()` so a missing quarter alerts.
- **Staging guide and M-7:** `deploy/leapswitch/scripts/clean-db.sh` and `scripts/clean-staging-db.sh` run `DELETE FROM users` without clearing the asset tables first; they fail on the foreign key once any asset exists (add the asset tables, children first).
- **Plan correction:** cash-flow kinds are eight (spec 2.3), not nine.
- **Pre-existing:** `tests/test_admin_modules_wiring.py::test_today_adapters_are_idempotent_and_pipelines_stay_absent` fails on the base before any GRE work (module order); manager to look.
- **Owner decisions, 11 Dec:** all pending wording approved (placeholders 'Shares must total 100%', 'Carpet', 'Net value', '{count} holdings excluded from this comparison', rough-entry note). The Delhi Ready Reckoner table is signed off: use the real loaded table (`load_rr_delhi.py`, `# OWNER-CHECKED` csv); the card must not show the 'illustrative' hint for Delhi rows (frontend shows it only when `rr_source === 'placeholder'`; the contract Literal in `api/real_estate.py` and `types.ts` must be widened at W2-C merge). Staging guide: run `load_rr_delhi.py` once on the VM. Fixtures keep their hand-made 140000 rate (test data only).
- **Owner decisions, 11 Dec (2):** accepted: SGB payment correction raises only (lower amount returns 422, revisit later); unit-split confirmation stays admin-only (spec 12.B.1); per-family reminder cap not built (platform-wide, shown read-only; per-family storage is a later decision); all new backend error messages and the C-R labels (Buyer kind, Area kind, Male, Female, Joint, Urban, Rural, Metro cess) approved. Replace the C-R `TODO(copy)` markers with plain text when wiring is done.

## Owner decision 11 Dec: primary button colour
Primary buttons stay #22C55E (the existing token, hsl 142 71% 45%). White text on it measures 2.28:1; the owner keeps the brand colour. Do not change the token or flag this again in fidelity passes.

## Status 11 Dec 2026: build complete
All rows above are MERGED on `batch/gre` (wiring phases 1 and 2, W3, W4, fidelity and fix rounds, two Opus review rounds). Alembic head 0096. M-7 docs done. Remaining: third Opus whole-branch review, tag `gre-rc`, staging guide SHA and evidence (draft `2026-12-11-staging-deploy-guide-gre.md`), deploy only on the owner's word. Known gaps: `DEFERRED_FEATURES.md`.
