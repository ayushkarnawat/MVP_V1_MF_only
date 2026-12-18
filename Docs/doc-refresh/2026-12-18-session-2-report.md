# Documentation refresh, session 2 report (18 Dec 2026)

Continues the lane run in `00-brief.md`. Code truth: `36a7d8f1` (`qa-fixes-rc2`), Alembic 0099, read from `C:/Users/Dell/lanes/unifolio-q2-rel` (read-only). Nothing committed or pushed.

## Done this session
| File | Change |
|---|---|
| `Docs/PRDs/Database-Schema-Unifolio.md` | v3.0: status banner, Part A/B/C structure, Part C = generated catalogue of all 118 tables (32 model modules) from the models; stale RDS/S3 wording fixed |
| `Docs/API-Reference.md` | NEW: 413 routes in 80 router modules, generated from the routers, with auth dependency per route |
| `Docs/PRDs/TDD-Unifolio.md` | v2.0 rewritten: LeapSwitch VM, 118 tables, 413 routes, domain packages, flows, NFRs, risks |
| `Docs/PRDs/ADR-Technical-Stack-Decisions.md` | v2.0: index table with current status of ADR-001..008 and pointer to ADR-009..025; update notes on ADR-003/004/005/006; ADR-008 status |
| `Docs/PRDs/App-Flow-Unifolio.md` | v2.0: Part A navigation map (boot paths, auth gate, 67 registered routes generated from `shell/routes`); old flow kept as Part B |
| `Docs/PRDs/Design-Schema-Unifolio.md`, `Design-Brief-Unifolio-updated.md`, `Design-Brief-Unifolio.md` | Status headers; added token files; old brief marked Historical |
| `Docs/PRDs/Migration-Plan-SQLite-to-Postgres.md` | Marked Historical (largely executed) |
| `Docs/PRDs/PRD-02`, `03`, `04`, `05`, `06` | Status addendum at top (bodies not rewritten); PRD-05 AWS wording fixed |
| `Docs/PRDs/PRD-11`, `15`, `16`, `19`, `20`, `21` | NEW retrospective PRDs (were referenced by `Docs/README.md` and PRD-00 but missing) |
| `Docs/PRD-03-Main-Dashboard.md`, `Docs/PRD-04-MF-Analytics-Dashboard.md` | Marked as historical duplicates of the `Docs/PRDs/` versions |
| `README.md` | Written (was 17 bytes) |
| `AGENTS.md`, `CLAUDE.md` | Stack, read order, commands and non-negotiables corrected; CLAUDE.md Session State reduced to a pointer (old paragraphs are in git history and `log.md`) |
| `Docs/README.md` | PRD-15/16/19/20/21 links made exact |

## Conflicts found (code vs docs)
- Database schema doc described ~22 tables and AWS RDS; code has 118 tables on PostgreSQL 16 in Docker on the VM.
- PRD-04 listed cap-wise composition, overlap, scenario simulator, PDF export as deferred; all are built (`DEFERRED_FEATURES.md` section B).
- ADR-003/004/005/006 were presented as current; they are superseded or amended by ADR-009, 012, 017.
- `backend/app/config.py` and `main.py` comments still say S3 storage is "not yet built" (see `L3-config-notes.md`).
- `Docs/PRDs/PRD-12`, `13`, `14`, `17`, `18`, `09`, `10` exist only in this docs worktree (not on `release/qa-fixes-2`'s `Docs/PRDs/`); they must travel with the handoff.

## Not done / not verified (needs a follow-up pass)
- Part B of the schema doc (original `users` to `sessions` design notes) was not line-by-line reconciled with Part C; Part C wins.
- PRD-02, 03, 04, 05, 06 bodies were not rewritten; only the addendum is verified. `Updated-CAS-PRD.md`/`Updated-CAS-App-Flow.md` and PRD-01 were touched by the earlier lane only.
- The retrospective PRDs (11, 15, 16, 19, 20, 21) summarise ADRs, PRD-00 rows, routes and file layout; field-level behaviour and screens were not re-derived. Admin modules that are complete screens were not audited.
- Per-route request/response bodies are not in `API-Reference.md` (schemas are the contract).
- Append-only history (`log.md`, `decisions.md`, `backend.md`, `database.md`, orchestration records) was deliberately not edited; `backend.md` and `database.md` still end at Nov 2026.
- Competitor, intern and analytics-spec folders under `Docs/` were not reviewed.
- Open questions carried from `L8-report.md` are unchanged.

## Follow-up pass (same day): items listed above as "not done"
| Item | Result |
|---|---|
| PRD-02 to 06 bodies | Each now has an "As built" requirement-by-requirement table checked against code (status: Built, Changed, Removed, Not built, Not re-verified). Bodies were not rewritten; the table wins. |
| New PRDs 11, 15, 19, 20, 21 | Field-level facts added: score weights verified in `score_config.py`; admin screens listed from `AdminApp.tsx` (only `pipelines` is unbuilt); 8 placeholder shell routes named; profile routes and pages listed; planning screens listed. |
| Schema Part B | Reconciled by script against the models: only `fund_scores` (dropped, 0097) and `pending_identity_verifications.used_at` are doc-only; code-only columns are listed per table. |
| `database.md`, `backend.md` | Catch-up entries appended (migrations 0054 to 0099 one-liners; backend surface). `log.md` and `decisions.md` untouched. |
| Competitor, Intern, CAS Parsers, analytics, superpowers, investigations | Status README added to each; contents not edited. Analytics README maps each attribute to its built state. |

### Conflicts found in this pass
- PRD-06 says the nav-shell contract removed the route `overlap/compare`; the route is still registered (`portfolio-mutual-funds-overlap-compare.route.tsx`).
- PRD-06 section 4.2 (chart-type picker per allocation breakdown) is not built.
- PRD-02 FR-2a (PIN or biometric login) is not built.
- Five registered shell routes plus `/portfolio/debt` and `/liabilities` are placeholders, so Direct Stocks, US Stocks, FDs and bonds, and Liabilities have no screens.

### Still unverified
Microcopy and FR-2/FR-3 wording in PRD-02; "today's gain" same-day NAV rule; Direct/Regular badge; empty-member placeholders; whether TRI series are loaded; PRD-06 deferred CoverageBanner reason list and Valuation edge states; exact fields on each profile tab.
