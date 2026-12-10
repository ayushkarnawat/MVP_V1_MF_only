# Handoff: gre-h-g3 (H-G3: SGB master and schedule)
**Status:** OPEN (round 3; unblocked 10 Dec evening). **Plan:** backend plan, "Task H-G3" (files, the produced functions and the test names are listed there); rules `2026-12-10-gre-common-rules.md` (including "Fewer blocked reports"); spec 12.B.4 and 9 (section 12 wins); lane board carry-forward (the H-G3 migration also adds the foreign key `gold_details.sgb_series_id -> sgb_series` with an explicit delete rule).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-m1`, branch `batch/gre-h-g3` (cut from `batch/gre`). Worker: Codex. No shell, no git.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan section, `Docs/gold-real-estate/research/data/2026-12-10-sgb-flagged-cells-review.md` (including the confirmation addendum at the end) and the draft `...-sgb-series-draft.csv`, the merged `models/metals.py` and `services/assets/`.
## Task queue
That one task. Tests and implementation in the same pass. Migration file `XXXX_gre_sgb.py`, `revision = "XXXX_gre_sgb"` (double quotes), `# NUMBERED AT MERGE`; Claude numbers it.
## What the plan leaves to you
- All 67 tranches have a confirmed price and subscription window (see the addendum); the loader still enforces the rule in code (`UnconfirmedTranche` when a row lacks a price or window, `issue_date_derived` logic as the plan states). Confirmed issue dates store `issue_date_derived=false`; only rows whose date is not confirmed in the note are derived (the CSV column that flags this is the one before the RBI URL; read it, do not guess).
- The loader reads a frozen copy of the CSV under `backend/data/` (copy the draft byte for byte; no cell is edited from memory). The three fixture rows in the plan (tranches 1, 66, 67) and the tranche 61 month-end case come from that copy.
- Admin reference tab entry: follow how H-R1 and H-R2 added theirs. Decide and report anything open. Report line: CODEX REPORT: H-G3.
