# P1-c2: Investment Journal (item 02) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first.

**Goal:** Mutual Funds › Journal: notes workspace (TipTap, editor JSON) with types, versions, search, collections, attachments, review dates, the event feed with "Worth noting", and pre-linked entry points.

**Architecture:** `services/journal/`, `services/events/` (registry, 14 generators, worth noting), `api/journal.py`; events pulled from our tables after confirm and nightly (CAS and MF Central alike). Lazy `features/journal/`; other features reach it only via `lib/journal/noteIntent.ts` and `components/journal/NoteThisButton.tsx`.

**Tech Stack:** master plan; TipTap free extensions (Q30): StarterKit, Underline, Link, TaskList/TaskItem, Table (+Row, Cell, Header), Placeholder, Mention + suggestion, CharacterCount, Typography.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` v12: item 02, sections 3 and 7; Q6-Q8, Q29-Q31, Q40, Q41, Q63, Q64. Mockups `02` states 1-14.

**Global Constraints:** inherits the master plan's Global Constraints. Verbatim from the spec: "stored as editor JSON, never raw HTML"; "each save after a pause of 2 minutes keeps the earlier version"; attachments "10 MB each", "deleted with the note (after the note's 30-day trash) and with the account"; "An empty draft is never saved"; "Dismissed or noted suggestions don't return for the same event"; "nothing at all on a member's first import"; a later import "only when there are real events (a new fund, an SIP stopped, a fund fully sold)"; FTS with "the simple configuration". 

**Review Focus:** 1. script in a note [Task 2, 14]; 2. stale tab overwrites a newer save, versions per keystroke [Task 3]; 3. `from_history` from coverage that already includes this import [Task 5, CAS / MF Central / mixed]; 4. attachment read by another account or surviving the purge [Task 8]; 5. advice wording in suggestions [Task 6].

**Waits for:** P1-0a, P1-0b, P1-c1, P1-b merged (wave-2 gate).

**Branches and folders:** `batch/p1-c2` from `mf-candidate`; `-be` (Codex-2) and `-rt` at `C:\Users\Dell\lanes\unifolio-p1-c2-{be,rt}`; AG-2 `ag/p1c2-<task>` at `C:\Users\Dell\ag-p1-c2`; check lanes `p1c2`, `ag-p1-c2`. Migration `p1-c2_journal_tables.py` (unnumbered).

## File Structure

| Path | Action | Responsibility |
|---|---|---|
| `backend/app/models/journal.py`, the migration, `services/journal/*`, `services/events/*`, `api/journal.py`, `scripts/jobs/journal_nightly.py`, tests | Create | Tasks 1-9 |
| `backend/app/api/imports.py` (L375), `services/import_/schemas.py` (L222), `services/auth/account_deletion.py` (L81), `main.py` | Modify (Claude) | Task 10 |
| `frontend/src/features/journal/**`, `lib/journal/noteIntent.ts`, `components/journal/NoteThisButton.tsx` | Create | Tasks 11-17 |
| `frontend/package.json`, `features/mutual-funds/frame/{tabs.ts,MutualFundsFrame.tsx}`, `shell/routes/portfolio-mutual-funds-journal.route.tsx`, `shell/layout/TopBar.tsx` | Modify/Create (Claude) | Task 11 |
| `features/individual-fund/OverviewPage.tsx`, `mutual-funds/transactions/Ledger.tsx`, `mutual-funds/overlap/TopPairs.tsx`, `import/ImportFlow.tsx`, `mutual-funds/xray/XrayChangeTable.tsx`, `folio-health/FixDrawer.tsx` | Modify (Claude) | Task 18 |

## Task list

| # | What | Builder | Days | Gate |
|---|---|---|---|---|
| 0 | Lanes, baseline | Claude | 0.25 | |
| 1 | Models, migration | Codex-BE | 1 | G1, M2 |
| 2 | Editor JSON safety | Codex-BE | 1 | G1 |
| 3 | Notes, versions, trash | Codex-BE | 2 | G1 |
| 4 | Types, templates, search, collections | Codex-BE | 2 | G1 |
| 5 | Events registry | Codex-BE | 1.5 | G1 |
| 6 | 14 generators | Codex-BE | 3 | G1 |
| 7 | Worth noting, review due | Codex-BE | 1.5 | G1 |
| 8 | Links, blocks, attachments, lifecycle | Codex-BE | 2 | G1, Opus |
| 9 | API routes | Codex-BE (Claude runs) | 1.5 | G1 |
| 10 | Backend wiring, cron | Claude | 0.5 | |
| 11 | TipTap, tab, route, TopBar | Claude | 0.75 | bundle |
| 12 | Workspace red tests | Codex-RT | 1.5 | |
| 13 | Workspace UI | Antigravity | 4 | G2, M3 |
| 14 | Suggestions/editor red tests | Codex-RT | 1 | |
| 15 | Suggestions/editor UI | Antigravity | 3 | G2, M3 |
| 16 | Entry-point red tests | Codex-RT | 0.5 | |
| 17 | Drawer, button, import line UI | Antigravity | 1.5 | G2, M3 |
| 18 | Entry points in hosts | Claude | 1 | G2 |
| 19 | Review, merge | Claude | 0.5 | |

Commit: `git add <task files>`; `git commit -m "feat(p1-c2): <task>"`; never `-A`.

### Task 0: Lanes (Claude)
- [ ] Branches, check-script lines, baseline (`test_imports_routes.py`, `test_account_deletion_routes.py`, `MutualFundsFrame.test.tsx`, `TopBar.test.tsx`), handoffs, packets.

### Task 1: Models and migration (Codex-BE)
**Files:** `models/journal.py`, migration; `tests/models/test_journal_models.py`, `tests/functional_postgres/test_journal_search_pg.py` (Claude runs).
**Produces** (`uuid.UUID`; columns per spec "Database"): `JournalNote` (`type` = built-in key or `"custom"`, `title str(200)`, `version=1`, `deleted_at?`), `JournalNoteType` (`colour` palette key; unique `(user_id, name)`), `JournalNoteLink` (PK `note_id, kind, target_id str(64)`; index `(kind, target_id)`), `JournalNoteVersion` (PK `note_id, version`; + `title`), `JournalCollection`, `JournalAttachment` (`stored_object_id` FK `stored_objects`), `PortfolioEvent` (`dedupe_key` unique; `noted_by_note_id` SET NULL; index `(user_id, from_history, dismissed_at, occurred_on)`).
- [ ] Tests: `test_portfolio_event_dedupe_key_unique` (`IntegrityError`); `test_link_index_exists`; `test_note_defaults`; Postgres `test_fts_index_simple_config` (indexdef has `gin`, `'simple'::regconfig`), `test_migration_additive`.
- [ ] `cd backend && pytest tests/models/test_journal_models.py -q` → FAIL `ModuleNotFoundError: app.models.journal`; implement (GIN on postgresql only: `to_tsvector('simple', coalesce(title,'')||' '||coalesce(body_text,''))`); PASS; commit.

### Task 2: Editor JSON safety (Codex-BE)
**Files:** `services/journal/doc.py`; `tests/services/journal/test_doc.py`.
**Produces:** `ALLOWED_NODES` (StarterKit nodes, task list, table, `mention`, `fundBlock`, `factsBlock`, `attachment`; heading 1-3), `ALLOWED_MARKS` (`bold italic underline link code`), `UnsafeDoc(ValueError)`, `validate_doc(doc: dict) -> dict` (clean copy; raises on unknown node or mark, href not `https:`/`mailto:`/`/portfolio/`, depth > 40, > 512 KB; drops unlisted attrs), `doc_text`, `mention_links -> set[tuple[str, str]]`, `word_count`.
- [ ] Tests: `test_rejects_unknown_node_and_js_link`; `test_drops_unlisted_attrs`; `test_doc_text_and_words` (`ALPHA_NOTE`: 148 words); `test_mentions_become_links`. `pytest tests/services/journal/test_doc.py -q` → FAIL `ImportError`; implement; PASS; commit.

### Task 3: Notes, versions, trash (Codex-BE)
**Files:** `services/journal/notes.py`; `tests/services/journal/test_notes.py`.
**Produces:**
```python
@dataclass(frozen=True)
class NoteLinkIn: kind: str; target_id: str
class StaleNote(Exception): current: JournalNote
class EmptyNote(ValueError): ...
def create_note(db, *, user_id: uuid.UUID, member_id: uuid.UUID | None, type_key: str, title: str, body_doc: dict,
                links: Sequence[NoteLinkIn], snapshot: dict | None = None, note_date: date | None = None, tags: Sequence[str] = (),
                review_on: date | None = None, custom_type_id: uuid.UUID | None = None, from_event_id: uuid.UUID | None = None,
                now: datetime | None = None) -> JournalNote
def update_note(db, *, user_id, note_id, expected_version: int, changes: NoteChanges, now=None) -> JournalNote
def restore_version(db, *, user_id, note_id, version: int, expected_version: int) -> JournalNote
def snooze_review(db, *, user_id, note_id, today: date, months: int = 3) -> JournalNote
def add_follow_up(db, *, user_id, note_id, today: date) -> JournalNote
# also soft_delete, restore_from_trash, purge_trash(db, now) -> int, set_pinned, list_versions
```
`member_id` becomes a `member` link (no member column). Links = given ∪ `mention_links`. `from_event_id` sets `noted_by_note_id`. `version` +1 per save; a version row only when `now - updated_at >= 120 s`.
- [ ] Tests (`db_session`, `rahul`): `test_create_note_contract_for_what_if` (P3's exact call with `type_key="fund_note"`, one scheme link, `snapshot={"whatif": {...}}` → links `{("scheme", A), ("member", rahul.member_id)}`, `version == 1`); `test_empty_note_never_saved` (`EmptyNote`, 0 rows); `test_stale_save_409_keeps_newer` (expected 1 on v2 → `StaleNote`, `current.version == 2`); `test_version_kept_only_after_two_minute_pause` (saves t0, +30 s, +90 s → 0 rows; +210 s → 1 row with the +90 s body); `test_restore_version_writes_new_version` (v1 on v3 → v4); `test_purge_after_30_days_only` (29 d kept, 31 d purged); `test_other_account_note_is_not_found`.
- [ ] `pytest tests/services/journal/test_notes.py -q` → FAIL `ImportError`; implement; PASS; commit.

### Task 4: Types, templates, search, collections (Codex-BE)
**Files:** `services/journal/{types,search}.py`; `test_types.py`, `test_search.py`, Postgres case.
**Produces:** `BUILTIN_TYPES` (key, label, token) in order: `fund_note` "Fund note" `--c3`, `goal` "Goal" `--c1`, `life_event` "Life event" `--c7`, `market_view` "Market view" `--c6`, `advisor_ca` "Advisor / CA" `--c4`, `idea_watchlist` "Idea / watchlist" `--c2`, `lesson` "Lesson learnt" `--c5`, `free_note` "Free note". `template_for(type_key, custom) -> dict` (Advisor / CA: "What we discussed", "What we decided", "Action items"; Fund note: "Why I'm holding", "What would change my mind"; custom: its headings). `create_type`, `rename_type`, `recolour_type`, `archive_type`, `merge_types -> int`, `type_counts -> dict[str, int]`. `search_notes(db, *, user_id, q=None, view: Literal["all","pinned","review_due","trash"]="all", type_key=None, custom_type_id=None, tag=None, link=None, member_id=None, date_from=None, date_to=None, today) -> list[NoteListItem]`, newest first; `q` over title + body (Postgres `plainto_tsquery('simple', q)`, SQLite `ILIKE`), tags, linked scheme names. `NoteListItem(id, type_key, custom_type_id, title, excerpt, note_date, tags, chips, has_review, pinned)`. Collections: `create_collection(db, *, user_id, name, filter: CollectionFilter)` (= the `search_notes` filters), list, reorder, delete.
- [ ] Tests: `test_builtin_order_and_labels`; `test_advisor_template_headings`; `test_custom_type_template_from_headings` ("Insurance review", `pink`); `test_merge_moves_notes` (2 + 1 → 3); with `journal_seed` (the 18 `WORKSPACE` notes): `test_search_tax_two_results` (`["Harvest ₹1.25 L LTCG before March","Annual review with CA"]`), `test_search_by_linked_fund_name`, `test_review_due_view` (2027-01-02 → 2), `test_collection_applies_filter` (Priya → `["Priya's job change"]`); Postgres `test_fts_simple_does_not_stem`.
- [ ] `pytest tests/services/journal/test_types.py tests/services/journal/test_search.py -q` → FAIL; implement; PASS; commit.

### Task 5: Events registry (Codex-BE)
**Files:** `services/events/registry.py`; `tests/services/events/test_registry.py`. **Consumes:** `coverage_for_member` (P1-0b).
**Produces:** contract names, plus `EventContext(user_id, member_id, import_id | None, now, window)`, `PriorWindow(first_date, covered_to)`, `prior_window(db, member_id, import_id) -> PriorWindow | None` (other imports confirmed before this one; `None` = first import), `RunResult(written, new, history, new_kinds)`, `run_after_import_detail(db, import_id) -> RunResult`. Import: `from_history = window is None or occurred_on <= window.covered_to or occurred_on < window.first_date`; nightly: `occurred_on < min(first_date)` (no coverage: true). Duplicates skipped; a raising generator is logged and skipped.
- [ ] Tests parametrised `cas_member`, `mfc_member`, `mixed_member` (P1-0b builders): `test_first_import_all_history` (`new 0`); `test_later_import_only_after_covered_to_is_new` (to 09-30 then 10-31 → only October new); `test_earlier_history_import_is_history`; `test_same_period_other_route_writes_nothing_new`; `test_failing_generator_does_not_stop_others`.
- [ ] `pytest tests/services/events/test_registry.py -q` → FAIL; implement; PASS; commit.

### Task 6: The 14 generators (Codex-BE)
**Files:** `services/events/{__init__,generators}.py`; `test_generators.py`.
**Consumes:** `sip_series`, `missed_instalments` (`dashboard/sip.py`), `compute_overlap`, `compute_lookthrough_table`, `build_fund_xray` (P1-c1), `scheme_fund_managers`, `get_setting`. **Produces:** `GENERATORS: dict[str, Generator]`, `facts_text(event, names) -> str`, `REAL_IMPORT_KINDS = ("new_fund","sip_stopped","fund_sold_out")`, seam `scheme_changes(db, since) -> list[SchemeChange]` (`[]`).
Dedupe `kind:member-or-user:subject:period`. Import: `new_fund`, `fund_sold_out`, `sip_started`, `sip_changed`, `statement_imported` (timeline only). Nightly: `sip_stopped` (2 missed), `overlap_rising` (vs 3 months ago ≥ `journal.overlap_rise_pct`), `xray_big_change` (top-3 fund, new + exited ≥ 1), `stock_exposure` (crosses `journal.stock_line_pct`), `fund_under_small` (`overview.small_holding_pct`), `manager_changed` (two latest `reference_period`s differ), `scheme_changed` (seam), `big_market_day` (year's largest move), `long_silence` (`journal.silence_months`). Facts as strings, one decimal, "%"; text per the spec's examples; new settings 10, 5, 12 (Conflict 3).
- [ ] Tests: a known answer per kind, e.g. `test_overlap_rising_known_answer` (38 → 52: "Alpha Flexi Cap and Beacon Large Cap now share 52% of their holdings, up from 38% in July."), `test_overlap_below_threshold_none` (45 → 49), `test_sip_stopped_two_missed` ("Echo ELSS: no SIP instalment in October or November."), `test_manager_changed_from_reference_periods` ("Crest Mid Cap has a new fund manager from 1 Nov 2026."), `test_dedupe_key_stable_across_runs`, `test_facts_text_has_no_advice_words` ("should", "consider", "switch", "recommend", "buy").
- [ ] `pytest tests/services/events/test_generators.py -q` → FAIL; implement; PASS; commit.

### Task 7: Worth noting, review due (Codex-BE)
**Files:** `services/events/worth_noting.py`; `test_worth_noting.py`. **Consumes:** `notify(...)` (P1-0a), `fund_move_since` (Task 8).
**Produces:** `worth_noting(db, *, user_id, member_id=None, now, limit=4) -> WorthNotingOut` (`total`, `items[event_id, kind, label, text, source_label, occurred_on]`); `dismiss_event`; `draft_for_event(...) -> NoteDraft` (unsaved); `import_journal_summary(db, import_id, result) -> ImportJournalSummary(member_id, first_import, count, kinds)`; `worth_noting_facts(db, user_id: uuid.UUID, now: datetime) -> list[str]` (top 3 texts); `send_review_due(db, now) -> int`; `welcome_history_card(...) -> str | None`.
Rules: cards = not history, dismissed or noted; last 31 days; newest first. Labels "OVERLAP RISING"/"From: Overlap tab", "FUND MANAGER CHANGED"/"From: Factsheet", "NEW FUND"/"From: Import", "SIP STOPPED"/"From: Transactions". Summary counts `REAL_IMPORT_KINDS` only (first import 0). Review due → `notify(kind="journal_review_due", dedupe_key=f"journal_review_due:{id}:{review_on}")`, IST.
- [ ] Tests: `test_cards_hide_history_dismissed_noted` (total 6, 4 items); `test_dismissed_never_returns`; `test_import_summary_counts_real_kinds_only` (3); `test_first_import_summary_is_silent[cas_member|mfc_member]`; `test_review_due_notifies_once`; `test_worth_noting_facts_top_three`; `test_draft_for_overlap_event` (title "Overlap rising: Alpha Flexi Cap and Beacon Large Cap").
- [ ] `pytest tests/services/events/test_worth_noting.py -q` → FAIL; implement; PASS; commit.

### Task 8: Links, blocks, attachments, lifecycle (Codex-BE)
**Files:** `services/journal/{links,attachments,lifecycle}.py`; `test_links.py`, `test_attachments.py`, `test_lifecycle.py`. **Consumes:** store `put`, `read`, `delete`, `usage_bytes`, `ObjectNotFound` (P1-0a); `vault.upload_max_mb`, `vault.storage_mb`.
**Produces:** `backlinks`, `fund_notes`; `capture_fund_block(...) -> dict` (`scheme_id, captured_on, nav, value, units`); `fund_block_today(...)` (+ `nav_change_pct`); `fund_move_since(db, scheme_id, since, on) -> FundMove` (category via seam `category_move_since() -> str | None`); `context_facts(...)` (units, value, XIRR, ≤ 3 X-Ray rows, ≤ 5 notes); `attach(db, *, user_id, note_id, data, name, mime)` (JPEG/PNG/PDF by magic bytes, ≤ 10 MB, family ≤ 500 MB, `put(kind="journal_attachment")`), `read_attachment`, `remove_attachment`; `delete_journal_for_user(db, user_id) -> int`; `export_journal_for_user(db, user_id) -> dict`.
- [ ] Tests: `test_other_account_404`; `test_rejects_exe_named_png`; `test_rejects_over_10_mb`; `test_purge_after_30_days_shreds`; `test_snapshot_vs_today` (512.40 → 610.27 = `"19.1"`); `test_backlinks_by_fund`; `test_delete_and_export_cover_all_tables`.
- [ ] `pytest tests/services/journal/test_links.py tests/services/journal/test_attachments.py tests/services/journal/test_lifecycle.py -q` → FAIL; implement; PASS; commit.

### Task 9: API routes (Codex-BE, Claude runs)
**Files:** `api/journal.py`; `tests/api/test_journal_routes.py`. One route per Task 3-8 function under `/journal/` (`notes`, `notes/{id}` PUT with `expected_version` → 409 `{code:"stale", current}`, `versions`, `types`, `templates`, `collections`, `backlinks`, `worth-noting`, `events/{id}/dismiss|draft`, `timeline`, `fund-blocks/today`, `context`, `attachments` `no-store`) and `GET /funds/{scheme_id}/notes`; foreign ids 404; 422 `empty_note`/`unsafe_doc`.
- [ ] Tests: `test_create_then_stale_put_409`; `test_html_body_rejected`; `test_other_account_note_404`; `test_worth_noting_shape`; `test_attachment_no_store_header`; `test_fund_notes_route`. `pytest tests/api/test_journal_routes.py -q` → FAIL 404 (Codex BLOCKED); implement; PASS (Claude); commit.

### Task 10: Backend wiring (Claude)
- [ ] Tests first: `test_imports_routes.py::test_confirm_returns_journal_summary` (later CAS with a new fund → `first_import False, count 1`; first import → `True, 0`; same for an MF Central fixture import; a failing generator never fails confirm); `test_account_deletion_routes.py::test_hard_delete_removes_journal`. Then: router; confirm runs `run_after_import_detail` per member in a savepoint, returns additive `journal: list[ImportJournalSummary]`; deletion calls `delete_journal_for_user`; `journal_nightly.py` (`run_nightly`, `purge_trash`, `send_review_due`) via `run-job.sh` + `job_registry` row (`30 2 * * *` IST, late after 60 min). PASS; commit.

### Task 11: Front-end shell (Claude)
- [ ] Tests first: `TopBar.test.tsx` (`mf-02-topbar-note` after `mf-nt-bell`, `aria-label` "New note", member prefilled when one is selected); `MutualFundsFrame.test.tsx` ("Journal" before "Other Analytics"); `lib/journal/noteIntent.test.ts`. `wave-fe-check.sh p1c2 test shell/layout/TopBar.test.tsx features/mutual-funds/frame/MutualFundsFrame.test.tsx lib/journal/noteIntent.test.ts` → FAIL.
- [ ] Implement: TipTap at one exact version (no `^`); `tabs.ts` (contract ids + `journal`, "New" dot); lazy route; `noteIntent.ts`: `NotePrefill {typeKey?, title?, links: {kind, targetId, label}[], factsBlock?, eventId?, source: EntrySource}`, `openNote(prefill)` (event `unifolio:journal-note`), `useNoteIntent()`, `EntrySource` = one value per entry point (`journal|topbar|fund_page|row_menu|transaction|import|overlap|xray|tax|what_if|folio_health|contact|suggestion|review`); lazy `NoteDrawer` in TopBar. PASS; `build`: TipTap outside the entry chunk, size recorded; commit.

### Task 12: Workspace foundation and red tests (Codex-RT)
**Files:** `features/journal/{types,api,journalCopy,fixtures}.ts`, `editor/useAutosave.ts`; red tests `JournalPage`, `NoteList`, `NoteEditor`, `TypeMenu`, `CustomTypeDialog`, `VersionPanel`, `FirstVisit` (`.test.tsx`), `editor/useAutosave.test.ts`.
**Copy:** every visible string of states 1, 7, 8, 10, 11, 12, 13 verbatim from `02/<state>.html`, data parts as `{placeholders}` (e.g. "Saved · just now", "SNAPSHOT WHEN WRITTEN · {DATE}", "Since this note, {fund} NAV is {nav} and its category average {cat}. How did the decision play out?"), plus the standard line. **New (flag):** "Timeline", "Drafts", "COLLECTIONS", "Trash", "Download as PDF", "This note changed in another tab. Keep yours, keep theirs, or see both.", "Saved on this device. Sending when you're back online.".
**Fixtures:** one per state (`WORKSPACE`: 18 notes, counts 6, 3, 2, 2, 2, 1, 1, 0 and 2, 1; `REVIEW_DUE` today 2027-01-02; …) and `ALPHA_NOTE` (148 words).
- [ ] Red tests: `JournalPage` with `WORKSPACE` shows `mf-02-list-count` "18 notes", first `mf-02-list-item` `aria-current="true"`, `mf-02-footer` "148 words · Markdown shortcuts on"; plus each state's strings; Ctrl K focuses `mf-02-search`; "N" opens a note outside inputs; `useAutosave` saves after 1 s idle, keeps `journal-draft:<id>` (try/catch) offline, raises the 409 merge prompt. `wave-fe-check.sh p1c2 test features/journal` → FAIL; commit on `-rt`.

### Task 13: Workspace UI (Antigravity card)
- **Reference:** `02/01-workspace`, `07-type-menu-with-custom`, `08-create-a-custom-type`, `10-review-due`, `11-version-history`, `12-search`, `13-first-visit` (`.html`, `.dark.html`, `.png`, `.tree.json`); route `/portfolio/mutual-funds/journal`.
- **Tree:** `JournalPage` (header, frame tabs, `DateStrip`, standard line) > `FirstVisit` | `JournalWorkspace` > `JournalNav`, `NoteList`, `NoteEditor` (header, `ReviewBanner`, title, `NoteProperties`, `EditorToolbar`, content, footer); `TypeMenu`, `CustomTypeDialog` (`components/Modal`), `VersionPanel`.
- **Test ids:** `mf-02-new-note`, `mf-02-nav-{all|pinned|review-due}`, `mf-02-nav-type-{key}`, `mf-02-tag`, `mf-02-search`, `mf-02-list-count`, `mf-02-list-item`, `mf-02-editor-type`, `mf-02-save-state`, `mf-02-{pin|review-bell|history|download|more}`, `mf-02-editor-title`, `mf-02-props`, `mf-02-toolbar`, `mf-02-snapshot`, `mf-02-footer`, `mf-02-type-{menu|option|dialog|name|colour|headings|create}`, `mf-02-review-{banner|follow-up|snooze}`, `mf-02-version-{row|diff|restore}`, `mf-02-first-visit`, `mf-02-starter`.
- **States:** 1 `WORKSPACE`; 7 click type; 8 "Custom…"; 10 `REVIEW_DUE` (`ban b-w`); 11 "View history"; 12 "tax" with highlights; 13 `FIRST_VISIT`.
- **Regions:** card `grid-template-columns:232px 340px minmax(0,1fr); height:800px`; nav `padding:14px 12px`, rows `7px 10px` radius 8, active `--posbg`/`--pos`; list item `padding:12px 16px`, selected `--posbg` + `inset 3px 0 0` accent; editor `padding:18px 30px 24px`, title DM Sans 26px/700; properties `130px 1fr; row-gap:9px`; toolbar `padding:6px 8px; radius 10; --ui-elevated`, 30x30 buttons, "Fund snapshot" in `--pos`; snapshot `radius 12; padding:14px 16px`, 4 columns; icons Pin, Bell, History, Download, MoreHorizontal; type menu `width:300px`; version panel `width:380px`; first visit `padding:56px 24px`. Shadows, diff and custom colours: escalate (Conflict 6).
- **Allowed:** `features/journal/*.tsx`, `journal.module.css`. **Forbidden:** red tests, copy, fixtures, `api.ts`, shell, other features, `backend/**`. **Gate:** M3 (1440, 1280, 1536, light, dark).

### Task 14: Suggestions and editor red tests (Codex-RT)
**Files:** red tests `WorthNoting`, `InsertMenu`, `FundSnapshotBlock`, `ReviewBanner`, `TimelineView`, `ContextPanel`, `AttachmentChip`, `editor/extensions.test.ts`; fixtures `WORTH_NOTING`, `DRAFT_OVERLAP`, `INSERT_MENU`. **Copy:** all visible strings of states 2, 3, 9. **New (flag):** other kinds' labels, "Your journal now shows {years} years of {name}'s history.", "from history", context headings, "Document", "Remove".
- [ ] Assert: 4 cards, "See all 6"; dismiss calls `dismissEvent`; "Note this" loads `getEventDraft`; untouched draft calls no create API; "/" lists 7 rows in order; `@` lists funds, members, contacts; pasted `<img onerror>` leaves no `img` in `getJSON()`; history marked on the timeline. Run → FAIL; commit.

### Task 15: Suggestions and editor UI (Antigravity card)
- **Reference:** `02/02-suggestions-worth-noting`, `03-pre-filled-draft`, `09-template-and-insert-menu`; undrawn parts per Conflict 2 (Claude sketches, owner approves).
- **Test ids:** `mf-02-wn-{card|note|dismiss|see-all}`, `mf-02-draft-{banner|save|discard}`, `mf-02-facts`, `mf-02-insert-{menu|row}`, `mf-02-mention-list`, `mf-02-fund-block`, `mf-02-timeline-row`, `mf-02-context`, `mf-02-attachment`.
- **Regions:** container `padding:16px 18px`; grid `repeat(4,1fr); gap:12px`; card `radius 12; padding:14px; --ui-elevated`; label `xs b6` in `--c3`/`--c4`/`--c1`; first "Note this" `btn s`, rest `btn s o`; insert menu `width:300px`, 30x30 tiles `--hov`. Allowed, forbidden, gate as Task 13.

### Task 16: Entry-point red tests (Codex-RT)
**Files:** `components/journal/NoteThisButton.test.tsx`, `features/journal/{NoteDrawer,ImportJournalLine}.test.tsx`; fixtures `OVERLAP_ROW`, `IMPORT_LATER`, `IMPORT_FIRST`. **Copy:** states 4-6 ("{n} things worth noting from this statement: {kinds}", "Open Journal"). **New (flag):** "New note", "Open in Journal", "Why did I do this?", "Add note", "Note what I did", "Note a meeting".
- [ ] Button `<button data-clickable data-effect="open-note">` (PenLine) calls `openNote`; line hidden for `count 0` or `first_import`; drawer opens on the event, Esc closes, empty draft unsaved. Run → FAIL; commit.

### Task 17: Drawer, button, import line UI (Antigravity card)
- **Reference:** `02/04-…` (`btn o s`), `05-…` (line in the success `dlg`: `gap:10px; padding:12px 14px; radius 10; --ui-card`, `lnk sm` "Open Journal"), `06-…`; drawer undrawn (Conflict 2), styled as `VersionPanel`. **Test ids:** `mf-02-note-this`, `mf-02-drawer`, `mf-02-import-line`. **Allowed:** `NoteThisButton.tsx`, `NoteDrawer.tsx`, `ImportJournalLine.tsx`, `journal.module.css`. **Gate:** M3.

### Task 18: Entry points in hosts (Claude)
Built here: 1 New note + N (Task 13); 2 top bar (Task 11); 3 fund page (`OverviewPage.tsx`); 5 "Why did I do this?" (`Ledger.tsx`); 6 import line (`ImportFlow.tsx`); 7 overlap pair (`TopPairs.tsx`); 8 X-Ray row (`XrayChangeTable.tsx`); 11 "Note what I did" (`FixDrawer.tsx`). Hooks: 4 row menu (no host, Conflict 8), 9 Tax & Gains (P2-b1, `tax_year` link), 10 What-If (P3, `create_note` then `?note=<id>`), 12 Contacts (P1-c3, `typeKey:"advisor_ca"`), each via `openNote`.
- [ ] Per host: failing test (`mf-02-note-this` → `openNote`, exact links and source), add `<NoteThisButton>`, PASS; bump `guards.test.ts`; commit.

### Task 19: Review and merge (Claude)
- [ ] Sonnet branch review; Opus store-use check; suites, `tsc -b`, `oxlint`, `build`; merge per M2.

## QA rows
1. Rahul: starter opens a template; "Saved · just now"; reload keeps it; two tabs → merge prompt; offline edit sent later; pasted script never runs.
2. 9 MB PDF ok; 11 MB and renamed .exe refused; trash restore; gone after 30 days.
3. Later CAS with a new fund → one line, card on top; Asha's first CAS → no line, "from history" on Timeline; repeat via MF Central.
4. "Note this" from each host: right links and facts; untouched draft unsaved; dismissed card stays gone.
5. Review date today → one `journal_review_due`; Snooze 3 months; search "tax" → 2; collection "Priya"; custom type merge; version restore.
6. Account deletion clears rows, shreds files; export has 7 tables.

## Conflicts to resolve with the owner
1. **State 14 vs 5:** 14 ("Write a note / Not now / Don't ask again") contradicts the 1 Dec S3 rethink (state 5, Q64). Built 5 and 6 only.
2. **Undrawn UI:** Timeline, Drafts, Collections, Trash, context panel, attachments, Note drawer and button.
3. **Thresholds not in the spec:** overlap rise 10%, stock line 5%, silence 12 months, "this month" 31 days, big day = year's largest move.
4. **Scheme change log:** spec adds one; ledger gives no table. Seam returns `[]`.
5. **Types:** mockup's 8 names beat the spec's 6; 5 templates undrawn.
6. **No tokens:** `#8B5CF6 #0EA5E9 #F59E0B #EC4899 #14B8A6 #64748B #94A3B8`, diff highlights, shadows (stored as keys `violet sky amber pink teal slate`).
7. **"Her past…"** (state 6) needs a gender; use "{Name}'s past…"?
8. **Row menu** (entry 4): no host.
9. **Ownership:** Task 18 edits `xray/*` (P1-c1), `folio-health/*` (P1-b); Task 10 edits `api/imports.py`, `import_/schemas.py`, `auth/account_deletion.py` (also P1-0a).
10. **Category average move:** no service; seam `None`.
11. **Contract input:** `from_history` uses `prior_window`, since `member_coverage` already holds the new import after confirm.
12. **06/07 generators:** P1-b has no `folio_health` generator; P1-b or this plan adds it. P2-a registers 07's.

## Interfaces: Produces (for the contracts file)
- `services/journal/notes.create_note(...)` exactly as P3 calls it (plus optional keywords), key `fund_note`; `NoteLinkIn`; `doc.ALLOWED_NODES` (P3's `whatif_note_doc` uses heading, paragraph, table, bold).
- `services/events/worth_noting.worth_noting_facts(db, user_id: uuid.UUID, now: datetime) -> list[str]` (feeds P1-b's seam).
- Consumed (P1-c1): `disclosure_diff.diff_funds(previous, current, thresholds, actions=()) -> FundDiff`, `build_fund_xray`.
- Registry extras `EventContext`, `PriorWindow`, `prior_window`, `RunResult`, `run_after_import_detail`; `lifecycle.delete_journal_for_user`, `export_journal_for_user` (P1-ad-2); `ImportConfirmResponse.journal`.
- `lib/journal/noteIntent.ts` (`openNote`, `useNoteIntent`, `NotePrefill`, `EntrySource`), `NoteThisButton`, tab `journal`, `?note=<id>`, `journal.*` settings, job `journal_nightly`.

## Self-review
Every part of item 02 maps to a task; both ways in tested in Tasks 5, 7, 10; no debt dependency; ids `uuid.UUID`; under 30 KB.
