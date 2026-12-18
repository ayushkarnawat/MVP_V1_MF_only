---
artifact: prd
version: "1.0"
created: 2026-12-18
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic 0099)"
product: Unifolio
module: PDF export and reports
type: retrospective
---

# PRD-16: PDF export and reports

> **Retrospective PRD (written 18 Dec 2026 from the built system).** This module was built from decision documents and plans before a PRD of this number existed. This file records what is built and the rules it follows, and points to the original design material. It does not invent requirements; anything not confirmed in code is listed under Open questions.

## Purpose
Let a user download a branded PDF of their portfolio analysis and of specific reports (Tax, Journal, What-if), matching the owner's sample PDF.

## Users
Signed-in members exporting for themselves, their family or an adviser.

## Scope (built)
Full report export (`POST /export/report`) with progress, single-use download and delete; document reports (`/reports`: Tax, Journal, What-if) that can also be kept in Vault > Reports; print routes `/print/report` and `/print/document` in the customer SPA.

## Out of scope / deferred
Data the sample shows but the screens lack is not included. PAN never prints. Real-export pass on staging after `qa-fixes-rc2` is pending QA round 3 Part B.

## User flows
Click Export, choose scope, watch honest progress, download once. Reports: request, poll `/reports/jobs/{job_id}`, download or re-run (`/reports/{document_id}/again`).

## Functional requirements
FR-1 PDF prints the screens' own components in print versions; heavy sections (Portfolio History, Benchmark Comparison, Cash Flow yearly, Overlap heatmap, Overview value over time and SIPs) have static or table versions. FR-2 cover, contents, header/footer, headings and notes page match the sample. FR-3 limits: 2 concurrent exports, 15-second per-user cooldown, 40 MB cap, browser closed after 120 idle seconds.

## Business rules
The print page reads data with a short-lived pass (HMAC, 180 seconds, allow-listed read routes), not the user session. `EXPORT_PASS_SECRET` and `EXPORT_API_ORIGIN` are required outside development. Any speed change must pass the page-by-page look gate (`backend/scripts/export_look_gate.py`).

## Data
Files in object storage via `stored_objects`; job state in the export job directory. Routes: `Docs/API-Reference.md` (`export`, `reports`).

## Edge cases
Chromium not started; print page cannot reach `EXPORT_API_ORIGIN`; member names containing page markers (stripped); expired pass.

## Non-functional notes
Needs enough `/dev/shm` and memory in the backend container. A diagnosis script exists (`backend/scripts/diagnose_export_pipeline.py`).

## Code map
`backend/app/services/export/`, `backend/app/services/reports/`, `backend/app/api/export.py`, `backend/app/api/reports.py`, `frontend/src/print/`, `frontend/src/features/export/`.

## Test coverage pointers
Export tests in `backend/tests/`; fidelity and look gate (`Docs/Testing-Strategy.md`).

## Open questions
Whether the real exports pass on staging after rc2; the document print page job id fix of 17 Dec.

## References
`Docs/adr/ADR-019-PDF-Export-with-Headless-Chromium.md`, `ADR-020`.
