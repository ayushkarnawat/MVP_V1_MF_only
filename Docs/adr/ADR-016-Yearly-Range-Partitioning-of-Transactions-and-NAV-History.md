# ADR-016: `transactions` and `nav_history` are range-partitioned by year on Postgres

**Status:** Accepted. Recurring operational duty: new yearly partitions must exist before 1 January of each year (2027 and 2028 added by migration 0072; the next set is not created).
**Date decided:** Database schema v1.1 (July 2026, before migration 0001); 2027/2028 partitions added Dec 2026 (migration 0072, Explore X0).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
`nav_history` holds about 22 million rows (2006 to date, staging, Oct 2026) and `transactions` grows with every import. Date-bounded reads dominate (NAV on a date, ledger by period).

## Decision
- On PostgreSQL both tables are `PARTITION BY RANGE (date)` with one partition per calendar year, plus a `_default` partition (`0001_initial_schema.py`: transactions 2020 to 2026; nav_history 2015 to 2026). The primary key of `transactions` is `(id, date)`.
- On SQLite (development and most unit tests) the tables are plain tables. Hand-written DDL branches by dialect inside migration 0001; later migrations alter the partitioned parent so every partition receives the change (for example 0032, 0059).
- Consequences for design: enum-like columns on `transactions` are `VARCHAR` plus `CHECK` (not native enums; migration 0010); unique keys must contain the partition key `date` (0026, and the planned `(folio_id, external_ref, date)` for MF Central); foreign keys to the partitioned table need Postgres 12 or later (0027).
- Migration 0072 refuses to run if a `_default` partition already holds rows dated 2027 or 2028, and verifies the new tables are real attached partitions.

## Consequences
- **A row dated into a year with no partition lands in the default partition and blocks the later creation of that year's partition.** The owner's build freeze target (decisions.md, 7 Dec 2026, OD-7) was to have 2027 partitions live before 2 Jan 2027 06:00 IST. After 2028 a new migration is needed; there is **no automatic partition-creation job** (unverified: none found in `backend/scripts/jobs/` or the crontab).
- Postgres-only behaviour must be tested on Postgres (`tests/functional_postgres/`).

## Evidence
`backend/alembic/versions/0001_initial_schema.py`, `0010`, `0026`, `0027`, `0032`, `0072`; `decisions.md` 6 Oct 2026 (Phase checkpoints), 7 Dec 2026; `Docs/PRDs/Migration-Plan-SQLite-to-Postgres.md`.
