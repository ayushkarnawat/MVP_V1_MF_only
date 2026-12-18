# ADR-019: PDF reports are printed by a server-side headless Chromium from the app's own print pages

**Status:** Accepted and built (Batch I, M4, 24 Nov 2026; patches 26 Nov and later). Performance work (heavy sections, warming) is partly open.
**Date decided:** 24 Nov 2026 (option C), security review 24 Nov, patch scope 25 to 26 Nov 2026.
**Deciders:** Owner (option C), Claude (orchestrator); an independent Opus security review found no blockers.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
The owner supplied a sample PDF (cover, contents, running header and footer, tab headings, notes page). The report must match it and print the same charts and tables the screens show.

## Decision
1. **Option C:** the PDF prints the screens' own components in print versions; only the heavy sections whose screens cannot print (Portfolio History, Benchmark Comparison, Cash Flow yearly, Overlap heatmap with a name key, Overview value over time and SIPs) get static or table versions. The cover, contents, header/footer, headings and notes page match the sample. Data the sample shows but the screens lack is **not** included. PAN never prints. The Fund Quality Scorer section is printed only when its flag allows.
2. **Rendering:** the backend runs headless Chromium through **Playwright** (`playwright==1.62.0`, `playwright install --with-deps chromium` in the `Dockerfile`) against the frontend's `/print/report` and `/print/document` routes (`frontend/src/print/`, dispatched from `main.tsx`). `backend/app/services/export/` holds `render.py`, `browser_pool.py`, `jobs.py`, `pass_token.py`, `pass_routes.py`, `pdf_pages.py`, `timing.py`. `pypdf` splices a contents-only second print.
3. **Access to data from the print page uses a short-lived pass, not the user's session.** A pass (`exp1.` prefix, HMAC with `EXPORT_PASS_SECRET`, audience `export-render`, 180-second lifetime, tied to a job and scope) is valid only for an allow-list of read routes (`PASS_READ_ROUTES`) and is bound to a proof carried in the URL fragment. `EXPORT_PASS_SECRET` (32 characters, 8 distinct) and `EXPORT_API_ORIGIN` are required settings everywhere except `development`; `FRONTEND_BASE_URL` must be HTTPS.
4. **API:** `POST /export/report` starts a job, `GET /export/report/{job_id}` reports honest progress, `GET .../file` is a single-use download, `DELETE` removes it. Limits: at most 2 concurrent exports, 15-second per-user cooldown, 40 MB PDF cap, a lazily started browser closed after 120 idle seconds.
5. **Renderer hardening:** navigation limits, member names stripped of `[[` and `]]` (page markers), blocking file locks and database calls moved off the event loop (`asyncio.to_thread`).
6. **Look gate:** any speed change must pass a page-by-page image comparison against a saved baseline (QA-19 A, 25 Nov); `scripts/export_look_gate.py`.
7. Reports can also be kept in Vault > Reports (ADR-020, owner call 1 Dec).

## Alternatives considered
The owner "chose C" among options A, B and C described in `Docs/orchestration/2026-11-24-print-audit.md` (not re-read in this pass); the reasons options A and B were rejected are rationale not recorded in `decisions.md`.

## Consequences
- Slow: the final `page.pdf` dominated (212 to 218 s of 216 to 264 s for a full 24-section report on staging, 25 Nov); the target "under 2 minutes" (QA-18) is not confirmed met. The contents page numbers failed on full reports in the 25 Nov measurement.
- On staging on 16 Dec 2026 the Tax report and every PDF export failed with `print_error`, recorded as a server printing-setup problem (decisions.md, 16 Dec). Status after that is not recorded.
- Accepted open security items: unclaimed PDFs removed only when another export call reaches the container; a pass is not tied to its job still running; WebSocket/WebRTC from the print page not filtered; 401 versus 403 reveals a genuine pass; Chromium runs without its own sandbox in the container.
- ADR-004's idea of storing generated exports in S3 was not adopted: files are written under `export_job_dir` and deleted after download.
- The "no Playwright in production" ruling of 12 Oct 2026 applied to the disclosure engine only; the export introduced Playwright as a production dependency on purpose.

## Evidence
`decisions.md` 24 Nov, 25 Nov, 26 Nov, 16 Dec 2026; `Docs/superpowers/plans/2026-11-17-batch-i-pdf-export-plan.md`, `2026-11-25-export-speed-plan.md`; `Docs/orchestration/2026-11-25-export-timing-result*.md`; `backend/app/api/export.py`, `backend/app/services/export/`; `frontend/src/print/`.
