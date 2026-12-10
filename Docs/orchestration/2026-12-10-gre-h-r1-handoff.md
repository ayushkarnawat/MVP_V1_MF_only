# Handoff: gre-h-r1 (H-R1: PIN directory, stamp duty, duplicate check)
**Status:** OPEN (10 Dec 2026, round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md` Task H-R1; program rules `Docs/orchestration/2026-12-10-gre-common-rules.md`; lane board `Docs/orchestration/2026-12-10-gre-lane-board.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-r1` (new worktree, branch `batch/gre-r1`, cut from `batch/gre`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (last bullets: no skills, no sandbox git, decide and report), the plan task named above, then spec sections 3, 6.2, 12.C.6, 12.C.7, 12.C.9, 12.A.5 of `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).

## Your task queue
Task H-R1 only (all its steps and tests as written in the plan).

## What the plan leaves to you (decisions made here)
- Files you own: `backend/app/models/real_estate_ref.py` (`PinDirectory`, `StampDutyRule`; H-R2 uses its own `models/price_index.py`, H-R6 later adds `RrRate` here), `backend/app/services/places/{__init__,pin}.py`, `backend/app/services/real_estate/{__init__,stamp_duty,duplicates}.py` (another lane may create `real_estate/__init__.py`; create it only if absent), `backend/scripts/jobs/refresh_pin_directory_monthly.py`, migration `XXXX_gre_re_reference.py`, seed `backend/data/stamp_duty_rules.json`, tests.
- The two routes (`GET /places/pin/{pin}` in `api/places.py`, `GET /real-estate/stamp-duty` in `api/real_estate.py`) are written and their `TestClient` tests are listed under `For Claude to run:`. Both use `get_asset_user` once H-F2 merges; until then use `get_data_user` and add a `# TODO(gre): get_asset_user after H-F2` marker Claude replaces at merge.
- `PinDirectory` columns per spec section 3 (`pin, office_name, office_type, district, state_code, lat, lng, lgd_district_code, lgd_subdistrict_code, index_geo_code`). The spec also says `property_details` stores no latitude or longitude: that is about user data; the **reference** table may keep `lat, lng`. The loader reads a CSV with India Post's published column names; if you cannot find a sample file, build a 1,000-row synthetic fixture and say so. The loader is idempotent (upsert on `(pin, office_name)`). Do not download anything. Add the monthly crontab line only if `deploy/leapswitch/crontab.leapswitch` has a place for it; otherwise report the exact line (`0 6 1 * * $RUN pin-directory-monthly scripts/jobs/refresh_pin_directory_monthly.py`).
- `index_geo_code` (nearest NHB index city) is filled by a small hand-kept mapping file `backend/data/pin_index_city_map.json` keyed by state and district for the five spike cities (Pune, Mumbai, Delhi, Bengaluru, Hyderabad) plus an `unmapped` fallback of None; Claude extends the mapping later. Do not invent a distance calculation.
- Stamp duty seed: **Maharashtra and Delhi only**, from spec 12.C.7 and `Docs/gold-real-estate/research/` (read `2026-12-01-spike-0d-ready-reckoner-pdfs-and-maharashtra.md` and the real-estate sources note). Where the notes give a rate, use it and fill `source_notification_url`; where a rate is disputed (joint with a woman: 6.5% vs 7%) seed the conservative reading and record the dispute in a `note` column in the seed file. Do not seed any other state. Mumbai is 6%, no local body tax.
- Estimator returns `None` for an unseeded state; the women's concession is residential only and lost with a male co-owner on the deed.

## Update 10 Dec (after your first report; this overrides the lines above)
- **Duplicate check is removed from H-R1** (it needs the spine models from H-F1; it moves to H-R3). Do not write `duplicates.py` or its test.
- **Model registration is authorised:** add the one import line for your models to `backend/app/models/__init__.py`.
- **Stamp-duty seed (decide and report, do not stop):** build the table, the seed loader and the estimator completely. Seed **Maharashtra** from the research notes you have, each row with `source_notification_url = null` and a `note` of `"third-party guide; verify against the state notification"`; do not invent a URL. **Delhi: no rows yet**: the estimator returns `None` for Delhi until Claude supplies verified rows, and a test (`test_delhi_returns_none_until_seeded`) says so. Never invent a rate. Name the data gap in the report under `Not built because`.
- Do not run shell commands (including PowerShell `Get-Content`); read files with your file tools.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), `For Claude to run:` (Postgres-only and TestClient tests), `Decisions`, open questions, drift found. Do not commit; Claude reviews and merges.
