# Handoff: gre-h-f1 (H-F1: spine tables, models and lifecycle)
**Status:** OPEN (10 Dec 2026, round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md` Task H-F1; program rules `Docs/orchestration/2026-12-10-gre-common-rules.md`; lane board `Docs/orchestration/2026-12-10-gre-lane-board.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f1` (new worktree, branch `batch/gre-f1`, cut from `batch/gre`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (last bullets: no skills, no sandbox git, decide and report), the plan task named above, then spec sections 2.1 to 2.6, 10, 12.A.5, 12.F.1, 12.F.2, 12.F.6, 12.F.7 of `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).

## Your task queue
Task H-F1 only (all its steps and tests as written in the plan).

## What the plan leaves to you (decisions made here)
- Files you own: `backend/app/models/assets.py`, `backend/app/services/assets/{__init__,owners,privacy}.py`, one migration `backend/alembic/versions/XXXX_gre_spine.py` (name literally `XXXX_gre_spine.py`; Claude numbers it), and your tests. Register the models where other models register (`backend/app/models/__init__.py` or the metadata import the migration test uses); that one-line edit may collide with other lanes and Claude resolves it at merge.
- Read `backend/app/services/vault/privacy.py` and the `USER_DATA` structure in `backend/app/services/admin/user_data.py` first; copy their shape for `assets.privacy` (children before parents; `_scope` needs `asset_id` and `liability_id` entries).
- `asset_owners.household_member_id` is nullable (outside co-owner with a label) and `ondelete=RESTRICT`. `UNIQUE(asset_id, household_member_id)` must not reject two rows with null member and different labels (SQLite and Postgres both allow multiple NULLs in a unique index; test it).
- Member removal: `_remove_member` calls `assets.privacy.on_member_removed`; owning any `asset_owners` row makes `removed_with_last_import` false (change it in `household_members.py`, smallest edit, with the test). If removal would orphan an owned asset, the hook raises a clear error so removal is refused rather than silently deleting data.
- Member merge: add `on_member_merged` to the merge path (`dashboard/member_merge.py`): shares of the two members on the same asset are summed into the kept member's row; rows for assets only the dropped member owns are moved.
- Account deletion: `hard_delete_expired_accounts` calls `assets.privacy.delete_for_user`; deletion is table by table, children first (not FK cascade).
- The Postgres cascade test goes in `backend/tests/functional_postgres/test_assets_cascade.py`; you cannot run it: list it under `For Claude to run:`.
- Detail tables (`gold_details`, `property_details`, `property_recurring_items`, `property_reference_values`) use the columns exactly as spec 2.6 lists them, and `rr_zone_ref` is a plain nullable `Uuid` column with **no foreign key yet** (the `rr_rates` table arrives in H-R6; Claude adds the FK then).
- `gold_details.scheme_id` FK to `schemes`; `gold_details.sgb_series_id` is a plain nullable `Uuid` with **no foreign key yet** (`sgb_series` arrives in H-G3).
- Opus gate 1 reviews this lane; write the tests so each Review Focus item 4 and 5 case in the master plan has a named test.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), `For Claude to run:` (Postgres-only and TestClient tests), `Decisions`, open questions, drift found. Do not commit; Claude reviews and merges.
